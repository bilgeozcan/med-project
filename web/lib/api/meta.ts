import { z } from "zod";
import { apiFetch } from "./client";

const HealthResponseSchema = z.object({
  status: z.string(),
  version: z.string(),
  mock_llm: z.boolean(),
  llm_provider: z.string().default("unknown"),
  llm_model: z.string().default("unknown"),
});
export type HealthResponse = z.infer<typeof HealthResponseSchema>;

const StatsResponseSchema = z.object({
  datasets_count: z.number().int(),
  examples_count: z.number().int(),
  branches_count: z.number().int(),
  last_updated_at: z.string(),
  chunks_count: z.number().int().default(0),
  raw_count: z.number().int().default(0),
});
export type StatsResponse = z.infer<typeof StatsResponseSchema>;

const BranchItemSchema = z.object({
  id: z.string(),
  label_tr: z.string(),
  label_en: z.string(),
});
export type BranchItem = z.infer<typeof BranchItemSchema>;

const BranchesResponseSchema = z.object({
  branches: z.array(BranchItemSchema),
});
export type BranchesResponse = z.infer<typeof BranchesResponseSchema>;

export async function getHealth(): Promise<HealthResponse> {
  return apiFetch("/api/health", undefined, HealthResponseSchema);
}

export async function getStats(): Promise<StatsResponse> {
  return apiFetch("/api/meta/stats", undefined, StatsResponseSchema);
}

/** Cached variant for landing page RSC — revalidates every 60 s. */
export async function getStatsLanding(): Promise<StatsResponse | null> {
  const API_BASE =
    process.env["NEXT_PUBLIC_API_URL"] ?? "http://127.0.0.1:8000";
  try {
    const res = await fetch(`${API_BASE}/api/meta/stats`, {
      next: { revalidate: 60 },
      headers: { Accept: "application/json" },
    });
    if (!res.ok) return null;
    const json: unknown = await res.json();
    return StatsResponseSchema.parse(json);
  } catch {
    return null;
  }
}

export async function getBranches(): Promise<BranchesResponse> {
  return apiFetch("/api/meta/branches", undefined, BranchesResponseSchema);
}
