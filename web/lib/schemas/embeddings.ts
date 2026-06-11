import { z } from "zod";

export const EmbeddingStatsSchema = z.object({
  total_chunks: z.number().int(),
  embedding_model: z.string(),
  bm25_loaded: z.boolean(),
  embedding_loaded: z.boolean(),
  chroma_loaded: z.boolean().optional().default(false),
  vector_backend: z.string().optional().default("unknown"),
  sources: z.record(z.string(), z.number().int()),
});
export type EmbeddingStats = z.infer<typeof EmbeddingStatsSchema>;

export const EmbeddingSearchResultSchema = z.object({
  id: z.string(),
  text: z.string(),
  score: z.number(),
  rank: z.number().int(),
  metadata: z.record(z.string(), z.unknown()),
  bm25_rank: z.number().int().nullable().optional(),
  dense_rank: z.number().int().nullable().optional(),
  cosine_score: z.number().nullable().optional(),
  rrf_score: z.number().nullable().optional(),
});
export type EmbeddingSearchResult = z.infer<typeof EmbeddingSearchResultSchema>;

export const EmbeddingSearchResponseSchema = z.object({
  query: z.string(),
  mode: z.string(),
  results: z.array(EmbeddingSearchResultSchema),
});
export type EmbeddingSearchResponse = z.infer<
  typeof EmbeddingSearchResponseSchema
>;

export const EmbeddingChunkSchema = z.object({
  id: z.string(),
  text: z.string(),
  metadata: z.record(z.string(), z.unknown()),
});
export type EmbeddingChunk = z.infer<typeof EmbeddingChunkSchema>;

export const EmbeddingChunksResponseSchema = z.object({
  total: z.number().int(),
  offset: z.number().int(),
  limit: z.number().int(),
  chunks: z.array(EmbeddingChunkSchema),
});
export type EmbeddingChunksResponse = z.infer<
  typeof EmbeddingChunksResponseSchema
>;
