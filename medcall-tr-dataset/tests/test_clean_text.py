"""Tests for Turkish text cleaning and normalization helpers."""

from __future__ import annotations

from medcall_dataset.preprocessing.clean_text import clean_text
from medcall_dataset.preprocessing.normalize_tr import normalize_tr


def test_clean_text_strips_html_and_decodes_entities() -> None:
    """HTML tags and entity escapes should be removed from cleaned text."""

    text = "<p>Dr. Ayşe &amp; ekip <strong>takip</strong> ediyor.</p>"
    assert clean_text(text) == "Doktor Ayşe & ekip takip ediyor."


def test_clean_text_removes_doktorsitesi_footer() -> None:
    """Scraping footers from Doktorsitesi.com should be removed."""

    text = "Baş ağrısı hakkında bilgi www.doktorsitesi.com Bu içerik bilgilendirme amaçlıdır."
    assert "doktorsitesi.com" not in clean_text(text).lower()


def test_clean_text_collapses_whitespace() -> None:
    """Repeated whitespace should collapse to a single space."""

    text = "Başım   çok   ağrıyor.\n\nMide de\nbulanıyor."
    assert clean_text(text) == "Başım çok ağrıyor. Mide de bulanıyor."


def test_normalize_tr_handles_dotted_and_dotless_i() -> None:
    """Turkish-aware normalization should preserve dotted and dotless I semantics."""

    assert normalize_tr("İ") == "i"
    assert normalize_tr("I") == "ı"
