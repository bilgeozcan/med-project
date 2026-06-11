"""Duplicate detection helpers for MedCall-TR examples.

The exact strategy hashes normalized complaint + medical term pairs. The near
strategy uses 5-character shingles and MinHash-style signatures to group highly
similar complaints, then keeps the highest-confidence example per cluster.
"""

from __future__ import annotations

import hashlib
import logging
import re
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations
from typing import Iterable, Mapping

from medcall_dataset.schemas import MedCallExample

logger = logging.getLogger(__name__)

MINHASH_NUM_PERM = 128
MINHASH_THRESHOLD = 0.85
SHINGLE_SIZE = 5


@dataclass(slots=True)
class _ExampleRecord:
    """Internal normalized representation for duplicate detection."""

    sample_id: str
    confidence: float
    normalized_complaint_tr: str
    medical_term_tr: str
    original_index: int


def _text_value(example: MedCallExample | Mapping[str, object], field: str) -> str:
    """Extract a string field from either a MedCallExample or a mapping."""
    if isinstance(example, Mapping):
        value = example.get(field, "")
    else:
        value = getattr(example, field)
    return "" if value is None else str(value)


def _float_value(example: MedCallExample | Mapping[str, object], field: str) -> float:
    """Extract a float field from either a MedCallExample or a mapping."""
    value = _text_value(example, field)
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _normalize_text(text: str) -> str:
    """Normalize Turkish complaint text for duplicate detection."""
    return re.sub(r"\s+", " ", text.replace("İ", "i").replace("I", "ı").lower()).strip()


def _shingles(text: str, size: int = SHINGLE_SIZE) -> set[str]:
    """Return a set of character shingles for MinHash-style comparison."""
    normalized = _normalize_text(text)
    if not normalized:
        return set()
    if len(normalized) <= size:
        return {normalized}
    return {normalized[index : index + size] for index in range(len(normalized) - size + 1)}


def _hash_seed(seed: int, token: str) -> int:
    """Create a deterministic hash for a shingle/seed pair."""
    payload = f"{seed}:{token}".encode("utf-8")
    digest = hashlib.sha256(payload).digest()
    return int.from_bytes(digest[:8], "big", signed=False)


def _signature(shingles: set[str], num_perm: int = MINHASH_NUM_PERM) -> tuple[int, ...]:
    """Build a simple MinHash-style signature for the provided shingles."""
    if not shingles:
        return tuple(0 for _ in range(num_perm))
    signature: list[int] = []
    for seed in range(num_perm):
        signature.append(min(_hash_seed(seed, shingle) for shingle in shingles))
    return tuple(signature)


def _jaccard(left: set[str], right: set[str]) -> float:
    """Compute the exact Jaccard similarity between two shingle sets."""
    if not left and not right:
        return 1.0
    union = left | right
    if not union:
        return 1.0
    return len(left & right) / len(union)


