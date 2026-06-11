"""Synthetic complaint generation from chunked evidence text."""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Callable

from rich.progress import BarColumn, Progress, SpinnerColumn, TaskProgressColumn, TextColumn

from medcall_dataset.config import GenerationConfig
from medcall_dataset.generation.llm_client import LLMClient
from medcall_dataset.generation.prompts import COMPLAINT_GENERATION_PROMPT
from medcall_dataset.schemas import (
    GenerationMethod,
    LabelSource,
    MedCallExample,
    Split,
)

logger = logging.getLogger(__name__)


class ComplaintGenerator:
    """Generates synthetic Turkish patient complaints from medical article chunks.

    Args:
        config: GenerationConfig loaded from configs/generation.yaml.
        llm_client: Pre-initialised LLMClient instance.
        version: Dataset version string injected from dataset.yaml.
        id_factory: Optional callable that returns a 12-character sample suffix.
        clock: Optional callable returning the current UTC datetime.
    """

    def __init__(
        self,
        config: GenerationConfig,
        llm_client: LLMClient,
        version: str = "0.1.0",
        id_factory: Callable[[], str] | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.config = config
        self.llm = llm_client
        self.version = version
        self._id_factory = id_factory or (lambda: uuid.uuid4().hex[:12])
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def generate_from_chunks(
        self,
        chunks: list[dict],
        limit: int | None = None,
    ) -> tuple[list[MedCallExample], list[dict]]:
        """Generate MedCallExample rows from a list of source chunks.

        Args:
            chunks: Source chunk dictionaries.
            limit: Maximum number of chunks to process.

        Returns:
            A tuple of (valid_examples, failed_chunks).
        """
        valid: list[MedCallExample] = []
        failed: list[dict] = []

        target = min(len(chunks), limit) if limit is not None else len(chunks)
        logger.info("Generating complaints from %d chunks (target: %d)", len(chunks), target)

        with Progress(
            SpinnerColumn(),
            TextColumn("[bold cyan]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
        ) as progress:
            task = progress.add_task("Generating synthetic complaints...", total=target)

            for chunk in chunks[:target]:
                if not self._chunk_is_valid(chunk):
                    chunk_id = chunk.get("chunk_id")
                    logger.warning("Skipping invalid chunk %s", chunk_id)
                    failed.append({"chunk": chunk, "error": "missing chunk_id or empty text"})
                    progress.advance(task)
                    continue

                try:
                    examples = self._process_chunk(chunk)
                    valid.extend(examples)
                except Exception as exc:
                    logger.warning("Chunk %s failed: %s", chunk.get("chunk_id"), exc)
                    failed.append({"chunk": chunk, "error": str(exc)})
                finally:
                    progress.advance(task)

        logger.info("Generated %d examples; %d chunk failures", len(valid), len(failed))
        return valid, failed

    def _process_chunk(self, chunk: dict) -> list[MedCallExample]:
        """Generate MedCallExample objects from a single chunk."""
        prompt = COMPLAINT_GENERATION_PROMPT.format(
            n_complaints=self.config.complaints_per_chunk,
            branch=chunk.get("branch", "Diğer"),
            evidence_text=chunk["text"],
        )

        raw: dict = self.llm.complete_json(prompt)
        examples_data: list[dict] = raw.get("examples", [])

        results: list[MedCallExample] = []
        for item in examples_data:
            try:
                example = self._build_example(item, chunk)
                results.append(example)
            except Exception as exc:
                logger.warning(
                    "Failed to build example from chunk %s item: %s",
                    chunk.get("chunk_id"),
                    exc,
                )
        return results

    def _build_example(self, item: dict, chunk: dict) -> MedCallExample:
        """Map a raw LLM output dict plus source chunk to a validated example."""
        confidence = float(item.get("confidence", 0.5))
        review_reason = list(item.get("review_reason", []))
        if confidence < self.config.review_confidence_threshold and "low_confidence" not in review_reason:
            review_reason.append("low_confidence")

        return MedCallExample(
            sample_id=f"medcall_{self._id_factory()}",
            complaint_tr=item["complaint_tr"],
            normalized_complaint_tr=item.get("normalized_complaint_tr", ""),
            medical_term_tr=item.get("medical_term_tr", ""),
            symptom_terms_tr=item.get("symptom_terms_tr", []),
            branch=item.get("branch", chunk.get("branch", "Diğer")),
            icd10_candidate=item.get("icd10_candidate"),
            snomed_candidate=item.get("snomed_candidate"),
            source_dataset=chunk.get("source_dataset", "unknown"),
            source_url=chunk.get("source_url"),
            source_title=chunk.get("source_title"),
            source_branch=chunk.get("branch"),
            source_chunk_id=chunk["chunk_id"],
            evidence_text=chunk["text"],
            generation_method=GenerationMethod.LLM_SYNTHETIC,
            label_source=LabelSource.SYNTHETIC,
            confidence=confidence,
            needs_review=bool(
                item.get("needs_review", False)
                or confidence < self.config.review_confidence_threshold
            ),
            review_reason=review_reason,
            split=Split.UNASSIGNED,
            created_at=self._clock(),
            version=self.version,
        )

    @staticmethod
    def _chunk_is_valid(chunk: dict) -> bool:
        """Check whether a chunk has the minimum fields required for generation."""
        chunk_id = chunk.get("chunk_id")
        text = chunk.get("text")
        return bool(chunk_id and isinstance(text, str) and text.strip())
