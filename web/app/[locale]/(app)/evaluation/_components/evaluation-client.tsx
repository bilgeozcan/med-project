"use client";

import { useTranslations } from "next-intl";
import {
  Tabs,
  TabsContent,
  TabsList,
  TabsTrigger,
} from "@/components/ui/tabs";
import { MetaStrip } from "./meta-strip";
import { BaselineGrid } from "./baseline-grid";
import { MetricsTable } from "./metrics-table";
import { BranchDistributionChart } from "./branch-distribution-chart";
import { ConfusionMatrixSection } from "./confusion-matrix";
import { ErrorSamplesTable } from "./error-samples-table";
import type { EvalSummary } from "@/lib/schemas/evaluation";

interface EvaluationClientProps {
  summary: EvalSummary;
}

export function EvaluationClient({ summary }: EvaluationClientProps) {
  const t = useTranslations("evaluation");

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
        <div>
          <h1 className="text-2xl font-semibold leading-snug text-foreground">
            {t("page.title")}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {t("page.subtitle", { count: summary.baselines.length })}
          </p>
        </div>
        <MetaStrip summary={summary} />
      </div>

      {/* Baseline cards */}
      <BaselineGrid summary={summary} />

      {/* Tabs for detailed views — lazy-loaded */}
      <Tabs defaultValue="metrics">
        <TabsList className="h-auto w-full flex-wrap sm:w-auto">
          <TabsTrigger value="metrics">{t("tabs.metrics")}</TabsTrigger>
          <TabsTrigger value="branchDist">{t("tabs.branchDist")}</TabsTrigger>
          <TabsTrigger value="confusion">{t("tabs.confusion")}</TabsTrigger>
          <TabsTrigger value="errors">{t("tabs.errors")}</TabsTrigger>
        </TabsList>

        <TabsContent value="metrics" className="mt-4">
          <MetricsTable summary={summary} />
        </TabsContent>

        <TabsContent value="branchDist" className="mt-4">
          <BranchDistributionChart />
        </TabsContent>

        <TabsContent value="confusion" className="mt-4">
          <ConfusionMatrixSection summary={summary} />
        </TabsContent>

        <TabsContent value="errors" className="mt-4">
          <ErrorSamplesTable summary={summary} />
        </TabsContent>
      </Tabs>
    </div>
  );
}
