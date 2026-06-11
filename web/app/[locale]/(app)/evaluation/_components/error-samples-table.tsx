"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { useQuery } from "@tanstack/react-query";
import { ExternalLink, AlertCircle } from "lucide-react";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertTitle, AlertDescription } from "@/components/ui/alert";
import { Link } from "@/i18n/navigation";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import { getErrorSamples } from "@/lib/api/evaluation";
import { ChartSkeleton } from "./chart-skeleton";
import type { EvalSummary } from "@/lib/schemas/evaluation";

interface ErrorSamplesTableProps {
  summary: EvalSummary;
}

// Confidence badge uses design system token classes
function ConfidenceBadge({ value }: { value: number }) {
  const t = useTranslations("dataset.confidence");

  if (value >= 0.8) {
    return (
      <Badge
        className="bg-[hsl(var(--confidence-high)/0.15)] text-[hsl(var(--confidence-high))]"
        variant="outline"
      >
        {t("high")} · {value.toFixed(2)}
      </Badge>
    );
  }
  if (value >= 0.5) {
    return (
      <Badge
        className="bg-[hsl(var(--confidence-mid)/0.15)] text-[hsl(var(--confidence-mid))]"
        variant="outline"
      >
        {t("mid")} · {value.toFixed(2)}
      </Badge>
    );
  }
  return (
    <Badge
      className="bg-[hsl(var(--confidence-low)/0.15)] text-[hsl(var(--confidence-low))]"
      variant="outline"
    >
      {t("low")} · {value.toFixed(2)}
    </Badge>
  );
}

export function ErrorSamplesTable({ summary }: ErrorSamplesTableProps) {
  const t = useTranslations("evaluation");
  const [selectedBaseline] = useState(
    summary.baselines[0]?.name ?? "hybrid_rrf",
  );

  const { data, isPending, isError } = useQuery({
    queryKey: ["evaluation", "error-samples", selectedBaseline],
    queryFn: () => getErrorSamples({ baseline: selectedBaseline, limit: 20 }),
    staleTime: 30_000,
  });

  if (isPending) {
    return <ChartSkeleton height={300} />;
  }

  if (isError) {
    return (
      <Alert variant="destructive">
        <AlertCircle className="h-4 w-4" aria-hidden="true" />
        <AlertTitle>{t("error.title")}</AlertTitle>
        <AlertDescription>{t("errors.noErrors")}</AlertDescription>
      </Alert>
    );
  }

  if (!data || data.items.length === 0) {
    return (
      <div className="flex flex-col items-center gap-3 rounded-lg border border-border bg-muted/30 px-6 py-12 text-center">
        <AlertCircle
          className="h-8 w-8 text-muted-foreground"
          aria-hidden="true"
        />
        <div className="space-y-1">
          <p className="text-sm font-medium text-foreground">
            {t("errors.noErrors")}
          </p>
          <p className="text-sm text-muted-foreground">
            {t("errors.noErrorsHelper")}
          </p>
        </div>
      </div>
    );
  }

  // Sort by confidence desc (high-confidence errors are most interesting)
  const sorted = [...data.items].sort((a, b) => b.confidence - a.confidence);

  return (
    <div className="overflow-x-auto rounded-lg border border-border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="w-64">
              {t("errors.col.complaint")}
            </TableHead>
            <TableHead>{t("errors.col.trueBranch")}</TableHead>
            <TableHead>{t("errors.col.predBranch")}</TableHead>
            <TableHead>{t("errors.col.confidence")}</TableHead>
            <TableHead>{t("errors.col.action")}</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {sorted.map((sample) => (
            <TableRow key={sample.sample_id}>
              <TableCell
                className="max-w-[16rem] truncate text-sm"
                title={sample.complaint_tr}
              >
                {sample.complaint_tr}
              </TableCell>
              <TableCell className="text-sm">{sample.branch}</TableCell>
              <TableCell className="text-sm text-destructive">
                {sample.predicted_branch}
              </TableCell>
              <TableCell>
                <ConfidenceBadge value={sample.confidence} />
              </TableCell>
              <TableCell>
                <Link
                  href={`/dataset?sample_id=${encodeURIComponent(sample.sample_id)}`}
                  className={cn(
                    buttonVariants({ variant: "ghost", size: "sm" }),
                    "gap-1",
                  )}
                >
                  <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
                  {t("errors.viewDetails")}
                </Link>
              </TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
