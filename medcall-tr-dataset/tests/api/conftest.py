"""Pytest fixtures for API tests.

Uses FastAPI TestClient so no real network is required.
The RAG pipeline dependency is monkeypatched so indexes don't need to exist.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

# Ensure src is on sys.path
_SRC = Path(__file__).resolve().parents[3] / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))

os.environ["MOCK_LLM"] = "true"


@pytest.fixture(scope="session")
def mock_pipeline() -> MagicMock:
    """A minimal mock that mimics MedCallRAGPipeline.map_complaint()."""
    from medcall_dataset.rag.rag_pipeline import MedCallRAGResult

    mock = MagicMock()
    mock.top_k = 5
    mock.map_complaint.return_value = MedCallRAGResult(
        complaint_tr="başım zonkluyor",
        medical_term_tr="Migren",
        normalized_complaint_tr="baş ağrısı",
        symptom_terms_tr=["baş ağrısı", "bulantı"],
        branch="Nöroloji",
        icd10_candidate="G43",
        confidence=0.85,
        retrieved_chunks=[
            {
                "id": "chunk_001",
                "text": "Migren baş ağrısı",
                "source_dataset": "fixture",
                "source_url": None,
                "source_title": "Test",
                "branch": "Nöroloji",
                "rrf_score": 0.04,
                "cosine_score": 0.8,
            }
        ],
        evidence_ids_used=["chunk_001"],
        reasoning="Test reasoning",
        icd10_is_valid=True,
        icd10_note="Valid ICD-10 code",
        icd10_official_name="Migrene",
    )
    return mock


@pytest.fixture(scope="session")
def client(mock_pipeline: MagicMock) -> TestClient:
    """Return a synchronous TestClient with the pipeline dependency overridden."""
    from medcall_dataset.api import deps
    from medcall_dataset.api.main import create_app

    application = create_app()
    application.dependency_overrides[deps.get_rag_pipeline] = lambda: mock_pipeline

    return TestClient(application, raise_server_exceptions=False)
