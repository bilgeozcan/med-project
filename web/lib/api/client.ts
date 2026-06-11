import { type ZodType } from "zod";

const API_BASE = process.env["NEXT_PUBLIC_API_URL"] ?? "http://127.0.0.1:8000";

export class ApiError extends Error {
  readonly code: string;
  readonly status: number;
  readonly details: unknown;
  readonly requestId: string | undefined;

  constructor(params: {
    code: string;
    message: string;
    status: number;
    details?: unknown;
    requestId?: string;
  }) {
    super(params.message);
    this.name = "ApiError";
    this.code = params.code;
    this.status = params.status;
    this.details = params.details;
    this.requestId = params.requestId;
  }
}

interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
    details?: unknown;
    request_id?: string;
  };
}

function isApiErrorEnvelope(value: unknown): value is ApiErrorEnvelope {
  return (
    typeof value === "object" &&
    value !== null &&
    "error" in value &&
    typeof (value as ApiErrorEnvelope).error === "object"
  );
}

export async function apiFetch<T>(
  path: string,
  init?: RequestInit,
  schema?: ZodType<T>,
): Promise<T> {
  const url = `${API_BASE}${path}`;

  const response = await fetch(url, {
    cache: "no-store",
    ...init,
    headers: {
      "Content-Type": "application/json",
      Accept: "application/json",
      ...(init?.headers ?? {}),
    },
  });

  if (!response.ok) {
    let envelope: unknown;
    try {
      envelope = await response.json();
    } catch {
      throw new ApiError({
        code: "internal_error",
        message: `HTTP ${response.status} ${response.statusText}`,
        status: response.status,
      });
    }

    if (isApiErrorEnvelope(envelope)) {
      throw new ApiError({
        code: envelope.error.code,
        message: envelope.error.message,
        status: response.status,
        details: envelope.error.details,
        requestId: envelope.error.request_id,
      });
    }

    throw new ApiError({
      code: "internal_error",
      message: `HTTP ${response.status} ${response.statusText}`,
      status: response.status,
    });
  }

  const json: unknown = await response.json();

  if (schema) {
    return schema.parse(json);
  }

  return json as T;
}
