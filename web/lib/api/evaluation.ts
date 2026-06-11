import {
  type BranchDistribution,
  BranchDistributionSchema,
  type ConfusionMatrix,
  ConfusionMatrixSchema,
  type ErrorSamplesResponse,
  ErrorSamplesResponseSchema,
  type EvalSummary,
  EvalSummarySchema,
} from "@/lib/schemas/evaluation";
import { apiFetch } from "./client";

export async function getEvalSummary(): Promise<EvalSummary> {
  return apiFetch("/api/evaluation/summary", undefined, EvalSummarySchema);
}

export async function getBranchDistribution(): Promise<BranchDistribution> {
  return apiFetch(
    "/api/evaluation/branch-distribution",
    undefined,
    BranchDistributionSchema,
  );
}

export async function getConfusionMatrix(
  baseline: string,
): Promise<ConfusionMatrix> {
  return apiFetch(
    `/api/evaluation/confusion-matrix?baseline=${encodeURIComponent(baseline)}`,
    undefined,
    ConfusionMatrixSchema,
  );
}

export async function getErrorSamples(params: {
  baseline: string;
  limit?: number;
}): Promise<ErrorSamplesResponse> {
  const { baseline, limit = 20 } = params;
  return apiFetch(
    `/api/evaluation/error-samples?baseline=${encodeURIComponent(baseline)}&limit=${limit}`,
    undefined,
    ErrorSamplesResponseSchema,
  );
}
