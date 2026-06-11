"""ChromaDB-backed vector indexes for MedCall retrieval.

Two classes are provided:

- ``ChromaIndex`` — legacy class used by build-index / CLI, operates on
  MedCallExample objects.
- ``ChromaVectorIndex`` — primary API-facing wrapper that exposes the same
  duck-type surface as ``EmbeddingIndex`` so the FastAPI routers and the
  HybridRetriever can swap backends transparently.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "intfloat/multilingual-e5-small"

# Set by run_api.py on the main thread before uvicorn starts.
_WARM_TOKENIZER = None
_WARM_MODEL = None
_WARM_DEVICE = None


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------


def _flatten_metadata(raw: dict[str, Any]) -> dict[str, str | int | float | bool]:
    """Coerce a metadata dict to Chroma-safe scalar values.

    Chroma rejects nested dicts/lists — serialize them to JSON strings.
    """
    out: dict[str, str | int | float | bool] = {}
    for key, value in raw.items():
        if isinstance(value, (str, int, float, bool)):
            out[key] = value
        elif value is None:
            out[key] = ""
        else:
            out[key] = json.dumps(value, ensure_ascii=False, default=str)
    return out


def _unflatten_metadata(raw: dict[str, Any]) -> dict[str, Any]:
    """Best-effort attempt to decode JSON-string values back to Python objects."""
    out: dict[str, Any] = {}
    for key, value in raw.items():
        if isinstance(value, str) and value.startswith(("{", "[")):
            try:
                out[key] = json.loads(value)
            except (json.JSONDecodeError, ValueError):
                out[key] = value
        else:
            out[key] = value
    return out


# ---------------------------------------------------------------------------
# Primary API backend — same surface as EmbeddingIndex
# ---------------------------------------------------------------------------


class _BGEEmbeddingFunction:
    """Chroma-compatible embedding function using transformers directly.

    Avoids sentence_transformers entirely because its 5.x init imports
    transformers.Trainer which fatally crashes on Windows + PyTorch 2.6.
    Uses mean-pooling + L2-norm to match the vectors stored in ChromaDB
    (sentence_transformers produces identical embeddings for the same model).
    """

    def __init__(self, model_name: str = DEFAULT_MODEL) -> None:
        self._model_name = model_name
        self._tokenizer: Any = None
        self._model: Any = None
        self._device: str = "cpu"

    def _load(self) -> tuple[Any, Any]:
        if self._model is None:
            import medcall_dataset.indexing.chroma_index as _self_mod
            warm_tok = getattr(_self_mod, "_WARM_TOKENIZER", None)
            warm_mdl = getattr(_self_mod, "_WARM_MODEL", None)
            warm_dev = getattr(_self_mod, "_WARM_DEVICE", None)
            if warm_tok is not None and warm_mdl is not None:
                logger.info("Reusing pre-warmed embedding model on %s", warm_dev)
                self._tokenizer = warm_tok
                self._model = warm_mdl
                self._device = warm_dev or "cpu"
            else:
                import torch
                from transformers import AutoModel, AutoTokenizer

                self._device = "cuda" if torch.cuda.is_available() else "cpu"
                logger.info("Loading embedding model %s on %s", self._model_name, self._device)
                self._tokenizer = AutoTokenizer.from_pretrained(self._model_name)
                self._model = AutoModel.from_pretrained(self._model_name).to(self._device)
                self._model.eval()
                logger.info("Embedding model ready on %s", self._device)
        return self._tokenizer, self._model

    def __call__(self, input: list[str]) -> list[list[float]]:  # noqa: A002
        import torch

        tokenizer, model = self._load()
        encoded = tokenizer(
            input,
            padding=True,
            truncation=True,
            max_length=512,
            return_tensors="pt",
        )
        encoded = {k: v.to(self._device) for k, v in encoded.items()}
        with torch.no_grad():
            out = model(**encoded)
        # Mean pooling over token embeddings, then L2-normalise
        mask = encoded["attention_mask"].unsqueeze(-1).float()
        summed = (out.last_hidden_state * mask).sum(1)
        counts = mask.sum(1).clamp(min=1e-9)
        embeddings = summed / counts
        embeddings = torch.nn.functional.normalize(embeddings, p=2, dim=1)
        return embeddings.cpu().numpy().tolist()


class ChromaVectorIndex:
    """Persistent ChromaDB vector index with the same API surface as EmbeddingIndex.

    This is the primary vector backend for the MedCall API.  It uses Chroma's
    ``PersistentClient`` so data survives restarts without pickling numpy arrays.

    Distance metric: cosine (via HNSW ``hnsw:space=cosine``).  Chroma returns
    cosine *distance* in [0, 2]; we convert to similarity via ``1 - distance``
    to match the [0, 1] scores returned by ``EmbeddingIndex.search()``.
    """

    def __init__(
        self,
        collection_name: str = "medcall_chunks",
        persist_dir: str | Path = "data/indexes/chroma",
        embedding_model: str = DEFAULT_MODEL,
    ) -> None:
        self._collection_name = collection_name
        self._persist_dir = Path(persist_dir)
        self._embedding_model = embedding_model
        self._ef = _BGEEmbeddingFunction(model_name=embedding_model)

        import chromadb

        self._persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(self._persist_dir))
        self._collection = self._client.get_or_create_collection(
            name=self._collection_name,
            embedding_function=self._ef,  # type: ignore[arg-type]
            metadata={"hnsw:space": "cosine"},
        )
        logger.info(
            "ChromaVectorIndex ready: collection=%s persist=%s count=%d",
            self._collection_name,
            self._persist_dir,
            self._collection.count(),
        )

    # ------------------------------------------------------------------
    # Public API (duck-type compatible with EmbeddingIndex)
    # ------------------------------------------------------------------

    @property
    def model_name(self) -> str:
        return self._embedding_model

    def __len__(self) -> int:
        return self._collection.count()

    def add(
        self,
        ids: list[str],
        texts: list[str],
        embeddings: list[list[float]] | None = None,
        metadatas: list[dict[str, Any]] | None = None,
    ) -> None:
        """Upsert documents into the collection.

        If ``embeddings`` is supplied (pre-computed float vectors) they are
        passed directly to Chroma so the embedding function is not called
        again.  Otherwise Chroma will invoke the registered ``_BGEEmbeddingFunction``.
        """
        if not ids:
            return

        flat_metas = [_flatten_metadata(m) if m else {} for m in (metadatas or [{} for _ in ids])]

        kwargs: dict[str, Any] = {
            "ids": [str(i) for i in ids],
            "documents": texts,
            "metadatas": flat_metas,
        }
        if embeddings is not None:
            kwargs["embeddings"] = embeddings

        self._collection.upsert(**kwargs)

    def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """Return the most similar documents by cosine similarity.

        Return shape matches ``EmbeddingIndex.search()``:
            [{"id": str, "text": str, "score": float, "rank": int, "metadata": dict}, ...]
        """
        count = self._collection.count()
        if count == 0:
            return []

        n_results = min(top_k, count)
        results = self._collection.query(
            query_texts=[query],
            n_results=n_results,
            include=["documents", "metadatas", "distances"],
        )

        ids = results.get("ids", [[]])[0]
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        return [
            {
                "id": str(doc_id),
                "text": str(documents[index]),
                "score": float(1.0 - distances[index]),
                "rank": index + 1,
                "metadata": _unflatten_metadata(metadatas[index]) if metadatas[index] else {},
            }
            for index, doc_id in enumerate(ids)
        ]


# ---------------------------------------------------------------------------
# Legacy CLI/build class — keeps existing build-index workflow intact
# ---------------------------------------------------------------------------


class ChromaIndex:
    """Persistent ChromaDB vector index with graceful offline fallback."""

    COLLECTION_NAME = "medcall_evidence"

    def __init__(
        self,
        persist_dir: str | Path | None = None,
        collection_name: str = COLLECTION_NAME,
        embedding_model: str = DEFAULT_MODEL,
    ) -> None:
        self.persist_dir = Path(persist_dir or os.getenv("CHROMA_PERSIST_DIR", "./data/indexes/chroma"))
        self.collection_name = collection_name
        self.embedding_model = embedding_model
        self._available = False
        self._client: Any = None
        self._collection: Any = None

        try:
            import chromadb
            from chromadb.utils import embedding_functions
        except ImportError:
            logger.warning("chromadb is not installed; ChromaIndex will be a no-op")
            return

        self.persist_dir.mkdir(parents=True, exist_ok=True)
        self._client = chromadb.PersistentClient(path=str(self.persist_dir))
        self._ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name=self.embedding_model
        )
        self._collection = self._client.get_or_create_collection(
            name=self.collection_name,
            embedding_function=self._ef,
            metadata={"hnsw:space": "cosine"},
        )
        self._available = True
        logger.info("ChromaDB collection %s ready at %s", self.collection_name, self.persist_dir)

    @staticmethod
    def _metadata_from_example(example: Any) -> dict[str, Any]:
        """Build a JSON-safe Chroma metadata payload from a MedCall example."""

        payload = example.model_dump(mode="json") if hasattr(example, "model_dump") else dict(example)
        metadata = {
            "sample_id": payload.get("sample_id", ""),
            "branch": payload.get("branch", ""),
            "medical_term_tr": payload.get("medical_term_tr", ""),
            "source_chunk_id": payload.get("source_chunk_id", ""),
            "source_dataset": payload.get("source_dataset", ""),
            "source_url": payload.get("source_url") or "",
            "source_title": payload.get("source_title") or "",
            "source_branch": payload.get("source_branch") or "",
            "label_source": payload.get("label_source", ""),
            "generation_method": payload.get("generation_method", ""),
            "split": payload.get("split", ""),
            "confidence": payload.get("confidence", 0.0),
            "needs_review": payload.get("needs_review", False),
            "review_reason": "; ".join(payload.get("review_reason", [])),
            "created_at": payload.get("created_at", ""),
            "version": payload.get("version", ""),
            "example_json": json.dumps(payload, ensure_ascii=False),
        }
        return metadata

    def build(self, examples: list[Any], batch_size: int = 100) -> None:
        """Add examples to the collection without duplicating existing ids."""

        if not self._available:
            logger.info("ChromaDB unavailable; skipping build for %d examples", len(examples))
            return
        existing_ids = set(self._collection.get().get("ids", []))
        new_examples: list[Any] = []
        seen_ids = set(existing_ids)
        for example in examples:
            if example.sample_id in seen_ids:
                continue
            seen_ids.add(example.sample_id)
            new_examples.append(example)
        if not new_examples:
            logger.info("Nothing to add; all %d examples already exist in ChromaDB.", len(examples))
            return

        logger.info("Adding %d new examples to ChromaDB", len(new_examples))
        for offset in range(0, len(new_examples), batch_size):
            batch = new_examples[offset : offset + batch_size]
            self._collection.add(
                ids=[example.sample_id for example in batch],
                documents=[example.evidence_text for example in batch],
                metadatas=[self._metadata_from_example(example) for example in batch],
            )
        logger.info("ChromaDB build complete. Total docs: %d", self._collection.count())

    def search(
        self,
        query: str,
        top_k: int = 5,
        branch_filter: str | None = None,
    ) -> list[dict[str, Any]]:
        """Query the collection and return ranked similarity matches."""

        if not self._available:
            logger.info("ChromaDB unavailable; returning no results")
            return []
        where = {"branch": branch_filter} if branch_filter else None
        results = self._collection.query(
            query_texts=[query],
            n_results=top_k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        ids = results.get("ids", [[]])[0]
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]
        return [
            {
                "id": doc_id,
                "text": documents[index],
                "metadata": metadatas[index],
                "score": 1.0 - distances[index],
                "rank": index + 1,
            }
            for index, doc_id in enumerate(ids)
        ]


__all__ = ["ChromaIndex", "ChromaVectorIndex", "DEFAULT_MODEL"]
