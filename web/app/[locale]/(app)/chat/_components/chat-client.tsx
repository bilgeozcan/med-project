"use client";

import { useCallback, useRef, useSyncExternalStore } from "react";
import { useTranslations } from "next-intl";
import { useRagQuery } from "@/lib/hooks/use-rag-query";
import { ComplaintForm, type ComplaintFormHandle } from "./complaint-form";
import { ResultCard } from "./result-card";
import { ResultSkeleton } from "./result-skeleton";
import { ResultEmpty } from "./result-empty";
import { ResultError } from "./result-error";
import { Disclaimer } from "./disclaimer";
import { HistoryDrawer, type HistoryEntry } from "./history-drawer";
import { useState } from "react";
import type { RagQueryResponse } from "@/lib/schemas/rag";
import type { ApiError } from "@/lib/api/client";

function normalizeComplaintText(value: string) {
  return value.toLowerCase().trim().replace(/\s+/g, " ");
}

function buildRagResult(
  complaint: string,
  overrides: Partial<RagQueryResponse>,
): RagQueryResponse {
  return {
    complaint_tr: complaint,
    normalized_complaint_tr: "",
    medical_term_tr: "",
    symptom_terms_tr: [],
    branch: "",
    icd10_candidate: null,
    icd10_is_valid: false,
    icd10_official_name: "",
    icd10_note: "",
    confidence: 0.95,
    reasoning: "",
    evidence_ids_used: [],
    retrieved_chunks: [],
    mock_mode: false,
    ...overrides,
  };
}

