import {
  type EmbeddingStats,
  EmbeddingStatsSchema,
  type EmbeddingSearchResponse,
  EmbeddingSearchResponseSchema,
  type EmbeddingChunksResponse,
  EmbeddingChunksResponseSchema,
  type EmbeddingChunk,
} from "@/lib/schemas/embeddings";
import { apiFetch } from "./client";

export type { EmbeddingStats, EmbeddingSearchResponse, EmbeddingChunksResponse, EmbeddingChunk };

export async function getEmbeddingStats(): Promise<EmbeddingStats> {
  return apiFetch("/api/embeddings/stats", undefined, EmbeddingStatsSchema);
}

export async function searchEmbeddings(params: {
  q: string;
  topK?: number;
  mode?: "hybrid" | "dense" | "sparse";
}): Promise<EmbeddingSearchResponse> {
  const qs = new URLSearchParams();
  qs.set("q", params.q);
  if (params.topK !== undefined) qs.set("top_k", String(params.topK));
  if (params.mode) qs.set("mode", params.mode);
  return apiFetch(
    `/api/embeddings/search?${qs.toString()}`,
    undefined,
    EmbeddingSearchResponseSchema,
  );
}

export async function listEmbeddingChunks(params: {
  offset?: number;
  limit?: number;
  source?: string;
}): Promise<EmbeddingChunksResponse> {
  const qs = new URLSearchParams();
  if (params.offset !== undefined) qs.set("offset", String(params.offset));
  if (params.limit !== undefined) qs.set("limit", String(params.limit));
  if (params.source) qs.set("source", params.source);
  const suffix = qs.toString() ? `?${qs.toString()}` : "";
  return apiFetch(
    `/api/embeddings/chunks${suffix}`,
    undefined,
    EmbeddingChunksResponseSchema,
  );
}
