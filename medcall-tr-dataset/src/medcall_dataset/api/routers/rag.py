"""Router for POST /api/rag/query — Turkish complaint to medical terminology."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, Depends

from medcall_dataset.api.deps import get_rag_pipeline, is_mock_llm
from medcall_dataset.api.schemas_io import RAGQueryRequest, RAGQueryResponse, RetrievedChunk

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/rag/query", response_model=RAGQueryResponse)
async def rag_query(
    body: RAGQueryRequest,
    pipeline: Any = Depends(get_rag_pipeline),
) -> RAGQueryResponse:
    """Map a Turkish patient complaint to medical terminology via hybrid RAG-LLM.

    Returns 503 pipeline_unavailable if the retrieval indexes have not been
    built yet (``data/indexes/bm25.pkl`` and ``data/indexes/embedding.pkl``
    must both exist).
    """
    logger.info("RAG query: complaint=%r top_k=%d", body.complaint[:80], body.top_k)

    # Override top_k if specified
    pipeline.top_k = body.top_k

    result = pipeline.map_complaint(body.complaint)

    # Map retrieved chunks to the API schema
    chunks: list[RetrievedChunk] = []
    if body.include_evidence:
        for chunk in result.retrieved_chunks:
            metadata = chunk.get("metadata") if isinstance(chunk.get("metadata"), dict) else {}
            chunk_id = str(
                metadata.get("chunk_id")
                or metadata.get("source_chunk_id")
                or chunk.get("id")
                or chunk.get("chunk_id")
                or ""
            )
            chunks.append(
                RetrievedChunk(
                    chunk_id=chunk_id,
                    text=str(
                        metadata.get("evidence_text")
                        or chunk.get("text")
                        or metadata.get("source_title")
                        or chunk.get("source_title")
                        or ""
                    ),
                    source_dataset=str(metadata.get("source_dataset") or chunk.get("source_dataset") or ""),
                    source_url=metadata.get("source_url") or chunk.get("source_url") or chunk.get("url"),
                    source_title=metadata.get("source_title") or chunk.get("source_title") or chunk.get("title"),
                    branch=str(
                        metadata.get("branch")
                        or metadata.get("source_branch")
                        or chunk.get("branch")
                        or chunk.get("source_branch")
                        or ""
                    ),
                    score_bm25=float(chunk.get("bm25_score") or chunk.get("score", 0.0)),
                    score_dense=float(chunk.get("cosine_score") or chunk.get("dense_score") or 0.0),
                    score_rrf=float(chunk.get("rrf_score") or chunk.get("score") or 0.0),
                )
            )

    return RAGQueryResponse(
        complaint_tr=result.complaint_tr,
        normalized_complaint_tr=result.normalized_complaint_tr,
        medical_term_tr=result.medical_term_tr,
        symptom_terms_tr=result.symptom_terms_tr,
        branch=result.branch,
        icd10_candidate=result.icd10_candidate,
        icd10_is_valid=result.icd10_is_valid,
        icd10_official_name=result.icd10_official_name,
        icd10_note=result.icd10_note,
        confidence=result.confidence,
        reasoning=result.reasoning,
        evidence_ids_used=result.evidence_ids_used,
        retrieved_chunks=chunks,
        mock_mode=is_mock_llm(),
    )
