"use client";

import { useCallback, useRef } from "react";
import { useTranslations } from "next-intl";
import { TableRow, TableCell } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";
import type { MedCallExample } from "@/lib/schemas/example";

interface DatasetRowProps {
  example: MedCallExample;
  index: number;
  onClick: (example: MedCallExample, rowEl: HTMLTableRowElement) => void;
}

function ConfidenceCell({ confidence }: { confidence: number }) {
  const t = useTranslations("dataset.confidence");
  const label =
    confidence >= 0.8
      ? t("high")
      : confidence >= 0.5
        ? t("mid")
        : t("low");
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

function LabelBadge({ labelSource }: { labelSource: MedCallExample["label_source"] }) {
  const t = useTranslations("dataset.labelSource");
  const labelMap: Record<MedCallExample["label_source"], string> = {
    synthetic: t("synthetic"),
    weak_label: t("weakLabel"),
    expert_verified: t("expertVerified"),
    manual: t("manual"),
  };
  return (
    <Badge variant="outline" className="text-xs">
      {labelMap[labelSource]}
    </Badge>
  );
}

export function DatasetRow({ example, index, onClick }: DatasetRowProps) {
  const t = useTranslations("dataset");
  const rowRef = useRef<HTMLTableRowElement>(null);

  const handleClick = useCallback(() => {
    if (rowRef.current) {
      onClick(example, rowRef.current);
    }
  }, [example, onClick]);

  const handleKeyDown = useCallback(
    (e: React.KeyboardEvent<HTMLTableRowElement>) => {
      if (e.key === "Enter" || e.key === " ") {
        e.preventDefault();
        handleClick();
      }
    },
    [handleClick],
  );

  const createdAt = (() => {
    try {
      return new Intl.DateTimeFormat("tr-TR", {
        year: "numeric",
        month: "2-digit",
        day: "2-digit",
      }).format(new Date(example.created_at));
    } catch {
      return example.created_at.slice(0, 10);
    }
  })();

  return (
    <TableRow
      ref={rowRef}
      role="row"
      tabIndex={0}
      onClick={handleClick}
      onKeyDown={handleKeyDown}
      className="cursor-pointer transition-colors hover:bg-muted/50 focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-ring focus-visible:outline-none"
      aria-label={`${t("table.col.complaint")}: ${example.complaint_tr}`}
    >
      {/* # index */}
      <TableCell className="text-muted-foreground hidden w-10 tabular-nums sm:table-cell">
        {index}
      </TableCell>

      {/* Complaint */}
      <TableCell className="max-w-[28ch]">
        <Tooltip>
          <TooltipTrigger className="block w-full truncate text-left text-sm">
            {example.complaint_tr}
          </TooltipTrigger>
          <TooltipContent side="top" className="max-w-xs">
            <p className="text-xs">{example.complaint_tr}</p>
          </TooltipContent>
        </Tooltip>
      </TableCell>

      {/* Medical term */}
      <TableCell className="max-w-[16ch] truncate text-sm">
        {example.medical_term_tr}
      </TableCell>

      {/* Branch */}
      <TableCell>
        <Badge variant="secondary" className="text-xs">
          {example.branch}
        </Badge>
      </TableCell>

      {/* ICD-10 — hidden below md */}
      <TableCell className="hidden font-mono text-xs md:table-cell">
        {example.icd10_candidate ?? "—"}
      </TableCell>

      {/* Confidence */}
      <TableCell>
        <ConfidenceCell confidence={example.confidence} />
      </TableCell>

      {/* Label source — hidden below lg */}
      <TableCell className="hidden lg:table-cell">
        <LabelBadge labelSource={example.label_source} />
      </TableCell>

      {/* Created at — hidden below lg */}
      <TableCell className="text-muted-foreground hidden tabular-nums text-xs lg:table-cell">
        {createdAt}
      </TableCell>
    </TableRow>
  );
}
