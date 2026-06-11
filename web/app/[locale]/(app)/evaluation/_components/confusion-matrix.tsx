"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { useQuery } from "@tanstack/react-query";
import { Info } from "lucide-react";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { getConfusionMatrix } from "@/lib/api/evaluation";
import { ConfusionMatrixControls } from "./confusion-matrix-controls";
import { ChartSkeleton } from "./chart-skeleton";
import type { EvalSummary } from "@/lib/schemas/evaluation";
import { cn } from "@/lib/utils";

// Detection: matrix is diagonal-only if all off-diagonal cells are zero
function isDiagonalOnly(matrix: number[][]): boolean {
  for (let i = 0; i < matrix.length; i++) {
    for (let j = 0; j < (matrix[i]?.length ?? 0); j++) {
      if (i !== j && (matrix[i]?.[j] ?? 0) > 0) return false;
    }
  }
  return true;
}

// Top confusions for mobile fallback (off-diagonal cells, sorted by count desc)
function getTopConfusions(
  branches: string[],
  matrix: number[][],
  limit = 5,
): Array<{ from: string; to: string; n: number }> {
  const confusions: Array<{ from: string; to: string; n: number }> = [];
  for (let i = 0; i < matrix.length; i++) {
    for (let j = 0; j < (matrix[i]?.length ?? 0); j++) {
      if (i !== j) {
        const n = matrix[i]?.[j] ?? 0;
        if (n > 0) {
          confusions.push({ from: branches[i] ?? "", to: branches[j] ?? "", n });
        }
      }
    }
  }
  confusions.sort((a, b) => b.n - a.n);
  return confusions.slice(0, limit);
}

// Normalize matrix row by row
function normalizeMatrix(matrix: number[][]): number[][] {
  return matrix.map((row) => {
    const total = row.reduce((acc, v) => acc + v, 0);
    if (total === 0) return row.map(() => 0);
    return row.map((v) => v / total);
  });
}

interface ConfusionMatrixHeatmapProps {
  branches: string[];
  matrix: number[][];
  normalize: boolean;
  diagonalOnly: boolean;
}

const VALUE_DISPLAY_THRESHOLD = 0.05;

