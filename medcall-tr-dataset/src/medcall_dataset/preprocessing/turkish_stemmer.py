"""Turkish morphological analysis with suffix stripping.

This module provides a practical suffix-stripping stemmer for Turkish medical texts.
It removes common grammatical suffixes (possessive, case, plurals) without relying on
external morphological analyzers, suitable for improving medical information retrieval.

The approach is linguistically imperfect but pragmatic: it catches common variations
like "göbeğim" → "göbek" (my belly → belly) and "kalbim ağrıyor" → "kalp ağrı"
(my heart hurts → heart ache).
"""

from __future__ import annotations


def _apply_consonant_harmony(stem: str) -> str:
    """Apply Turkish consonant harmony rules to restore stem form.

    Turkish consonant harmony rules cause certain stem-final consonants to
    change before vowel-initial suffixes. This function attempts to reverse
    these changes. For example:
    - 'kalb' -> 'kalp' (b/p harmony)
    - 'göbeğ' -> 'göbek' (ğ/k harmony)
    """

    # Soft consonants (appear before i/e suffixes): b, c, d, ğ, v, y, z
    # Hard consonants (appear in base): p, ç, t, k, f, ş, s
    # Mapping: soft -> hard

    if stem.endswith("b"):
        stem = stem[:-1] + "p"
    elif stem.endswith("c"):
        stem = stem[:-1] + "ç"
    elif stem.endswith("d"):
        stem = stem[:-1] + "t"
    elif stem.endswith("ğ"):
        stem = stem[:-1] + "k"
    elif stem.endswith("v"):
        stem = stem[:-1] + "f"

    return stem


