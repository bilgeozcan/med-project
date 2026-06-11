import {
  type CreateJobRequest,
  type Job,
  JobDoneEventSchema,
  JobListResponseSchema,
  type JobListResponse,
  JobLogEventSchema,
  JobSchema,
  JobStatusEventSchema,
} from "@/lib/schemas/jobs";
import { apiFetch } from "./client";

export async function createJob(request: CreateJobRequest): Promise<Job> {
  return apiFetch(
    "/api/jobs",
    {
      method: "POST",
      body: JSON.stringify(request),
    },
    JobSchema,
  );
}

export async function listJobs(params?: {
  status?: string;
  kind?: string;
  limit?: number;
}): Promise<JobListResponse> {
  const searchParams = new URLSearchParams();
  if (params?.status) searchParams.set("status", params.status);
  if (params?.kind) searchParams.set("kind", params.kind);
  if (params?.limit !== undefined)
    searchParams.set("limit", String(params.limit));
  const qs = searchParams.toString();
  return apiFetch(
    `/api/jobs${qs ? `?${qs}` : ""}`,
    undefined,
    JobListResponseSchema,
  );
}

export async function getJob(jobId: string): Promise<Job> {
  return apiFetch(
    `/api/jobs/${encodeURIComponent(jobId)}`,
    undefined,
    JobSchema,
  );
}

export async function cancelJob(jobId: string): Promise<Job> {
  return apiFetch(
    `/api/jobs/${encodeURIComponent(jobId)}/cancel`,
    { method: "POST" },
    JobSchema,
  );
}

export type JobLogHandler = {
  onLog?: (event: import("@/lib/schemas/jobs").JobLogEvent) => void;
  onStatus?: (event: import("@/lib/schemas/jobs").JobStatusEvent) => void;
  onDone?: (event: import("@/lib/schemas/jobs").JobDoneEvent) => void;
  onError?: (error: Event) => void;
};

export function openJobLogs(
  jobId: string,
  handlers: JobLogHandler,
): EventSource {
  const apiBase =
    (typeof window !== "undefined"
      ? window.__NEXT_PUBLIC_API_URL
      : undefined) ??
    process.env["NEXT_PUBLIC_API_URL"] ??
    "http://127.0.0.1:8000";

  const url = `${apiBase}/api/jobs/${encodeURIComponent(jobId)}/logs`;
  const source = new EventSource(url);

  source.addEventListener("log", (e: MessageEvent) => {
    const parsed = JobLogEventSchema.safeParse(JSON.parse(e.data as string));
    if (parsed.success && handlers.onLog) {
      handlers.onLog(parsed.data);
    }
  });

  source.addEventListener("status", (e: MessageEvent) => {
    const parsed = JobStatusEventSchema.safeParse(JSON.parse(e.data as string));
    if (parsed.success && handlers.onStatus) {
      handlers.onStatus(parsed.data);
    }
  });

  source.addEventListener("done", (e: MessageEvent) => {
    const parsed = JobDoneEventSchema.safeParse(JSON.parse(e.data as string));
    if (parsed.success && handlers.onDone) {
      handlers.onDone(parsed.data);
    }
    source.close();
  });

  if (handlers.onError) {
    source.onerror = handlers.onError;
  }

  return source;
}

declare global {
  interface Window {
    __NEXT_PUBLIC_API_URL?: string;
  }
}
