"""Turkish-aware normalization utilities.

ASCII folding is forbidden here because it collapses medically meaningful
Turkish distinctions such as `ş` versus `s` or dotted/dotless `i` variants.
The normalization step keeps diacritics intact while applying Turkish-aware
lowercasing and light punctuation cleanup.
"""

from __future__ import annotations

import re
import unicodedata

_NON_WORD_PATTERN = re.compile(r"[^\w\s-]", flags=re.UNICODE)
_TRAILING_HYPHEN_PATTERN = re.compile(r"(?<!\w)-|-(?!\w)", flags=re.UNICODE)
_UNDERSCORE_PATTERN = re.compile(r"_+", flags=re.UNICODE)
_WHITESPACE_PATTERN = re.compile(r"\s+", flags=re.UNICODE)


def normalize_tr(s: str) -> str:
    """Normalize a Turkish text fragment without ASCII folding.

    Args:
        s: Input string to normalize.

    Returns:
        A lowercased Turkish-aware string with punctuation removed, hyphens in
        compound terms preserved, and Unicode normalized to NFC.
    """

    text = s.replace("İ", "i").replace("I", "ı")
    text = unicodedata.normalize("NFC", text)
    text = text.lower()
    text = _NON_WORD_PATTERN.sub(" ", text)
    text = _TRAILING_HYPHEN_PATTERN.sub(" ", text)
    text = _UNDERSCORE_PATTERN.sub(" ", text)
    text = _WHITESPACE_PATTERN.sub(" ", text).strip()
    return unicodedata.normalize("NFC", text)
