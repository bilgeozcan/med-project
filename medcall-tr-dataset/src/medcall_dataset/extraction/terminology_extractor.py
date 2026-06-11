"""Extract symptom keywords from cleaned Turkish medical text."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import re

from medcall_dataset.preprocessing.normalize_tr import normalize_tr

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SYMPTOM_VOCAB_PATH = PROJECT_ROOT / "data" / "interim" / "symptom_vocab.json"
RAW_CLINICAL_NER_DIR = PROJECT_ROOT / "data" / "raw" / "clinical_ner"
_DEFAULT_SYMPTOM_VOCAB = frozenset(
    {
        "baş ağrısı",
        "bulantı",
        "kusma",
        "ateş",
        "öksürük",
        "nefes darlığı",
        "baş dönmesi",
        "karın ağrısı",
        "göğüs ağrısı",
        "ishal",
    }
)
_SEED_VOCAB_CACHE: set[str] = set()
_SEED_VOCAB_MTIME: float | None = None


def _read_vocab_file(path: Path) -> set[str]:
    """Read a symptom vocabulary file from disk."""

    if not path.exists():
        return set()
    raw = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        candidates = raw.get("terms") or raw.get("symptom_terms") or raw.get("vocab") or []
    else:
        candidates = raw
    if not isinstance(candidates, list):
        return set()
    vocab = {normalize_tr(str(item)) for item in candidates if str(item).strip()}
    return {term for term in vocab if term}


def _scan_clinical_ner_directory() -> set[str]:
    """Extract symptom terms from any local raw clinical NER corpus files."""

    if not RAW_CLINICAL_NER_DIR.exists():
        return set()

    vocab: set[str] = set()
    for path in sorted(RAW_CLINICAL_NER_DIR.rglob("*")):
        if not path.is_file():
            continue
        suffix = path.suffix.lower()
        try:
            if suffix in {".json", ".jsonl"}:
                vocab.update(_scan_json_rows(path))
            elif suffix in {".csv", ".tsv"}:
                vocab.update(_scan_tabular_rows(path, separator="\t" if suffix == ".tsv" else ","))
            elif suffix == ".parquet":
                vocab.update(_scan_parquet_rows(path))
        except Exception as exc:  # pragma: no cover - defensive offline fallback
            logger.warning("Could not scan %s for symptom terms: %s", path, exc)
    return {term for term in vocab if term}


def _scan_json_rows(path: Path) -> set[str]:
    """Scan JSON or JSONL rows for symptom spans."""

    vocab: set[str] = set()
    payload = path.read_text(encoding="utf-8").strip()
    if not payload:
        return vocab
    if payload.startswith("["):
        rows = json.loads(payload)
    else:
        rows = [json.loads(line) for line in payload.splitlines() if line.strip()]
    for row in rows:
        if isinstance(row, dict):
            vocab.update(_extract_terms_from_row(row))
    return vocab


def _scan_tabular_rows(path: Path, *, separator: str) -> set[str]:
    """Scan CSV or TSV rows for symptom spans."""

    import csv

    vocab: set[str] = set()
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=separator)
        for row in reader:
            vocab.update(_extract_terms_from_row(row))
    return vocab


def _scan_parquet_rows(path: Path) -> set[str]:
    """Scan Parquet rows for symptom spans."""

    import pandas as pd

    vocab: set[str] = set()
    frame = pd.read_parquet(path)
    for row in frame.to_dict(orient="records"):
        if isinstance(row, dict):
            vocab.update(_extract_terms_from_row(row))
    return vocab


def _extract_terms_from_row(row: dict[str, Any]) -> set[str]:
    """Extract symptom spans from a clinical NER row-like dictionary."""

    spans: set[str] = set()
    if isinstance(row.get("symptom_terms"), (list, tuple)):
        for term in row["symptom_terms"]:
            text = normalize_tr(str(term))
            if text:
                spans.add(text)

    tokens = row.get("tokens") or row.get("words") or row.get("word")
    tags = row.get("tags") or row.get("ner_tags") or row.get("labels")
    if not isinstance(tokens, list) or not isinstance(tags, list) or len(tokens) != len(tags):
        return spans

    current: list[str] = []
    for token, tag in zip(tokens, tags, strict=False):
        token_text = str(token).strip()
        tag_text = str(tag).strip().lower()
        is_symptom = "symptom" in tag_text or "semptom" in tag_text or tag_text in {
            "b-symptom",
            "i-symptom",
            "symptom",
        }
        if is_symptom and token_text:
            current.append(token_text)
            continue
        if current:
            spans.add(normalize_tr(" ".join(current)))
            current = []
    if current:
        spans.add(normalize_tr(" ".join(current)))
    return {term for term in spans if term}


def _load_seed_vocab_uncached() -> set[str]:
    """Load the seed vocabulary from disk or fall back to bundled defaults."""

    vocab = _read_vocab_file(SYMPTOM_VOCAB_PATH)
    if vocab:
        return vocab
    vocab = _scan_clinical_ner_directory()
    if vocab:
        return vocab
    return {normalize_tr(term) for term in _DEFAULT_SYMPTOM_VOCAB}


def _refresh_seed_vocab_cache() -> None:
    """Refresh the module-level symptom vocabulary cache when the source file changes."""

    global _SEED_VOCAB_CACHE, _SEED_VOCAB_MTIME

    mtime = SYMPTOM_VOCAB_PATH.stat().st_mtime if SYMPTOM_VOCAB_PATH.exists() else None
    if _SEED_VOCAB_MTIME == mtime and _SEED_VOCAB_CACHE:
        return
    _SEED_VOCAB_CACHE = _load_seed_vocab_uncached()
    _SEED_VOCAB_MTIME = mtime


_refresh_seed_vocab_cache()


def _current_seed_vocab() -> set[str]:
    """Return the current symptom seed vocabulary."""

    _refresh_seed_vocab_cache()
    return set(_SEED_VOCAB_CACHE)


def _pattern_matches(text: str, term: str) -> bool:
    """Check whether a normalized symptom term appears in normalized text."""

    if not term or not text:
        return False
    pattern = re.compile(rf"(?<!\w){re.escape(term)}(?!\w)")
    return bool(pattern.search(text))


def extract_symptom_terms(text: str, ner_seed_vocab: set[str]) -> list[str]:
    """Extract symptom keywords from a Turkish text fragment.

    Args:
        text: Cleaned or raw text to search for symptom spans.
        ner_seed_vocab: Extra seed vocabulary provided by the caller.

    Returns:
        A de-duplicated lowercase list of matched symptom terms.
    """

    normalized_text = normalize_tr(text)
    candidate_terms = {
        normalize_tr(term)
        for term in (_current_seed_vocab() | set(ner_seed_vocab))
        if normalize_tr(term)
    }
    matched_terms: list[str] = []
    seen: set[str] = set()
    for term in sorted(candidate_terms, key=lambda value: (-len(value), value)):
        if term in seen:
            continue
        if _pattern_matches(normalized_text, term):
            seen.add(term)
            matched_terms.append(term)
    return matched_terms
