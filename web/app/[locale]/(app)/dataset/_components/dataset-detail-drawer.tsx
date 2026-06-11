"use client";

import { useCallback } from "react";
import { Copy, ExternalLink } from "lucide-react";
import { useTranslations } from "next-intl";
import { toast } from "sonner";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
} from "@/components/ui/sheet";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Badge } from "@/components/ui/badge";
import { cn } from "@/lib/utils";
import type { MedCallExample } from "@/lib/schemas/example";

interface DatasetDetailDrawerProps {
  example: MedCallExample | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
}

function ConfidencePill({
  confidence,
  high,
  mid,
  low,
}: {
  confidence: number;
  high: string;
  mid: string;
  low: string;
}) {
  const label =
    confidence >= 0.8 ? high : confidence >= 0.5 ? mid : low;
  const colorClass =
    confidence >= 0.8
      ? "bg-[hsl(var(--confidence-high))]/15 text-[hsl(var(--confidence-high))]"
      : confidence >= 0.5
        ? "bg-[hsl(var(--confidence-mid))]/15 text-[hsl(var(--confidence-mid))]"
        : "bg-[hsl(var(--confidence-low))]/15 text-[hsl(var(--confidence-low))]";

  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2 py-0.5 text-xs font-medium tabular-nums",
        colorClass,
      )}
    >
      {label} · {confidence.toFixed(2)}
    </span>
  );
}

interface FieldRowProps {
  label: string;
  children: React.ReactNode;
}

function FieldRow({ label, children }: FieldRowProps) {
  return (
    <div className="grid grid-cols-[10rem_1fr] items-start gap-2 py-2">
      <dt className="text-muted-foreground shrink-0 text-xs font-medium pt-0.5">
        {label}
      </dt>
      <dd className="text-foreground min-w-0 break-words text-sm">{children}</dd>
    </div>
  );
}

function CopyButton({ value, copiedLabel }: { value: string; copiedLabel: string }) {
  const handleCopy = useCallback(async () => {
    try {
      await navigator.clipboard.writeText(value);
      toast.success(copiedLabel);
    } catch {
      // Clipboard unavailable in non-secure context
    }
  }, [value, copiedLabel]);

  return (
    <button
      type="button"
      onClick={handleCopy}
      className="text-muted-foreground hover:text-foreground focus-visible:ring-ring/50 ml-1 inline-flex items-center rounded focus-visible:ring-2 focus-visible:outline-none"
      aria-label={`Kopyala: ${value}`}
    >
      <Copy className="h-3 w-3" aria-hidden="true" />
    </button>
  );
}

