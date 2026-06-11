"""BM25 sparse retrieval index for Turkish medical evidence texts."""

from __future__ import annotations

import logging
import pickle
import re
from pathlib import Path
from typing import Any

from rank_bm25 import BM25Okapi

from medcall_dataset.preprocessing.turkish_stemmer import turkish_stem

logger = logging.getLogger(__name__)

TR_STOPWORDS = {
    "ve",
    "ile",
    "bir",
    "bu",
    "da",
    "de",
    "ki",
    "için",
    "olan",
    "gibi",
    "kadar",
    "sonra",
    "önce",
    "ama",
    "fakat",
    "çünkü",
    "ya",
    "veya",
    "hem",
    "ne",
    "mi",
    "mu",
    "mı",
    "mü",
    "var",
    "yok",
    "çok",
    "en",
    "daha",
}


def tokenize_tr(text: str) -> list[str]:
    """Tokenize Turkish text into lowercase word tokens without stopwords, then stem.

    Applies morphological stemming to match different grammatical forms of the same
    root word. For example: "göbeğim" (my belly) and "göbek" (belly) both stem to
    "göbek", improving recall in medical information retrieval.
    """

    normalized = text.lower().replace("i̇", "i")
    tokens = re.split(r"[^\w]+", normalized)
    # Filter stopwords and short tokens
    filtered_tokens = [token for token in tokens if len(token) > 1 and token not in TR_STOPWORDS]
    # Apply Turkish stemming to improve morphological matching
    return [turkish_stem(token) for token in filtered_tokens]


class BM25Index:
    """In-memory BM25 retrieval index with pickle persistence."""

    def __init__(self, k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self._bm25: BM25Okapi | None = None
        self._ids: list[str] = []
        self._texts: list[str] = []
        self._metadatas: list[dict[str, Any]] = []

    def build(
        self,
        texts: list[str],
        ids: list[str],
        metadatas: list[dict[str, Any]] | None = None,
    ) -> None:
        """Build the BM25 index from parallel text and id lists."""

        if len(texts) != len(ids):
            raise ValueError("texts and ids must have the same length")
        if metadatas is not None and len(metadatas) != len(texts):
            raise ValueError("metadatas must match the length of texts when provided")

        logger.info("Building BM25 index for %d documents", len(texts))
        tokenized = [tokenize_tr(text) for text in texts]
        self._bm25 = BM25Okapi(tokenized, k1=self.k1, b=self.b)
        self._ids = list(ids)
        self._texts = list(texts)
        self._metadatas = list(metadatas) if metadatas is not None else [{} for _ in texts]
        logger.info("BM25 index built")

    def search(self, query: str, top_k: int = 5) -> list[dict[str, Any]]:
        """Search the index and return ranked matches with BM25 scores."""

        if self._bm25 is None:
            raise RuntimeError("Index not built. Call build() or load() first.")
        if not self._texts:
            return []

        scores = self._bm25.get_scores(tokenize_tr(query))
        ranked_indices = sorted(range(len(scores)), key=lambda idx: scores[idx], reverse=True)[
            :top_k
        ]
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
        """Persist the BM25 index, ids, texts, and metadata to disk."""

        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open("wb") as handle:
            pickle.dump(
                {
                    "bm25": self._bm25,
                    "ids": self._ids,
                    "texts": self._texts,
                    "metadatas": self._metadatas,
                    "k1": self.k1,
                    "b": self.b,
                },
                handle,
            )
        logger.info("BM25 index saved to %s", output_path)

    @classmethod
    def load(cls, path: str | Path) -> "BM25Index":
        """Load a BM25 index previously written by :meth:`save`."""

        input_path = Path(path)
        with input_path.open("rb") as handle:
            data = pickle.load(handle)

        instance = cls(k1=data.get("k1", 1.5), b=data.get("b", 0.75))
        instance._bm25 = data["bm25"]
        instance._ids = data["ids"]
        instance._texts = data["texts"]
        instance._metadatas = data.get("metadatas", [{} for _ in instance._texts])
        logger.info("BM25 index loaded from %s (%d docs)", input_path, len(instance._ids))
        return instance


__all__ = ["BM25Index", "TR_STOPWORDS", "tokenize_tr"]
