"use client";

import { useTranslations } from "next-intl";
import { RefreshCw, Loader2 } from "lucide-react";
import { useState } from "react";
import { toast } from "sonner";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { createJob } from "@/lib/api/jobs";
import type { EvalSummary } from "@/lib/schemas/evaluation";

interface MetaStripProps {
  summary: EvalSummary;
}

export function MetaStrip({ summary }: MetaStripProps) {
  const t = useTranslations("evaluation");
  const [isPending, setIsPending] = useState(false);

  const formattedDate = new Date(summary.generated_at).toLocaleDateString(
    undefined,
    { year: "numeric", month: "short", day: "numeric" },
  );

  async function handleRunAgain() {
    setIsPending(true);
    try {
      const job = await createJob({ kind: "evaluate", params: {} });
      toast.success(`Job ${job.job_id} queued. Follow progress in Admin.`);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Unknown error";
      toast.error(`Failed to start evaluation: ${message}`);
    } finally {
      setIsPending(false);
    }
  }

  return (
    <div className="flex flex-wrap items-center justify-between gap-2">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-sm text-muted-foreground">
          {t("meta.lastEvaluated", { date: formattedDate })}
        </span>
        <Badge variant="secondary">
          {t("meta.split")}: {summary.split}
        </Badge>
      </div>
      <Button
        variant="outline"
        size="sm"
        onClick={() => void handleRunAgain()}
        disabled={isPending}
        aria-label={t("meta.runAgain")}
        className="min-h-[44px]"
      >
        {isPending ? (
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
        ) : (
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
        )}
        <span className="ml-1.5">{t("meta.runAgain")}</span>
      </Button>
    </div>
  );
}
