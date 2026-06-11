"""Deterministic quality rules for MedCall-TR examples.

The validator is intentionally cheap and pure: it does not mutate examples,
does not call external services, and only returns rejection reasons that can be
used to route rows into the review queue.
"""

from __future__ import annotations

import logging
import re
from difflib import SequenceMatcher
from typing import Callable

from medcall_dataset.schemas import (
    GenerationMethod,
    LabelSource,
    MedCallExample,
    VALID_BRANCHES,
)

logger = logging.getLogger(__name__)

DIAGNOSIS_ADVICE_KEYWORDS: list[str] = [
    "ilaç kullanın",
    "ilaç kullan",
    "ilaç al",
    "ilaç alın",
    "doktora gidin",
    "doktora görün",
    "ameliyat gerekiyor",
    "ameliyat ol",
    "ameliyat olun",
    "tanınız",
    "tanın",
    "hastalığınız",
    "tedavi edilmelidir",
    "tedavi olun",
    "antibiyotik alın",
    "reçete",
    "reçete yaz",
    "you should",
    "take medicine",
    "surgery required",
]


def _enum_value(value: object) -> object:
    """Return the underlying value for Enum instances, otherwise the object itself."""
    return getattr(value, "value", value)


def _turkish_lower(text: str) -> str:
    """Lowercase text while preserving dotted and dotless I semantics."""
    return text.replace("İ", "i").replace("I", "ı").lower()


def _normalize_for_match(text: str) -> str:
    """Normalize text for cheap matching without changing Turkish characters."""
    compact = re.sub(r"\s+", " ", _turkish_lower(text)).strip()
    return compact


def similarity(a: str, b: str) -> float:
    """Compute a cheap SequenceMatcher ratio for echo-detection heuristics.

    This is a deliberate heuristic, not semantic similarity. It is only meant to
    catch lazy outputs that closely mirror the evidence text.
    """
    return SequenceMatcher(None, _normalize_for_match(a), _normalize_for_match(b)).ratio()


def contains_diagnosis_advice(text: str) -> bool:
    """Return True when the text contains diagnosis or treatment advice phrases."""
    normalized = _normalize_for_match(text)
    return any(keyword in normalized for keyword in DIAGNOSIS_ADVICE_KEYWORDS)


def _has_short_source_prefix(source_dataset: str) -> bool:
    """Detect source dataset prefixes used by the upstream article loaders."""
    normalized = _normalize_for_match(source_dataset)
    return normalized.startswith("umurt") or normalized.startswith("umut")


def _synthetic_not_labeled(example: MedCallExample) -> bool:
    """Check whether synthetic rows were tagged with the required label source."""
    generation_method = _enum_value(example.generation_method)
    label_source = _enum_value(example.label_source)
    return generation_method in {GenerationMethod.LLM_SYNTHETIC.value, GenerationMethod.RULE_BASED.value} and label_source not in {
        LabelSource.SYNTHETIC.value,
        LabelSource.WEAK_LABEL.value,
    }


REJECTION_RULES: list[tuple[str, Callable[[MedCallExample], bool]]] = [
    ("empty_complaint", lambda r: len(r.complaint_tr.strip()) < 5),
    ("empty_medical_term", lambda r: len(r.medical_term_tr.strip()) < 3),
    ("empty_evidence", lambda r: len(r.evidence_text.strip()) < 30),
    ("complaint_equals_evidence", lambda r: similarity(r.complaint_tr, r.evidence_text) > 0.92),
    ("invalid_confidence", lambda r: not (0.0 <= r.confidence <= 1.0)),
    ("unknown_branch", lambda r: r.branch not in VALID_BRANCHES),
    ("diagnosis_advice", lambda r: contains_diagnosis_advice(r.complaint_tr)),
    ("synthetic_not_labeled", _synthetic_not_labeled),
    ("missing_source_url", lambda r: r.source_url is None and _has_short_source_prefix(r.source_dataset)),
    ("too_long_complaint", lambda r: len(r.complaint_tr.split()) > 80),
    ("too_short_complaint", lambda r: len(r.complaint_tr.split()) < 3),
]


class RuleValidator:
    """Apply the canonical deterministic rejection rules to a MedCallExample."""

    def __init__(self, rules: list[tuple[str, Callable[[MedCallExample], bool]]] | None = None) -> None:
        self._rules = rules or REJECTION_RULES

    def validate(self, example: MedCallExample) -> tuple[bool, list[str]]:
        """Validate a row and return the pass flag together with rejection reasons."""
        reasons = [name for name, predicate in self._rules if predicate(example)]
        passed = not reasons
        if not passed:
            logger.debug("Rule validation rejected %s with reasons: %s", example.sample_id, reasons)
        return passed, reasons
