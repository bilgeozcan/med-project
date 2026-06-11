"""Dev launcher for the MedCall-TR FastAPI service.

Usage:
    python scripts/run_api.py [--port 8000] [--reload]

The script delegates to uvicorn using the configured live provider from .env.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Ensure the medcall_dataset package is importable when running from repo root.
_REPO_ROOT = Path(__file__).resolve().parents[1]
_SRC = _REPO_ROOT / "src"
if str(_SRC) not in sys.path:
    sys.path.insert(0, str(_SRC))


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Start the MedCall-TR FastAPI server.")
    parser.add_argument("--host", default="127.0.0.1", help="Bind host (default 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8000, help="Port (default 8000)")
    parser.add_argument("--reload", action="store_true", help="Enable uvicorn auto-reload")
    parser.add_argument(
        "--log-level",
        default="info",
        choices=["critical", "error", "warning", "info", "debug", "trace"],
        help="Uvicorn log level",
    )
    return parser.parse_args()


def main() -> None:
    args = _parse_args()

    # Pre-import torch._dynamo in the main thread so its module-level
    # populate_builtin_to_tensor_fn_map() runs with a clean GIL state.
    # On Windows + Python 3.12 + PyTorch 2.6 this call crashes when
    # triggered inside uvicorn's async event loop (_PyThreadState_Attach).
    try:
        import torch._dynamo  # noqa: F401
    except Exception:
        pass

    # sentence_transformers 5.5.0 imports transformers.trainer.Trainer at init
    # time via sentence_transformers.base.trainer.BaseTrainer.  On Windows +
    # Python 3.12 + PyTorch 2.6 that import fatally crashes the process
    # (_PyThreadState_Attach: non-NULL old thread state, exit code 5).
    # We only use SentenceTransformer for inference, so stub both modules out
    # before uvicorn loads any application code.
    import sys
    import types

    def _make_stub(name: str, **attrs: object) -> types.ModuleType:
        mod = types.ModuleType(name)
        for k, v in attrs.items():
            setattr(mod, k, v)
        return mod

    class _StubTrainer:  # noqa: D101
        def __init__(self, *a: object, **kw: object) -> None:
            raise RuntimeError("Training is disabled in this deployment")

    sys.modules.setdefault("transformers.trainer", _make_stub("transformers.trainer", Trainer=_StubTrainer))
    sys.modules.setdefault(
        "sentence_transformers.base.trainer",
        _make_stub("sentence_transformers.base.trainer", BaseTrainer=_StubTrainer),
    )

    # Pre-warm the embedding model (transformers-based, no sentence_transformers)
    # on the main thread so CUDA init never fires inside uvicorn's async loop.
    try:
        import os as _os
        from dotenv import load_dotenv as _ldenv
        _ldenv(_REPO_ROOT / ".env")
        if _os.environ.get("VECTOR_BACKEND", "").strip().lower() == "chroma":
            import torch as _torch
            from transformers import AutoModel as _AM, AutoTokenizer as _AT
            _dev = "cuda" if _torch.cuda.is_available() else "cpu"
            print(f"[run_api] Pre-warming embedding model on {_dev}…", flush=True)
            _tok = _AT.from_pretrained("intfloat/multilingual-e5-small")
            _mdl = _AM.from_pretrained("intfloat/multilingual-e5-small").to(_dev)
            _mdl.eval()
            _enc = _tok(["ısınma"], return_tensors="pt", padding=True, truncation=True)
            _enc = {k: v.to(_dev) for k, v in _enc.items()}
            with _torch.no_grad():
                _mdl(**_enc)
            # Hand the loaded model to the embedding function so it doesn't reload.
            import medcall_dataset.indexing.chroma_index as _ci
            _ci._WARM_TOKENIZER = _tok
            _ci._WARM_MODEL = _mdl
            _ci._WARM_DEVICE = _dev
            print("[run_api] Embedding model ready.", flush=True)
    except Exception as _e:
        print(f"[run_api] Pre-warm skipped: {_e}", flush=True)

    import uvicorn

    uvicorn.run(
        "medcall_dataset.api.main:app",
        host=args.host,
        port=args.port,
        reload=args.reload,
        log_level=args.log_level,
    )


if __name__ == "__main__":
    main()
