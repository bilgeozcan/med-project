"""Turkish medical text cleaning helpers.

This module strips markup, decodes entities, removes common scraping footers,
and expands a handful of abbreviations while preserving Turkish diacritics.
The function is intentionally pure so it can be reused in tests and offline
preprocessing steps without any I/O.
"""

from __future__ import annotations

import html
import re
import unicodedata

_ABBREVIATIONS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"\bdr\.?(?=\s|$|[^\w])", flags=re.IGNORECASE), "Doktor"),
    (re.compile(r"\bmg\b", flags=re.IGNORECASE), "miligram"),
    (re.compile(r"\bcc\b", flags=re.IGNORECASE), "santimetreküp"),
)
_FOOTER_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"(?is)<(script|style)[^>]*>.*?</\1>"),
    re.compile(
        r"(?i)(?:doktorsitesi\.com|www\.doktorsitesi\.com|"
        r"©\s*acıbadem sağlık grubu|"
        r"bu içerik(?: yalnızca)? bilgilendirme amaçlıdır|"
        r"bu içerik bilgilendirme amaçlıdır)"
    ),
)
_HTML_TAG_PATTERN = re.compile(r"(?s)<[^>]+>")
_WHITESPACE_PATTERN = re.compile(r"\s+")


def clean_text(s: str) -> str:
    """Clean a Turkish medical text fragment.

    Args:
        s: Raw text that may contain HTML, entities, footer text, or short
            medical abbreviations.

    Returns:
        A cleaned string with markup removed, entities decoded, common footer
        phrases dropped, whitespace collapsed, and common abbreviations
        expanded.
    """

    text = html.unescape(s)
    text = unicodedata.normalize("NFC", text)
    text = text.replace("İ", "İ").replace("i̇", "i").replace("ı̇", "ı")
    text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", text)
    text = _HTML_TAG_PATTERN.sub(" ", text)
    for pattern in _FOOTER_PATTERNS:
        text = pattern.sub(" ", text)
    for pattern, replacement in _ABBREVIATIONS:
        text = pattern.sub(replacement, text)
    text = _WHITESPACE_PATTERN.sub(" ", text).strip()
    return text