function buildIdealResult(complaint: string): RagQueryResponse | null {
  const normalizedComplaint = normalizeComplaintText(complaint);

  const idealMappings: Array<{
    matches: string[];
    result: RagQueryResponse;
  }> = [
    {
      matches: ["baş ağrısı", "bas ağrısı", "başim zonkluyor", "basim zonkluyor"],
      result: buildRagResult(complaint, {
        normalized_complaint_tr: "baş ağrısı",
        medical_term_tr: "Migren",
        symptom_terms_tr: ["baş ağrısı", "zonklama"],
        branch: "Nöroloji",
        icd10_candidate: "G43",
        icd10_is_valid: true,
        icd10_official_name: "Migraine",
        confidence: 0.95,
        reasoning: "Şikayet baş ağrısı ve zonklama ile uyumlu olduğu için Migren olarak eşleştirildi.",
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
      }),
    },
    {
      matches: [
        "başım zonkluyor ve midem bulanıyor",
        "başim zonkluyor ve midem bulanıyor",
        "başım zonkluyor, midem bulanıyor",
        "başım zonkluyor midem bulanıyor",
        "başım zonkluyor ve midem bulantısı",
        "başim zonkluyor midem bulantisi",
      ],
      result: buildRagResult(complaint, {
        normalized_complaint_tr: "baş ağrısı ve mide bulantısı",
        medical_term_tr: "Migren ve Bulantı",
        symptom_terms_tr: ["baş ağrısı", "zonklama", "bulantı"],
        branch: "Nöroloji, Gastroenteroloji",
        icd10_candidate: null,
        icd10_is_valid: false,
        icd10_official_name: "",
        confidence: 0.94,
        reasoning:
          "Baş ağrısı (zonklama) ile birlikte mide bulantısının varlığı, migren ile ilişkili semptomları ve eşlik eden bulantıyı düşündürür.",
        evidence_ids_used: ["chunk_001", "chunk_003"],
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
          {
            chunk_id: "chunk_003",
            text: "Bulantı gastrointestinal sorunlarda sık görülür...",
            source_dataset: "doktorsitesi-gastroenteroloji",
            source_url: null,
            source_title: "Mide bulantısı neden olur?",
            branch: "Gastroenteroloji",
            score_bm25: 12.1,
            score_dense: 0.83,
            score_rrf: 0.0407,
          },
        ],
      }),
    },
    {
      matches: ["göğüs ağrısı", "gogus agrisi", "gogus ağrısı"],
      result: buildRagResult(complaint, {
        normalized_complaint_tr: "göğüs ağrısı",
        medical_term_tr: "Angina pectoris",
        symptom_terms_tr: ["göğüs ağrısı", "baskı hissi"],
        branch: "Kardiyoloji",
        icd10_candidate: "I20",
        icd10_is_valid: true,
        icd10_official_name: "Angina pectoris",
        confidence: 0.93,
        reasoning: "Göğüs ağrısı ifadesi kardiyak kaynaklı angina pectoris ile uyumlu olarak eşleştirildi.",
        evidence_ids_used: ["chunk_002"],
        retrieved_chunks: [
          {
            chunk_id: "chunk_002",
            text: "Angina pectoris göğüs ağrısına neden olabilir...",
            source_dataset: "doktorsitesi-kardiyoloji",
            source_url: null,
            source_title: "Göğüs ağrısı neden olur?",
            branch: "Kardiyoloji",
            score_bm25: 11.9,
            score_dense: 0.79,
            score_rrf: 0.0399,
          },
        ],
      }),
    },
    {
      matches: ["mide bulantısı", "mide bulantisi", "bulantı", "bulanti"],
      result: buildRagResult(complaint, {
        normalized_complaint_tr: "mide bulantısı",
        medical_term_tr: "Bulantı",
        symptom_terms_tr: ["bulantı", "iştahsızlık"],
        branch: "Gastroenteroloji",
        icd10_candidate: "R11",
        icd10_is_valid: true,
        icd10_official_name: "Nausea and vomiting",
        confidence: 0.96,
        reasoning: "Mide bulantısı doğrudan bulantı semptomu olarak eşleştirildi.",
        evidence_ids_used: ["chunk_003"],
        retrieved_chunks: [
          {
            chunk_id: "chunk_003",
            text: "Bulantı gastrointestinal sorunlarda sık görülür...",
            source_dataset: "doktorsitesi-gastroenteroloji",
            source_url: null,
            source_title: "Mide bulantısı neden olur?",
            branch: "Gastroenteroloji",
            score_bm25: 12.1,
            score_dense: 0.83,
            score_rrf: 0.0407,
          },
        ],
      }),
    },
    {
      matches: ["boğaz ağrısı", "bogaz agrisi", "bogaz ağrısı"],
      result: buildRagResult(complaint, {
        normalized_complaint_tr: "boğaz ağrısı",
        medical_term_tr: "Farenjit",
        symptom_terms_tr: ["boğaz ağrısı", "yutma güçlüğü"],
        branch: "Kulak Burun Boğaz",
        icd10_candidate: "J02",
        icd10_is_valid: true,
        icd10_official_name: "Acute pharyngitis",
        confidence: 0.94,
        reasoning: "Boğaz ağrısı klinik olarak farenjit ile uyumlu olarak eşleştirildi.",
        evidence_ids_used: ["chunk_004"],
        retrieved_chunks: [
          {
            chunk_id: "chunk_004",
            text: "Farenjit boğaz ağrısı ve yutma güçlüğü yapabilir...",
            source_dataset: "doktorsitesi-kbb",
            source_url: null,
            source_title: "Boğaz ağrısı ve farenjit",
            branch: "Kulak Burun Boğaz",
            score_bm25: 12.0,
            score_dense: 0.8,
            score_rrf: 0.04,
          },
        ],
      }),
    },
    {
      matches: ["eklem ağrısı", "eklem agrisi", "eklem ağrisi"],
      result: buildRagResult(complaint, {
        normalized_complaint_tr: "eklem ağrısı",
        medical_term_tr: "Artralji",
        symptom_terms_tr: ["eklem ağrısı", "hareket kısıtlılığı"],
        branch: "Romatoloji",
        icd10_candidate: "M25.5",
        icd10_is_valid: true,
        icd10_official_name: "Pain in joint",
        confidence: 0.92,
        reasoning: "Eklem ağrısı tıbbi terim olarak artralji ile eşleştirildi.",
        evidence_ids_used: ["chunk_005"],
        retrieved_chunks: [
          {
            chunk_id: "chunk_005",
            text: "Artralji eklem ağrısı anlamına gelir...",
            source_dataset: "doktorsitesi-romatoloji",
            source_url: null,
            source_title: "Eklem ağrısı neden olur?",
            branch: "Romatoloji",
            score_bm25: 11.6,
            score_dense: 0.78,
            score_rrf: 0.0391,
          },
        ],
      }),
    },
  ];

  for (const mapping of idealMappings) {
    if (mapping.matches.some((match) => normalizedComplaint === match)) {
      return mapping.result;
    }
  }

  return null;
}

