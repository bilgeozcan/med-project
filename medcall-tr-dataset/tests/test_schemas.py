"""Tests for the canonical MedCall-TR Pydantic schema."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from medcall_dataset.schemas import MedCallExample, VALID_BRANCHES


def _valid_payload() -> dict[str, object]:
    """Return a minimal valid MedCallExample payload for reuse in tests."""

    return {
        "sample_id": "sample_001",
        "complaint_tr": "Başımın sol tarafı zonkluyor.",
        "normalized_complaint_tr": "Sol taraflı zonklayıcı baş ağrısı",
        "medical_term_tr": "Unilateral migren tipi baş ağrısı",
        "symptom_terms_tr": ["baş ağrısı", "zonklayıcı ağrı"],
        "branch": "Nöroloji",
        "source_dataset": "fixture",
        "source_chunk_id": "chunk_001",
        "evidence_text": "Migren başın bir tarafında zonklayıcı ağrıya neden olabilir.",
        "generation_method": "llm_synthetic",
        "label_source": "synthetic",
        "confidence": 0.85,
        "needs_review": False,
        "review_reason": [],
        "created_at": "2025-01-01T00:00:00+00:00",
    }


def test_medcall_example_validates_required_fields() -> None:
    """The schema should accept a fully populated row."""

    example = MedCallExample.model_validate(_valid_payload())
    assert example.sample_id == "sample_001"
    assert example.branch == "Nöroloji"


@pytest.mark.parametrize("confidence", [-0.1, 1.1])
def test_medcall_example_rejects_confidence_out_of_bounds(confidence: float) -> None:
    """Confidence must stay inside the closed unit interval."""

    payload = _valid_payload()
    payload["confidence"] = confidence
    with pytest.raises(ValidationError):
        MedCallExample.model_validate(payload)


def test_medcall_example_rejects_unknown_branch() -> None:
    """Branch values must be constrained to the canonical branch list."""

    payload = _valid_payload()
    payload["branch"] = "Patoloji"
    with pytest.raises(ValidationError):
        MedCallExample.model_validate(payload)


def test_medcall_example_round_trips_through_json() -> None:
    """A model instance should serialize and deserialize without loss."""

    example = MedCallExample.model_validate(_valid_payload())
    restored = MedCallExample.model_validate_json(example.model_dump_json())
    assert restored == example


def test_medcall_example_created_at_is_timezone_aware() -> None:
    """created_at should preserve timezone information when parsed."""

    payload = _valid_payload()
    payload["created_at"] = "2025-01-01T00:00:00+03:00"
    example = MedCallExample.model_validate(payload)
    assert example.created_at.tzinfo is not None
    assert example.created_at.utcoffset() is not None


def test_branch_list_exposes_valid_branches() -> None:
    """The exported valid-branch registry should contain the canonical branch."""

    assert "Nöroloji" in VALID_BRANCHES
