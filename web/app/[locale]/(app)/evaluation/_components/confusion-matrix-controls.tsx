"use client";

import { useTranslations } from "next-intl";
import { Label } from "@/components/ui/label";
import type { Baseline } from "@/lib/schemas/evaluation";

interface ConfusionMatrixControlsProps {
  baselines: Baseline[];
  selectedBaseline: string;
  onBaselineChange: (baseline: string) => void;
  normalize: boolean;
  onNormalizeChange: (normalize: boolean) => void;
}

export function ConfusionMatrixControls({
  baselines,
  selectedBaseline,
  onBaselineChange,
  normalize,
  onNormalizeChange,
}: ConfusionMatrixControlsProps) {
  const t = useTranslations("evaluation.confusion.controls");

  return (
    <div className="flex flex-wrap items-center gap-4">
      <div className="flex items-center gap-2">
        <Label
          htmlFor="baseline-select"
          className="text-sm text-muted-foreground"
        >
          {t("baseline")}:
        </Label>
        <select
          id="baseline-select"
          value={selectedBaseline}
          onChange={(e) => onBaselineChange(e.target.value)}
          className="min-h-[44px] rounded-md border border-border bg-background px-3 py-1.5 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
        >
          {baselines.map((b) => (
            <option key={b.name} value={b.name}>
              {b.label_tr}
            </option>
          ))}
        </select>
      </div>

      <div className="flex items-center gap-2">
        <input
          id="normalize-toggle"
          type="checkbox"
          checked={normalize}
          onChange={(e) => onNormalizeChange(e.target.checked)}
          className="h-4 w-4 rounded border-border accent-primary focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
        />
        <Label
          htmlFor="normalize-toggle"
          className="cursor-pointer text-sm text-muted-foreground"
        >
          {t("normalize")}
        </Label>
      </div>
    </div>
  );
}
