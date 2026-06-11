import {
  type DatasetFilter,
  type DatasetListResponse,
  DatasetListResponseSchema,
} from "@/lib/schemas/dataset";
import {
  type MedCallExample,
  MedCallExampleSchema,
} from "@/lib/schemas/example";
import { apiFetch } from "./client";

function buildQueryString(filter: DatasetFilter): string {
  const params = new URLSearchParams();

  if (filter.q) params.set("q", filter.q);
  if (filter.confidence_min !== undefined)
    params.set("confidence_min", String(filter.confidence_min));
  if (filter.confidence_max !== undefined)
    params.set("confidence_max", String(filter.confidence_max));
  if (filter.needs_review !== undefined)
    params.set("needs_review", String(filter.needs_review));
  if (filter.page !== undefined) params.set("page", String(filter.page));
  if (filter.page_size !== undefined)
    params.set("page_size", String(filter.page_size));
  if (filter.sort) params.set("sort", filter.sort);

  if (filter.label_source) params.set("label_source", filter.label_source);
  if (filter.split) params.set("split", filter.split);

  const branches = filter.branch;
  if (branches) {
    const arr = Array.isArray(branches) ? branches : [branches];
    arr.forEach((b) => params.append("branch", b));
  }

  const sourceDatasets = filter.source_dataset;
  if (sourceDatasets) {
    const arr = Array.isArray(sourceDatasets)
      ? sourceDatasets
      : [sourceDatasets];
    arr.forEach((s) => params.append("source_dataset", s));
  }

  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

export async function listDataset(
  filter: DatasetFilter = {},
): Promise<DatasetListResponse> {
  return apiFetch(
    `/api/dataset${buildQueryString(filter)}`,
    undefined,
    DatasetListResponseSchema,
  );
}

export async function getDatasetExample(
  sampleId: string,
): Promise<MedCallExample> {
  return apiFetch(
    `/api/dataset/${encodeURIComponent(sampleId)}`,
    undefined,
    MedCallExampleSchema,
  );
}
