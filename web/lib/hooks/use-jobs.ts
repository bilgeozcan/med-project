"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { cancelJob, createJob, getJob, listJobs } from "@/lib/api/jobs";
import type { CreateJobRequest, Job, JobStatus } from "@/lib/schemas/jobs";

const JOBS_KEY = "jobs";

function hasActiveJobs(jobs: Job[]): boolean {
  return jobs.some(
    (j) => j.status === "queued" || j.status === "running",
  );
}

export function useJobs(params?: {
  status?: string;
  kind?: string;
  limit?: number;
}) {
  return useQuery({
    queryKey: [JOBS_KEY, params],
    queryFn: () => listJobs(params),
    select: (data) => data.items,
    refetchInterval: (query) => {
      const jobs = query.state.data?.items ?? [];
      return hasActiveJobs(jobs) ? 5_000 : false;
    },
  });
}

export function useJob(jobId: string | null) {
  return useQuery({
    queryKey: [JOBS_KEY, jobId],
    queryFn: () => getJob(jobId!),
    enabled: !!jobId,
    refetchInterval: (query) => {
      const job = query.state.data;
      if (!job) return false;
      const active: JobStatus[] = ["queued", "running"];
      return active.includes(job.status) ? 3_000 : false;
    },
  });
}

export function useCreateJob() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (request: CreateJobRequest) => createJob(request),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: [JOBS_KEY] });
    },
  });
}

export function useCancelJob() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: (jobId: string) => cancelJob(jobId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: [JOBS_KEY] });
    },
  });
}
