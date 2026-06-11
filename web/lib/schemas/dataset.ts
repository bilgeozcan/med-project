import { z } from "zod";
import { MedCallExampleSchema } from "./example";

export const FacetValueSchema = z.object({
  value: z.string(),
  count: z.number().int(),
});
export type FacetValue = z.infer<typeof FacetValueSchema>;

export const DatasetFacetsSchema = z.object({
  branch: z.array(FacetValueSchema),
  source_dataset: z.array(FacetValueSchema),
  label_source: z.array(FacetValueSchema),
});
export type DatasetFacets = z.infer<typeof DatasetFacetsSchema>;

export const DatasetListResponseSchema = z.object({
  items: z.array(MedCallExampleSchema),
  page: z.number().int(),
  page_size: z.number().int(),
  total: z.number().int(),
  facets: DatasetFacetsSchema,
});
export type DatasetListResponse = z.infer<typeof DatasetListResponseSchema>;

export const DatasetFilterSchema = z.object({
  q: z.string().optional(),
  branch: z.union([z.string(), z.array(z.string())]).optional(),
  source_dataset: z.union([z.string(), z.array(z.string())]).optional(),
  label_source: z
    .enum(["synthetic", "weak_label", "expert_verified", "manual"])
    .optional(),
  split: z.enum(["train", "validation", "test", "unassigned"]).optional(),
  confidence_min: z.number().min(0).max(1).optional(),
  confidence_max: z.number().min(0).max(1).optional(),
  needs_review: z.boolean().optional(),
  page: z.number().int().min(1).optional(),
  page_size: z.number().int().min(1).max(100).optional(),
  sort: z.string().optional(),
});
export type DatasetFilter = z.infer<typeof DatasetFilterSchema>;
