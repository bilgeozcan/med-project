"""Baseline retrieval evaluation utilities for MedCall-TR."""

from __future__ import annotations

import json
import logging
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from medcall_dataset.evaluation.metrics import compute_metrics
from medcall_dataset.schemas import MedCallExample

logger = logging.getLogger(__name__)

try:  # Task 06 is optional for Task 05.
    from medcall_dataset.rag.hybrid_retriever import HybridRetriever
except ImportError:  # pragma: no cover - Task 06 may not be present.
    HybridRetriever = None  # type: ignore[assignment]

EvaluationResult = dict[str, dict[str, Any]]


def _coerce_example(example: MedCallExample | Mapping[str, Any]) -> MedCallExample:
    """Convert a mapping or model instance into `MedCallExample`."""

    if isinstance(example, MedCallExample):
        return example
    return MedCallExample.model_validate(example)


def _extract_candidate_id(candidate: Mapping[str, Any]) -> str:
    """Extract the predicted identifier from a retriever result row."""

    metadata = candidate.get("metadata")
    if isinstance(metadata, Mapping):
        for key in ("medical_term_tr", "chunk_id", "source_chunk_id", "sample_id"):
            value = metadata.get(key)
            if value is not None:
                return str(value)

    for key in ("medical_term_tr", "chunk_id", "source_chunk_id", "sample_id", "id"):
        value = candidate.get(key)
        if value is not None:
            return str(value)
    text = candidate.get("text")
    return str(text) if text is not None else ""


def _extract_candidate_branch(candidate: Mapping[str, Any]) -> str | None:
    """Extract an optional branch label from a retriever result row."""

    for key in ("branch", "source_branch"):
        value = candidate.get(key)
        if value is not None:
            return str(value)
    metadata = candidate.get("metadata")
    if isinstance(metadata, Mapping):
        for key in ("branch", "source_branch"):
            value = metadata.get(key)
            if value is not None:
                return str(value)
    return None


def _extract_candidate_similarity(candidate: Mapping[str, Any]) -> float | None:
    """Extract a similarity score when the retriever exposes one."""

    for key in ("score", "similarity", "cosine_similarity"):
        value = candidate.get(key)
        if value is not None:
            try:
                return float(value)
            except (TypeError, ValueError):
                return None
    return None


def _resolve_gold_label(example: MedCallExample, retrieval_target: str) -> str:
    """Return the gold label field used for evaluation."""

    if retrieval_target == "source_chunk_id":
        return example.source_chunk_id
    return example.medical_term_tr


def _search_index(index: Any, query: str, top_k: int) -> list[dict[str, Any]]:
    """Run a retrieval query against an index or retriever object."""

    if not hasattr(index, "search"):
        raise TypeError(f"Index object {type(index).__name__} does not implement search()")
    results = index.search(query, top_k=top_k)
    if not isinstance(results, list):
        raise TypeError("search() must return a list of result mappings")
    return [dict(result) for result in results]


def _compute_branch_accuracy(
    examples: Sequence[MedCallExample],
    predictions: Sequence[dict[str, Any]],
) -> dict[str, Any] | None:
    """Compute optional branch-aware accuracy metrics."""

    gold_by_branch: dict[str, list[int]] = defaultdict(list)
    branch_hits: dict[str, list[int]] = defaultdict(list)

    for example, prediction in zip(examples, predictions):
        predicted_branch = _extract_candidate_branch(prediction)
        if predicted_branch is None:
            continue
        gold_branch = example.branch
        gold_by_branch[gold_branch].append(1)
        branch_hits[gold_branch].append(1 if predicted_branch == gold_branch else 0)

    if not branch_hits:
        return None

    per_branch = {
        branch: float(np.asarray(hits, dtype=np.float32).mean())
        for branch, hits in branch_hits.items()
    }
    branch_support = {branch: len(values) for branch, values in gold_by_branch.items()}
    macro = float(np.asarray(list(per_branch.values()), dtype=np.float32).mean())
    micro_hits = sum(sum(hits) for hits in branch_hits.values())
    micro_total = sum(len(hits) for hits in branch_hits.values())
    micro = float(micro_hits / micro_total) if micro_total else 0.0
    return {
        "micro": micro,
        "macro": macro,
        "per_branch": per_branch,
        "support": branch_support,
    }


def evaluate_baselines(
    test_examples: Iterable[MedCallExample | Mapping[str, Any]],
    indexes: dict[str, Any],
    top_k: list[int],
) -> dict[str, Any]:
    """Evaluate retrieval baselines and persist the aggregate results.

    Args:
        test_examples: Examples from the test split.
        indexes: Mapping of baseline names to retriever objects.
        top_k: Retrieval cutoffs used for metric computation.

    Returns:
        A nested evaluation payload keyed by baseline name.
    """

    examples = [_coerce_example(example) for example in test_examples]
    if not examples:
        logger.warning("No test examples were supplied for evaluation")

    normalized_top_k = sorted({int(value) for value in top_k if int(value) > 0})
    if not normalized_top_k:
        raise ValueError("top_k must contain at least one positive integer")
    max_k = max(normalized_top_k)
    retrieval_target = str(indexes.get("retrieval_target", "medical_term_tr"))

    baselines: dict[str, Any] = {}
    for baseline_name, index in indexes.items():
        if baseline_name == "retrieval_target":
            continue
        if baseline_name == "hybrid_rrf" and HybridRetriever is None and not hasattr(index, "search"):
            logger.info("Skipping hybrid_rrf because the hybrid retriever is unavailable")
            continue
        if not hasattr(index, "search"):
            logger.debug("Skipping %s because it does not expose search()", baseline_name)
            continue

        all_predictions: list[list[str]] = []
        top_predictions: list[dict[str, Any]] = []
        cosine_scores: list[float] = []
        gold_labels = [_resolve_gold_label(example, retrieval_target) for example in examples]

        for example in examples:
            candidates = _search_index(index, example.complaint_tr, top_k=max_k)
            all_predictions.append([_extract_candidate_id(candidate) for candidate in candidates])
            top_prediction = candidates[0] if candidates else {}
            top_predictions.append(top_prediction)
            similarity = _extract_candidate_similarity(top_prediction)
            if similarity is not None and baseline_name == "dense":
                cosine_scores.append(similarity)

        metrics = compute_metrics(all_predictions, gold_labels, normalized_top_k)
        branch_accuracy = _compute_branch_accuracy(examples, top_predictions)
        if branch_accuracy is not None:
            metrics["branch_accuracy"] = branch_accuracy
        if cosine_scores:
            metrics["cosine_similarity_mean"] = float(np.asarray(cosine_scores, dtype=np.float32).mean())

        baselines[baseline_name] = metrics

    payload = {
        "schema_version": "1",
        "generated_at": datetime.now(UTC).isoformat(),
        "config_seed": indexes.get("config_seed"),
        "retrieval_target": retrieval_target,
        "top_k_values": normalized_top_k,
        "baselines": baselines,
    }

    output_path = Path("reports") / "evaluation_results.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.info("Evaluation results written to %s", output_path)
    return payload


__all__ = ["evaluate_baselines"]
