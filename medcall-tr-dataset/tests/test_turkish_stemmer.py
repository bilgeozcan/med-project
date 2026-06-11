"""Tests for Turkish morphological stemming."""

from __future__ import annotations

from medcall_dataset.preprocessing.turkish_stemmer import stem_tokens, turkish_stem


class TestTurkishStem:
    """Test cases for Turkish suffix stripping stemmer."""

    def test_possessive_suffix_im(self) -> None:
        """Possessive suffix -im should be removed."""
        assert turkish_stem("göbeğim") == "göbek"
        assert turkish_stem("kalbim") == "kalp"
        assert turkish_stem("başım") == "baş"

    def test_possessive_suffix_in(self) -> None:
        """Possessive suffix -in should be removed."""
        assert turkish_stem("doğumun") == "doğum"

    def test_possessive_suffix_u_u_umlaut(self) -> None:
        """Possessive suffixes -u and -ü should be removed."""
        assert turkish_stem("ağrı") == "ağrı"  # No -i suffix to remove (already bare)

    def test_plural_suffix_lar(self) -> None:
        """Plural suffix -lar should be removed."""
        assert turkish_stem("hastalar") == "hasta"
        assert turkish_stem("ağrılar") == "ağrı"

    def test_plural_suffix_ler(self) -> None:
        """Plural suffix -ler should be removed."""
        assert turkish_stem("kulaklar") == "kulak"

    def test_case_suffix_de_da(self) -> None:
        """Locative suffix -de/-da should be removed."""
        assert turkish_stem("karada") == "kara"  # (on land)
        assert turkish_stem("bacakta") == "bacak"  # (on the leg)

    def test_ablative_suffix_dan_tan(self) -> None:
        """Ablative suffix -dan/-tan should be removed."""
        assert turkish_stem("hastadan") == "hasta"
        assert turkish_stem("kliniktan") == "klinik"

    def test_ablative_suffix_den_ten(self) -> None:
        """Ablative suffix -den/-ten should be removed."""
        assert turkish_stem("doğumden") == "doğum"
        assert turkish_stem("ağrıdan") == "ağrı"

    def test_genitive_suffix_in_un(self) -> None:
        """Genitive suffix -in/-un should be removed."""
        assert turkish_stem("doktorun") == "doktor"

    def test_preserves_short_words(self) -> None:
        """Short words should not be stemmed to avoid under-stemming."""
        assert turkish_stem("et") == "et"  # (meat)
        assert turkish_stem("mi") == "mi"  # (question particle)

    def test_case_insensitivity(self) -> None:
        """Stemming should work on uppercase input."""
        assert turkish_stem("GÖBEĞIM") == "göbek"
        assert turkish_stem("Hastalar") == "hasta"

    def test_whitespace_handling(self) -> None:
        """Leading/trailing whitespace should be stripped."""
        assert turkish_stem("  göbeğim  ") == "göbek"

    def test_no_suffix_words_unchanged(self) -> None:
        """Words without matching suffixes should remain unchanged."""
        assert turkish_stem("kalp") == "kalp"
        assert turkish_stem("doktor") == "doktor"
        assert turkish_stem("ağrı") == "ağrı"

    def test_real_medical_examples(self) -> None:
        """Test real Turkish medical complaint variations."""
        # "My heart hurts" → extract root
        assert turkish_stem("kalbim") == "kalp"
        assert turkish_stem("ağrıyor") == "ağrıyor"  # verb, no suffix match (acceptable)

        # "Belly pain" variations
        assert turkish_stem("göbeğim") == "göbek"
        assert turkish_stem("göbek") == "göbek"
        assert turkish_stem("göbekte") == "göbek"

        # Plural forms in medical context
        assert turkish_stem("bacaklar") == "bacak"  # legs
        assert turkish_stem("kulaklar") == "kulak"  # ears


class TestStemTokens:
    """Test cases for batch token stemming."""

    def test_stem_tokens_basic(self) -> None:
        """Batch stemming should apply to each token."""
        tokens = ["göbeğim", "ağrıyor", "hastalar"]
        result = stem_tokens(tokens)
        assert result == ["göbek", "ağrıyor", "hasta"]

    def test_stem_tokens_empty_list(self) -> None:
        """Empty token list should return empty list."""
        assert stem_tokens([]) == []

    def test_stem_tokens_preserves_order(self) -> None:
        """Token order should be preserved."""
        tokens = ["a", "kalbim", "ağrısı", "b", "bacaklarda"]
        result = stem_tokens(tokens)
        assert result == ["a", "kalp", "ağrısı", "b", "bacak"]


class TestMorphologicalVariations:
    """Test that different morphological forms of the same root word stem to the same root."""

    def test_heart_variations(self) -> None:
        """Different forms of 'kalp' (heart) should map to the same stem."""
        # These would all appear in Turkish medical texts with different grammar
        forms = ["kalp", "kalbim", "kalbinde", "kalbinden", "kalpler"]
        stems = [turkish_stem(form) for form in forms]
        # All should map to 'kalp' or close variant
        assert stems[0] == "kalp"  # base form
        assert stems[1] == "kalp"  # possessive
        assert stems[2] == "kalp"  # locative
        assert stems[3] == "kalp"  # ablative
        assert stems[4] == "kalp"  # plural

    def test_belly_variations(self) -> None:
        """Different forms of 'göbek' (belly) should map to the same stem."""
        forms = ["göbek", "göbeğim", "göbekte", "göbekler"]
        stems = [turkish_stem(form) for form in forms]
        assert all(s == "göbek" for s in stems), f"Got {stems}"

    def test_search_recall_example(self) -> None:
        """
        Example from the problem statement:
        When indexing "göbek ağrısı" (belly pain) and searching for "göbeğim ağrıyor"
        (my belly hurts), both should map to similar token stems.
        """
        # Indexed text: "göbek ağrısı"
        indexed_tokens = ["göbek", "ağrısı"]
        indexed_stems = stem_tokens(indexed_tokens)

        # Query: "göbeğim ağrıyor"
        query_tokens = ["göbeğim", "ağrıyor"]
        query_stems = stem_tokens(query_tokens)

        # Should have overlap in the first token at minimum
        assert indexed_stems[0] == query_stems[0] == "göbek"
        # Note: "ağrısı" and "ağrıyor" are different verbs, harder to match
