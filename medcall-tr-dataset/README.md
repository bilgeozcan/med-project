# MedCall-TR Dataset And API

This directory contains the Python package for MedCall-TR: the data pipeline,
retrieval stack, evaluation code, and FastAPI backend used by the Next.js web
application in `../web`.

MedCall-TR maps Turkish patient complaint text to standardized medical
terminology and ICD-10 candidates. It is an academic/research prototype, not a
clinical diagnosis or treatment system.

## Main Capabilities

- Build and validate a synthetic Turkish patient complaint dataset.
- Generate complaint examples with live LLM providers.
- Build sparse BM25 and dense embedding indexes.
- Run hybrid retrieval with Reciprocal Rank Fusion.
- Evaluate retrieval quality and produce report artifacts.
- Serve dataset, retrieval, evaluation, and job-runner endpoints through FastAPI.

## Installation

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item .env.example .env
```

Edit `.env` and set `LLM_PROVIDER`, `LLM_MODEL`, and the matching provider key.
Supported runtime providers are OpenAI, OpenRouter, Groq, Cerebras, Gemini, and
Ollama-compatible local models.

## API Server

```powershell
python scripts/run_api.py
```

Default URLs:

- API health: `http://127.0.0.1:8000/api/health`
- API docs: `http://127.0.0.1:8000/api/docs`
- Frontend app: `../web`

The old Gradio UI has been removed. Use the Next.js frontend in `../web` for
interactive usage.

## CLI Pipeline

```powershell
medcall download
medcall preprocess
medcall generate --limit 100
medcall validate
medcall build-index
medcall evaluate
medcall report
medcall query "basim zonkluyor"
```

Pipeline outputs are written under `data/` and `reports/`. The repository keeps
the processed dataset and report bundle checked in so a fresh clone can run the
web app without rebuilding every artifact.

## Verification

```powershell
python -m pytest -q
python -m ruff check src scripts tests
```

The canonical automated tests live in `tests/`. One-off demo scripts and old UI
launchers are intentionally not part of the cleaned package.
