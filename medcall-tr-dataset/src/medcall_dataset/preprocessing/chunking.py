"""Sliding-window and sentence-boundary text chunking for MedCall-TR evidence windows."""

from __future__ import annotations

import hashlib
import re


def _chunk_id(text: str) -> str:
    """Return the deterministic chunk identifier for a chunk text."""

    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:12]
    return f"chunk_{digest}"


def _build_chunk(tokens: list[str], start: int, end: int) -> dict[str, str | int]:
    """Build a chunk dictionary from token indices."""

    chunk_text = " ".join(tokens[start:end])
    return {
        "chunk_id": _chunk_id(chunk_text),
        "text": chunk_text,
        "token_count": len(chunk_text.split()),
        "_start": start,
    }


def chunk_text(
    text: str,
    chunk_size: int = 400,
    chunk_overlap: int = 80,
    min_chunk_length: int = 100,
) -> list[dict]:
    """Split text into deterministic sliding-window chunks.

    Args:
        text: Source text to chunk.
        chunk_size: Maximum number of whitespace tokens per chunk.
        chunk_overlap: Number of tokens shared between consecutive chunks.
        min_chunk_length: Minimum acceptable chunk length in tokens.

    Returns:
        A list of dictionaries with `chunk_id`, `text`, and `token_count`.
    """

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be non-negative and smaller than chunk_size")
    if min_chunk_length <= 0:
        raise ValueError("min_chunk_length must be positive")

    tokens = text.split()
    if not tokens:
        return []
    if len(tokens) <= chunk_size:
        chunk_text_value = " ".join(tokens)
        return [
            {
                "chunk_id": _chunk_id(chunk_text_value),
                "text": chunk_text_value,
                "token_count": len(tokens),
            }
        ]

    step = chunk_size - chunk_overlap
    chunks: list[dict[str, str | int]] = []
    for start in range(0, len(tokens), step):
        end = min(start + chunk_size, len(tokens))
        if end <= start:
            continue
        chunk = _build_chunk(tokens, start, end)
        chunks.append(chunk)
        if end == len(tokens):
            break

    if len(chunks) > 1 and int(chunks[-1]["token_count"]) < min_chunk_length:
        previous_start = int(chunks[-2]["_start"])
        merged_text = " ".join(tokens[previous_start:len(tokens)])
        chunks[-2] = {
            "chunk_id": _chunk_id(merged_text),
            "text": merged_text,
            "token_count": len(merged_text.split()),
            "_start": previous_start,
        }
        chunks.pop()

    cleaned_chunks: list[dict[str, str | int]] = []
    for chunk in chunks:
        if not chunk.get("text"):
            continue
        if len(chunks) > 1 and int(chunk["token_count"]) < min_chunk_length:
            continue
        cleaned_chunks.append({key: value for key, value in chunk.items() if key != "_start"})
    return cleaned_chunks


# Sentence boundary: period/exclamation/question followed by whitespace (or end of string).
# Handles Turkish abbreviations poorly (Dr., No.) — acceptable trade-off for medical text.
_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


def _split_sentences(text: str) -> list[str]:
    """Split text into sentences on Turkish-compatible boundaries."""
    return [s.strip() for s in _SENTENCE_END.split(text) if s.strip()]


def chunk_text_sentences(
    text: str,
    chunk_size: int = 400,
    chunk_overlap_sentences: int = 1,
    min_chunk_length: int = 50,
) -> list[dict]:
    """Split text into chunks that never break mid-sentence.

    Sentences are grouped greedily until the token budget is full.  The last
    ``chunk_overlap_sentences`` sentences of each chunk are repeated at the
    start of the next chunk to preserve cross-boundary context.

    Args:
        text: Source text to chunk.
        chunk_size: Soft token budget per chunk (may be exceeded by one sentence).
        chunk_overlap_sentences: Number of trailing sentences to repeat as overlap.
        min_chunk_length: Drop chunks shorter than this many tokens.

    Returns:
        List of dicts with ``chunk_id``, ``text``, and ``token_count``.
    """
    sentences = _split_sentences(text)
    if not sentences:
        return []

    chunks: list[dict] = []
    current: list[str] = []
    current_tokens = 0

    for sentence in sentences:
        sentence_tokens = len(sentence.split())
        if current_tokens + sentence_tokens > chunk_size and current:
            chunk_text_value = " ".join(current)
            if len(chunk_text_value.split()) >= min_chunk_length:
                chunks.append({
                    "chunk_id": _chunk_id(chunk_text_value),
                    "text": chunk_text_value,
                    "token_count": len(chunk_text_value.split()),
                })
            # Overlap: carry forward the last N sentences
            overlap = current[-chunk_overlap_sentences:] if chunk_overlap_sentences > 0 else []
            current = overlap + [sentence]
            current_tokens = sum(len(s.split()) for s in current)
        else:
            current.append(sentence)
            current_tokens += sentence_tokens

    if current:
        chunk_text_value = " ".join(current)
        if len(chunk_text_value.split()) >= min_chunk_length:
            chunks.append({
                "chunk_id": _chunk_id(chunk_text_value),
                "text": chunk_text_value,
                "token_count": len(chunk_text_value.split()),
            })

    return chunks
