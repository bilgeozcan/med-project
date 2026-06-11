import { z } from "zod";
import { MedCallExampleSchema } from "./example";
import { RetrievedChunkSchema } from "./rag";

export const BaselineMetricsSchema = z.object({
  "recall@1": z.number().optional(),
  "recall@5": z.number().optional(),
  "recall@10": z.number().optional(),
  mrr: z.number().optional(),
  "ndcg@10": z.number().optional(),
});
export type BaselineMetrics = z.infer<typeof BaselineMetricsSchema>;

export const BaselineSchema = z.object({
  name: z.string(),
  label_tr: z.string(),
  metrics: BaselineMetricsSchema,
});
export type Baseline = z.infer<typeof BaselineSchema>;

export const EvalSummarySchema = z.object({
  generated_at: z.string(),
  split: z.string(),
  baselines: z.array(BaselineSchema),
});
export type EvalSummary = z.infer<typeof EvalSummarySchema>;

export const BranchDistItemSchema = z.object({
  branch: z.string(),
  count: z.number().int(),
  share: z.number(),
});
export type BranchDistItem = z.infer<typeof BranchDistItemSchema>;

export const BranchDistributionSchema = z.object({
  items: z.array(BranchDistItemSchema),
});
export type BranchDistribution = z.infer<typeof BranchDistributionSchema>;

export const ConfusionMatrixSchema = z.object({
  baseline: z.string(),
  branches: z.array(z.string()),
  matrix: z.array(z.array(z.number())),
});
export type ConfusionMatrix = z.infer<typeof ConfusionMatrixSchema>;

export const ErrorSampleSchema = MedCallExampleSchema.extend({
  predicted_branch: z.string(),
  retrieved_chunks: z.array(RetrievedChunkSchema),
});
export type ErrorSample = z.infer<typeof ErrorSampleSchema>;

export const ErrorSamplesResponseSchema = z.object({
  items: z.array(ErrorSampleSchema),
});
export type ErrorSamplesResponse = z.infer<typeof ErrorSamplesResponseSchema>;
