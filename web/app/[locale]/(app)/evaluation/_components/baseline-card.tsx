import { useTranslations } from "next-intl";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Baseline } from "@/lib/schemas/evaluation";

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

interface BaselineCardProps {
  baseline: Baseline;
  isBest: boolean;
}

function MetricRow({
  label,
  value,
}: {
  label: string;
  value: number | undefined;
}) {
  const displayValue =
    value !== undefined ? value.toFixed(2) : "—"; // em-dash for missing values

  return (
    <div className="flex items-center gap-3">
      <span className="w-24 flex-none text-sm text-muted-foreground">
        {label}
      </span>
      <span className="w-10 flex-none font-mono text-sm tabular-nums text-foreground">
        {displayValue}
      </span>
      {value !== undefined ? (
        <div
          className="h-1 flex-1 overflow-hidden rounded-full bg-primary/15"
          aria-hidden="true"
        >
          <div
            className="h-full rounded-full bg-primary transition-[width] duration-300 motion-safe:duration-300"
            style={{ width: `${Math.min(value * 100, 100)}%` }}
          />
        </div>
      ) : (
        <div className="h-1 flex-1 rounded-full bg-muted" aria-hidden="true" />
      )}
    </div>
  );
}

export function BaselineCard({ baseline, isBest }: BaselineCardProps) {
  const t = useTranslations("evaluation");

  return (
    <Card className="flex flex-col border border-border shadow-xs transition-shadow duration-200 hover:shadow-md">
      <CardHeader className="pb-3">
        <div className="flex items-start justify-between gap-2">
          <CardTitle className="text-base font-semibold leading-snug">
            {baseline.label_tr}
          </CardTitle>
          {isBest && (
            <Badge variant="default" className="shrink-0">
              {t("baseline.best")}
            </Badge>
          )}
        </div>
      </CardHeader>
      <CardContent className="flex flex-1 flex-col gap-2">
        {METRIC_KEYS.map((key) => {
          const i18nKey = METRIC_I18N_MAP[key];
          return (
            <MetricRow
              key={key}
              label={t(`metric.${i18nKey}`)}
              value={baseline.metrics[key]}
            />
          );
        })}
      </CardContent>
    </Card>
  );
}
