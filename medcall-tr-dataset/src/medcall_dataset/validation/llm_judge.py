"""LLM-backed quality judge for MedCall-TR examples.

The judge evaluates generated examples against their evidence text and returns a
structured verdict that the orchestrator can use to keep or route rows into the
review queue. Mock mode is supported without any API key.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass

from medcall_dataset.generation.llm_client import LLMClient
from medcall_dataset.generation.prompts import COMPLAINT_JUDGE_PROMPT
from medcall_dataset.schemas import MedCallExample
from medcall_dataset.validation.rule_validator import contains_diagnosis_advice

logger = logging.getLogger(__name__)

DEFAULT_SCORE_THRESHOLD = 0.70


@dataclass(slots=True)
class JudgeVerdict:
    """Structured result returned by the LLM judge."""

    passed: bool
    score: float
    needs_human_review: bool
    hallucination_detected: bool
    diagnosis_advice_detected: bool
    reasons: list[str]


class LLMJudge:
    """Evaluate MedCallExample rows with an LLM or deterministic mock mode."""

    def __init__(self, llm_client: LLMClient, score_threshold: float = DEFAULT_SCORE_THRESHOLD) -> None:
        self.llm = llm_client
        self.score_threshold = score_threshold

    def evaluate(self, example: MedCallExample) -> JudgeVerdict:
        """Evaluate a single example and return a structured verdict."""
        if self.llm.mock:
            return self._mock_verdict(example)

        prompt = COMPLAINT_JUDGE_PROMPT.format(
            complaint_tr=example.complaint_tr,
            normalized_complaint_tr=example.normalized_complaint_tr,
            medical_term_tr=example.medical_term_tr,
            branch=example.branch,
            evidence_text=example.evidence_text[:600],
        )

        try:
            raw = self.llm.complete_json(prompt)
        except Exception as exc:  # pragma: no cover - defensive fallback
            logger.warning("Judge evaluation failed for %s: %s", example.sample_id, exc)
            return JudgeVerdict(
                passed=False,
                score=0.0,
                needs_human_review=True,
                hallucination_detected=False,
                diagnosis_advice_detected=False,
                reasons=[f"judge_error: {exc!s}"],
            )

        return self._build_verdict(raw, example)

    def evaluate_batch(
        self,
        examples: list[MedCallExample],
        fail_fast: bool = False,
    ) -> list[tuple[MedCallExample, JudgeVerdict]]:
        """Evaluate multiple examples and optionally stop on the first safety failure."""
        results: list[tuple[MedCallExample, JudgeVerdict]] = []
        for example in examples:
            verdict = self.evaluate(example)
            results.append((example, verdict))
            if fail_fast and verdict.diagnosis_advice_detected:
                logger.error("Safety violation in %s; stopping batch.", example.sample_id)
                break
        return results

    def _mock_verdict(self, example: MedCallExample) -> JudgeVerdict:
        """Return a deterministic verdict for offline testing."""
        diagnosis_advice_detected = contains_diagnosis_advice(example.complaint_tr)
        if diagnosis_advice_detected:
            return JudgeVerdict(
                passed=False,
                score=0.0,
                needs_human_review=True,
                hallucination_detected=False,
                diagnosis_advice_detected=True,
                reasons=["diagnosis_advice_detected"],
            )

        score = min(0.98, max(self.score_threshold, example.confidence or self.score_threshold))
        passed = score >= self.score_threshold
        return JudgeVerdict(
            passed=passed,
            score=score,
            needs_human_review=not passed,
            hallucination_detected=False,
            diagnosis_advice_detected=False,
            reasons=[],
        )

    def _build_verdict(self, raw: object, example: MedCallExample) -> JudgeVerdict:
        """Convert the raw JSON response into a JudgeVerdict."""
        if not isinstance(raw, dict):
            raise ValueError(f"Judge response must be a JSON object, got {type(raw).__name__}")

        score = float(raw.get("score", 0.0))
        diagnosis_advice_detected = bool(raw.get("diagnosis_advice_detected", False))
        hallucination_detected = bool(raw.get("hallucination_detected", False))
        reasons = [str(reason) for reason in raw.get("reasons", []) if str(reason)]
        if diagnosis_advice_detected and "diagnosis_advice_detected" not in reasons:
            reasons.append("diagnosis_advice_detected")
        passed = bool(raw.get("pass", False)) and score >= self.score_threshold and not diagnosis_advice_detected
        needs_human_review = bool(raw.get("needs_human_review", not passed))
        if not passed and not reasons:
            reasons.append("below_threshold")
        return JudgeVerdict(
            passed=passed,
            score=score,
            needs_human_review=needs_human_review,
            hallucination_detected=hallucination_detected,
            diagnosis_advice_detected=diagnosis_advice_detected,
            reasons=reasons,
        )
