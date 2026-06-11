import {
  type RagQueryRequest,
  type RagQueryResponse,
  RagQueryResponseSchema,
} from "@/lib/schemas/rag";
import { apiFetch } from "./client";

export async function postRagQuery(
  request: RagQueryRequest,
): Promise<RagQueryResponse> {
  return apiFetch(
    "/api/rag/query",
    {
      method: "POST",
      body: JSON.stringify(request),
    },
    RagQueryResponseSchema,
  );
}
