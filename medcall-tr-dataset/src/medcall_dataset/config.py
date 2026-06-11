"""Settings and YAML configuration loading for the MedCall-TR pipeline."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, ConfigDict, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[2]
WORKSPACE_ROOT = PROJECT_ROOT.parent

# Load the package-local .env first, then let the workspace-level .env override it.
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(WORKSPACE_ROOT / ".env", override=True)


class RuntimeSettings(BaseSettings):
    """Environment-backed runtime settings loaded from `.env` and the process environment."""

    model_config = SettingsConfigDict(env_prefix="", extra="ignore", case_sensitive=False)

    gemini_api_key: str | None = None
    google_api_key: str | None = None
    llm_provider: str | None = None
    llm_model: str | None = None
    openai_api_key: str | None = None
    openai_model: str | None = None
    openrouter_api_key: str | None = None
    openrouter_api_key_free: str | None = None
    openrouter_model: str | None = None
    groq_api_key: str | None = None
    groq_api_key_free: str | None = None
    groq_model: str | None = None
    cerebras_api_key: str | None = None
    cerebras: str | None = None
    cerebras_model: str | None = None
    gemini_model: str | None = None
    ollama_model: str | None = None
    chroma_persist_dir: Path = Path("./data/indexes/chroma")
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: str | None = None
    mock_llm: bool = False
    random_seed: int = 42
    log_level: str = "INFO"
    max_workers: int = 4
    hf_token: str | None = None
    hf_datasets_cache: Path = Path("./data/raw/.hf_cache")


class DatasetSourceConfig(BaseModel):
    """Configuration for a single dataset source entry."""

    model_config = ConfigDict(extra="forbid")

    name: str
    weight: float
    limit: int | None = None
    hospitals: list[str] | None = None
    text_column: str | None = None
    id_column: str | None = None


class DatasetChunkingConfig(BaseModel):
    """Chunking parameters used during source preprocessing."""

    model_config = ConfigDict(extra="forbid")

    chunk_size: int
    chunk_overlap: int
    min_chunk_length: int


class DatasetSplitConfig(BaseModel):
    """Proportions used to split the dataset into train, validation, and test sets."""

    model_config = ConfigDict(extra="forbid")

    train: float
    validation: float
    test: float


class DatasetQualityConfig(BaseModel):
    """Quality thresholds applied during dataset creation."""

    model_config = ConfigDict(extra="forbid")

    min_evidence_length: int
    max_complaint_length: int
    min_confidence_threshold: float
    review_confidence_threshold: float = Field(ge=0.0, le=1.0)


class DatasetConfig(BaseModel):
    """Typed representation of `configs/dataset.yaml`."""

    model_config = ConfigDict(extra="forbid")

    version: str
    random_seed: int
    sources: dict[str, DatasetSourceConfig]
    chunking: DatasetChunkingConfig
    splits: DatasetSplitConfig
    quality: DatasetQualityConfig


class GenerationJudgeConfig(BaseModel):
    """Judge-model settings used by downstream validation."""

    model_config = ConfigDict(extra="forbid")

    model: str
    temperature: float
    confidence_threshold: float


class GenerationConfig(BaseModel):
    """Typed representation of `configs/generation.yaml`.

    The `review_confidence_threshold` field is injected from
    `configs/dataset.yaml`'s `quality.review_confidence_threshold` so the
    generation pipeline can flag low-confidence rows without re-reading the
    dataset config.
    """

    model_config = ConfigDict(extra="forbid")

    model: str
    max_tokens: int
    temperature: float
    top_p: float
    random_seed: int
    complaints_per_chunk: int
    batch_size: int
    retry_attempts: int
    retry_delay_seconds: int
    judge: GenerationJudgeConfig
    review_confidence_threshold: float = Field(default=0.70, ge=0.0, le=1.0)


class EvaluationBM25Config(BaseModel):
    """BM25 hyperparameters for retrieval evaluation."""

    model_config = ConfigDict(extra="forbid")

    k1: float
    b: float


class EvaluationConfig(BaseModel):
    """Typed representation of `configs/evaluation.yaml`."""

    model_config = ConfigDict(extra="forbid")

    embedding_model: str
    embedding_batch_size: int
    top_k_values: list[int]
    bm25: EvaluationBM25Config
    retrieval_target: str
    metrics: list[str]


@dataclass(frozen=True, slots=True)
class Configs:
    """Container for the three core configuration objects."""

    dataset: DatasetConfig
    generation: GenerationConfig
    evaluation: EvaluationConfig


def _read_yaml(path: Path) -> dict[str, Any]:
    """Read a YAML file into a dictionary."""
    with path.open("r", encoding="utf-8") as handle:
        data = yaml.safe_load(handle) or {}
    if not isinstance(data, dict):
        raise TypeError(f"Expected mapping at {path}, got {type(data).__name__}")
    return data


def load_config(config_dir: Path | None = None) -> Configs:
    """Load dataset, generation, and evaluation configs from YAML files.

    Args:
        config_dir: Optional directory containing `dataset.yaml`,
            `generation.yaml`, and `evaluation.yaml`. Defaults to the project
            root `configs/` directory.

    Returns:
        A frozen `Configs` bundle containing the three validated config models.
    """

    base_dir = config_dir or Path(__file__).resolve().parents[2] / "configs"
    dataset = DatasetConfig.model_validate(_read_yaml(base_dir / "dataset.yaml"))
    generation = GenerationConfig.model_validate(
        {
            **_read_yaml(base_dir / "generation.yaml"),
            "review_confidence_threshold": dataset.quality.review_confidence_threshold,
        }
    )
    evaluation = EvaluationConfig.model_validate(_read_yaml(base_dir / "evaluation.yaml"))
    logger.debug("Loaded configs from %s", base_dir)
    return Configs(dataset=dataset, generation=generation, evaluation=evaluation)