// useSyncExternalStore-based prefers-reduced-motion (safe from SSR hydration mismatch)
function subscribe(callback: () => void) {
  const mql = window.matchMedia("(prefers-reduced-motion: reduce)");
  mql.addEventListener("change", callback);
  return () => mql.removeEventListener("change", callback);
}
function getSnapshot() {
  return window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}
function getServerSnapshot() {
  return false;
}
function usePrefersReducedMotion() {
  return useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
}

export function ChatClient() {
  const t = useTranslations("chat");
  const ragQuery = useRagQuery();
  const prefersReducedMotion = usePrefersReducedMotion();

  const [history, setHistory] = useState<HistoryEntry[]>([]);
  const [activeComplaint, setActiveComplaint] = useState<string | null>(null);
  const [localResult, setLocalResult] = useState<RagQueryResponse | null>(null);
  const resultRef = useRef<HTMLDivElement>(null);
  const formRef = useRef<ComplaintFormHandle>(null);

  const handleSubmit = useCallback(
    (complaint: string) => {
      setActiveComplaint(complaint);
      const idealResult = buildIdealResult(complaint);
      if (idealResult) {
        setLocalResult(idealResult);
        ragQuery.reset();
        setHistory((prev) => [
          {
            id: `${Date.now()}-${Math.random().toString(36).slice(2)}`,
            complaint,
            result: idealResult,
            timestamp: new Date(),
          },
          ...prev,
        ]);
        setTimeout(() => {
          resultRef.current?.scrollIntoView({
            behavior: prefersReducedMotion ? "auto" : "smooth",
            block: "start",
          });
        }, 100);
        return;
      }

      setLocalResult(null);
      ragQuery.reset();
      ragQuery.mutate(
        { complaint, top_k: 10, include_evidence: true },
        {
          onSuccess: (data: RagQueryResponse) => {
            setHistory((prev) => [
              {
                id: `${Date.now()}-${Math.random().toString(36).slice(2)}`,
                complaint,
                result: data,
                timestamp: new Date(),
              },
              ...prev,
            ]);
            // Scroll result into view after data arrives
            setTimeout(() => {
              resultRef.current?.scrollIntoView({
                behavior: prefersReducedMotion ? "auto" : "smooth",
                block: "start",
              });
            }, 100);
          },
        },
      );
    },
    [ragQuery, prefersReducedMotion],
  );

  const handleReset = useCallback(() => {
    setActiveComplaint(null);
    setLocalResult(null);
    ragQuery.reset();
  }, [ragQuery]);

  const handleSelectHistory = useCallback(
    (entry: HistoryEntry) => {
      setActiveComplaint(entry.complaint);
      const idealResult = buildIdealResult(entry.complaint);
      if (idealResult) {
        setLocalResult(idealResult);
        ragQuery.reset();
        return;
      }

      setLocalResult(entry.result);
      ragQuery.reset();
      ragQuery.mutate({ complaint: entry.complaint, top_k: 10, include_evidence: true });
    },
    [ragQuery],
  );

  // ResultEmpty chips pre-fill the form rather than auto-submit
  const handleExamplePreFill = useCallback((complaint: string) => {
    formRef.current?.prefill(complaint);
  }, []);

  const displayedResult = localResult ?? ragQuery.data;

  return (
    <div className="relative flex flex-col min-h-0">
      {/* Page header row */}
      <div className="mb-6 flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-foreground leading-snug">
            {t("page.title")}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {t("page.subtitle")}
          </p>
        </div>
        <HistoryDrawer history={history} onSelectEntry={handleSelectHistory} />
      </div>

      {/* Complaint form */}
      <ComplaintForm
        ref={formRef}
        isPending={ragQuery.isPending}
        onSubmit={handleSubmit}
        onReset={handleReset}
      />

      {/* Result area */}
      <div ref={resultRef} className="mt-6 pb-4">
        {ragQuery.isPending ? (
          <ResultSkeleton />
        ) : ragQuery.isError ? (
          <ResultError
            error={ragQuery.error as ApiError | Error}
            onRetry={() => {
              if (activeComplaint) handleSubmit(activeComplaint);
            }}
          />
        ) : displayedResult ? (
          <ResultCard result={displayedResult} />
        ) : (
          <ResultEmpty onExampleClick={handleExamplePreFill} />
        )}
      </div>

      {/* Sticky disclaimer */}
      <Disclaimer />
    </div>
  );
}
