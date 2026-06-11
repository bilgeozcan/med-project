"""Typer CLI for the MedCall-TR dataset pipeline.

Exit codes:
0 on success, 1 on user-facing errors such as missing inputs or missing index
files, and 2 on internal errors. The CLI uses `rich.console.Console` for stdout
and writes timestamped logs to `logs/medcall_{timestamp}.log`.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import shutil
import sys
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Callable

import pandas as pd
import typer
from rich.console import Console
from rich.progress import BarColumn, Progress, TaskProgressColumn, TextColumn
from rich.table import Table

from medcall_dataset.config import Configs, load_config
from medcall_dataset.evaluation.evaluate_retrieval import evaluate_baselines
from medcall_dataset.generation.complaint_generator import ComplaintGenerator
from medcall_dataset.generation.llm_client import (
    LLMClient,
    has_provider_key,
    resolve_model,
    resolve_provider,
)
from medcall_dataset.indexing.bm25_index import BM25Index
from medcall_dataset.indexing.embedding_index import EmbeddingIndex
from medcall_dataset.indexing.chroma_index import ChromaVectorIndex
from medcall_dataset.io.export import export_dataset
from medcall_dataset.io.load_hf_dataset import load_all_sources
from medcall_dataset.preprocessing.chunking import chunk_text_sentences
from medcall_dataset.preprocessing.clean_text import clean_text
from medcall_dataset.preprocessing.normalize_tr import normalize_tr
from medcall_dataset.rag.hybrid_retriever import HybridRetriever
from medcall_dataset.rag.rag_pipeline import MedCallRAGPipeline
from medcall_dataset.extraction.branch_mapper import map_to_canonical_branch
from medcall_dataset.extraction.terminology_extractor import extract_symptom_terms
from medcall_dataset.reporting.report_builder import build_report
from medcall_dataset.schemas import MedCallExample
from medcall_dataset.setup import SetupWizard
from medcall_dataset.validation.deduplication import Deduplicator
from medcall_dataset.validation.llm_judge import LLMJudge
from medcall_dataset.validation.rule_validator import RuleValidator

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
LOGS_DIR = PROJECT_ROOT / "logs"


class MedCallCLIError(RuntimeError):
    """User-facing CLI error with an explicit exit code."""

    def __init__(self, message: str, exit_code: int = 1) -> None:
        super().__init__(message)
        self.exit_code = exit_code


@dataclass(slots=True)
class RuntimeOptions:
    """Typer callback options shared by all commands."""

    config_dir: Path | None
    seed: int
    log_level: str
    mock_llm: bool


@dataclass(slots=True)
class RuntimeState:
    """Resolved runtime objects for a single CLI invocation."""

    console: Console
    options: RuntimeOptions
    configs: Configs
    log_file: Path
    raw_dir: Path
    interim_dir: Path
    synthetic_dir: Path
    processed_dir: Path
    indexes_dir: Path
    reports_dir: Path


app = typer.Typer(add_completion=False, no_args_is_help=True)


def _timestamp() -> str:
    """Return a compact timestamp for log and artifact filenames."""

    return datetime.now().strftime("%Y%m%d_%H%M%S")


def _configure_logging(log_level: str) -> Path:
    """Configure root logging for a single CLI invocation."""

    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_file = LOGS_DIR / f"medcall_{_timestamp()}.log"
    root_logger = logging.getLogger()
    for handler in list(root_logger.handlers):
        root_logger.removeHandler(handler)
    level = getattr(logging, log_level.upper(), logging.INFO)
    root_logger.setLevel(level)
    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(level)
    file_handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    root_logger.addHandler(file_handler)
    return log_file


def _resolve_llm_provider(model: str) -> str:
    """Infer the active LLM provider from env overrides and model naming."""

    return resolve_provider(model=model)


def _provider_has_api_key(provider: str) -> bool:
    """Return whether the active provider has a configured API key."""

    return has_provider_key(provider)


def _resolve_generation_model(configured_model: str) -> str:
    """Resolve the effective generation model for the current environment."""

    explicit_provider = os.getenv("LLM_PROVIDER", "").strip().lower()
    explicit_model = os.getenv("LLM_MODEL", "").strip()
    if explicit_provider:
        return resolve_model(explicit_provider, explicit_model or None)

    provider = resolve_provider(model=explicit_model or configured_model)
    return resolve_model(provider, explicit_model or configured_model)


def _build_state(options: RuntimeOptions) -> RuntimeState:
    """Resolve configs, paths, and runtime logging for the current command."""

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    log_file = _configure_logging(options.log_level)
    console = Console(legacy_windows=False)
    configs = load_config(options.config_dir)
    configs.generation.model = _resolve_generation_model(configs.generation.model)

    if options.mock_llm or os.getenv("MOCK_LLM", "").lower() == "true":
        os.environ["MOCK_LLM"] = "true"

    if options.seed != configs.dataset.random_seed:
        logger.info(
            "Overriding configured seed %s with runtime seed %s",
            configs.dataset.random_seed,
            options.seed,
        )
    return RuntimeState(
        console=console,
        options=options,
        configs=configs,
        log_file=log_file,
        raw_dir=DATA_DIR / "raw",
        interim_dir=DATA_DIR / "interim",
        synthetic_dir=DATA_DIR / "synthetic",
        processed_dir=DATA_DIR / "processed",
        indexes_dir=DATA_DIR / "indexes",
        reports_dir=PROJECT_ROOT / "reports",
    )


def _get_options(ctx: typer.Context) -> RuntimeOptions:
    """Return runtime options from the Typer context."""

    stored = ctx.obj if isinstance(ctx.obj, RuntimeOptions) else None
    if stored is not None:
        return stored
    return RuntimeOptions(config_dir=None, seed=42, log_level="INFO", mock_llm=False)


def _run_with_error_handling(state: RuntimeState, func: Callable[..., Any], *args: Any, **kwargs: Any) -> Any:
    """Execute a command helper with standardized CLI error handling."""

    try:
        return func(state, *args, **kwargs)
    except MedCallCLIError as exc:
        state.console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=exc.exit_code) from exc
    except Exception as exc:  # pragma: no cover - defensive top-level guard
        logger.exception("Internal error while running CLI command")
        state.console.print(f"[red]Internal error: {exc}[/red]")
        raise typer.Exit(code=2) from exc


def _read_parquet_records(path: Path) -> list[dict[str, Any]]:
    """Load a parquet file into a list of dictionaries."""

    if not path.exists():
        return []
    return pd.read_parquet(path).to_dict(orient="records")


def _write_parquet_records(path: Path, rows: list[dict[str, Any]]) -> Path:
    """Persist a list of dictionaries to parquet."""

    path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_parquet(path, index=False)
    return path


def _clean_optional_text_fields(row: dict[str, Any]) -> dict[str, Any]:
    """Normalize pandas/parquet null sentinels before schema validation."""

    cleaned = dict(row)
    for key in (
        "icd10_candidate",
        "snomed_candidate",
        "source_url",
        "source_title",
        "source_branch",
    ):
        value = cleaned.get(key)
        if value is None:
            continue
        try:
            if pd.isna(value):
                cleaned[key] = None
        except (TypeError, ValueError):
            continue
    return cleaned


def _build_llm_client(state: RuntimeState) -> LLMClient:
    """Create an LLM client for the resolved provider/model."""

    generation = state.configs.generation
    provider = _resolve_llm_provider(generation.model)
    use_mock = state.options.mock_llm or os.getenv("MOCK_LLM", "").lower() == "true"
    try:
        return LLMClient(
            model=generation.model,
            provider=provider,
            max_tokens=generation.max_tokens,
            temperature=generation.temperature,
            max_retries=generation.retry_attempts,
            retry_delay=generation.retry_delay_seconds,
            mock=use_mock,
        )
    except EnvironmentError as exc:
        raise MedCallCLIError(str(exc)) from exc


def _deterministic_id_factory(seed: int) -> Callable[[], str]:
    """Create a deterministic suffix factory for sample IDs."""

    counter = 0

    def factory() -> str:
        nonlocal counter
        counter += 1
        payload = f"{seed}:{counter}".encode("utf-8")
        return hashlib.sha256(payload).hexdigest()[:12]

    return factory


def _deterministic_clock_factory(seed: int) -> Callable[[], datetime]:
    """Create a deterministic UTC timestamp factory for mock/offline reruns."""

    base = datetime(2025, 1, 1, tzinfo=UTC) + timedelta(days=seed % 365)
    counter = 0

    def factory() -> datetime:
        nonlocal counter
        timestamp = base + timedelta(seconds=counter)
        counter += 1
        return timestamp

    return factory


def _load_or_download_sources(state: RuntimeState) -> list[dict[str, Any]]:
    """Load source rows, falling back to the bundled fixture if needed."""

    raw_path = state.raw_dir / "all_sources.parquet"
    dry_run_env = os.environ.get("MEDCALL_DRY_RUN", "").lower()
    is_dry_run = dry_run_env in {"1", "true", "yes"}

    if raw_path.exists() and not is_dry_run:
        records = _read_parquet_records(raw_path)
        if len(records) > 10:  # Only skip if we have more than just fixtures
            return records

    sources = load_all_sources(state.configs.dataset)
    rows: list[dict[str, Any]] = []
    for source_name, source_rows in sources.items():
        for row in source_rows:
            payload = dict(row)
            payload["source_name"] = source_name
            rows.append(payload)

    if not rows:
        logger.warning("No rows downloaded; falling back to fixture data")
        os.environ["MEDCALL_DRY_RUN"] = "true"
        sources = load_all_sources(state.configs.dataset)
        for source_name, source_rows in sources.items():
            for row in source_rows:
                payload = dict(row)
                payload["source_name"] = source_name
                rows.append(payload)

    if not rows:
        raise MedCallCLIError("No source rows could be loaded. Check config files and network access.")

    _write_parquet_records(raw_path, rows)
    logger.info("Saved %d source rows to %s", len(rows), raw_path)
    return rows


def _run_download(state: RuntimeState) -> Path:
    """Download and normalize the upstream source datasets."""

    rows = _load_or_download_sources(state)
    state.console.print(
        f"[green]Downloaded[/green] {len(rows)} normalized rows -> {state.raw_dir / 'all_sources.parquet'}"
    )
    return state.raw_dir / "all_sources.parquet"


def _run_preprocess(state: RuntimeState) -> Path:
    """Clean, normalize, chunk, and annotate the raw source rows."""

    raw_rows = _load_or_download_sources(state)
    chunk_cfg = state.configs.dataset.chunking
    processed_rows: list[dict[str, Any]] = []
    for raw_row in raw_rows:
        cleaned_text = clean_text(str(raw_row.get("text", "")))
        cleaned_title = clean_text(str(raw_row.get("title", "")))
        normalized_text = normalize_tr(cleaned_text)
        canonical_branch = map_to_canonical_branch(str(raw_row.get("source_branch") or raw_row.get("branch") or ""))
        for chunk in chunk_text_sentences(
            cleaned_text,
            chunk_size=chunk_cfg.chunk_size,
            chunk_overlap_sentences=1,
            min_chunk_length=chunk_cfg.min_chunk_length,
        ):
            chunk_text_value = str(chunk.get("text", "")).strip()
            if not chunk_text_value:
                continue
            processed_rows.append(
                {
                    "chunk_id": str(chunk.get("chunk_id")),
                    "source_dataset": raw_row.get("source_dataset", ""),
                    "source_name": raw_row.get("source_name", ""),
                    "source_url": raw_row.get("source_url"),
                    "source_title": cleaned_title or raw_row.get("title", ""),
                    "source_branch": raw_row.get("source_branch"),
                    "branch": canonical_branch,
                    "source_record_id": raw_row.get("source_record_id", ""),
                    "source_chunk_id": raw_row.get("source_chunk_id", ""),
                    "title": cleaned_title or raw_row.get("title", ""),
                    "text": chunk_text_value,
                    "normalized_text": normalize_tr(chunk_text_value),
                    "normalized_source_text": normalized_text,
                    "token_count": int(chunk.get("token_count", len(chunk_text_value.split()))),
                    "symptom_terms_tr": extract_symptom_terms(chunk_text_value, set()),
                    "created_at": datetime.now(UTC).isoformat(),
                }
            )

    if not processed_rows:
        raise MedCallCLIError("No chunks were produced during preprocessing.")

    out_path = state.interim_dir / "chunks.parquet"
    _write_parquet_records(out_path, processed_rows)
    state.console.print(f"[green]Preprocessed[/green] {len(processed_rows)} chunks -> {out_path}")
    return out_path



def _run_generate(state: RuntimeState, limit: int | None = None) -> Path:
    """Generate synthetic complaint examples from chunked evidence."""

    chunks_path = state.interim_dir / "chunks.parquet"
    if not chunks_path.exists():
        _run_preprocess(state)
    chunks = _read_parquet_records(chunks_path)
    if not chunks:
        raise MedCallCLIError("No chunks available for generation.")

    use_mock_llm = state.options.mock_llm or os.getenv("MOCK_LLM", "").lower() == "true"
    generator = ComplaintGenerator(
        config=state.configs.generation.model_copy(update={"random_seed": state.options.seed}),
        llm_client=_build_llm_client(state),
        version=state.configs.dataset.version,
        id_factory=_deterministic_id_factory(state.options.seed),
        clock=_deterministic_clock_factory(state.options.seed) if use_mock_llm else None,
    )
    collected: list[MedCallExample] = []
    failures: list[dict[str, Any]] = []

    import math
    # Compute how many chunks we need to hit the desired example `limit`.
    # Each chunk produces at most `complaints_per_chunk` examples, so we only
    # need to process ceil(limit / complaints_per_chunk) chunks.  Passing
    # limit=None here would process all 20 k+ chunks, which is unnecessarily
    # slow and expensive.
    chunk_limit: int | None = (
        math.ceil(limit / max(state.configs.generation.complaints_per_chunk, 1))
        if limit is not None
        else None
    )
    generated, failed = generator.generate_from_chunks(chunks, limit=chunk_limit)
    collected.extend(generated)
    failures.extend(failed)

    if limit is not None and len(collected) < limit:
        cursor = 0
        max_rounds = max(2, (limit // max(len(chunks), 1)) + 2)
        while len(collected) < limit and cursor < max_rounds * len(chunks):
            chunk = chunks[cursor % len(chunks)]
            try:
                collected.extend(generator._process_chunk(chunk))
            except Exception as exc:  # pragma: no cover - defensive fallback
                failures.append({"chunk": chunk, "error": str(exc)})
            cursor += 1

    if limit is not None:
        collected = collected[:limit]

    if not collected:
        raise MedCallCLIError("No synthetic examples were generated.")

    out_path = state.synthetic_dir / "raw_examples.parquet"
    _write_parquet_records(out_path, [example.model_dump(mode="json") for example in collected])
    state.console.print(
        f"[green]Generated[/green] {len(collected)} examples "
        f"({len(failures)} failed chunk(s)) -> {out_path}"
    )
    return out_path


def _validate_example_rows(state: RuntimeState, rows: list[dict[str, Any]]) -> list[MedCallExample]:
    """Apply rule validation, LLM judging, and deduplication."""

    validator = RuleValidator()
    judge = LLMJudge(_build_llm_client(state), score_threshold=state.configs.generation.judge.confidence_threshold)
    validated: list[MedCallExample] = []

    for row in rows:
        example = MedCallExample.model_validate(_clean_optional_text_fields(row))
        passed, reasons = validator.validate(example)
        verdict = judge.evaluate(example)
        review_reasons = list(example.review_reason)
        if not passed:
            review_reasons.extend(reasons)
        if not verdict.passed:
            review_reasons.extend(verdict.reasons)
        needs_review = bool(example.needs_review or not passed or verdict.needs_human_review)
        validated.append(
            example.model_copy(
                update={
                    "needs_review": needs_review,
                    "review_reason": sorted({reason for reason in review_reasons if reason}),
                    "confidence": float(example.confidence),
                }
            )
        )

    deduplicator = Deduplicator()
    strategy = "exact" if state.options.mock_llm or os.getenv("MOCK_LLM", "").lower() == "true" else "near"
    deduped = [MedCallExample.model_validate(row) for row in deduplicator.dedupe(validated, strategy=strategy)]
    return deduped


def _run_validate(state: RuntimeState) -> Path:
    """Validate synthetic examples and export the processed dataset."""

    raw_examples_path = state.synthetic_dir / "raw_examples.parquet"
    if not raw_examples_path.exists():
        _run_generate(state, limit=None)
    rows = _read_parquet_records(raw_examples_path)
    if not rows:
        raise MedCallCLIError("No synthetic examples were found for validation.")

    validated = _validate_example_rows(state, rows)
    validated_path = state.processed_dir / "validated.parquet"
    _write_parquet_records(validated_path, [example.model_dump(mode="json") for example in validated])
    manifest_path = export_dataset(
        validated,
        state.processed_dir,
        seed=state.options.seed,
        train=state.configs.dataset.splits.train,
        val=state.configs.dataset.splits.validation,
        test=state.configs.dataset.splits.test,
    )
    dataset_path = state.processed_dir / "dataset.parquet"
    if dataset_path.exists():
        shutil.copyfile(dataset_path, validated_path)
    state.console.print(f"[green]Validated[/green] {len(validated)} rows -> {manifest_path.parent}")
    return manifest_path


def _load_processed_examples(state: RuntimeState) -> list[dict[str, Any]]:
    """Load the exported dataset, falling back to validation output if needed."""

    dataset_path = state.processed_dir / "dataset.parquet"
    validated_path = state.processed_dir / "validated.parquet"
    if dataset_path.exists():
        return _read_parquet_records(dataset_path)
    if validated_path.exists():
        return _read_parquet_records(validated_path)
    _run_validate(state)
    return _read_parquet_records(dataset_path)


def _run_build_index(state: RuntimeState) -> Path:
    """Build BM25, embedding, and optional Chroma indexes."""

    # Prefer preprocessed chunks for retrieval corpus if available
    chunks_path = state.interim_dir / "chunks.parquet"
    if chunks_path.exists():
        rows = _read_parquet_records(chunks_path)
        logger.info("Indexing from %d preprocessed chunks", len(rows))
    else:
        rows = _load_processed_examples(state)
        logger.info("Indexing from %d processed examples", len(rows))

    if not rows:
        raise MedCallCLIError("No data available for indexing. Run download and preprocess first.")

    texts = [
        " ".join(
            part
            for part in (
                str(row.get("medical_term_tr") or row.get("source_title") or row.get("title") or ""),
                str(row.get("normalized_complaint_tr") or row.get("complaint_tr") or row.get("normalized_text") or ""),
                str(row.get("evidence_text") or row.get("text") or ""),
            )
            if part.strip()
        ).strip()
        for row in rows
    ]
    ids = [
        str(
            row.get("sample_id")
            or row.get("chunk_id")
            or row.get("source_chunk_id")
            or row.get("medical_term_tr")
            or index
        )
        for index, row in enumerate(rows)
    ]
    metadatas = list(rows)

    bm25_path = state.indexes_dir / "bm25.pkl"
    embedding_path = state.indexes_dir / "embedding.pkl"
    state.indexes_dir.mkdir(parents=True, exist_ok=True)

    bm25 = BM25Index(
        k1=state.configs.evaluation.bm25.k1,
        b=state.configs.evaluation.bm25.b,
    )
    bm25.build(texts, ids, metadatas=metadatas)
    bm25.save(bm25_path)

    embedding = EmbeddingIndex(
        model_name=state.configs.evaluation.embedding_model,
        batch_size=state.configs.evaluation.embedding_batch_size,
    )
    embedding.build(texts, ids, metadatas=metadatas)
    embedding.save(embedding_path)

    try:
        import shutil
        chroma_dir = state.indexes_dir / "chroma"
        if chroma_dir.exists():
            shutil.rmtree(chroma_dir)
        chroma = ChromaVectorIndex(
            collection_name="medcall_chunks",
            persist_dir=chroma_dir,
            embedding_model=state.configs.evaluation.embedding_model,
        )
        batch_size = 512
        for offset in range(0, len(ids), batch_size):
            batch_ids = ids[offset : offset + batch_size]
            batch_texts = texts[offset : offset + batch_size]
            batch_metas = metadatas[offset : offset + batch_size]
            chroma.add(ids=batch_ids, texts=batch_texts, metadatas=batch_metas)
            state.console.print(
                f"  Chroma: {min(offset + batch_size, len(ids))}/{len(ids)} chunks indexed"
            )
    except Exception as exc:  # pragma: no cover - optional dependency fallback
        logger.warning("Skipping Chroma index: %s", exc)

    state.console.print(
        f"[green]Built indexes[/green] -> {bm25_path.name}, {embedding_path.name}"
    )
    return state.indexes_dir


def _render_metrics_table(results: dict[str, Any]) -> Table:
    """Render baseline metrics as a Rich table."""

    table = Table(title="Evaluation Metrics")
    table.add_column("Baseline")
    table.add_column("top_1")
    table.add_column("top_3")
    table.add_column("top_5")
    table.add_column("MRR")
    table.add_column("Exact")
    table.add_column("Cosine")

    baselines = results.get("baselines", {})
    for baseline_name, metrics in baselines.items():
        table.add_row(
            baseline_name,
            f"{float(metrics.get('top_1_accuracy', 0.0)):.3f}",
            f"{float(metrics.get('top_3_accuracy', 0.0)):.3f}",
            f"{float(metrics.get('top_5_accuracy', 0.0)):.3f}",
            f"{float(metrics.get('mean_reciprocal_rank', 0.0)):.3f}",
            f"{float(metrics.get('exact_match', 0.0)):.3f}",
            f"{float(metrics.get('cosine_similarity_mean', 0.0) or 0.0):.3f}",
        )
    return table


def _run_evaluate(state: RuntimeState) -> Path:
    """Evaluate the retrieval baselines and print a metrics table."""

    processed_rows = _load_processed_examples(state)
    if not processed_rows:
        raise MedCallCLIError("No processed examples are available for evaluation.")

    test_path = state.processed_dir / "test.jsonl"
    test_examples: list[dict[str, Any]] = []
    if test_path.exists():
        with test_path.open("r", encoding="utf-8") as handle:
            for line in handle:
                stripped = line.strip()
                if stripped:
                    test_examples.append(json.loads(stripped))
    if not test_examples:
        test_examples = [
            row for row in processed_rows if str(row.get("split", "")).lower() == "test"
        ]
    if not test_examples:
        raise MedCallCLIError("No test split examples are available for evaluation.")

    bm25_path = state.indexes_dir / "bm25.pkl"
    embedding_path = state.indexes_dir / "embedding.pkl"
    if not bm25_path.exists() or not embedding_path.exists():
        _run_build_index(state)

    indexes: dict[str, Any] = {
        "retrieval_target": state.configs.evaluation.retrieval_target,
        "config_seed": state.options.seed,
        "bm25": BM25Index.load(bm25_path),
        "dense": EmbeddingIndex.load(embedding_path),
    }
    try:
        indexes["hybrid_rrf"] = HybridRetriever(indexes["bm25"], indexes["dense"])
    except Exception as exc:  # pragma: no cover - defensive fallback
        logger.warning("Could not instantiate hybrid retriever: %s", exc)

    results = evaluate_baselines(
        test_examples,
        indexes,
        top_k=state.configs.evaluation.top_k_values,
    )
    state.console.print(_render_metrics_table(results))
    state.console.print(
        f"[green]Evaluation results written[/green] -> {state.reports_dir / 'evaluation_results.json'}"
    )
    return state.reports_dir / "evaluation_results.json"


def _run_report(state: RuntimeState) -> Path:
    """Build the dataset card, datasheet, figures, and metrics tables."""

    processed_dir = state.processed_dir
    reports_dir = state.reports_dir
    if not (reports_dir / "evaluation_results.json").exists():
        _run_evaluate(state)
    report_path = build_report(processed_dir, reports_dir)
    state.console.print(f"[green]Report artifacts written[/green] -> {report_path}")
    return report_path


def _load_index_lookup(state: RuntimeState) -> dict[str, dict[str, Any]]:
    """Build a lookup table for retrieved results from processed rows."""

    try:
        rows = _load_processed_examples(state)
    except MedCallCLIError as exc:
        logger.warning("Processed examples unavailable; falling back to index metadata: %s", exc)
        rows = []

    if not rows:
        bm25_path = state.indexes_dir / "bm25.pkl"
        if bm25_path.exists():
            bm25 = BM25Index.load(bm25_path)
            rows = []
            for index, row_id in enumerate(bm25._ids):
                metadata = (
                    dict(bm25._metadatas[index])
                    if index < len(bm25._metadatas) and isinstance(bm25._metadatas[index], dict)
                    else {}
                )
                metadata.setdefault("sample_id", row_id)
                if index < len(bm25._texts):
                    metadata.setdefault("evidence_text", bm25._texts[index])
                rows.append(metadata)

    lookup: dict[str, dict[str, Any]] = {}
    for row in rows:
        for key in (
            str(row.get("medical_term_tr") or ""),
            str(row.get("sample_id") or ""),
            str(row.get("source_chunk_id") or ""),
            str(row.get("chunk_id") or ""),
        ):
            if key and key not in lookup:
                lookup[key] = dict(row)
    return lookup


def _run_query(state: RuntimeState, complaint: str, top_k: int = 3) -> Path | None:
    """Run the RAG pipeline on a single complaint and print a rich result view."""

    bm25_path = state.indexes_dir / "bm25.pkl"
    embedding_path = state.indexes_dir / "embedding.pkl"
    if not bm25_path.exists() or not embedding_path.exists():
        raise MedCallCLIError(
            "No indexes found. Run `python -m medcall_dataset build-index` first."
        )

    bm25 = BM25Index.load(bm25_path)
    dense = EmbeddingIndex.load(embedding_path)
    retriever = HybridRetriever(bm25, dense)
    pipeline = MedCallRAGPipeline(retriever, _build_llm_client(state), top_k=max(3, top_k))
    result = pipeline.map_complaint(complaint)
    lookup = _load_index_lookup(state)

    summary = Table(title="Mapped Complaint")
    summary.add_column("Field")
    summary.add_column("Value")
    summary.add_row("medical_term_tr", result.medical_term_tr)
    summary.add_row("normalized_complaint_tr", result.normalized_complaint_tr)
    summary.add_row("branch", result.branch)
    summary.add_row("icd10_candidate", str(result.icd10_candidate or ""))
    summary.add_row("confidence", f"{result.confidence:.3f}")
    summary.add_row("reasoning", result.reasoning)

    evidence = Table(title="Top Retrieved Chunks")
    evidence.add_column("Rank")
    evidence.add_column("medical_term_tr")
    evidence.add_column("branch")
    evidence.add_column("source_dataset")
    evidence.add_column("score")
    evidence.add_column("text")

    for chunk in result.retrieved_chunks[: max(3, top_k)]:
        chunk_id = str(chunk.get("id") or chunk.get("medical_term_tr") or "")
        metadata = chunk.get("metadata") if isinstance(chunk.get("metadata"), dict) else {}
        row = lookup.get(chunk_id, {})
        text = str(
            row.get("evidence_text")
            or metadata.get("evidence_text")
            or metadata.get("text")
            or chunk.get("text")
            or ""
        )
        evidence.add_row(
            str(chunk.get("rank", "")),
            str(row.get("medical_term_tr") or metadata.get("source_title") or chunk_id),
            str(row.get("branch") or metadata.get("branch") or metadata.get("source_branch") or ""),
            str(row.get("source_dataset") or metadata.get("source_dataset") or ""),
            f"{float(chunk.get('score', 0.0)):.3f}",
            text[:160],
        )

    state.console.print(summary)
    state.console.print(evidence)
    return None


def _run_pipeline(state: RuntimeState, limit: int | None = None) -> None:
    """Run download, preprocess, generate, validate, build-index, evaluate, and report."""

    steps: list[tuple[str, Callable[..., Any], tuple[Any, ...], dict[str, Any]]] = [
        ("download", _run_download, (), {}),
        ("preprocess", _run_preprocess, (), {}),
        ("generate", _run_generate, (), {"limit": limit}),
        ("validate", _run_validate, (), {}),
        ("build-index", _run_build_index, (), {}),
        ("evaluate", _run_evaluate, (), {}),
        ("report", _run_report, (), {}),
    ]

    with Progress(
        TextColumn("[bold cyan]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
    ) as progress:
        task = progress.add_task("Running MedCall pipeline...", total=len(steps))
        for name, func, args, kwargs in steps:
            state.console.print(f"[cyan]Running[/cyan] {name}...")
            _run_with_error_handling(state, func, *args, **kwargs)
            progress.advance(task)


@app.command(help="Interactive setup wizard for first-time users.")
def init(ctx: typer.Context) -> None:
    """Run setup wizard to configure provider and generate .env."""
    wizard = SetupWizard()
    wizard.run()


@app.callback()
def _callback(
    ctx: typer.Context,
    config_dir: Path | None = typer.Option(None, "--config-dir", help="Directory containing YAML configs."),
    seed: int = typer.Option(42, "--seed", help="Override the random seed."),
    log_level: str = typer.Option("INFO", "--log-level", help="Logging level for the file logger."),
    mock_llm: bool = typer.Option(
        False,
        "--mock-llm",
        help="Enable deterministic mock LLM behavior without requiring any LLM API key.",
    ),
) -> None:
    """Capture global CLI options for later command execution."""

    ctx.obj = RuntimeOptions(
        config_dir=config_dir,
        seed=seed,
        log_level=log_level,
        mock_llm=mock_llm,
    )


@app.command(help="Download all configured source datasets into data/raw/.")
def download(ctx: typer.Context) -> None:
    """Download the configured source datasets."""

    state = _build_state(_get_options(ctx))
    _run_with_error_handling(state, _run_download)


@app.command(help="Clean, normalize, and chunk the raw sources into data/interim/.")
def preprocess(ctx: typer.Context) -> None:
    """Preprocess the raw source rows into chunked evidence."""

    state = _build_state(_get_options(ctx))
    _run_with_error_handling(state, _run_preprocess)


@app.command(help="Generate synthetic complaints from chunked evidence.")
def generate(
    ctx: typer.Context,
    limit: int = typer.Option(100, "--limit", min=1, help="Maximum number of synthetic examples."),
) -> None:
    """Generate synthetic complaint examples."""

    state = _build_state(_get_options(ctx))
    _run_with_error_handling(state, _run_generate, limit)


@app.command(help="Validate generated examples and export the processed dataset.")
def validate(ctx: typer.Context) -> None:
    """Validate generated examples."""

    state = _build_state(_get_options(ctx))
    _run_with_error_handling(state, _run_validate)


@app.command("build-index", help="Build BM25, dense, and optional Chroma indexes.")
def build_index(ctx: typer.Context) -> None:
    """Build retrieval indexes from the processed dataset."""

    state = _build_state(_get_options(ctx))
    _run_with_error_handling(state, _run_build_index)


@app.command(help="Evaluate retrieval baselines and write reports/evaluation_results.json.")
def evaluate(ctx: typer.Context) -> None:
    """Evaluate retrieval baselines."""

    state = _build_state(_get_options(ctx))
    _run_with_error_handling(state, _run_evaluate)


@app.command(help="Build dataset card, datasheet, figures, and tables in reports/.")
def report(ctx: typer.Context) -> None:
    """Build the final report artifacts."""

    state = _build_state(_get_options(ctx))
    _run_with_error_handling(state, _run_report)


@app.command(help="Run the hybrid RAG pipeline on a single Turkish complaint.")
def query(
    ctx: typer.Context,
    complaint: str = typer.Argument(..., help="Turkish complaint to map."),
    top_k: int = typer.Option(3, "--top-k", min=3, help="Number of retrieved chunks to display."),
) -> None:
    """Run the MedCall RAG pipeline for a single complaint."""

    state = _build_state(_get_options(ctx))
    _run_with_error_handling(state, _run_query, complaint, top_k)


@app.command(help="Run download -> preprocess -> generate -> validate -> build-index -> evaluate -> report.")
def pipeline(
    ctx: typer.Context,
    limit: int = typer.Option(100, "--limit", min=1, help="Maximum number of synthetic examples."),
    config_dir: Path | None = typer.Option(
        None,
        "--config-dir",
        help="Directory containing YAML configs.",
    ),
    seed: int | None = typer.Option(None, "--seed", help="Override the random seed."),
    log_level: str | None = typer.Option(None, "--log-level", help="Logging level for the file logger."),
    mock_llm: bool = typer.Option(
        False,
        "--mock-llm",
        help="Enable deterministic mock LLM behavior without requiring any LLM API key.",
    ),
) -> None:
    """Run the full MedCall dataset build pipeline."""

    options = _get_options(ctx)
    merged_options = RuntimeOptions(
        config_dir=config_dir if config_dir is not None else options.config_dir,
        seed=seed if seed is not None else options.seed,
        log_level=log_level if log_level is not None else options.log_level,
        mock_llm=options.mock_llm or mock_llm,
    )
    state = _build_state(merged_options)
    _run_with_error_handling(state, _run_pipeline, limit)


def _run_populate_chroma(state: RuntimeState, batch_size: int) -> None:
    """Load embedding.pkl and push all vectors into ChromaDB."""

    embedding_path = state.indexes_dir / "embedding.pkl"
    chroma_dir = state.indexes_dir / "chroma"

    if not embedding_path.exists():
        raise MedCallCLIError(
            f"Embedding index not found at {embedding_path}. "
            "Wait for the rebuild to finish or run `medcall build-index` first."
        )

    state.console.print(f"[cyan]Loading[/cyan] embedding index from {embedding_path} ...")
    source = EmbeddingIndex.load(embedding_path)
    total = len(source._ids)
    state.console.print(f"  [green]{total:,}[/green] documents, model: {source.model_name}")

    if total == 0:
        raise MedCallCLIError("Embedding index is empty — nothing to populate.")

    assert source._embeddings is not None, "Embeddings array is None in the loaded index."

    state.console.print(f"[cyan]Initialising[/cyan] ChromaVectorIndex at {chroma_dir} ...")
    chroma = ChromaVectorIndex(
        collection_name="medcall_chunks",
        persist_dir=chroma_dir,
        embedding_model=source.model_name,
    )
    existing = len(chroma)
    state.console.print(f"  Collection currently holds [yellow]{existing:,}[/yellow] documents")

    state.console.print(f"[cyan]Uploading[/cyan] in batches of {batch_size:,} ...")
    with Progress(
        TextColumn("[bold cyan]{task.description}"),
        BarColumn(),
        TaskProgressColumn(),
        console=state.console,
    ) as progress:
        task = progress.add_task("Populating ChromaDB", total=total)
        for offset in range(0, total, batch_size):
            end = min(offset + batch_size, total)
            chroma.add(
                ids=source._ids[offset:end],
                texts=source._texts[offset:end],
                embeddings=source._embeddings[offset:end].tolist(),
                metadatas=source._metadatas[offset:end] if source._metadatas else None,
            )
            progress.advance(task, end - offset)

    final = len(chroma)
    state.console.print(f"\n[green]Done.[/green] ChromaDB now contains [bold]{final:,}[/bold] documents.")
    if final < total:
        state.console.print(
            f"[yellow]Warning:[/yellow] expected >= {total:,} but got {final:,}. "
            "Some docs may have been filtered."
        )


def _run_vector_stats(state: RuntimeState) -> None:
    """Print active vector backend type and document count."""

    import os

    explicit = os.environ.get("VECTOR_BACKEND", "").strip().lower()
    chroma_dir = state.indexes_dir / "chroma"
    embedding_pkl = state.indexes_dir / "embedding.pkl"

    chroma_populated = chroma_dir.exists() and any(chroma_dir.iterdir())

    # Mirror the logic in deps.get_vector_backend()
    if explicit in ("chroma", "pickle"):
        backend = explicit
        source = "VECTOR_BACKEND env var"
    elif chroma_populated:
        backend = "chroma"
        source = "auto-detected (chroma dir is populated)"
    else:
        backend = "pickle"
        source = "auto-detected (chroma dir absent or empty)"

    table = Table(title="Vector Backend Stats")
    table.add_column("Property")
    table.add_column("Value")
    table.add_row("Active backend", backend)
    table.add_row("Selection reason", source)

    if backend == "chroma" and chroma_populated:
        try:
            chroma = ChromaVectorIndex(
                collection_name="medcall_chunks",
                persist_dir=chroma_dir,
            )
            count = len(chroma)
            model = chroma.model_name
        except Exception as exc:
            count = -1
            model = f"(error: {exc})"
        table.add_row("ChromaDB path", str(chroma_dir))
        table.add_row("ChromaDB count", f"{count:,}" if count >= 0 else "error")
        table.add_row("Model (registered)", model)
    else:
        if embedding_pkl.exists():
            try:
                dense = EmbeddingIndex.load(embedding_pkl)
                count = len(dense._ids)
                model = dense.model_name
            except Exception as exc:
                count = -1
                model = f"(error: {exc})"
            table.add_row("Pickle path", str(embedding_pkl))
            table.add_row("Pickle count", f"{count:,}" if count >= 0 else "error")
            table.add_row("Model", model)
        else:
            table.add_row("Pickle path", str(embedding_pkl))
            table.add_row("Status", "[red]NOT FOUND[/red]")

    state.console.print(table)


@app.command("populate-chroma", help="Load embedding.pkl and push all vectors into ChromaDB.")
def populate_chroma(
    ctx: typer.Context,
    batch_size: int = typer.Option(1000, "--batch-size", min=1, help="Documents per Chroma upsert batch."),
) -> None:
    """Populate the ChromaDB vector store from the existing embedding pickle index."""

    state = _build_state(_get_options(ctx))
    _run_with_error_handling(state, _run_populate_chroma, batch_size)


@app.command("vector-stats", help="Print the active vector backend and its document count.")
def vector_stats(ctx: typer.Context) -> None:
    """Show which vector backend is active (ChromaDB or pickle) and its stats."""

    state = _build_state(_get_options(ctx))
    _run_with_error_handling(state, _run_vector_stats)


__all__ = ["app"]
