"use client";

import { AlertCircle, RefreshCw } from "lucide-react";
import { useTranslations } from "next-intl";
import { Button } from "@/components/ui/button";
import { Link } from "@/i18n/navigation";
import type { ApiError } from "@/lib/api/client";

interface ResultErrorProps {
  error: ApiError | Error | null;
  onRetry: () => void;
}

export function ResultError({ error, onRetry }: ResultErrorProps) {
  const t = useTranslations("chat");

  const isPipelineUnavailable =
    error instanceof Error &&
    "code" in error &&
    (error as ApiError).code === "pipeline_unavailable";

  return (
    <div className="flex flex-col items-center gap-4 rounded-xl border border-destructive/20 bg-destructive/5 py-10 px-6 text-center">
      <AlertCircle
        className="h-10 w-10 text-destructive"
        aria-hidden="true"
      />
      <div className="space-y-1">
        <h2 className="text-base font-semibold text-foreground">
          {isPipelineUnavailable
            ? t("error.pipelineUnavailable.title")
            : t("error.title")}
        </h2>
        <p className="text-sm text-muted-foreground max-w-sm">
          {isPipelineUnavailable
            ? t("error.pipelineUnavailable.body")
            : (error?.message ?? t("error.generic"))}
        </p>
      </div>
      {isPipelineUnavailable ? (
        <Link
          href="/admin"
          className="inline-flex items-center rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
        >
          {t("error.pipelineUnavailable.cta")}
        </Link>
      ) : (
        <Button
          variant="outline"
          size="sm"
          onClick={onRetry}
          className="gap-2"
        >
          <RefreshCw className="h-4 w-4" aria-hidden="true" />
          {t("error.retry")}
        </Button>
      )}
    </div>
  );
}
