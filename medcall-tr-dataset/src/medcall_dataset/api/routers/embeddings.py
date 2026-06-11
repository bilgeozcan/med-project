"""Router for GET /api/embeddings/* — index stats, search, and chunk browsing."""

from __future__ import annotations

import logging
from functools import lru_cache
from typing import Any

from fastapi import APIRouter, Query

from medcall_dataset.api.deps import DATA_DIR, INDEXES_DIR, get_vector_backend
from medcall_dataset.api.errors import ApiError

logger = logging.getLogger(__name__)
router = APIRouter()

_CHUNKS_PATH = DATA_DIR / "interim" / "chunks.parquet"


def _cuda_available() -> bool:
    try:
        import torch
        return torch.cuda.is_available()
    except Exception:
        return False


def _sanitize(obj: Any) -> Any:
    """Recursively coerce numpy types to native Python so Pydantic can serialize them."""
    import math

    if obj is None or isinstance(obj, (str, bool)):
        return obj
    if isinstance(obj, float):
        return None if (math.isnan(obj) or math.isinf(obj)) else obj
    if isinstance(obj, (int,)):
        return obj
    if hasattr(obj, "tolist"):  # numpy.ndarray
        return _sanitize(obj.tolist())
    if hasattr(obj, "item"):  # numpy scalar (np.float32, np.int64, …)
        return _sanitize(obj.item())
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize(v) for v in obj]
    return obj


@lru_cache(maxsize=1)
def _get_indexes() -> tuple[Any, Any, Any]:
    """Return (bm25, dense, retriever) loaded via the shared pipeline loader.

    Raises ApiError(503) when indexes are not yet built.
    Respects the VECTOR_BACKEND env var / auto-detection from deps.get_vector_backend().
    """
    from medcall_dataset.api.deps import INDEXES_DIR as _INDEXES_DIR, CHROMA_DIR, get_vector_backend
    from medcall_dataset.api.errors import ApiError as _ApiError
    from medcall_dataset.indexing.bm25_index import BM25Index
    from medcall_dataset.indexing.embedding_index import EmbeddingIndex
    from medcall_dataset.indexing.chroma_index import ChromaVectorIndex
    from medcall_dataset.rag.hybrid_retriever import HybridRetriever

    bm25_path = _INDEXES_DIR / "bm25.pkl"

    if not bm25_path.exists():
        raise _ApiError(
            "pipeline_unavailable",
            f"BM25 index not found at {bm25_path}. "
            "Run `medcall build-index` first.",
        )

    backend = get_vector_backend()

    try:
        bm25 = BM25Index.load(bm25_path)

        if backend == "bm25":
            dense = None
        elif backend == "chroma":
            dense: EmbeddingIndex | ChromaVectorIndex = ChromaVectorIndex(
                collection_name="medcall_chunks",
                persist_dir=CHROMA_DIR,
            )
        else:
            embedding_path = _INDEXES_DIR / "embedding.pkl"
            if not embedding_path.exists():
                raise _ApiError(
                    "pipeline_unavailable",
                    f"Embedding index not found at {embedding_path}. "
                    "Run `medcall build-index` first.",
                )
            dense = EmbeddingIndex.load(embedding_path)

        retriever = HybridRetriever(bm25, dense)
        return bm25, dense, retriever
    except _ApiError:
        raise
    except Exception as exc:
        logger.exception("Failed to load indexes")
        raise _ApiError(
            "pipeline_unavailable",
            f"Failed to load indexes: {exc}",
        ) from exc


# ---------------------------------------------------------------------------
# GET /api/embeddings/stats
# ---------------------------------------------------------------------------


