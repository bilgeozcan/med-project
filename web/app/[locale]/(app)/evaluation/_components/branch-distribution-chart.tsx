"use client";

import { useSyncExternalStore } from "react";
import { useTranslations } from "next-intl";
import {
  Bar,
  BarChart,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from "recharts";
import { useQuery } from "@tanstack/react-query";
import { Database } from "lucide-react";
import { getBranchDistribution } from "@/lib/api/evaluation";
import { ChartSkeleton } from "./chart-skeleton";

function subscribe(callback: () => void) {
  const mql = window.matchMedia("(prefers-reduced-motion: reduce)");
  mql.addEventListener("change", callback);
  return () => mql.removeEventListener("change", callback);
}

function useReducedMotion(): boolean {
  return useSyncExternalStore(
    subscribe,
    () => window.matchMedia("(prefers-reduced-motion: reduce)").matches,
    () => false, // server snapshot
  );
}

export function BranchDistributionChart() {
  const t = useTranslations("evaluation");
  const reducedMotion = useReducedMotion();

  const { data, isPending, isError } = useQuery({
    queryKey: ["evaluation", "branch-distribution"],
    queryFn: getBranchDistribution,
    staleTime: 30_000,
  });

  if (isPending) {
    return <ChartSkeleton height={420} />;
  }

  if (isError || !data) {
    return (
      <div className="flex flex-col items-center gap-3 rounded-lg border border-border bg-muted/30 py-12 text-center">
        <Database className="h-8 w-8 text-muted-foreground" aria-hidden="true" />
        <p className="text-sm text-muted-foreground">{t("error.title")}</p>
      </div>
    );
  }

  if (data.items.length === 0) {
    return (
      <div className="flex flex-col items-center gap-3 rounded-lg border border-border bg-muted/30 py-12 text-center">
        <Database className="h-8 w-8 text-muted-foreground" aria-hidden="true" />
        <p className="text-sm text-muted-foreground">{t("branchDist.empty")}</p>
      </div>
    );
  }

  // Sort descending by count
  const sorted = [...data.items].sort((a, b) => b.count - a.count);
  // 24px per row for auto-scaling
  const chartHeight = Math.max(300, sorted.length * 28);

  return (
    <div>
      <h3 className="mb-4 text-base font-semibold text-foreground">
        {t("branchDist.title")}
      </h3>
      <div style={{ height: chartHeight }}>
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={sorted}
            layout="vertical"
            margin={{ top: 4, right: 32, bottom: 4, left: 0 }}
          >
            <CartesianGrid
              strokeDasharray="3 3"
              stroke="hsl(var(--border))"
              horizontal={false}
            />
            <XAxis
              type="number"
              stroke="hsl(var(--muted-foreground))"
              tick={{ fontSize: 12, fill: "hsl(var(--muted-foreground))" }}
              label={{
                value: t("branchDist.xAxisLabel"),
                position: "insideBottomRight",
                offset: -8,
                style: {
                  fontSize: 11,
                  fill: "hsl(var(--muted-foreground))",
                },
              }}
            />
            <YAxis
              type="category"
              dataKey="branch"
              width={130}
              stroke="hsl(var(--muted-foreground))"
              tick={{ fontSize: 12, fill: "hsl(var(--muted-foreground))" }}
            />
            <Tooltip
              cursor={{ fill: "hsl(var(--primary)/0.08)" }}
              contentStyle={{
                background: "hsl(var(--background))",
                border: "1px solid hsl(var(--border))",
                borderRadius: "var(--radius)",
                fontSize: 12,
              }}
              formatter={(value) => [
                typeof value === "number" ? value.toLocaleString() : String(value ?? ""),
                t("branchDist.xAxisLabel"),
              ]}
            />
            <Bar
              dataKey="count"
              fill="hsl(var(--primary))"
              radius={[0, 3, 3, 0]}
              isAnimationActive={!reducedMotion}
              maxBarSize={20}
            />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
