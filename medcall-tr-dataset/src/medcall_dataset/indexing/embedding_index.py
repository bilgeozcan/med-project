"""Dense embedding retrieval index using sentence-transformers."""

from __future__ import annotations

import logging
import pickle
from pathlib import Path
from typing import Any, TYPE_CHECKING

import numpy as np

if TYPE_CHECKING:  # pragma: no cover - imported lazily at runtime
    from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)

DEFAULT_MODEL = "intfloat/multilingual-e5-small"


class EmbeddingIndex:
    """In-memory dense retrieval index with pickle persistence."""

    def __init__(self, model_name: str = DEFAULT_MODEL, batch_size: int = 64) -> None:
        self.model_name = model_name
        self.batch_size = batch_size
        self._model: SentenceTransformer | None = None
        self._embeddings: np.ndarray | None = None
        self._ids: list[str] = []
        self._texts: list[str] = []
        self._metadatas: list[dict[str, Any]] = []

    @property
    def model(self) -> SentenceTransformer:
        """Load the sentence-transformers model on first access."""

        if self._model is None:
            from sentence_transformers import SentenceTransformer as _SentenceTransformer

            logger.info("Loading embedding model: %s", self.model_name)
            self._model = _SentenceTransformer(self.model_name)
        return self._model

    def build(
        self,
        texts: list[str],
        ids: list[str],
        metadatas: list[dict[str, Any]] | None = None,
    ) -> None:
        """Encode texts into normalized embeddings and store them in memory."""

        if len(texts) != len(ids):
            raise ValueError("texts and ids must have the same length")
        if metadatas is not None and len(metadatas) != len(texts):
            raise ValueError("metadatas must match the length of texts when provided")

        logger.info("Building embedding index for %d documents", len(texts))
        if texts:
            embeddings = self.model.encode(
                texts,
                batch_size=self.batch_size,
                show_progress_bar=True,
                normalize_embeddings=True,
                convert_to_numpy=True,
            )
            self._embeddings = np.asarray(embeddings, dtype=np.float32)
        else:
            self._embeddings = np.empty((0, 0), dtype=np.float32)
        self._ids = list(ids)
        self._texts = list(texts)
        self._metadatas = list(metadatas) if metadatas is not None else [{} for _ in texts]
        logger.info("Embedding index built with shape %s", self._embeddings.shape)

    def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """Return the most similar documents by cosine similarity."""

        if self._embeddings is None:
            raise RuntimeError("Index not built. Call build() or load() first.")
        if not self._ids:
            return []

        query_embedding = self.model.encode(
            [query],
            normalize_embeddings=True,
            convert_to_numpy=True,
        ).astype(np.float32)
        scores = np.asarray(self._embeddings @ query_embedding.T, dtype=np.float32).ravel()
        ranked_indices = np.argsort(scores)[::-1][:top_k]
        return [
            {
                "id": self._ids[index],
                "text": self._texts[index],
                "score": float(scores[index]),
                "rank": rank + 1,
                "metadata": dict(self._metadatas[index]) if index < len(self._metadatas) else {},
            }
            for rank, index in enumerate(ranked_indices)
        ]

    def save(self, path: str | Path) -> None:
        """Persist ids, texts, metadata, embeddings, and model name to disk."""

        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("wb") as handle:
            pickle.dump(
                {
                    "model_name": self.model_name,
                    "batch_size": self.batch_size,
                    "embeddings": self._embeddings,
                    "ids": self._ids,
                    "texts": self._texts,
                    "metadatas": self._metadatas,
                },
                handle,
            )
        logger.info("Embedding index saved to %s", output_path)

    @classmethod
    def load(cls, path: str | Path) -> "EmbeddingIndex":
        """Load a previously saved embedding index from disk."""

        input_path = Path(path)
        with input_path.open("rb") as handle:
            data = pickle.load(handle)

        instance = cls(
            model_name=data["model_name"],
            batch_size=data.get("batch_size", 64),
        )
        instance._embeddings = data["embeddings"]
        instance._ids = data["ids"]
        instance._texts = data["texts"]
        instance._metadatas = data.get("metadatas", [{} for _ in instance._texts])
        logger.info("Embedding index loaded from %s (%d docs)", input_path, len(instance._ids))
        return instance


__all__ = ["DEFAULT_MODEL", "EmbeddingIndex"]
