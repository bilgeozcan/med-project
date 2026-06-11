import { BaselineCard } from "./baseline-card";
import type { EvalSummary } from "@/lib/schemas/evaluation";

interface BaselineGridProps {
  summary: EvalSummary;
}

function getBestBaselineIndex(summary: EvalSummary): number {
  let bestIdx = 0;
  let bestMrr = -Infinity;

  summary.baselines.forEach((baseline, idx) => {
    const mrr = baseline.metrics.mrr;
    if (mrr !== undefined && mrr > bestMrr) {
      bestMrr = mrr;
      bestIdx = idx;
    }
  });

  return bestIdx;
}

export function BaselineGrid({ summary }: BaselineGridProps) {
  const bestIdx = getBestBaselineIndex(summary);

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {summary.baselines.map((baseline, idx) => (
        <BaselineCard
          key={baseline.name}
          baseline={baseline}
          isBest={idx === bestIdx}
        />
      ))}
    </div>
  );
}
