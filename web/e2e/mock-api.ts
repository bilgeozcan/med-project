/**
 * Shared mock API helpers for Playwright tests.
 * Every spec imports this and calls setupMocks(page) before navigation.
 * No FastAPI process is required.
 */

import type { Page } from "@playwright/test";

const API_BASE = "http://127.0.0.1:8000";

export const MOCK_STATS = {
  datasets_count: 9,
  examples_count: 12483,
  branches_count: 17,
  last_updated_at: "2026-05-14T12:34:56Z",
};

export const MOCK_HEALTH = {
  status: "ok",
  version: "0.1.0",
  mock_llm: false,
};

export const MOCK_BRANCHES = {
  branches: [
    { id: "noroloji", label_tr: "Nöroloji", label_en: "Neurology" },
    { id: "kardiyoloji", label_tr: "Kardiyoloji", label_en: "Cardiology" },
    { id: "ortopedi", label_tr: "Ortopedi", label_en: "Orthopedics" },
  ],
};

export const MOCK_RAG_RESPONSE = {
  complaint_tr: "başım zonkluyor",
  normalized_complaint_tr: "baş ağrısı",
  medical_term_tr: "Migren",
  symptom_terms_tr: ["baş ağrısı", "zonklama"],
  branch: "Nöroloji",
  icd10_candidate: "G43",
  icd10_is_valid: true,
  icd10_official_name: "Migraine",
  icd10_note: "",
  confidence: 0.87,
  reasoning: "Pulsatil baş ağrısı migren ile uyumlu.",
  evidence_ids_used: ["chunk_001"],
  retrieved_chunks: [
    {
      chunk_id: "chunk_001",
      text: "Migren baş ağrısı kaynakları...",
      source_dataset: "doktorsitesi-noroloji",
      source_url: null,
      source_title: "Migren nedir?",
      branch: "Nöroloji",
      score_bm25: 12.7,
      score_dense: 0.81,
      score_rrf: 0.0413,
    },
  ],
  mock_mode: false,
};

export const MOCK_DATASET_RESPONSE = {
  items: [
    {
      sample_id: "sample_001",
      complaint_tr: "başım zonkluyor",
      normalized_complaint_tr: "baş ağrısı",
      medical_term_tr: "Migren",
      symptom_terms_tr: ["baş ağrısı"],
      branch: "Nöroloji",
      icd10_candidate: "G43",
      snomed_candidate: null,
      source_dataset: "doktorsitesi-noroloji",
      source_url: null,
      source_title: "Migren nedir?",
      source_branch: "Nöroloji",
      source_chunk_id: "chunk_001",
      evidence_text: "Migren baş ağrısı...",
      generation_method: "llm_synthetic",
      label_source: "synthetic",
      confidence: 0.87,
      needs_review: false,
      review_reason: [],
      split: "train",
      created_at: "2026-05-14T12:34:56Z",
      version: "0.1.0",
    },
  ],
  page: 1,
  page_size: 25,
  total: 1,
  facets: {
    branch: [{ value: "Nöroloji", count: 1 }],
    source_dataset: [{ value: "doktorsitesi-noroloji", count: 1 }],
    label_source: [{ value: "synthetic", count: 1 }],
  },
};

export const MOCK_EVAL_SUMMARY = {
  generated_at: "2026-05-12T10:00:00Z",
  split: "test",
  baselines: [
    {
      name: "bm25",
      label_tr: "BM25 (sparse)",
      metrics: {
        "recall@1": 0.42,
        "recall@5": 0.71,
        mrr: 0.55,
      },
    },
    {
      name: "hybrid_rrf",
      label_tr: "Hybrid RRF (k=60)",
      metrics: {
        "recall@1": 0.58,
        "recall@5": 0.82,
        mrr: 0.68,
      },
    },
  ],
};

export const MOCK_BRANCH_DIST = {
  items: [
    { branch: "Nöroloji", count: 1820, share: 0.146 },
    { branch: "Kardiyoloji", count: 1540, share: 0.123 },
  ],
};

export const MOCK_CONFUSION_MATRIX = {
  baseline: "hybrid_rrf",
  branches: ["Nöroloji", "Kardiyoloji"],
  matrix: [
    [810, 0],
    [0, 720],
  ],
};

