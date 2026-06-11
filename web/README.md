# MedCall-TR Web UI

Next.js frontend for the MedCall-TR research system. It calls the FastAPI
backend in `../medcall-tr-dataset` and provides localized Turkish/English pages
for complaint mapping, dataset browsing, evaluation, embeddings, and pipeline
jobs.

## Requirements

- Node 20 LTS
- pnpm 11
- Backend API running at `http://127.0.0.1:8000`

## Setup

```powershell
pnpm install
Copy-Item .env.example .env.local
pnpm dev
```

The app runs at `http://localhost:3000`.

## Environment

| Variable | Default | Purpose |
| --- | --- | --- |
| `NEXT_PUBLIC_API_URL` | `http://127.0.0.1:8000` | FastAPI backend URL |
| `NEXT_PUBLIC_SITE_URL` | `http://localhost:3000` | Public site URL for metadata |

## Routes

| Route | Purpose |
| --- | --- |
| `/` | Landing page |
| `/chat` | Patient complaint mapping |
| `/dataset` | Dataset explorer |
| `/evaluation` | Metrics dashboard |
| `/embeddings` | Retrieval/index status |
| `/admin` | Pipeline job runner |

Use `/en/...` for English routes. Turkish is the default locale.

## Scripts

| Command | Purpose |
| --- | --- |
| `pnpm dev` | Start the development server |
| `pnpm build` | Build production assets |
| `pnpm start` | Serve a production build |
| `pnpm typecheck` | Run TypeScript checks |
| `pnpm lint` | Run ESLint |
| `pnpm format` | Format source files |
| `pnpm test:a11y` | Run axe accessibility checks |
| `pnpm test:e2e` | Run Playwright smoke tests |

## Verification

```powershell
pnpm typecheck
pnpm lint
pnpm build
```

Playwright tests mock API responses where appropriate, but production usage
requires the FastAPI backend.
