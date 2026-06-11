"use client";

import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { ConfidencePill } from "./confidence-pill";
import { IcdBadge } from "./icd-badge";
import { EvidenceList } from "./evidence-list";
import type { RagQueryResponse } from "@/lib/schemas/rag";
import { getHealth } from "@/lib/api/meta";

interface ResultCardProps {
  result: RagQueryResponse;
}

export function ResultCard({ result }: ResultCardProps) {
  const t = useTranslations("chat");
  const [modelInfo, setModelInfo] = useState<string | null>(null);

  useEffect(() => {
    getHealth()
      .then((h) => {
        if (!h.mock_llm) {
          setModelInfo(`${h.llm_provider} / ${h.llm_model}`);
        }
      })
      .catch(() => {});
  }, []);

  return (
    <div className="space-y-4">
      <Card>
        <CardHeader>
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <p className="mb-1 text-xs font-medium uppercase tracking-wide text-muted-foreground">
                {t("result.term")}
              </p>
              <h2 className="text-2xl font-semibold text-foreground leading-snug">
                {result.medical_term_tr}
              </h2>
            </div>
            <div className="flex items-center gap-2">
              {modelInfo && (
                <span className="rounded-full border px-2 py-0.5 text-xs text-muted-foreground">
                  {modelInfo}
                </span>
              )}
              {result.mock_mode && (
                <span className="rounded-full border border-yellow-500/30 bg-yellow-500/10 px-2 py-0.5 text-xs text-yellow-600">
                  Mock
                </span>
              )}
              <ConfidencePill value={result.confidence} />
            </div>
          </div>
        </CardHeader>

        <CardContent className="space-y-4">
          {/* Branch + ICD-10 row */}
          <div className="flex flex-wrap items-center gap-3">
            <div className="flex items-center gap-2">
              <span className="text-sm text-muted-foreground">
                {t("result.branch")}:
              </span>
              <span className="text-sm font-medium text-foreground">
                {result.branch}
              </span>
            </div>
            {result.icd10_candidate && (
              <div className="flex items-center gap-2">
                <span className="text-sm text-muted-foreground">
                  {t("result.icd10")}:
                </span>
                <IcdBadge
                  code={result.icd10_candidate}
                  isValid={result.icd10_is_valid}
                  officialName={result.icd10_official_name}
                  note={result.icd10_note}
                />
              </div>
            )}
          </div>

          {/* Symptom tags */}
          {result.symptom_terms_tr.length > 0 && (
            <div>
              <p className="mb-2 text-sm font-medium text-muted-foreground">
                {t("result.symptoms")}:
              </p>
              <div className="flex flex-wrap gap-2">
                {result.symptom_terms_tr.map((symptom) => (
                  <Badge key={symptom} variant="secondary">
                    {symptom}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {/* Normalized complaint */}
          {result.normalized_complaint_tr && (
            <div>
              <p className="mb-1 text-sm font-medium text-muted-foreground">
                {t("result.normalized")}:
              </p>
              <p className="text-sm italic text-muted-foreground">
                {result.normalized_complaint_tr}
              </p>
            </div>
          )}

          {/* Reasoning */}
          {result.reasoning && (
            <div>
              <p className="mb-1 text-sm font-medium text-muted-foreground">
                {t("result.reasoning")}:
              </p>
              <p className="text-sm text-foreground leading-relaxed">
                {result.reasoning}
              </p>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Evidence */}
      {result.retrieved_chunks.length > 0 && (
        <EvidenceList
          chunks={result.retrieved_chunks}
          evidenceIdsUsed={result.evidence_ids_used}
        />
      )}
    </div>
  );
}