class Deduplicator:
    """Detect and collapse exact or near duplicates in generated examples."""

    def __init__(
        self,
        threshold: float = MINHASH_THRESHOLD,
        num_perm: int = MINHASH_NUM_PERM,
        shingle_size: int = SHINGLE_SIZE,
    ) -> None:
        self.threshold = threshold
        self.num_perm = num_perm
        self.shingle_size = shingle_size

    def find_duplicates(
        self,
        examples: Iterable[MedCallExample | Mapping[str, object]],
        strategy: str = "near",
    ) -> dict[str, list[str]]:
        """Return duplicate clusters keyed by the chosen representative sample ID."""
        records = self._prepare_records(list(examples))
        if strategy not in {"exact", "near"}:
            raise ValueError("strategy must be either 'exact' or 'near'")

        if strategy == "exact":
            clusters = self._exact_clusters(records)
        else:
            clusters = self._near_clusters(records)
        return {
            self._cluster_representative(cluster): [
                record.sample_id for record in sorted(cluster, key=lambda record: (-record.confidence, record.sample_id))
            ]
            for cluster in clusters
            if len(cluster) > 1
        }

    def dedupe(
        self,
        examples: list[MedCallExample | Mapping[str, object]],
        strategy: str = "near",
    ) -> list[MedCallExample | Mapping[str, object]]:
        """Return a deduplicated list while keeping the highest-confidence example per cluster."""
        records = self._prepare_records(examples)
        if strategy not in {"exact", "near"}:
            raise ValueError("strategy must be either 'exact' or 'near'")
        clusters = self._exact_clusters(records) if strategy == "exact" else self._near_clusters(records)

        selected_indices: set[int] = set()
        clustered_indices: set[int] = set()
        for cluster in clusters:
            clustered_indices.update(member.original_index for member in cluster)
            if len(cluster) == 1:
                selected_indices.add(cluster[0].original_index)
                continue
            winner = self._choose_winner(cluster)
            selected_indices.add(winner.original_index)

        for record in records:
            if record.original_index not in clustered_indices:
                selected_indices.add(record.original_index)

        deduped = [examples[index] for index in sorted(selected_indices)]
        logger.debug(
            "Deduplicated %d examples into %d examples using %s strategy",
            len(examples),
            len(deduped),
            strategy,
        )
        return deduped

    def _prepare_records(
        self,
        examples: list[MedCallExample | Mapping[str, object]],
    ) -> list[_ExampleRecord]:
        """Normalize incoming examples into internal records."""
        records: list[_ExampleRecord] = []
        for index, example in enumerate(examples):
            records.append(
                _ExampleRecord(
                    sample_id=_text_value(example, "sample_id") or f"row_{index}",
                    confidence=_float_value(example, "confidence"),
                    normalized_complaint_tr=_text_value(example, "normalized_complaint_tr"),
                    medical_term_tr=_text_value(example, "medical_term_tr"),
                    original_index=index,
                )
            )
        return records

    def _exact_clusters(self, records: list[_ExampleRecord]) -> list[list[_ExampleRecord]]:
        """Group records by the exact hash of normalized complaint plus medical term."""
        buckets: dict[str, list[_ExampleRecord]] = defaultdict(list)
        for record in records:
            payload = f"{_normalize_text(record.normalized_complaint_tr)}\0{_normalize_text(record.medical_term_tr)}"
            digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
            buckets[digest].append(record)
        return [bucket for bucket in buckets.values() if len(bucket) > 1]

    def _near_clusters(self, records: list[_ExampleRecord]) -> list[list[_ExampleRecord]]:
        """Cluster records using a MinHash-style signature and exact Jaccard filtering."""
        shingles_by_id: dict[str, set[str]] = {
            record.sample_id: _shingles(record.normalized_complaint_tr, self.shingle_size) for record in records
        }
        signatures: dict[str, tuple[int, ...]] = {
            record.sample_id: _signature(shingles_by_id[record.sample_id], self.num_perm) for record in records
        }

        candidate_pairs: set[tuple[str, str]] = set()
        band_size = 4
        bands = max(1, self.num_perm // band_size)
        for band_index in range(bands):
            start = band_index * band_size
            end = start + band_size
            buckets: dict[tuple[int, ...], list[str]] = defaultdict(list)
            for record in records:
                band_key = signatures[record.sample_id][start:end]
                buckets[band_key].append(record.sample_id)
            for bucket in buckets.values():
                if len(bucket) > 1:
                    for left, right in combinations(sorted(bucket), 2):
                        candidate_pairs.add((left, right))

        if not candidate_pairs:
            for left, right in combinations(records, 2):
                candidate_pairs.add((left.sample_id, right.sample_id))

        parent = {record.sample_id: record.sample_id for record in records}

        def find(sample_id: str) -> str:
            while parent[sample_id] != sample_id:
                parent[sample_id] = parent[parent[sample_id]]
                sample_id = parent[sample_id]
            return sample_id

        def union(left: str, right: str) -> None:
            root_left = find(left)
            root_right = find(right)
            if root_left != root_right:
                parent[root_right] = root_left

        for left_id, right_id in candidate_pairs:
            score = _jaccard(shingles_by_id[left_id], shingles_by_id[right_id])
            if score >= self.threshold:
                union(left_id, right_id)

        clusters_by_root: dict[str, list[_ExampleRecord]] = defaultdict(list)
        for record in records:
            clusters_by_root[find(record.sample_id)].append(record)
        return [cluster for cluster in clusters_by_root.values() if len(cluster) > 1]

    def _choose_winner(self, cluster: list[_ExampleRecord]) -> _ExampleRecord:
        """Choose the highest-confidence member from a duplicate cluster."""
        return max(cluster, key=lambda record: (record.confidence, -record.original_index))

    def _cluster_representative(self, cluster: list[_ExampleRecord]) -> str:
        """Choose the representative sample ID for a duplicate cluster."""
        return self._choose_winner(cluster).sample_id
