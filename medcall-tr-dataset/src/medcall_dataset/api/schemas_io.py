"""Pydantic v2 I/O models for the MedCall-TR API.

These are *request and response* models only.  The canonical data model
(MedCallExample, LabelSource, Split, …) lives in medcall_dataset.schemas and
must NOT be duplicated here.
"""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Health & meta
# ---------------------------------------------------------------------------


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    version: str
    mock_llm: bool
    llm_provider: str = "unknown"
    llm_model: str = "unknown"


class MetaStatsResponse(BaseModel):
    datasets_count: int
    examples_count: int
    branches_count: int
    last_updated_at: str  # ISO-8601
    chunks_count: int = 0
    raw_count: int = 0


class BranchItem(BaseModel):
    id: str
    label_tr: str
    label_en: str


class MetaBranchesResponse(BaseModel):
    branches: list[BranchItem]


# ---------------------------------------------------------------------------
# RAG
# ---------------------------------------------------------------------------


class RAGQueryRequest(BaseModel):
    complaint: str = Field(..., min_length=1)
    top_k: int = Field(default=10, ge=1, le=20)
    include_evidence: bool = True


class RetrievedChunk(BaseModel):
    chunk_id: str
    text: str
    source_dataset: str
    source_url: str | None = None
    source_title: str | None = None
    branch: str
    score_bm25: float
    score_dense: float
    score_rrf: float


class RAGQueryResponse(BaseModel):
    complaint_tr: str
    normalized_complaint_tr: str
    medical_term_tr: str
    symptom_terms_tr: list[str]
    branch: str
    icd10_candidate: str | None
    icd10_is_valid: bool
    icd10_official_name: str
    icd10_note: str
    confidence: float
    reasoning: str
    evidence_ids_used: list[str]
    retrieved_chunks: list[RetrievedChunk]
    mock_mode: bool


# ---------------------------------------------------------------------------
# Dataset
# ---------------------------------------------------------------------------


class FacetItem(BaseModel):
    value: str
    count: int


class DatasetFacets(BaseModel):
    branch: list[FacetItem]
    source_dataset: list[FacetItem]
    label_source: list[FacetItem]


class DatasetListResponse(BaseModel):
    items: list[dict[str, Any]]
    page: int
    page_size: int
    total: int
    facets: DatasetFacets


# ---------------------------------------------------------------------------
# Evaluation
# ---------------------------------------------------------------------------


class BaselineMetrics(BaseModel):
    recall_at_1: float | None = Field(None, alias="recall@1")
    recall_at_5: float | None = Field(None, alias="recall@5")
    recall_at_10: float | None = Field(None, alias="recall@10")
    mrr: float | None = None
    ndcg_at_10: float | None = Field(None, alias="ndcg@10")

    model_config = {"populate_by_name": True}


class BaselineResult(BaseModel):
    name: str
    label_tr: str
    metrics: dict[str, Any]


class EvaluationSummaryResponse(BaseModel):
    generated_at: str
    split: str
    baselines: list[BaselineResult]


class BranchDistributionItem(BaseModel):
    branch: str
    count: int
    share: float


class BranchDistributionResponse(BaseModel):
    items: list[BranchDistributionItem]


class ConfusionMatrixResponse(BaseModel):
    baseline: str
    branches: list[str]
    matrix: list[list[int]]


# ---------------------------------------------------------------------------
# Jobs
# ---------------------------------------------------------------------------


class JobKind(str):
    """Allowed job kind literals; kept as plain str for openness."""


class JobCreateRequest(BaseModel):
    kind: Literal["generate", "validate", "index", "evaluate"]
    params: dict[str, Any] = Field(default_factory=dict)


class JobResponse(BaseModel):
    job_id: str
    kind: str
    status: str
    progress: float | None = None
    params: dict[str, Any] = Field(default_factory=dict)
    created_at: str
    started_at: str | None = None
    finished_at: str | None = None
    exit_code: int | None = None
    error: str | None = None


class JobDetailResponse(JobResponse):
    log_tail: str
    artifacts: list[dict[str, Any]] = Field(default_factory=list)


class JobListResponse(BaseModel):
    items: list[JobResponse]


class JobCreateResponse(BaseModel):
    job_id: str
    kind: str
    status: str
    created_at: str