export function DatasetDetailDrawer({
  example,
  open,
  onOpenChange,
}: DatasetDetailDrawerProps) {
  const t = useTranslations("dataset");

  const f = (key: string) =>
    t(`drawer.fields.${key}` as Parameters<typeof t>[0]);

  if (!example) return null;

  const createdAt = (() => {
    try {
      return new Intl.DateTimeFormat("tr-TR", {
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
        hour: "2-digit",
        minute: "2-digit",
      }).format(new Date(example.created_at));
    } catch {
      return example.created_at;
    }
  })();

  const copiedLabel = t("drawer.copied");

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        side="right"
        className="flex w-full flex-col sm:max-w-xl p-0"
      >
        <SheetHeader className="border-b px-6 py-4 flex-shrink-0">
          <SheetTitle>{t("drawer.title")}</SheetTitle>
          <SheetDescription className="font-mono text-xs">
            {example.sample_id}
          </SheetDescription>
        </SheetHeader>

        <ScrollArea className="flex-1">
          <dl className="px-6 pb-6 divide-y divide-border">
            {/* Sample ID */}
            <FieldRow label={f("sampleId")}>
              <span className="font-mono text-xs">{example.sample_id}</span>
              <CopyButton value={example.sample_id} copiedLabel={copiedLabel} />
            </FieldRow>

            {/* Created at */}
            <FieldRow label={f("createdAt")}>
              <span className="tabular-nums">{createdAt}</span>
            </FieldRow>

            {/* Split */}
            <FieldRow label={f("split")}>
              <Badge variant="outline" className="text-xs">
                {example.split}
              </Badge>
            </FieldRow>

            {/* Branch */}
            <FieldRow label={f("branch")}>
              <Badge variant="secondary" className="text-xs">
                {example.branch}
              </Badge>
            </FieldRow>

            {/* Medical term */}
            <FieldRow label={f("medicalTerm")}>
              <span className="font-medium">{example.medical_term_tr}</span>
            </FieldRow>

            {/* ICD-10 */}
            <FieldRow label={f("icd10")}>
              {example.icd10_candidate ? (
                <span className="flex items-center gap-1">
                  <span className="font-mono text-xs">{example.icd10_candidate}</span>
                  <CopyButton
                    value={example.icd10_candidate}
                    copiedLabel={copiedLabel}
                  />
                </span>
              ) : (
                <span className="text-muted-foreground text-xs">{f("none")}</span>
              )}
            </FieldRow>

            {/* SNOMED */}
            <FieldRow label={f("snomed")}>
              {example.snomed_candidate ? (
                <span className="font-mono text-xs">{example.snomed_candidate}</span>
              ) : (
                <span className="text-muted-foreground text-xs">{f("none")}</span>
              )}
            </FieldRow>

            {/* Complaint (TR) */}
            <FieldRow label={f("complaintTr")}>
              <span>{example.complaint_tr}</span>
            </FieldRow>

            {/* Normalized complaint */}
            <FieldRow label={f("normalizedComplaint")}>
              <span>{example.normalized_complaint_tr}</span>
            </FieldRow>

            {/* Symptoms */}
            <FieldRow label={f("symptoms")}>
              {example.symptom_terms_tr.length > 0 ? (
                <span>{example.symptom_terms_tr.join(" · ")}</span>
              ) : (
                <span className="text-muted-foreground text-xs">{f("none")}</span>
              )}
            </FieldRow>

            {/* Confidence */}
            <FieldRow label={f("confidence")}>
              <ConfidencePill
                confidence={example.confidence}
                high={t("confidence.high")}
                mid={t("confidence.mid")}
                low={t("confidence.low")}
              />
            </FieldRow>

            {/* Label source */}
            <FieldRow label={f("labelSource")}>
              <span className="capitalize">{example.label_source.replace("_", " ")}</span>
            </FieldRow>

            {/* Generation method */}
            <FieldRow label={f("generationMethod")}>
              <span className="capitalize">
                {example.generation_method.replace("_", " ")}
              </span>
            </FieldRow>

            {/* Source dataset */}
            <FieldRow label={f("sourceDataset")}>
              <span className="font-mono text-xs">{example.source_dataset}</span>
            </FieldRow>

            {/* Source URL */}
            <FieldRow label={f("sourceUrl")}>
              {example.source_url ? (
                <a
                  href={example.source_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-primary inline-flex items-center gap-1 text-xs hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
                >
                  <span className="truncate max-w-[20ch]">{example.source_url}</span>
                  <ExternalLink className="h-3 w-3 shrink-0" aria-hidden="true" />
                </a>
              ) : (
                <span className="text-muted-foreground text-xs">{f("none")}</span>
              )}
            </FieldRow>

            {/* Source title */}
            <FieldRow label={f("sourceTitle")}>
              {example.source_title ?? (
                <span className="text-muted-foreground text-xs">{f("none")}</span>
              )}
            </FieldRow>

            {/* Source chunk ID */}
            <FieldRow label={f("sourceChunkId")}>
              <span className="font-mono text-xs">{example.source_chunk_id}</span>
              <CopyButton
                value={example.source_chunk_id}
                copiedLabel={copiedLabel}
              />
            </FieldRow>

            {/* Evidence text */}
            <FieldRow label={f("evidenceText")}>
              <div className="bg-muted/50 max-h-72 overflow-y-auto rounded-md p-2 text-xs leading-relaxed">
                {example.evidence_text}
              </div>
            </FieldRow>

            {/* Needs review */}
            <FieldRow label={f("needsReview")}>
              <span
                className={cn(
                  "text-xs font-medium",
                  example.needs_review
                    ? "text-[hsl(var(--warning))]"
                    : "text-[hsl(var(--success))]",
                )}
              >
                {example.needs_review ? "Evet" : "Hayır"}
              </span>
            </FieldRow>

            {/* Review reasons */}
            {example.needs_review && example.review_reason.length > 0 && (
              <FieldRow label={f("reviewReasons")}>
                <ul className="list-disc list-inside space-y-0.5 text-xs">
                  {example.review_reason.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              </FieldRow>
            )}

            {/* Version */}
            <FieldRow label={f("version")}>
              <span className="font-mono text-xs">{example.version}</span>
            </FieldRow>
          </dl>
        </ScrollArea>
      </SheetContent>
    </Sheet>
  );
}
