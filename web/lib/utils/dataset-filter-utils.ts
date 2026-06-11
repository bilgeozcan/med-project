/**
 * Pure utilities for transforming dataset filters — no hooks, no React.
 * Safe to import from both Server Components and Client Components.
 */

import type { DatasetFilter } from "@/lib/schemas/dataset";

export interface DatasetFilters {
  q: string;
  branch: string[];
  source_dataset: string[];
  label_source: string[];
  confidence_min: number;
  confidence_max: number;
  needs_review: boolean;
  sort: string;
  page: number;
  page_size: number;
}

export const DATASET_FILTER_DEFAULTS: DatasetFilters = {
  q: "",
  branch: [],
  source_dataset: [],
  label_source: [],
  confidence_min: 0,
  confidence_max: 1,
  needs_review: false,
  sort: "confidence:desc",
  page: 1,
  page_size: 25,
};

export function parseFiltersFromURLSearchParams(
  params: URLSearchParams,
): DatasetFilters {
  const defaults = DATASET_FILTER_DEFAULTS;
  const q = params.get("q") ?? defaults.q;
  const branch = params.getAll("branch");
  const source_dataset = params.getAll("source_dataset");
  const label_source = params.getAll("label_source");
  const confidence_min_raw = params.get("confidence_min");
  const confidence_max_raw = params.get("confidence_max");
  const needs_review_raw = params.get("needs_review");
  const sort = params.get("sort") ?? defaults.sort;
  const page_raw = params.get("page");
  const page_size_raw = params.get("page_size");

  const confidence_min =
    confidence_min_raw !== null
      ? Math.max(0, Math.min(1, parseFloat(confidence_min_raw)))
      : defaults.confidence_min;
  const confidence_max =
    confidence_max_raw !== null
      ? Math.max(0, Math.min(1, parseFloat(confidence_max_raw)))
      : defaults.confidence_max;
  const needs_review = needs_review_raw === "true";
  const page =
    page_raw !== null ? Math.max(1, parseInt(page_raw, 10)) : defaults.page;
  const page_size_val =
    page_size_raw !== null ? parseInt(page_size_raw, 10) : defaults.page_size;
  const page_size = [10, 25, 50, 100].includes(page_size_val)
    ? page_size_val
    : defaults.page_size;

  return {
    q,
    branch,
    source_dataset,
    label_source,
    confidence_min,
    confidence_max,
    needs_review,
    sort,
    page,
    page_size,
  };
}

export function filtersFromSearchParams(
  params: Record<string, string | string[]>,
): DatasetFilters {
  const urlParams = new URLSearchParams();
  for (const [key, val] of Object.entries(params)) {
    if (Array.isArray(val)) {
      val.forEach((v) => urlParams.append(key, v));
    } else {
      urlParams.set(key, val);
    }
  }
  return parseFiltersFromURLSearchParams(urlParams);
}

export function filtersToApiFilter(filters: DatasetFilters): DatasetFilter {
  const defaults = DATASET_FILTER_DEFAULTS;
  return {
    q: filters.q || undefined,
    branch: filters.branch.length > 0 ? filters.branch : undefined,
    source_dataset:
      filters.source_dataset.length > 0 ? filters.source_dataset : undefined,
    label_source:
      filters.label_source.length > 0
        ? (filters.label_source[0] as DatasetFilter["label_source"])
        : undefined,
    confidence_min:
      filters.confidence_min !== defaults.confidence_min
        ? filters.confidence_min
        : undefined,
    confidence_max:
      filters.confidence_max !== defaults.confidence_max
        ? filters.confidence_max
        : undefined,
    needs_review: filters.needs_review || undefined,
    sort: filters.sort !== defaults.sort ? filters.sort : undefined,
    page: filters.page,
    page_size: filters.page_size,
  };
}

export function filtersToQueryString(filters: DatasetFilters): string {
  const defaults = DATASET_FILTER_DEFAULTS;
  const params = new URLSearchParams();
  if (filters.q) params.set("q", filters.q);
  filters.branch.forEach((b) => params.append("branch", b));
  filters.source_dataset.forEach((s) => params.append("source_dataset", s));
  filters.label_source.forEach((l) => params.append("label_source", l));
  if (filters.confidence_min !== defaults.confidence_min)
    params.set("confidence_min", String(filters.confidence_min));
  if (filters.confidence_max !== defaults.confidence_max)
    params.set("confidence_max", String(filters.confidence_max));
  if (filters.needs_review) params.set("needs_review", "true");
  if (filters.sort !== defaults.sort) params.set("sort", filters.sort);
  if (filters.page !== defaults.page) params.set("page", String(filters.page));
  if (filters.page_size !== defaults.page_size)
    params.set("page_size", String(filters.page_size));
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

export function hasActiveFilters(filters: DatasetFilters): boolean {
  const defaults = DATASET_FILTER_DEFAULTS;
  return (
    filters.q !== defaults.q ||
    filters.branch.length > 0 ||
    filters.source_dataset.length > 0 ||
    filters.label_source.length > 0 ||
    filters.confidence_min !== defaults.confidence_min ||
    filters.confidence_max !== defaults.confidence_max ||
    filters.needs_review
  );
}
