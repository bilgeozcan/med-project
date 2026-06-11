"""Hybrid BM25+dense retriever for MedCall RAG inference.

The BM25 and embedding indexes must be built over the same documents and
document IDs. The retriever does not validate that contract at runtime.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Any

from medcall_dataset.indexing.bm25_index import BM25Index
logger = logging.getLogger(__name__)

RRF_K = 60


class HybridRetriever:
    """Fuse sparse and dense retrieval results with Reciprocal Rank Fusion."""

    def __init__(
        self,
        bm25: BM25Index,
        dense: Any | None,
        bm25_weight: float = 0.1,
        dense_weight: float = 0.9,
    ) -> None:
        """Store the backing indexes and fusion weights.

        Args:
            bm25: Sparse BM25 index built over the MedCall chunks.
            dense: Dense embedding index built over the same MedCall chunks.
            bm25_weight: Weight applied to BM25 ranks during fusion.
            dense_weight: Weight applied to dense ranks during fusion.
        """

        self.bm25 = bm25
        self.dense = dense
        self.bm25_weight = bm25_weight
        self.dense_weight = dense_weight

    def search(
        self,
        query: str,
        top_k: int = 5,
        candidate_pool: int = 50,
    ) -> list[dict[str, Any]]:
        """Search both indexes and fuse results with Reciprocal Rank Fusion.

        Args:
            query: Turkish patient complaint text.
            top_k: Number of fused results to return.
            candidate_pool: Number of candidates to request from each index.

        Returns:
            Ranked evidence chunks with fused scores and provenance ranks.
        """

        if top_k <= 0 or candidate_pool <= 0:
            return []

        bm25_results = self.bm25.search(query, top_k=candidate_pool)
        dense_results = self.dense.search(query, top_k=candidate_pool) if self.dense is not None else []

        bm25_ranks = {str(result["id"]): int(result["rank"]) for result in bm25_results}
        dense_ranks = {str(result["id"]): int(result["rank"]) for result in dense_results}

        canonical_results: dict[str, dict[str, Any]] = {}
        for result in (*bm25_results, *dense_results):
            doc_id = str(result["id"])
            canonical = canonical_results.setdefault(doc_id, {"id": doc_id})
            for key, value in result.items():
                if key not in {"rank", "score"}:
                    canonical.setdefault(key, value)

        rrf_scores: dict[str, float] = defaultdict(float)
        for doc_id in canonical_results:
            if doc_id in bm25_ranks:
                rrf_scores[doc_id] += self.bm25_weight / (RRF_K + bm25_ranks[doc_id])
            if doc_id in dense_ranks:
                rrf_scores[doc_id] += self.dense_weight / (RRF_K + dense_ranks[doc_id])

        ranked_doc_ids = sorted(
            canonical_results,
            key=lambda doc_id: (
                -rrf_scores[doc_id],
                min(
                    rank
                    for rank in (
                        bm25_ranks.get(doc_id),
                        dense_ranks.get(doc_id),
                    )
                    if rank is not None
                )
                if (bm25_ranks.get(doc_id) is not None or dense_ranks.get(doc_id) is not None)
                else candidate_pool + 1,
                doc_id,
            ),
        )[:top_k]

        results: list[dict[str, Any]] = []
        for result_rank, doc_id in enumerate(ranked_doc_ids, start=1):
            payload = dict(canonical_results[doc_id])
            rrf = rrf_scores[doc_id]
            payload["rank"] = result_rank
            payload["rrf_score"] = rrf
            payload["score"] = rrf
            payload["bm25_rank"] = bm25_ranks.get(doc_id)
            payload["dense_rank"] = dense_ranks.get(doc_id)
            # Expose raw cosine similarity from dense results when available
            dense_match = next(
                (r for r in dense_results if str(r["id"]) == doc_id), None
            )
            payload["cosine_score"] = float(dense_match["score"]) if dense_match else 0.0
            results.append(payload)

        logger.debug(
            "Hybrid search returned %d results for query=%r", len(results), query[:80]
        )
        return results


__all__ = ["HybridRetriever", "RRF_K"]
