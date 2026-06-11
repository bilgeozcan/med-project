"use client";

import { useMutation } from "@tanstack/react-query";
import { postRagQuery } from "@/lib/api/rag";
import type { RagQueryRequest, RagQueryResponse } from "@/lib/schemas/rag";
import type { ApiError } from "@/lib/api/client";

export function useRagQuery() {
  return useMutation<RagQueryResponse, ApiError, RagQueryRequest>({
    mutationFn: (request: RagQueryRequest) => postRagQuery(request),
  });
}
