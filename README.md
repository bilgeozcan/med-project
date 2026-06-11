# MedCall-TR

MedCall-TR is a thesis/research prototype for mapping Turkish patient complaint
text to standardized medical terminology and ICD-10 candidates with a hybrid
BM25 + dense retrieval pipeline and live LLM providers.

This project is not a clinical diagnosis or treatment tool. All packaged
complaint examples are synthetic research data.

## Repository Layout

```text
med-project/
  medcall-tr-dataset/        Python package, data pipeline, FastAPI backend
    src/medcall_dataset/
      api/                   FastAPI service for the web app
      rag/                   Hybrid retrieval and mapping pipeline
      generation/            LLM-backed synthetic complaint generation
      indexing/              BM25 and dense embedding indexes
      evaluation/            Offline metrics
    data/processed/          Packaged dataset artifacts
    reports/                 Dataset card, metrics, and figures
    scripts/run_api.py       Local API launcher
  web/                       Next.js frontend
    app/[locale]/            Turkish and English routes
    components/              Shared UI components
    lib/api/                 Typed API client layer
    e2e/                     Playwright checks
```

## Run Locally

Start the backend:

```powershell
cd medcall-tr-dataset
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
Copy-Item .env.example .env
python scripts/run_api.py
```

The API runs at `http://127.0.0.1:8000` and exposes docs at
`http://127.0.0.1:8000/api/docs`.

Start the frontend in another terminal:

```powershell
cd web
pnpm install
Copy-Item .env.example .env.local
pnpm dev
```

The web app runs at `http://localhost:3000`.

## Web Routes

| Route | Purpose |
| --- | --- |
| `/` | Landing page |
| `/chat` | Patient complaint mapping flow |
| `/dataset` | Dataset browser and filters |
| `/evaluation` | Metrics and evaluation dashboard |
| `/embeddings` | Retrieval/index status |
| `/admin` | Pipeline job runner |

Turkish is the default locale. Use `/en/...` for English routes.

## Verification

Backend:

```powershell
cd medcall-tr-dataset
python -m pytest -q
python -m ruff check src scripts tests
```

Frontend:

```powershell
cd web
pnpm typecheck
pnpm lint
pnpm build
pnpm test:a11y
pnpm test:e2e
```

## Deployment Notes

Deploy `web/` as the frontend and `medcall-tr-dataset/` as the Python API. Set
`NEXT_PUBLIC_API_URL` in the frontend environment to the public backend URL.