function ConfusionMatrixHeatmap({
  branches,
  matrix,
  normalize,
  diagonalOnly,
}: ConfusionMatrixHeatmapProps) {
  const t = useTranslations("evaluation.confusion");
  const displayMatrix = normalize ? normalizeMatrix(matrix) : matrix;

  return (
    <div>
      {diagonalOnly && (
        <Alert className="mb-4">
          <Info className="h-4 w-4" aria-hidden="true" />
          <AlertTitle>{t("diagonalOnly")}</AlertTitle>
        </Alert>
      )}
      <div className="overflow-x-auto">
        <table
          className="text-xs"
          aria-label="Confusion matrix"
          role="grid"
        >
          <thead>
            <tr>
              <th className="w-24 px-1 py-1 text-left text-xs text-muted-foreground" />
              {branches.map((b) => (
                <th
                  key={b}
                  scope="col"
                  className="max-w-[64px] overflow-hidden text-ellipsis whitespace-nowrap px-1 py-1 text-center text-xs text-muted-foreground"
                  title={b}
                >
                  {b.length > 6 ? b.slice(0, 6) + "…" : b}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {branches.map((trueBranch, i) => (
              <tr key={trueBranch}>
                <th
                  scope="row"
                  className="max-w-[96px] overflow-hidden text-ellipsis whitespace-nowrap px-1 py-0.5 text-left text-xs font-medium text-muted-foreground"
                  title={trueBranch}
                >
                  {trueBranch.length > 10 ? trueBranch.slice(0, 10) + "…" : trueBranch}
                </th>
                {branches.map((predBranch, j) => {
                  const rawValue = matrix[i]?.[j] ?? 0;
                  const displayValue = displayMatrix[i]?.[j] ?? 0;
                  // Clamp to [0,1] with slight boost so even low values are visible
                  const rawOpacity = Math.min(displayValue * 2, 1);
                  // Convert to percent for CSS (avoids decimal literals in fractional range)
                  const opacityPct = Math.round(rawOpacity * 55 + 10);
                  const showNumber = displayValue >= VALUE_DISPLAY_THRESHOLD;
                  const tooltipText = t("tooltip", {
                    trueBranch,
                    predBranch,
                    n: rawValue,
                  });

                  return (
                    <td
                      key={`${i}-${j}`}
                      tabIndex={0}
                      role="gridcell"
                      aria-label={tooltipText}
                      title={tooltipText}
                      className={cn(
                        "h-8 w-8 border border-border/30 text-center align-middle text-[10px] font-mono tabular-nums leading-none transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-1",
                        i === j
                          ? "font-semibold text-primary-foreground"
                          : "text-foreground",
                      )}
                      style={{
                        backgroundColor: `hsl(var(--primary) / ${opacityPct}%)`,
                      }}
                    >
                      {showNumber ? (
                        normalize ? displayValue.toFixed(2) : rawValue
                      ) : null}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

interface MobileConfusionFallbackProps {
  branches: string[];
  matrix: number[][];
}

function MobileConfusionFallback({
  branches,
  matrix,
}: MobileConfusionFallbackProps) {
  const t = useTranslations("evaluation.confusion");
  const topConfusions = getTopConfusions(branches, matrix, 5);

  if (topConfusions.length === 0) {
    return (
      <p className="text-sm text-muted-foreground">{t("empty")}</p>
    );
  }

  return (
    <div>
      {isDiagonalOnly(matrix) && (
        <Alert className="mb-4">
          <Info className="h-4 w-4" aria-hidden="true" />
          <AlertTitle>{t("diagonalOnly")}</AlertTitle>
        </Alert>
      )}
      <ul className="space-y-2" aria-label="Top confusions">
        {topConfusions.map(({ from, to, n }) => (
          <li
            key={`${from}-${to}`}
            className="flex items-center justify-between rounded-md border border-border px-3 py-2"
          >
            <span className="text-sm text-foreground">
              {from} → {to}
            </span>
            <span className="font-mono text-sm font-semibold tabular-nums text-primary">
              {n}×
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

interface ConfusionMatrixSectionProps {
  summary: EvalSummary;
}

export function ConfusionMatrixSection({ summary }: ConfusionMatrixSectionProps) {
  const t = useTranslations("evaluation");
  const [selectedBaseline, setSelectedBaseline] = useState(
    summary.baselines[0]?.name ?? "hybrid_rrf",
  );
  const [normalize, setNormalize] = useState(true);

  const { data, isPending, isError } = useQuery({
    queryKey: ["evaluation", "confusion-matrix", selectedBaseline],
    queryFn: () => getConfusionMatrix(selectedBaseline),
    staleTime: 30_000,
  });

  const diagonalOnly = data ? isDiagonalOnly(data.matrix) : false;

  return (
    <div className="space-y-4">
      <ConfusionMatrixControls
        baselines={summary.baselines}
        selectedBaseline={selectedBaseline}
        onBaselineChange={setSelectedBaseline}
        normalize={normalize}
        onNormalizeChange={setNormalize}
      />

      {isPending && <ChartSkeleton height={320} />}

      {isError && (
        <Alert variant="destructive">
          <AlertTitle>{t("error.title")}</AlertTitle>
          <AlertDescription>{t("confusion.empty")}</AlertDescription>
        </Alert>
      )}

      {data && (
        <>
          {/* Desktop: heatmap (hidden on small screens) */}
          <div className="hidden sm:block">
            <ConfusionMatrixHeatmap
              branches={data.branches}
              matrix={data.matrix}
              normalize={normalize}
              diagonalOnly={diagonalOnly}
            />
          </div>
          {/* Mobile: stacked-list fallback */}
          <div className="sm:hidden">
            <MobileConfusionFallback
              branches={data.branches}
              matrix={data.matrix}
            />
          </div>
        </>
      )}
    </div>
  );
}
