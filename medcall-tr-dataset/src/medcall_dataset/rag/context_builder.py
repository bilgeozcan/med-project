"""Evidence context formatting helpers for MedCall RAG inference."""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from typing import Any

logger = logging.getLogger(__name__)


def _first_non_empty(*values: Any, default: str = "") -> str:
    """Return the first non-empty string representation from the given values."""

    for value in values:
        if value is None:
            continue
        text = str(value).strip()
        if text:
            return text
    return default


def _chunk_metadata(chunk: Mapping[str, Any]) -> Mapping[str, Any]:
    """Return the chunk metadata mapping if it exists."""

    metadata = chunk.get("metadata")
    if isinstance(metadata, Mapping):
        return metadata
    return {}


def build_evidence_context(
    chunks: Sequence[Mapping[str, Any]],
    max_chars_per_chunk: int = 500,
    numbered: bool = True,
    include_metadata: bool = False,
) -> str:
    """Format retrieved evidence chunks into an LLM-friendly context block.

    Args:
        chunks: Retrieved evidence chunks from the hybrid retriever.
        max_chars_per_chunk: Maximum number of characters to keep per chunk.
        numbered: Whether to prefix each chunk with a 1-based ordinal.
        include_metadata: Whether to surface provenance metadata for debugging.

    Returns:
        A double-newline-separated evidence block suitable for prompt insertion.
    """

    if not chunks:
        logger.debug("No evidence chunks supplied to context builder")
        return ""

    lines: list[str] = []
    for index, chunk in enumerate(chunks, start=1):
        text = str(chunk.get("text", "")).strip()
        if max_chars_per_chunk > 0:
            text = text[:max_chars_per_chunk].rstrip()

        metadata = _chunk_metadata(chunk)
        branch = _first_non_empty(
            chunk.get("branch"),
            metadata.get("branch"),
            metadata.get("source_branch"),
            default="Bilinmiyor",
        )

        prefix = f"[{index}] " if numbered else ""
        header = f"{prefix}(Branş: {branch}"
        if include_metadata:
            source_dataset = _first_non_empty(
                chunk.get("source_dataset"),
                metadata.get("source_dataset"),
                default="",
            )
            source_url = _first_non_empty(
                chunk.get("source_url"),
                metadata.get("source_url"),
                default="",
            )
            chunk_id = _first_non_empty(
                chunk.get("chunk_id"),
                chunk.get("id"),
                metadata.get("chunk_id"),
                metadata.get("source_chunk_id"),
                default="",
            )
            provenance_bits = []
            if source_dataset:
                provenance_bits.append(f"Kaynak: {source_dataset}")
            if source_url:
                provenance_bits.append(f"URL: {source_url}")
            if chunk_id:
                provenance_bits.append(f"Chunk: {chunk_id}")
            if provenance_bits:
                header = f"{header} | " + " | ".join(provenance_bits)
        header = f"{header})"
        lines.append(f"{header} {text}".rstrip())

    context = "\n\n".join(lines)
    logger.debug("Built evidence context for %d chunks", len(chunks))
    return context


__all__ = ["build_evidence_context"]