export const MOCK_ERROR_SAMPLES = { items: [] };

export const MOCK_JOB_CREATED = {
  job_id: "job_mock_001",
  kind: "validate",
  status: "queued",
  created_at: "2026-05-14T12:34:56Z",
};

export const MOCK_JOB_RUNNING = {
  items: [
    {
      job_id: "job_mock_001",
      kind: "validate",
      status: "running",
      progress: 0.5,
      params: { mock_llm: true },
      created_at: "2026-05-14T12:34:56Z",
      started_at: "2026-05-14T12:35:00Z",
      finished_at: null,
      exit_code: null,
      error: null,
    },
  ],
};

export const MOCK_JOB_SUCCEEDED = {
  items: [
    {
      job_id: "job_mock_001",
      kind: "validate",
      status: "succeeded",
      progress: 1,
      params: { mock_llm: true },
      created_at: "2026-05-14T12:34:56Z",
      started_at: "2026-05-14T12:35:00Z",
      finished_at: "2026-05-14T12:36:01Z",
      exit_code: 0,
      error: null,
    },
  ],
};

export async function setupMocks(page: Page) {
  // Health
  await page.route(`${API_BASE}/api/health`, (route) =>
    route.fulfill({ json: MOCK_HEALTH }),
  );

  // Stats
  await page.route(`${API_BASE}/api/meta/stats`, (route) =>
    route.fulfill({ json: MOCK_STATS }),
  );

  // Branches
  await page.route(`${API_BASE}/api/meta/branches`, (route) =>
    route.fulfill({ json: MOCK_BRANCHES }),
  );

  // RAG
  await page.route(`${API_BASE}/api/rag/query`, (route) =>
    route.fulfill({ json: MOCK_RAG_RESPONSE }),
  );

  // Dataset list (with glob for query params)
  await page.route(`${API_BASE}/api/dataset*`, (route) => {
    const url = new URL(route.request().url());
    const sampleId = url.pathname.split("/api/dataset/")[1];
    if (sampleId) {
      route.fulfill({ json: MOCK_DATASET_RESPONSE.items[0] });
    } else {
      route.fulfill({ json: MOCK_DATASET_RESPONSE });
    }
  });

  // Evaluation
  await page.route(`${API_BASE}/api/evaluation/summary`, (route) =>
    route.fulfill({ json: MOCK_EVAL_SUMMARY }),
  );
  await page.route(`${API_BASE}/api/evaluation/branch-distribution`, (route) =>
    route.fulfill({ json: MOCK_BRANCH_DIST }),
  );
  await page.route(`${API_BASE}/api/evaluation/confusion-matrix*`, (route) =>
    route.fulfill({ json: MOCK_CONFUSION_MATRIX }),
  );
  await page.route(`${API_BASE}/api/evaluation/error-samples*`, (route) =>
    route.fulfill({ json: MOCK_ERROR_SAMPLES }),
  );

  // Jobs
  await page.route(`${API_BASE}/api/jobs`, async (route) => {
    if (route.request().method() === "POST") {
      route.fulfill({ status: 202, json: MOCK_JOB_CREATED });
    } else {
      route.fulfill({ json: MOCK_JOB_RUNNING });
    }
  });

  await page.route(`${API_BASE}/api/jobs/job_mock_001`, (route) =>
    route.fulfill({
      json: { ...MOCK_JOB_SUCCEEDED.items[0], log_tail: "Validation done.\n", artifacts: [] },
    }),
  );

  await page.route(`${API_BASE}/api/jobs/job_mock_001/logs`, (route) => {
    const body = [
      'event: log\ndata: {"ts":"2026-05-14T12:35:00Z","level":"INFO","message":"Starting validate","progress":0}\n\n',
      'event: status\ndata: {"status":"running","progress":0.5}\n\n',
      'event: done\ndata: {"status":"succeeded","exit_code":0,"finished_at":"2026-05-14T12:36:01Z"}\n\n',
    ].join("");

    route.fulfill({
      status: 200,
      headers: { "Content-Type": "text/event-stream" },
      body,
    });
  });
}
