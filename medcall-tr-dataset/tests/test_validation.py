"""Tests for deterministic validation, deduplication, and leakage checks."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest

from medcall_dataset.generation.llm_client import LLMClient
from medcall_dataset.schemas import MedCallExample
from medcall_dataset.validation.deduplication import Deduplicator
from medcall_dataset.validation.leakage_checks import LeakageError, check_leakage
from medcall_dataset.validation.llm_judge import LLMJudge
from medcall_dataset.validation.rule_validator import RuleValidator


def _example(**updates: object) -> MedCallExample:
    """Construct a valid example and apply updates without re-validating."""

    payload = {
        "sample_id": "sample_001",
        "complaint_tr": "Başımın sol tarafı zonkluyor.",
        "normalized_complaint_tr": "Sol taraflı zonklayıcı baş ağrısı",
        "medical_term_tr": "Unilateral migren tipi baş ağrısı",
        "symptom_terms_tr": ["baş ağrısı", "zonklayıcı ağrı"],
        "branch": "Nöroloji",
        "icd10_candidate": None,
        "snomed_candidate": None,
        "source_dataset": "umutertugrul/turkish-medical-articles",
        "source_url": "https://example.com/migren",
        "source_title": "Migren Hakkında",
        "source_branch": "Nöroloji",
        "source_chunk_id": "chunk_001",
        "evidence_text": "Migren, başın bir tarafında zonklayıcı ağrıya neden olabilir.",
        "generation_method": "llm_synthetic",
        "label_source": "synthetic",
        "confidence": 0.85,
        "needs_review": False,
        "review_reason": [],
        "split": "train",
        "created_at": datetime(2025, 1, 1, tzinfo=UTC),
        "version": "0.1.0",
    }
    payload.update(updates)
    return MedCallExample.model_construct(**payload)


@pytest.mark.parametrize(
    ("rule_name", "updates"),
    [
        ("empty_complaint", {"complaint_tr": "abc"}),
        ("empty_medical_term", {"medical_term_tr": "  "}),
        ("empty_evidence", {"evidence_text": "kısa metin"}),
        ("complaint_equals_evidence", {"complaint_tr": "aynı", "evidence_text": "aynı"}),
        ("invalid_confidence", {"confidence": 1.5}),
        ("unknown_branch", {"branch": "Patoloji"}),
        ("diagnosis_advice", {"complaint_tr": "İlaç kullanın ve doktora gidin."}),
        ("synthetic_not_labeled", {"label_source": "manual"}),
        ("missing_source_url", {"source_url": None}),
        ("too_long_complaint", {"complaint_tr": " ".join(["ağırsız"] * 81)}),
        ("too_short_complaint", {"complaint_tr": "Ağrı var"}),
    ],
)
def test_each_rejection_rule_fires(rule_name: str, updates: dict[str, object]) -> None:
    """Each canonical rejection rule should fire on a crafted example."""

    example = _example(**updates)
    validator = RuleValidator()
    passed, reasons = validator.validate(example)
    assert passed is False
    assert rule_name in reasons


def test_llm_judge_works_in_mock_mode(mock_llm_client: LLMClient) -> None:
    """The LLM judge should return a deterministic verdict in mock mode."""

    verdict = LLMJudge(mock_llm_client).evaluate(_example())
    assert verdict.passed is True
    assert 0.0 <= verdict.score <= 1.0
    assert verdict.needs_human_review is False


def test_deduplicator_keeps_highest_confidence_near_duplicate() -> None:
    """Near-duplicate rows should collapse to the highest-confidence member."""

    deduplicator = Deduplicator(threshold=0.8)
    lower = _example(sample_id="low", confidence=0.6, complaint_tr="Başım zonkluyor.")
    higher = _example(sample_id="high", confidence=0.9, complaint_tr="Başım zonkluyor ")
    distinct = _example(
        sample_id="other",
        confidence=0.8,
        complaint_tr="Omzum ağrıyor ve yürüyemiyorum.",
        normalized_complaint_tr="Sağ omuz ağrısı ve hareket kısıtlılığı",
        medical_term_tr="Omuz ekleminde ağrı",
        source_chunk_id="chunk_002",
        evidence_text="Omuz yaralanmaları hareket kısıtlılığı ve ağrı yapabilir.",
    )

    kept = deduplicator.dedupe([lower, higher, distinct], strategy="near")
    kept_ids = {row.sample_id for row in kept}
    assert "high" in kept_ids
    assert "low" not in kept_ids
    assert "other" in kept_ids


def test_check_leakage_raises_on_chunk_overlap() -> None:
    """Chunk-level overlap across splits must be rejected."""

    train = [_example(sample_id="train_1", source_chunk_id="chunk_shared")]
    val = [_example(sample_id="val_1", source_chunk_id="chunk_shared")]
    test = [_example(sample_id="test_1", source_chunk_id="chunk_test")]

    with pytest.raises(LeakageError):
        check_leakage(train, val, test)
