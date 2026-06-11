"""Map raw source article branches to the canonical MedCall branch list."""

from __future__ import annotations

from difflib import SequenceMatcher

from medcall_dataset.schemas import VALID_BRANCHES
from medcall_dataset.preprocessing.normalize_tr import normalize_tr

try:  # pragma: no cover - exercised when rapidfuzz is installed locally
    from rapidfuzz.fuzz import partial_ratio as _rapidfuzz_partial_ratio
except Exception:  # pragma: no cover - standard-library fallback
    _rapidfuzz_partial_ratio = None

CANONICAL_BRANCHES: tuple[str, ...] = (
    "Nöroloji",
    "Kardiyoloji",
    "Gastroenteroloji",
    "Ortopedi",
    "Dermatoloji",
    "Göz Hastalıkları",
    "KBB",
    "Üroloji",
    "Kadın Hastalıkları ve Doğum",
    "Psikiyatri",
    "Endokrinoloji",
    "Göğüs Hastalıkları",
    "Dahiliye",
    "Pediatri",
    "Diş Hekimliği",
    "Romatoloji",
    "Diğer",
)

_ALIASES: dict[str, str] = {
    normalize_tr("Beyin ve Sinir Cerrahisi"): "Nöroloji",
    normalize_tr("Kalp Damar Cerrahisi"): "Kardiyoloji",
    normalize_tr("Çocuk Sağlığı ve Hastalıkları"): "Pediatri",
    normalize_tr("Kulak Burun Boğaz"): "KBB",
    normalize_tr("Göz Hastalıkları ve Şaşılık"): "Göz Hastalıkları",
    normalize_tr("Kadın Hastalıkları"): "Kadın Hastalıkları ve Doğum",
    normalize_tr("Kadın Doğum"): "Kadın Hastalıkları ve Doğum",
    normalize_tr("Dahiliye"): "Dahiliye",
    normalize_tr("İç Hastalıkları"): "Dahiliye",
    normalize_tr("Ağız ve Diş Sağlığı"): "Diş Hekimliği",
}


def _partial_ratio(left: str, right: str) -> float:
    """Compute a rapidfuzz-like partial ratio with a standard-library fallback."""

    if _rapidfuzz_partial_ratio is not None:
        return float(_rapidfuzz_partial_ratio(left, right))
    short, long = sorted((left, right), key=len)
    if not short:
        return 0.0
    if len(short) == len(long):
        return SequenceMatcher(None, short, long).ratio() * 100.0

    best = 0.0
    window = len(short)
    for start in range(0, len(long) - window + 1):
        candidate = long[start : start + window]
        score = SequenceMatcher(None, short, candidate).ratio() * 100.0
        if score > best:
            best = score
        if best >= 100.0:
            break
    return best


def map_to_canonical_branch(raw_branch: str) -> str:
    """Map a raw source branch name to the canonical MedCall branch list.

    Args:
        raw_branch: Branch name from a source dataset or scraped article.

    Returns:
        One of the canonical branch names or `Diğer` when the branch cannot be
        matched reliably.
    """

    branch = normalize_tr(raw_branch).strip()
    if not branch:
        return "Diğer"

    if branch in _ALIASES:
        return _ALIASES[branch]

    best_branch = "Diğer"
    best_score = 0.0
    for canonical_branch in CANONICAL_BRANCHES:
        canonical_key = normalize_tr(canonical_branch)
        score = _partial_ratio(branch, canonical_key)
        if score > best_score:
            best_score = score
            best_branch = canonical_branch

    if best_score >= 80.0 and best_branch in VALID_BRANCHES:
        return best_branch
    return "Diğer"
