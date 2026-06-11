import { z } from "zod";

export const JobKindSchema = z.enum([
  "generate",
  "validate",
  "index",
  "evaluate",
]);
export type JobKind = z.infer<typeof JobKindSchema>;

export const JobStatusSchema = z.enum([
  "queued",
  "running",
  "succeeded",
  "failed",
  "canceled",
]);
export type JobStatus = z.infer<typeof JobStatusSchema>;

export const JobParamsSchema = z.object({
  limit: z.number().int().optional(),
  branches: z.array(z.string()).optional(),
  kind: z.string().optional(),
  baselines: z.array(z.string()).optional(),
  split: z.string().optional(),
});
export type JobParams = z.infer<typeof JobParamsSchema>;

export const JobArtifactSchema = z.object({
  name: z.string(),
  size_bytes: z.number().int(),
  path: z.string(),
});
export type JobArtifact = z.infer<typeof JobArtifactSchema>;

export const JobSchema = z.object({
  job_id: z.string(),
  kind: JobKindSchema,
  status: JobStatusSchema,
  progress: z.number().min(0).max(1).nullable(),
  params: JobParamsSchema,
  created_at: z.string(),
  started_at: z.string().nullable(),
  finished_at: z.string().nullable(),
  exit_code: z.number().int().nullable(),
  error: z.string().nullable(),
  log_tail: z.string().optional(),
  artifacts: z.array(JobArtifactSchema).optional(),
});
export type Job = z.infer<typeof JobSchema>;

export const JobListResponseSchema = z.object({
  items: z.array(JobSchema),
});
export type JobListResponse = z.infer<typeof JobListResponseSchema>;

export const CreateJobRequestSchema = z.object({
  kind: JobKindSchema,
  params: JobParamsSchema.optional(),
});
export type CreateJobRequest = z.infer<typeof CreateJobRequestSchema>;

export const JobLogEventSchema = z.object({
  ts: z.string(),
  level: z.string(),
  message: z.string(),
  progress: z.number().min(0).max(1).optional(),
});
export type JobLogEvent = z.infer<typeof JobLogEventSchema>;

export const JobStatusEventSchema = z.object({
  status: JobStatusSchema,
  progress: z.number().min(0).max(1).optional(),
});
export type JobStatusEvent = z.infer<typeof JobStatusEventSchema>;

export const JobDoneEventSchema = z.object({
  status: JobStatusSchema,
  exit_code: z.number().int().nullable(),
  finished_at: z.string(),
});
export type JobDoneEvent = z.infer<typeof JobDoneEventSchema>;

// Form schemas per job kind
export const GenerateFormSchema = z.object({
  limit: z.number().int().min(1).max(10000),
  branches: z.array(z.string()).optional(),
});
export type GenerateFormValues = z.infer<typeof GenerateFormSchema>;

export const ValidateFormSchema = z.object({});
export type ValidateFormValues = z.infer<typeof ValidateFormSchema>;

export const IndexKindSchema = z.enum(["bm25", "dense", "chroma", "all"]);
export type IndexKind = z.infer<typeof IndexKindSchema>;

export const IndexFormSchema = z.object({
  kind: IndexKindSchema,
});
export type IndexFormValues = z.infer<typeof IndexFormSchema>;

export const EvaluateFormSchema = z.object({
  baselines: z.array(z.string()).min(1),
  split: z.enum(["test", "validation"]),
});
export type EvaluateFormValues = z.infer<typeof EvaluateFormSchema>;
