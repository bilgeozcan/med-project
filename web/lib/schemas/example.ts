import { z } from "zod";

export const LabelSourceSchema = z.enum([
  "synthetic",
  "weak_label",
  "expert_verified",
  "manual",
]);
export type LabelSource = z.infer<typeof LabelSourceSchema>;

export const GenerationMethodSchema = z.enum([
  "rule_based",
  "llm_synthetic",
  "manual",
  "expert_verified",
]);
export type GenerationMethod = z.infer<typeof GenerationMethodSchema>;

export const SplitSchema = z.enum([
  "train",
  "validation",
  "test",
  "unassigned",
]);
export type Split = z.infer<typeof SplitSchema>;

export const MedCallExampleSchema = z.object({
  sample_id: z.string(),
  complaint_tr: z.string(),
  normalized_complaint_tr: z.string(),
  medical_term_tr: z.string(),
  symptom_terms_tr: z.array(z.string()),
  branch: z.string(),
  icd10_candidate: z.string().nullable(),
  snomed_candidate: z.string().nullable(),
  source_dataset: z.string(),
  source_url: z.string().nullable(),
  source_title: z.string().nullable(),
  source_branch: z.string().nullable(),
  source_chunk_id: z.string(),
  evidence_text: z.string(),
  generation_method: GenerationMethodSchema,
  label_source: LabelSourceSchema,
  confidence: z.number().min(0).max(1),
  needs_review: z.boolean(),
  review_reason: z.array(z.string()),
  split: SplitSchema,
  created_at: z.string(),
  version: z.string(),
});
export type MedCallExample = z.infer<typeof MedCallExampleSchema>;
