"""FastAPI dependency providers (singletons via functools.lru_cache).

The RAG pipeline is lazy-loaded on first use so the server starts even when
indexes are not yet built.  Endpoints that need the pipeline call
``get_rag_pipeline()`` which raises ApiError(503) if loading fails.

Vector backend selection
------------------------
Set the ``VECTOR_BACKEND`` environment variable to choose which retrieval
backend the API uses:

- ``"pickle"``  — load ``data/indexes/embedding.pkl`` (EmbeddingIndex, numpy)
- ``"chroma"``  — load ``data/indexes/chroma/`` (ChromaVectorIndex, ChromaDB)
- ``"bm25"``    — use BM25 only; no dense vector backend is loaded

When the variable is not set the backend is selected automatically:
- Use ``"pickle"`` if ``data/indexes/embedding.pkl`` exists.
- Fall back to stable BM25-only mode otherwise.

Chroma is explicit-only in API runtime because opening a multi-GB Chroma store
inside the web process can crash the Windows Python process.
"""

from __future__ import annotations

import logging
import os
from functools import lru_cache
from pathlib import Path

from medcall_dataset.config import load_config

logger = logging.getLogger(__name__)

# Project root is four levels up from this file:
#   src/medcall_dataset/api/deps.py  ->  medcall-tr-dataset/
_API_DIR = Path(__file__).resolve().parent
_PKG_DIR = _API_DIR.parent
_SRC_DIR = _PKG_DIR.parent
PROJECT_ROOT = _SRC_DIR.parent

DATA_DIR = PROJECT_ROOT / "data"
INDEXES_DIR = DATA_DIR / "indexes"
REPORTS_DIR = PROJECT_ROOT / "reports"
PROCESSED_DIR = DATA_DIR / "processed"
RUNTIME_LOGS_DIR = PROJECT_ROOT / "runtime_logs"

CHROMA_DIR = INDEXES_DIR / "chroma"


def _chroma_dir_is_populated() -> bool:
    """Return True when the Chroma persist directory exists and is non-empty."""
    if not CHROMA_DIR.exists():
        return False
    # Chroma stores at minimum a sqlite3 file; any non-empty dir signals population.
    return any(CHROMA_DIR.iterdir())


def get_vector_backend() -> str:
    """Return the active retrieval backend name.

    Priority order:
    1. ``VECTOR_BACKEND`` env var (explicit override).
    2. Auto-detect: pickle if available, else stable BM25-only mode.
    """
    explicit = os.environ.get("VECTOR_BACKEND", "").strip().lower()
    if explicit in ("chroma", "pickle", "bm25", "sparse"):
        return "bm25" if explicit == "sparse" else explicit

    if (INDEXES_DIR / "embedding.pkl").exists():
        return "pickle"

    # Keep the API process stable by not auto-loading a multi-GB Chroma store.
    # Chroma can still be enabled explicitly with VECTOR_BACKEND=chroma.
    return "bm25"


def is_mock_llm() -> bool:
    """Return True when the MOCK_LLM environment variable is truthy."""
    return os.environ.get("MOCK_LLM", "false").lower() in ("1", "true", "yes")


@lru_cache(maxsize=1)
def _load_pipeline():  # type: ignore[return]
    """Load and cache the RAG pipeline singleton.

    Raises RuntimeError if indexes are missing so callers can surface 503.
    Chooses the dense backend based on ``get_vector_backend()``.
    """
    from medcall_dataset.generation.llm_client import LLMClient, resolve_model, resolve_provider
    from medcall_dataset.indexing.bm25_index import BM25Index
    from medcall_dataset.indexing.embedding_index import EmbeddingIndex
    from medcall_dataset.indexing.chroma_index import ChromaVectorIndex
    from medcall_dataset.rag.hybrid_retriever import HybridRetriever
    from medcall_dataset.rag.rag_pipeline import MedCallRAGPipeline

    bm25_path = INDEXES_DIR / "bm25.pkl"

    if not bm25_path.exists():
        raise FileNotFoundError(
            f"BM25 index not found at {bm25_path}. "
            "Run `medcall build-index` first."
        )

    backend = get_vector_backend()
    logger.info("Loading BM25 index from %s", bm25_path)
    bm25 = BM25Index.load(bm25_path)

    if backend == "bm25":
        logger.info("Dense backend: disabled; using BM25-only retrieval")
        dense = None
    elif backend == "chroma":
        logger.info("Dense backend: ChromaDB at %s", CHROMA_DIR)
        dense: EmbeddingIndex | ChromaVectorIndex = ChromaVectorIndex(
            collection_name="medcall_chunks",
            persist_dir=CHROMA_DIR,
        )
    else:
        embedding_path = INDEXES_DIR / "embedding.pkl"
        if not embedding_path.exists():
            raise FileNotFoundError(
                f"Embedding index not found at {embedding_path}. "
                "Run `medcall build-index` first."
            )
        logger.info("Dense backend: pickle at %s", embedding_path)
        dense = EmbeddingIndex.load(embedding_path)

    retriever = HybridRetriever(bm25, dense)

    use_mock = is_mock_llm()
    configured_model = load_config().generation.model
    explicit_provider = os.environ.get("LLM_PROVIDER", "").strip().lower()
    explicit_model = os.environ.get("LLM_MODEL", "").strip()
    if explicit_provider:
        resolved_provider = explicit_provider
        resolved_model = resolve_model(explicit_provider, explicit_model or None)
    else:
        resolved_provider = resolve_provider(model=explicit_model or configured_model)
        resolved_model = resolve_model(
            resolved_provider,
            explicit_model or configured_model,
        )
    llm = LLMClient(model=resolved_model, provider=resolved_provider, mock=use_mock)
    pipeline = MedCallRAGPipeline(retriever, llm)
    logger.info(
        "RAG pipeline ready (mock_llm=%s provider=%s model=%s)",
        use_mock,
        resolved_provider,
        resolved_model,
    )
    return pipeline


def get_rag_pipeline():  # type: ignore[return]
    """FastAPI dependency: return the cached pipeline or raise ApiError 503."""
    from medcall_dataset.api.errors import ApiError

    try:
        return _load_pipeline()
    except FileNotFoundError as exc:
        raise ApiError(
            "pipeline_unavailable",
            str(exc),
        ) from exc
    except Exception as exc:
        logger.exception("Failed to load RAG pipeline")
        raise ApiError(
            "pipeline_unavailable",
            f"Pipeline failed to initialise: {exc}",
        ) from exc
