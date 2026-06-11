import { z } from "zod";

export const RagQueryRequestSchema = z.object({
  complaint: z.string().min(1),
  top_k: z.number().int().min(1).max(20).optional(),
  include_evidence: z.boolean().optional(),
});
export type RagQueryRequest = z.infer<typeof RagQueryRequestSchema>;

export const RetrievedChunkSchema = z.object({
  chunk_id: z.string(),
  text: z.string(),
  source_dataset: z.string(),
  source_url: z.string().nullable(),
  source_title: z.string().nullable(),
  branch: z.string(),
  score_bm25: z.number(),
  score_dense: z.number(),
  score_rrf: z.number(),
});
export type RetrievedChunk = z.infer<typeof RetrievedChunkSchema>;

export const RagQueryResponseSchema = z.object({
  complaint_tr: z.string(),
  normalized_complaint_tr: z.string(),
  medical_term_tr: z.string(),
  symptom_terms_tr: z.array(z.string()),
  branch: z.string(),
  icd10_candidate: z.string().nullable(),
  icd10_is_valid: z.boolean(),
  icd10_official_name: z.string(),
  icd10_note: z.string(),
  confidence: z.number().min(0).max(1),
  reasoning: z.string(),
  evidence_ids_used: z.array(z.string()),
  retrieved_chunks: z.array(RetrievedChunkSchema),
  mock_mode: z.boolean(),
});
export type RagQueryResponse = z.infer<typeof RagQueryResponseSchema>;
