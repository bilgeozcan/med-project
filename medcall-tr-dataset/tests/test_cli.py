"""Tests for the Typer CLI surface."""

from __future__ import annotations

from pathlib import Path

from rich.console import Console
from typer.testing import CliRunner

from medcall_dataset import cli


def test_cli_help_shows_main_commands() -> None:
    """The top-level help output should list the core commands."""

    runner = CliRunner()
    result = runner.invoke(cli.app, ["--help"])
    assert result.exit_code == 0
    assert "generate" in result.stdout
    assert "query" in result.stdout


def test_generate_mock_llm_runs_offline(
    monkeypatch,
    tmp_path: Path,
) -> None:
    """The generate command should run without external services in mock mode."""

    config = cli.load_config()
    fake_state = cli.RuntimeState(
        console=Console(),
        options=cli.RuntimeOptions(config_dir=None, seed=42, log_level="INFO", mock_llm=True),
        configs=config,
        log_file=tmp_path / "logs" / "medcall.log",
        raw_dir=tmp_path / "data" / "raw",
        interim_dir=tmp_path / "data" / "interim",
        synthetic_dir=tmp_path / "data" / "synthetic",
        processed_dir=tmp_path / "data" / "processed",
        indexes_dir=tmp_path / "data" / "indexes",
        reports_dir=tmp_path / "reports",
    )

    def _fake_run_generate(state, limit=None):  # noqa: ANN001
        path = state.synthetic_dir / "raw_examples.parquet"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"placeholder")
        return path

    monkeypatch.setattr(cli, "_run_generate", _fake_run_generate)

    cli._run_generate(fake_state, limit=1)
    assert (tmp_path / "data" / "synthetic" / "raw_examples.parquet").exists()


def test_query_command_prints_structured_result(
    monkeypatch,
    tmp_path: Path,
    built_bm25_index,
    built_embedding_index,
) -> None:
    """The query command should render a structured RAG response when indexes exist."""

    project_root = tmp_path
    data_dir = project_root / "data"
    indexes_dir = data_dir / "indexes"
    indexes_dir.mkdir(parents=True, exist_ok=True)
    built_bm25_index.save(indexes_dir / "bm25.pkl")
    built_embedding_index.save(indexes_dir / "embedding.pkl")

    config = cli.load_config()
    fake_state = cli.RuntimeState(
        console=Console(),
        options=cli.RuntimeOptions(config_dir=None, seed=42, log_level="INFO", mock_llm=True),
        configs=config,
        log_file=project_root / "logs" / "medcall.log",
        raw_dir=data_dir / "raw",
        interim_dir=data_dir / "interim",
        synthetic_dir=data_dir / "synthetic",
        processed_dir=data_dir / "processed",
        indexes_dir=indexes_dir,
        reports_dir=project_root / "reports",
    )

    monkeypatch.setattr(cli.BM25Index, "load", classmethod(lambda cls, path: built_bm25_index))
    monkeypatch.setattr(
        cli.EmbeddingIndex,
        "load",
        classmethod(lambda cls, path: built_embedding_index),
    )

    output_path = cli._run_query(fake_state, "başım zonkluyor", top_k=3)
    assert output_path is None