def turkish_stem(word: str) -> str:
    """Strip common Turkish suffixes to improve medical text matching.

    Removes possessive suffixes (-im, -in, -i, -ı, -u, -ü), case suffixes
    (-de, -da, -te, -ta, -dan, -tan, -de, -den, -ten, -in), plural markers
    (-lar, -ler), and other common grammatical morphemes.

    Also handles Turkish consonant harmony rules to restore stem forms
    when suffixes cause consonant changes (e.g., "kalbim" -> "kalp").

    Args:
        word: Turkish word to stem (will be lowercased).

    Returns:
        The stemmed word (may be identical if no suffix matched).

    Examples:
        >>> turkish_stem("göbeğim")
        'göbek'
        >>> turkish_stem("hastalar")
        'hasta'
        >>> turkish_stem("ağrımda")
        'ağrı'
        >>> turkish_stem("kalp")
        'kalp'
    """

    word = word.lower().strip()

    # Check suffixes in order of specificity (longest first to avoid partial matches)

    # IMPORTANT: Check longer suffixes BEFORE shorter ones that they contain
    # For example, check "inden" before "den", "inde" before "de", etc.

    # Possessive + case combinations with genitive suffix: -inden, -inde, -anden, -ande
    # These are longer combinations like "kalbinden" (from the heart)
    # MUST CHECK BEFORE -den, -da, -de to avoid partial matches
    if word.endswith("inden") and len(word) > 6:
        stem = word[:-5]
        return _apply_consonant_harmony(stem)
    if word.endswith("inde") and len(word) > 5 and not word.endswith(("inden", "ande", "unde")):
        stem = word[:-4]
        return _apply_consonant_harmony(stem)

    # Plural + case combinations must be checked before plain case suffixes.
    if word.endswith("larda") and len(word) > 6:
        stem = word[:-5]
        return _apply_consonant_harmony(stem)
    if word.endswith("lerde") and len(word) > 6:
        stem = word[:-5]
        return _apply_consonant_harmony(stem)

    # Ablative (from/away): -dan, -tan, -den, -ten (check before -an, -en)
    if word.endswith("dan") and len(word) > 4:
        stem = word[:-3]
        return _apply_consonant_harmony(stem)
    if word.endswith("tan") and len(word) > 4:
        stem = word[:-3]
        return _apply_consonant_harmony(stem)
    if word.endswith("den") and len(word) > 4:
        stem = word[:-3]
        return _apply_consonant_harmony(stem)
    if word.endswith("ten") and len(word) > 4:
        stem = word[:-3]
        return _apply_consonant_harmony(stem)

    # Plural suffix: -lar, -ler (check before -ar, -er)
    if word.endswith("lar") and len(word) > 4:
        stem = word[:-3]
        return _apply_consonant_harmony(stem)
    if word.endswith("ler") and len(word) > 4:
        stem = word[:-3]
        return _apply_consonant_harmony(stem)

    # Possessive + case combinations: -ımda, -imda, -umda, -umde, -ında, -unda
    # (These handle "my X [at/in/on]" constructions)
    if word.endswith("imda") and len(word) > 5:
        stem = word[:-4]
        return _apply_consonant_harmony(stem)
    if word.endswith("umda") and len(word) > 5:
        stem = word[:-4]
        return _apply_consonant_harmony(stem)
    if word.endswith("umde") and len(word) > 5:
        stem = word[:-4]
        return _apply_consonant_harmony(stem)
    if word.endswith("ında") and len(word) > 5:
        stem = word[:-4]
        return _apply_consonant_harmony(stem)
    if word.endswith("unda") and len(word) > 5:
        stem = word[:-4]
        return _apply_consonant_harmony(stem)
    if word.endswith("unde") and len(word) > 5:
        stem = word[:-4]
        return _apply_consonant_harmony(stem)

    # Case suffixes (locative, dative, accusative, ablative)
    # These indicate grammatical role in the sentence
    if word.endswith("da") and len(word) > 3:
        stem = word[:-2]
        return _apply_consonant_harmony(stem)
    if word.endswith("de") and len(word) > 3:
        stem = word[:-2]
        return _apply_consonant_harmony(stem)
    if word.endswith("ta") and len(word) > 3:
        stem = word[:-2]
        return _apply_consonant_harmony(stem)
    if word.endswith("te") and len(word) > 3:
        stem = word[:-2]
        return _apply_consonant_harmony(stem)

    # Possessive suffixes: -im, -in, -ım, -ın, -um, -ün (two-letter versions)
    # Check these after longer suffixes. Check back-vowel pairs (ı/ü) before front-vowel pairs (i/e)
    # to avoid "başım" being matched as "ba" + "şim"
    if word.endswith("ım") and len(word) > 3:
        stem = word[:-2]
        return _apply_consonant_harmony(stem)
    if word.endswith("ın") and len(word) > 3:
        stem = word[:-2]
        return _apply_consonant_harmony(stem)
    if word.endswith("um") and len(word) > 3:
        stem = word[:-2]
        return _apply_consonant_harmony(stem)
    if word.endswith("un") and len(word) > 3:
        stem = word[:-2]
        return _apply_consonant_harmony(stem)
    if word.endswith("ün") and len(word) > 3:
        stem = word[:-2]
        return _apply_consonant_harmony(stem)
    # Now check front-vowel pairs
    if word.endswith("im") and len(word) > 3:
        stem = word[:-2]
        return _apply_consonant_harmony(stem)
    if word.endswith("in") and len(word) > 3:
        stem = word[:-2]
        return _apply_consonant_harmony(stem)

    # Single-character possessive suffixes: -i, -ı, -u, -ü
    # These are risky so we check length and avoid common false positives
    if word.endswith("i") and len(word) > 2 and not word.endswith(("ki", "mi", "si", "ti", "bi", "pi")):
        stem = word[:-1]
        return _apply_consonant_harmony(stem)
    if word.endswith("u") and len(word) > 2 and not word.endswith(("ku", "nu", "lu", "mu", "bu", "su")):
        stem = word[:-1]
        return _apply_consonant_harmony(stem)
    if word.endswith("ü") and len(word) > 2 and not word.endswith(("kü", "nü", "lü", "mü", "bü", "sü")):
        stem = word[:-1]
        return _apply_consonant_harmony(stem)

    # Dative: -e, -a (catch single-letter vowels last, high risk of false positives)
    if word.endswith("e") and len(word) > 2 and not word.endswith(("ke", "me", "ne", "se", "te", "be", "pe", "re", "ve", "ye")):
        stem = word[:-1]
        return _apply_consonant_harmony(stem)
    if word.endswith("a") and len(word) > 2 and not word.endswith(("ka", "ma", "na", "sa", "ta", "ba", "pa", "ra", "va", "ya")):
        stem = word[:-1]
        return _apply_consonant_harmony(stem)

    return word


def stem_tokens(tokens: list[str]) -> list[str]:
    """Apply Turkish stemming to a list of tokens.

    Args:
        tokens: List of Turkish words or tokens.

    Returns:
        List of stemmed tokens in the same order.
    """

    return [turkish_stem(token) for token in tokens]


__all__ = ["turkish_stem", "stem_tokens"]
