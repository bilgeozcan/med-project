import { useTranslations } from "next-intl";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { EvalSummary } from "@/lib/schemas/evaluation";
import { cn } from "@/lib/utils";

const METRIC_KEYS = [
  "recall@1",
  "recall@5",
  "recall@10",
  "mrr",
  "ndcg@10",
] as const;

type MetricKey = (typeof METRIC_KEYS)[number];

const METRIC_I18N_MAP: Record<MetricKey, string> = {
  "recall@1": "recall1",
  "recall@5": "recall5",
  "recall@10": "recall10",
  mrr: "mrr",
  "ndcg@10": "ndcg10",
};

interface MetricsTableProps {
  summary: EvalSummary;
}

function getBestPerMetric(
  summary: EvalSummary,
): Record<MetricKey, number | undefined> {
  const best: Partial<Record<MetricKey, number>> = {};

  METRIC_KEYS.forEach((key) => {
    let bestVal: number | undefined;
    summary.baselines.forEach((b) => {
      const v = b.metrics[key];
      if (v !== undefined && (bestVal === undefined || v > bestVal)) {
        bestVal = v;
      }
    });
    if (bestVal !== undefined) {
      best[key] = bestVal;
    }
  });

  return best as Record<MetricKey, number | undefined>;
}

export function MetricsTable({ summary }: MetricsTableProps) {
  const t = useTranslations("evaluation");
  const bestPerMetric = getBestPerMetric(summary);

  // Only show columns where at least one baseline has data
  const presentMetrics = METRIC_KEYS.filter((key) =>
    summary.baselines.some((b) => b.metrics[key] !== undefined),
  );

  return (
    <div className="overflow-x-auto rounded-lg border border-border">
      <Table>
        <TableHeader>
          <TableRow>
            <TableHead className="w-40">
              {t("metricsTable.baseline")}
            </TableHead>
            {presentMetrics.map((key) => (
              <TableHead
                key={key}
                className="text-right font-mono text-xs tabular-nums"
              >
                {t(`metric.${METRIC_I18N_MAP[key]}`)}
              </TableHead>
            ))}
          </TableRow>
        </TableHeader>
        <TableBody>
          {summary.baselines.map((baseline) => (
            <TableRow key={baseline.name}>
              <TableCell className="font-medium">{baseline.label_tr}</TableCell>
              {presentMetrics.map((key) => {
                const value = baseline.metrics[key];
                const isBest =
                  value !== undefined && value === bestPerMetric[key];

                return (
                  <TableCell
                    key={key}
                    className={cn(
                      "text-right font-mono tabular-nums",
                      isBest && "font-semibold text-primary",
                    )}
                  >
                    {value !== undefined ? value.toFixed(3) : "—"}
                  </TableCell>
                );
              })}
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
