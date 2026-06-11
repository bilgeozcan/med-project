"""Tests for BM25, dense embedding, and hybrid retrieval indexes."""

from __future__ import annotations

from pathlib import Path

import pytest

from medcall_dataset.indexing.bm25_index import BM25Index
from medcall_dataset.indexing.embedding_index import EmbeddingIndex
from medcall_dataset.rag.hybrid_retriever import HybridRetriever, RRF_K


def test_bm25_build_save_load_roundtrip(tmp_path: Path, fixture_chunks: list[dict[str, str]]) -> None:
    """BM25 indices should survive a save/load round-trip."""

    index = BM25Index()
    texts = [chunk["text"] for chunk in fixture_chunks]
    ids = [chunk["chunk_id"] for chunk in fixture_chunks]
    metas = [dict(chunk) for chunk in fixture_chunks]

    index.build(texts, ids, metas)
    saved_path = tmp_path / "bm25.pkl"
    index.save(saved_path)

    loaded = BM25Index.load(saved_path)
    assert loaded.search("başım zonkluyor", top_k=2) == index.search("başım zonkluyor", top_k=2)


def test_embedding_index_search_is_deterministic(
    built_embedding_index: EmbeddingIndex,
) -> None:
    """The deterministic test encoder should give stable ranking results."""

    first = built_embedding_index.search("baş ağrısı", top_k=2)
    second = built_embedding_index.search("baş ağrısı", top_k=2)
    assert first == second
    assert [row["id"] for row in first]


class _FakeIndex:
    """Small stand-in index that returns canned retrieval rankings."""

    def __init__(self, rows: list[dict[str, object]]) -> None:
        self._rows = rows

    def search(self, query: str, top_k: int = 5) -> list[dict[str, object]]:
        """Return the canned rows truncated to the requested cutoff."""

        _ = query
        return [dict(row) for row in self._rows[:top_k]]


def test_hybrid_retriever_rrf_math() -> None:
    """Hybrid retriever scores should follow Reciprocal Rank Fusion math."""

    bm25 = _FakeIndex(
        [
            {"id": "doc_a", "text": "A", "score": 2.0, "rank": 1},
            {"id": "doc_b", "text": "B", "score": 1.0, "rank": 2},
        ]
    )
    dense = _FakeIndex(
        [
            {"id": "doc_b", "text": "B", "score": 0.9, "rank": 1},
            {"id": "doc_a", "text": "A", "score": 0.8, "rank": 2},
        ]
    )
    retriever = HybridRetriever(bm25, dense, bm25_weight=0.7, dense_weight=0.3)

    results = retriever.search("baş ağrısı", top_k=2)
    expected_a = 0.7 / (RRF_K + 1) + 0.3 / (RRF_K + 2)
    expected_b = 0.7 / (RRF_K + 2) + 0.3 / (RRF_K + 1)

    assert results[0]["id"] == "doc_a"
    assert results[0]["rrf_score"] == pytest.approx(expected_a)
    assert results[1]["id"] == "doc_b"
    assert results[1]["rrf_score"] == pytest.approx(expected_b)
