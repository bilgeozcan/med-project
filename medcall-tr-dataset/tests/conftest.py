"""Pytest fixtures and offline safety guards for MedCall-TR task 08."""

from __future__ import annotations

import hashlib
import os
import sys
from pathlib import Path

import numpy as np
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from medcall_dataset.generation.llm_client import LLMClient  # noqa: E402
from medcall_dataset.indexing.bm25_index import BM25Index  # noqa: E402
from medcall_dataset.indexing.embedding_index import EmbeddingIndex  # noqa: E402

FIXTURE_CHUNKS = [
    {
        "chunk_id": "chunk_001",
        "text": "Migren, genellikle başın bir tarafında hissedilen zonklayıcı ağrıdır. "
        "Bulantı, kusma ve ışığa duyarlılık (fotofobi) eşlik edebilir.",
        "branch": "Nöroloji",
        "source_url": "https://example.com/migren",
        "source_title": "Migren Hakkında",
    },
    {
        "chunk_id": "chunk_002",
        "text": "Hipertansiyon, kan basıncının sürekli yüksek seyretmesidir. "
        "Baş ağrısı, çarpıntı ve baş dönmesi belirtiler arasındadır.",
        "branch": "Kardiyoloji",
        "source_url": "https://example.com/hipertansiyon",
        "source_title": "Hipertansiyon Rehberi",
    },
]

FIXTURE_EXAMPLES = [
    {
        "sample_id": "test_001",
        "complaint_tr": "Başımın sol tarafı zonkluyor, midemi de bulanıyor.",
        "normalized_complaint_tr": "Sol taraflı zonklayıcı baş ağrısı ve bulantı",
        "medical_term_tr": "Unilateral migren tipi baş ağrısı",
        "symptom_terms_tr": ["baş ağrısı", "bulantı", "zonklayıcı ağrı"],
        "branch": "Nöroloji",
        "icd10_candidate": None,
        "snomed_candidate": None,
        "source_dataset": "fixture",
        "source_url": "https://example.com/migren",
        "source_title": "Migren Hakkında",
        "source_branch": "Nöroloji",
        "source_chunk_id": "chunk_001",
        "evidence_text": "Migren, başın bir tarafında zonklayıcı ağrıdır.",
        "generation_method": "llm_synthetic",
        "label_source": "synthetic",
        "confidence": 0.85,
        "needs_review": False,
        "review_reason": [],
        "split": "train",
        "created_at": "2025-01-01T00:00:00",
        "version": "0.1.0",
    }
]


class _DeterministicSentenceTransformer:
    """Tiny deterministic stand-in for sentence-transformers in offline tests."""

    def encode(
        self,
        texts,
        batch_size: int = 64,
        show_progress_bar: bool = False,
        normalize_embeddings: bool = True,
        convert_to_numpy: bool = True,
    ):
        """Encode text inputs into small deterministic unit vectors."""

        _ = batch_size, show_progress_bar, convert_to_numpy
        if isinstance(texts, str):
            texts = [texts]
        vectors: list[np.ndarray] = []
        for text in texts:
            digest = hashlib.sha256(str(text).encode("utf-8")).digest()
            vector = np.frombuffer(digest[:4], dtype=np.uint8).astype(np.float32)
            if not np.any(vector):
                vector[0] = 1.0
            if normalize_embeddings:
                norm = float(np.linalg.norm(vector))
                if norm:
                    vector = vector / norm
            vectors.append(vector)
        return np.vstack(vectors) if vectors else np.empty((0, 4), dtype=np.float32)


def pytest_configure() -> None:
    """Force mock LLM mode before the test session starts."""

    os.environ["MOCK_LLM"] = "true"


@pytest.fixture(scope="session", autouse=True)
def _offline_safety_guard() -> None:
    """Fail fast if a real Anthropic key leaks into the test environment."""

    if os.getenv("ANTHROPIC_API_KEY"):
        raise AssertionError("ANTHROPIC_API_KEY must be unset for offline tests")


@pytest.fixture(autouse=True)
def _forbid_real_dataset_downloads(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prevent any test from calling the real Hugging Face download path."""

    def _blocked(*args, **kwargs):  # noqa: ANN001, ANN003
        raise AssertionError("Real dataset downloads are forbidden in task-08 tests")

    monkeypatch.setattr("datasets.load_dataset", _blocked, raising=False)
    monkeypatch.setattr("medcall_dataset.io.load_hf_dataset.load_dataset", _blocked, raising=False)


@pytest.fixture()
def fixture_chunks() -> list[dict[str, str]]:
    """Return the tiny evidence chunk fixture from the task brief."""

    return [dict(chunk) for chunk in FIXTURE_CHUNKS]


@pytest.fixture()
def fixture_examples() -> list[dict[str, object]]:
    """Return the tiny generated-example fixture from the task brief."""

    return [dict(example) for example in FIXTURE_EXAMPLES]


@pytest.fixture()
def fixture_source_rows(fixture_chunks: list[dict[str, str]]) -> dict[str, list[dict[str, object]]]:
    """Return a small offline source mapping compatible with `load_all_sources`."""

    first, second = fixture_chunks
    return {
        "primary": [
            {
                "source_dataset": "umutertugrul/turkish-medical-articles",
                "url": first["source_url"],
                "title": first["source_title"],
                "text": first["text"],
                "branch": first["branch"],
                "name": "Migren",
            }
        ],
        "hospital_articles": [
            {
                "source_dataset": "umutertugrul/turkish-hospital-medical-articles",
                "url": second["source_url"],
                "title": second["source_title"],
                "text": second["text"],
                "branch": second["branch"],
                "name": "Hipertansiyon",
            }
        ],
    }


@pytest.fixture()
def mock_llm_client() -> LLMClient:
    """Return a deterministic mock LLM client with no external dependencies."""

    return LLMClient(mock=True)


@pytest.fixture()
def tmp_indexes_dir(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Return an isolated directory for building index artifacts."""

    return tmp_path_factory.mktemp("medcall-indexes")


@pytest.fixture(scope="session")
def built_bm25_index() -> BM25Index:
    """Build the BM25 fixture index once per test session."""

    index = BM25Index()
    index.build(
        texts=[chunk["text"] for chunk in FIXTURE_CHUNKS],
        ids=[chunk["chunk_id"] for chunk in FIXTURE_CHUNKS],
        metadatas=[dict(chunk) for chunk in FIXTURE_CHUNKS],
    )
    return index


@pytest.fixture(scope="session")
def built_embedding_index() -> EmbeddingIndex:
    """Build the deterministic embedding fixture index once per test session."""

    index = EmbeddingIndex(model_name="deterministic-test-model", batch_size=2)
    index._model = _DeterministicSentenceTransformer()
    index.build(
        texts=[chunk["text"] for chunk in FIXTURE_CHUNKS],
        ids=[chunk["chunk_id"] for chunk in FIXTURE_CHUNKS],
        metadatas=[dict(chunk) for chunk in FIXTURE_CHUNKS],
    )
    return index
