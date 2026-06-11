"""Load and normalize the MedCall-TR Hugging Face data sources.

This module provides the offline-friendly multi-source ingestion layer used by
the dataset build pipeline. It normalizes the supported Hugging Face datasets
into a compact per-source record format and persists a symptom vocabulary file
derived from the clinical NER corpus when available.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import os
import re
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Any

from datasets import Dataset, DatasetDict, IterableDataset, load_dataset

from medcall_dataset.config import DatasetConfig, RuntimeSettings, load_config
from medcall_dataset.extraction.terminology_extractor import _refresh_seed_vocab_cache
from medcall_dataset.preprocessing.clean_text import clean_text
from medcall_dataset.preprocessing.normalize_tr import normalize_tr

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
SYMPTOM_VOCAB_PATH = PROJECT_ROOT / "data" / "interim" / "symptom_vocab.json"
_FIXTURE_SOURCE_ROWS: dict[str, list[dict[str, Any]]] = {
    "primary": [
        {
            "url": "https://example.org/bas-agirisi",
            "title": "Baş ağrısı neden olur?",
            "text": "Baş ağrısı, bulantı ve ışığa hassasiyet sık görülür.",
            "branch": "Göz Hastalıkları ve Şaşılık",
            "name": "Baş ağrısı",
        }
    ],
    "hospital_articles": [
        {
            "url": "https://hospital.example.org/mide-agrisi",
            "title": "Mide ağrısı şikayeti",
            "text": "Karın ağrısı ve bulantı ile başvuran hastalarda değerlendirme önemlidir.",
            "branch": "Kalp Damar Cerrahisi",
            "name": "Mide ağrısı",
        }
    ],
    "patient_qa": [
        {
            "Title": "Bulantı sorusu",
            "Question": "Karnım ağrıyor ve bulantım var.",
            "Answer": "Yemekten sonra artıyor, bazen kusacak gibi oluyorum.",
        }
    ],
    "clinical_ner": [
        {
            "id": "clinical-ner-1",
            "tokens": ["baş", "ağrısı", "ve", "bulantı"],
            "tags": ["B-Symptom", "I-Symptom", "O", "B-Symptom"],
            "sentence": "baş ağrısı ve bulantı",
        }
    ],
}
_SPLIT_KEYS = {"train", "validation", "test", "dev", "validation_matched", "validation_mismatched"}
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


_WINDOWS_MAX_PATH = 60  # HF adds ~90-100 chars of dataset subdirectory path


def _get_cache_dir() -> Path:
    """Return the Hugging Face datasets cache directory and ensure it exists.

    On Windows, very long project paths can exceed MAX_PATH when combined with
    Hugging Face's deep cache subdirectory structure.  When the resolved cache
    path root is longer than ``_WINDOWS_MAX_PATH`` characters we fall back to a
    short user-level cache directory (``~/.cache/huggingface/datasets``) so
    that dataset generation does not fail with FileNotFoundError.
    """

    settings = RuntimeSettings()
    cache_dir = Path(os.environ.get("HF_DATASETS_CACHE") or settings.hf_datasets_cache)
    # Resolve relative paths against CWD so the length check is accurate.
    resolved = cache_dir.resolve()
    if len(str(resolved)) > _WINDOWS_MAX_PATH:
        fallback = Path.home() / ".cache" / "huggingface" / "datasets"
        logger.debug(
            "Cache path %s exceeds %d chars on Windows; using fallback %s",
            resolved,
            _WINDOWS_MAX_PATH,
            fallback,
        )
        cache_dir = fallback
    else:
        cache_dir = resolved
    cache_dir.mkdir(parents=True, exist_ok=True)
    os.environ["HF_DATASETS_CACHE"] = str(cache_dir)
    return cache_dir


def _normalize_hash_key(value: str | None) -> str:
    """Return a stable normalized string for hashing and deduplication."""

    if not value:
        return ""
    return normalize_tr(clean_text(value))


def _normalize_url_key(value: str | None) -> str:
    """Return a stable URL key for deduplication."""

    if not value:
        return ""
    return re.sub(r"\s+", "", value.strip().lower())


def _hash_text(*parts: str) -> str:
    """Create a short deterministic SHA-256 hash for the given text parts."""

    payload = "\u241f".join(parts).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()[:12]


def _coerce_text(value: Any) -> str:
    """Convert a Hugging Face row field into a plain string."""

    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="ignore")
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, (list, tuple)):
        return " ".join(_coerce_text(item) for item in value if item is not None).strip()
    return str(value)


def _first_present(row: dict[str, Any], *names: str) -> str:
    """Return the first non-empty field value from a row."""

    for name in names:
        value = row.get(name)
        if value is None:
            continue
        text = _coerce_text(value).strip()
        if text:
            return text
    return ""


def _iter_dataset_rows(dataset: Any) -> Iterator[dict[str, Any]]:
    """Yield row dictionaries from a Hugging Face dataset-like object."""

    if isinstance(dataset, DatasetDict):
        for split_name in ("train", "validation", "test"):
            if split_name in dataset:
                yield from _iter_dataset_rows(dataset[split_name])
        for split_name, split_dataset in dataset.items():
            if split_name not in {"train", "validation", "test"}:
                yield from _iter_dataset_rows(split_dataset)
        return
    if isinstance(dataset, (Dataset, IterableDataset)):
        for row in dataset:
            yield dict(row)
        return
    if isinstance(dataset, dict) and set(dataset).issubset(_SPLIT_KEYS):
        for split_name in ("train", "validation", "test"):
            if split_name in dataset:
                yield from _iter_dataset_rows(dataset[split_name])
        for split_name, split_dataset in dataset.items():
            if split_name not in {"train", "validation", "test"}:
                yield from _iter_dataset_rows(split_dataset)
        return
    if isinstance(dataset, list):
        for row in dataset:
            yield dict(row)
        return
    if isinstance(dataset, Iterable) and not isinstance(dataset, (str, bytes)):
        for row in dataset:
            yield dict(row)
        return
    raise TypeError(f"Unsupported dataset type: {type(dataset).__name__}")


def _dataset_rows_for_source(source_name: str, source_cfg: Any, cache_dir: Path) -> Any:
    """Load the raw Hugging Face dataset object for a configured source."""

    load_kwargs: dict[str, Any] = {"cache_dir": cache_dir}
    # The `hospitals` field was used to build per-hospital data_files for the
    # original (gated) umutertugrul dataset.  The replacement datasets are
    # standard single-split repos, so we intentionally ignore that field now.
    return load_dataset(source_cfg.name, **load_kwargs)


def _record_id(row: dict[str, Any], source_name: str, index: int) -> str:
    """Build a stable source record identifier."""

    candidate = _first_present(row, "id", "ID", "sample_id", "record_id", "uuid")
    if candidate:
        return candidate
    return f"{source_name}:{index}"


def _build_source_chunk_id(record: dict[str, Any]) -> str:
    """Build a stable chunk identifier from normalized source record fields."""

    return f"chunk_{_hash_text(record['source_dataset'], record['source_record_id'], record['title'], record['source_url'] or '')}"


def _normalize_article_row(
    row: dict[str, Any],
    *,
    source_name: str,
    source_dataset: str,
    index: int,
) -> dict[str, Any]:
    """Normalize an article-like row into the canonical loader schema."""

    title = _first_present(row, "title", "Title", "name", "Name", "headline", "instruction", "Instruction")
    text = _first_present(row, "text", "Text", "content", "Content", "body", "article", "output", "Output")
    if not title:
        title = text[:120].strip() or f"{source_name}-{index}"
    source_url = _first_present(row, "url", "URL", "source_url", "link", "href") or None
    source_branch = _first_present(row, "branch", "Branch", "category", "Category", "specialty")
    if not text:
        text = title

    record = {
        "text": text,
        "title": title,
        "source_url": source_url,
        "source_branch": source_branch or None,
        "source_dataset": source_dataset,
        "source_record_id": _record_id(row, source_name, index),
    }
    record["source_chunk_id"] = _build_source_chunk_id(record)
    return record


def _normalize_patient_qa_row(
    row: dict[str, Any],
    *,
    source_name: str,
    source_dataset: str,
    index: int,
) -> dict[str, Any]:
    """Normalize a patient QA row into the canonical loader schema."""

    title = _first_present(row, "Title", "title", "Question", "question", "Prompt")
    question = _first_present(row, "Question", "question", "Prompt", "text")
    answer = _first_present(row, "Answer", "answer", "Response", "response")
    text = " ".join(part for part in (question, answer) if part).strip()
    if not title:
        title = question[:120].strip() or f"{source_name}-{index}"
    if not text:
        text = title

    record = {
        "text": text,
        "title": title,
        "source_url": None,
        "source_branch": None,
        "source_dataset": source_dataset,
        "source_record_id": _record_id(row, source_name, index),
    }
    record["source_chunk_id"] = _build_source_chunk_id(record)
    return record


def _normalize_clinical_ner_row(
    row: dict[str, Any],
    *,
    source_name: str,
    source_dataset: str,
    index: int,
) -> tuple[dict[str, Any], set[str]]:
    """Normalize a clinical NER row and extract symptom spans when available.

    Handles two schemas:
    - Classic BIO-tagged NER: ``tokens`` + ``tags`` columns → joins tokens.
    - Complaint classification (sifahane-style): ``text`` + ``department`` /
      ``condition`` columns → uses text directly with branch metadata.
    """

    tokens = row.get("tokens") or row.get("words") or row.get("word")
    tags = row.get("tags") or row.get("ner_tags") or row.get("labels")
    symptom_terms = _extract_symptom_terms_from_row(tokens, tags, row)

    text = _first_present(row, "sentence", "text", "Text", "content")
    if not text and isinstance(tokens, list):
        text = " ".join(_coerce_text(token) for token in tokens if token is not None).strip()
    if not text:
        text = _first_present(row, "symptom", "symptoms") or f"{source_name}-{index}"

    title = _first_present(row, "title", "Title", "id", "ID")
    if not title:
        title = text[:120].strip() or f"{source_name}-{index}"

    # For complaint-style datasets pick up department/condition as branch.
    source_branch = _first_present(row, "department", "Department", "category", "Category") or None

    record = {
        "text": text,
        "title": title,
        "source_url": None,
        "source_branch": source_branch,
        "source_dataset": source_dataset,
        "source_record_id": _record_id(row, source_name, index),
    }
    record["source_chunk_id"] = _build_source_chunk_id(record)
    return record, symptom_terms


def _extract_symptom_terms_from_row(
    tokens: Any,
    tags: Any,
    row: dict[str, Any],
) -> set[str]:
    """Extract symptom spans from a BIO-tagged clinical NER row."""

    spans: set[str] = set()
    if isinstance(row.get("symptom_terms"), (list, tuple)):
        for term in row["symptom_terms"]:
            value = normalize_tr(_coerce_text(term))
            if value:
                spans.add(value)

    if not isinstance(tokens, list) or not isinstance(tags, list) or len(tokens) != len(tags):
        return spans

    current: list[str] = []
    for token, tag in zip(tokens, tags, strict=False):
        token_text = _coerce_text(token).strip()
        tag_text = _coerce_text(tag).strip().lower()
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


def _normalize_row(
    source_name: str,
    source_dataset: str,
    row: dict[str, Any],
    index: int,
    *,
    text_column: str | None = None,
    id_column: str | None = None,
) -> tuple[dict[str, Any], set[str]]:
    """Normalize a raw row according to its source family.

    When *text_column* or *id_column* are provided (from the YAML config), they
    override the default heuristic field look-up so that new sources can be
    wired without code changes.
    """

    # If explicit column overrides are provided inject them into the row under
    # the canonical field names before dispatching to the normaliser.
    if text_column and text_column in row and "text" not in row:
        row = dict(row)
        row["text"] = row[text_column]
    if id_column and id_column in row and "id" not in row:
        row = dict(row)
        row["id"] = row[id_column]

    source_name_lower = source_name.lower()
    if source_name_lower == "patient_qa":
        return _normalize_patient_qa_row(row, source_name=source_name, source_dataset=source_dataset, index=index), set()
    if source_name_lower == "clinical_ner":
        return _normalize_clinical_ner_row(row, source_name=source_name, source_dataset=source_dataset, index=index)
    return _normalize_article_row(row, source_name=source_name, source_dataset=source_dataset, index=index), set()


def _dedup_key(record: dict[str, Any]) -> str:
    """Return the cross-source deduplication key for a normalized record."""

    title_key = _normalize_hash_key(record.get("title"))
    url_key = _normalize_url_key(record.get("source_url"))
    return _hash_text(title_key, url_key)


def _write_symptom_vocab(symptom_terms: set[str]) -> None:
    """Persist the symptom vocabulary file used by the terminology extractor."""

    vocab = sorted({normalize_tr(term) for term in symptom_terms if term} | set(_DEFAULT_SYMPTOM_VOCAB))
    SYMPTOM_VOCAB_PATH.parent.mkdir(parents=True, exist_ok=True)
    SYMPTOM_VOCAB_PATH.write_text(json.dumps(vocab, ensure_ascii=False, indent=2), encoding="utf-8")
    _refresh_seed_vocab_cache()
    logger.debug("Wrote symptom vocabulary with %d terms to %s", len(vocab), SYMPTOM_VOCAB_PATH)


def _fixture_source_rows() -> dict[str, list[dict[str, Any]]]:
    """Return a tiny offline fixture for dry-run execution."""

    return {key: [dict(row) for row in rows] for key, rows in _FIXTURE_SOURCE_ROWS.items()}


def _load_from_fixture(config: DatasetConfig) -> dict[str, list[dict[str, Any]]]:
    """Load the bundled fixture data without touching Hugging Face."""

    normalized: dict[str, list[dict[str, Any]]] = {}
    seen_hashes: set[str] = set()
    symptom_terms: set[str] = set()

    for source_name, source_cfg in config.sources.items():
        rows = _fixture_source_rows().get(source_name, [])
        text_column: str | None = getattr(source_cfg, "text_column", None)
        id_column: str | None = getattr(source_cfg, "id_column", None)
        records: list[dict[str, Any]] = []
        for index, row in enumerate(rows):
            record, extracted_terms = _normalize_row(
                source_name,
                source_cfg.name,
                row,
                index,
                text_column=text_column,
                id_column=id_column,
            )
            if extracted_terms:
                symptom_terms.update(extracted_terms)
            dedup_key = _dedup_key(record)
            if dedup_key in seen_hashes:
                continue
            seen_hashes.add(dedup_key)
            records.append(record)
            if source_cfg.limit is not None and len(records) >= source_cfg.limit:
                break
        normalized[source_name] = records
        logger.info("Loaded %d records from %s", len(records), source_name)

    _write_symptom_vocab(symptom_terms or set(_DEFAULT_SYMPTOM_VOCAB))
    return normalized


def load_all_sources(config: DatasetConfig) -> dict[str, list[dict[str, Any]]]:
    """Load, normalize, and deduplicate all enabled Hugging Face sources.

    Args:
        config: Parsed dataset configuration from `configs/dataset.yaml`.

    Returns:
        A dictionary keyed by configuration source name whose values are lists of
        normalized source records with the canonical loader fields.

    Raises:
        RuntimeError: If one or more sources failed to load. The exception
            message lists every failing source with its error so the caller can
            decide whether to abort or continue.
    """

    if os.environ.get("MEDCALL_DRY_RUN", "").lower() in {"1", "true", "yes"}:
        return _load_from_fixture(config)

    cache_dir = _get_cache_dir()
    normalized: dict[str, list[dict[str, Any]]] = {}
    seen_hashes: set[str] = set()
    symptom_terms: set[str] = set()
    failed_sources: dict[str, str] = {}

    for source_name, source_cfg in config.sources.items():
        try:
            raw_dataset = _dataset_rows_for_source(source_name, source_cfg, cache_dir)
        except Exception as exc:  # pragma: no cover - exercised in offline/mock runs
            error_msg = f"{type(exc).__name__}: {exc}"
            logger.warning("Skipping %s because the dataset could not be loaded: %s", source_name, error_msg)
            failed_sources[source_name] = error_msg
            continue

        text_column: str | None = getattr(source_cfg, "text_column", None)
        id_column: str | None = getattr(source_cfg, "id_column", None)

        records: list[dict[str, Any]] = []
        for index, row in enumerate(_iter_dataset_rows(raw_dataset)):
            record, extracted_terms = _normalize_row(
                source_name,
                source_cfg.name,
                row,
                index,
                text_column=text_column,
                id_column=id_column,
            )
            if extracted_terms:
                symptom_terms.update(extracted_terms)
            dedup_key = _dedup_key(record)
            if dedup_key in seen_hashes:
                continue
            seen_hashes.add(dedup_key)
            records.append(record)
            if source_cfg.limit is not None and len(records) >= source_cfg.limit:
                break

        normalized[source_name] = records
        logger.info("Loaded %d records from %s", len(records), source_name)

    _write_symptom_vocab(symptom_terms or set(_DEFAULT_SYMPTOM_VOCAB))

    if failed_sources:
        summary_lines = [f"  {name}: {msg}" for name, msg in failed_sources.items()]
        summary = "The following sources failed to load and were skipped:\n" + "\n".join(summary_lines)
        logger.error(summary)
        # Print to stderr so users see this even when running without verbose logs.
        import sys
        print(f"\n[SOURCE LOAD FAILURES]\n{summary}\n", file=sys.stderr, flush=True)

    return normalized


def _build_arg_parser() -> argparse.ArgumentParser:
    """Create the CLI argument parser for module execution."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config-dir", type=Path, default=None, help="Override the config directory.")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Use the bundled offline fixture instead of downloading Hugging Face datasets.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run a small loader demonstration from the command line."""

    parser = _build_arg_parser()
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    config = load_config(args.config_dir).dataset

    if args.dry_run:
        os.environ["MEDCALL_DRY_RUN"] = "true"
    records = load_all_sources(config)

    for source_name, source_records in records.items():
        logger.info("Dry-run summary %s -> %d normalized records", source_name, len(source_records))
    return 0


if __name__ == "__main__":  # pragma: no cover - exercised via manual invocation
    raise SystemExit(main())
