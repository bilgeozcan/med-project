"""Backward-compatible wrapper expected by the API job runner.

This script delegates to the same index-building helper used by
`05_build_indexes.py` so the API's `index` job (which looks for
`scripts/rebuild_bm25.py`) works without modifying the runner.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def _bootstrap() -> None:
    """Add the project `src/` directory to `sys.path` when run directly."""

    project_root = Path(__file__).resolve().parents[1]
    src_dir = project_root / "src"
    if str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))


_bootstrap()

from medcall_dataset.cli import RuntimeOptions, _build_state, _run_build_index  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    """Run the index-building step from the command line."""

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config-dir", type=Path, default=None)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--log-level", type=str, default="INFO")
    parser.add_argument("--mock-llm", action="store_true")
    args = parser.parse_args(argv)

    state = _build_state(
        RuntimeOptions(
            config_dir=args.config_dir,
            seed=args.seed,
            log_level=args.log_level,
            mock_llm=args.mock_llm,
        )
    )
    _run_build_index(state)
    return 0


if __name__ == "__main__":  # pragma: no cover - direct script invocation
    raise SystemExit(main())