@router.get("/embeddings/stats")
async def get_embedding_stats() -> dict[str, Any]:
    """Return index statistics: total chunks, model name, load status, sources, vector backend."""
    from medcall_dataset.api.deps import CHROMA_DIR

    bm25_loaded = (INDEXES_DIR / "bm25.pkl").exists()
    embedding_loaded = (INDEXES_DIR / "embedding.pkl").exists()
    chroma_loaded = CHROMA_DIR.exists() and any(CHROMA_DIR.iterdir()) if CHROMA_DIR.exists() else False
    active_backend = get_vector_backend()

    total_chunks = 0
    embedding_model = "BM25 only"
    sources: dict[str, int] = {}

    if not bm25_loaded:
        return {
            "total_chunks": 0,
            "embedding_model": embedding_model,
            "bm25_loaded": bm25_loaded,
            "embedding_loaded": embedding_loaded,
            "chroma_loaded": chroma_loaded,
            "vector_backend": active_backend,
            "sources": sources,
        }

    try:
        bm25, dense, _retriever = _get_indexes()
        total_chunks = len(bm25._ids)

        if active_backend == "chroma" and dense is not None:
            embedding_model = f"{getattr(dense, 'model_name', 'intfloat/multilingual-e5-small')} (GPU)" if _cuda_available() else getattr(dense, "model_name", "intfloat/multilingual-e5-small")
        else:
            embedding_model = getattr(dense, "model_name", "BM25 only") if dense is not None else "BM25 only"

        for meta in bm25._metadatas:
            if isinstance(meta, dict):
                src = str(meta.get("source") or meta.get("source_dataset") or "unknown")
            else:
                src = "unknown"
            sources[src] = sources.get(src, 0) + 1
    except ApiError:
        pass

    return {
        "total_chunks": total_chunks,
        "embedding_model": embedding_model,
        "bm25_loaded": bm25_loaded,
        "embedding_loaded": embedding_loaded,
        "chroma_loaded": chroma_loaded,
        "vector_backend": active_backend,
        "sources": sources,
    }


# ---------------------------------------------------------------------------
# GET /api/embeddings/search
# ---------------------------------------------------------------------------


@router.get("/embeddings/search")
async def search_embeddings(
    q: str = Query(..., min_length=1),
    top_k: int = Query(default=10, ge=1, le=50),
    mode: str = Query(default="hybrid"),
) -> dict[str, Any]:
    """Search the indexes using BM25, dense, or hybrid retrieval."""
    if mode not in ("hybrid", "dense", "sparse"):
        raise ApiError(
            "validation_error",
            "mode must be one of: hybrid, dense, sparse",
            status_code=400,
        )

    bm25, dense, retriever = _get_indexes()

    if mode == "hybrid":
        raw = retriever.search(q, top_k=top_k, candidate_pool=max(top_k * 2, 50))
    elif mode == "dense":
        if dense is None:
            raise ApiError(
                "pipeline_unavailable",
                "Dense search is not available in BM25-only runtime mode.",
            )
        raw = dense.search(q, top_k=top_k)
    else:
        raw = bm25.search(q, top_k=top_k)

    results = _sanitize([
        {
            "id": str(item.get("id", "")),
            "text": str(item.get("text", "")),
            "score": float(item.get("score", 0.0)),
            "rank": int(item.get("rank", idx + 1)),
            "metadata": item.get("metadata") if isinstance(item.get("metadata"), dict) else {},
            # Per-mode breakdown scores (present in hybrid results)
            "bm25_rank": item.get("bm25_rank"),
            "dense_rank": item.get("dense_rank"),
            "cosine_score": float(item["cosine_score"]) if item.get("cosine_score") is not None else None,
            "rrf_score": float(item["rrf_score"]) if item.get("rrf_score") is not None else None,
        }
        for idx, item in enumerate(raw)
    ])

    return {"query": q, "mode": mode, "results": results}


# ---------------------------------------------------------------------------
# GET /api/embeddings/chunks
# ---------------------------------------------------------------------------


@router.get("/embeddings/chunks")
async def list_chunks(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=25, ge=1, le=100),
    source: str | None = Query(default=None),
) -> dict[str, Any]:
    """Paginated browse of indexed chunks without reading Parquet in the API process."""
    if not (INDEXES_DIR / "bm25.pkl").exists():
        raise ApiError(
            "pipeline_unavailable",
            f"BM25 index not found at {INDEXES_DIR / 'bm25.pkl'}. Run the data pipeline first.",
        )

    try:
        bm25, _dense, _retriever = _get_indexes()
    except Exception as exc:
        logger.exception("Failed to load chunk index")
        raise ApiError("internal_error", f"Failed to read chunks: {exc}") from exc

    rows: list[tuple[str, str, dict[str, Any]]] = []
    for idx, chunk_id in enumerate(bm25._ids):
        meta = bm25._metadatas[idx] if idx < len(bm25._metadatas) and isinstance(bm25._metadatas[idx], dict) else {}
        if source:
            row_source = str(meta.get("source") or meta.get("source_dataset") or "")
            if row_source != source:
                continue
        text = bm25._texts[idx] if idx < len(bm25._texts) else ""
        rows.append((str(chunk_id), str(text), meta))

    total = len(rows)
    chunks = [
        {"id": chunk_id, "text": text, "metadata": _sanitize(meta)}
        for chunk_id, text, meta in rows[offset : offset + limit]
    ]

    return {
        "total": total,
        "offset": offset,
        "limit": limit,
        "chunks": chunks,
    }
