"""Tests for the MedCall RAG inference pipeline and query CLI failure modes."""

from __future__ import annotations

from pathlib import Path

from typer.testing import CliRunner

from medcall_dataset import cli
from medcall_dataset.indexing.bm25_index import BM25Index
from medcall_dataset.indexing.embedding_index import EmbeddingIndex
from medcall_dataset.rag.hybrid_retriever import HybridRetriever
from medcall_dataset.rag.rag_pipeline import MedCallRAGPipeline


def test_rag_pipeline_map_complaint_with_mock_llm(
    built_bm25_index: BM25Index,
    built_embedding_index: EmbeddingIndex,
    mock_llm_client,
) -> None:
    """Mock mode should produce a populated, structured RAG result."""

    retriever = HybridRetriever(built_bm25_index, built_embedding_index)
    pipeline = MedCallRAGPipeline(retriever, mock_llm_client)

    result = pipeline.map_complaint("Başımın sol tarafı zonkluyor, ışık rahatsız ediyor.")
    assert result.medical_term_tr
    assert result.normalized_complaint_tr
    assert result.symptom_terms_tr
    assert result.branch
    assert result.retrieved_chunks
    assert result.evidence_ids_used


def test_query_cli_exits_one_when_indexes_are_missing(monkeypatch, tmp_path: Path) -> None:
    """The query command should fail cleanly when index files are absent."""

    monkeypatch.setattr(cli, "PROJECT_ROOT", tmp_path)
    monkeypatch.setattr(cli, "DATA_DIR", tmp_path / "data")
    monkeypatch.setattr(cli, "LOGS_DIR", tmp_path / "logs")

    runner = CliRunner()
    result = runner.invoke(cli.app, ["query", "başım zonkluyor"])
    assert result.exit_code == 1
    assert "No indexes found" in result.stdout
