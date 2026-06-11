"""Pydantic schemas for the MedCall-TR dataset pipeline."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from math import isfinite
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

_VALID_BRANCHES_ORDERED: tuple[str, ...] = (
    "Nöroloji",
    "Kardiyoloji",
    "Gastroenteroloji",
    "Ortopedi",
    "Dermatoloji",
    "Göz Hastalıkları",
    "KBB",
    "Üroloji",
    "Kadın Hastalıkları ve Doğum",
    "Psikiyatri",
    "Endokrinoloji",
    "Göğüs Hastalıkları",
    "Dahiliye",
    "Pediatri",
    "Diş Hekimliği",
    "Romatoloji",
    "Diğer",
)

VALID_BRANCHES = frozenset(_VALID_BRANCHES_ORDERED)


class GenerationMethod(str, Enum):
    """How a dataset row was created."""

    RULE_BASED = "rule_based"
    LLM_SYNTHETIC = "llm_synthetic"
    MANUAL = "manual"
    EXPERT_VERIFIED = "expert_verified"


class LabelSource(str, Enum):
    """Where the supervision label for a row originated."""

    SYNTHETIC = "synthetic"
    WEAK_LABEL = "weak_label"
    EXPERT_VERIFIED = "expert_verified"
    MANUAL = "manual"


class Split(str, Enum):
    """Dataset split assignment."""

    TRAIN = "train"
    VALIDATION = "validation"
    TEST = "test"
    UNASSIGNED = "unassigned"


class MedCallExample(BaseModel):
    """Canonical row schema for MedCall-TR examples."""

    model_config = ConfigDict(extra="forbid")

    sample_id: str
    complaint_tr: str
    normalized_complaint_tr: str
    medical_term_tr: str
    symptom_terms_tr: list[str]
    branch: str
    icd10_candidate: Optional[str] = None
    snomed_candidate: Optional[str] = None
    source_dataset: str
    source_url: Optional[str] = None
    source_title: Optional[str] = None
    source_branch: Optional[str] = None
    source_chunk_id: str
    evidence_text: str
    generation_method: GenerationMethod
    label_source: LabelSource
    confidence: float = Field(ge=0.0, le=1.0)
    needs_review: bool
    review_reason: list[str] = Field(default_factory=list)
    split: Split = Split.UNASSIGNED
    created_at: datetime
    version: str = "0.1.0"

    @field_validator("complaint_tr", "normalized_complaint_tr", "medical_term_tr", "evidence_text")
    @classmethod
    def _validate_non_empty_text(cls, value: str) -> str:
        """Ensure required text fields are not empty after stripping whitespace."""
        if not value or not value.strip():
            raise ValueError("field must not be empty")
        return value

    @field_validator("confidence")
    @classmethod
    def _validate_confidence(cls, value: float) -> float:
        """Ensure confidence stays within the closed unit interval."""
        if not isfinite(value) or not 0.0 <= value <= 1.0:
            raise ValueError("confidence must be between 0 and 1")
        return value

    @field_validator("branch")
    @classmethod
    def _validate_branch(cls, value: str) -> str:
        """Ensure branches are restricted to the canonical MedCall branch list."""
        branch = value.strip()
        if branch not in VALID_BRANCHES:
            allowed = ", ".join(_VALID_BRANCHES_ORDERED)
            raise ValueError(f"branch must be one of: {allowed}")
        return branch

