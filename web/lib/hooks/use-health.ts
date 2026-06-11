"use client";

import { useQuery } from "@tanstack/react-query";
import { getHealth } from "@/lib/api/meta";

export function useHealth() {
  return useQuery({
    queryKey: ["health"],
    queryFn: () => getHealth(),
    refetchInterval: 10_000,
    retry: 1,
    // Treat network errors as "disconnected" not as errors
    throwOnError: false,
  });
}
