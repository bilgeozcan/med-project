"use client";

import { useCallback, useMemo } from "react";
import { useRouter, usePathname } from "@/i18n/navigation";
import { useSearchParams } from "next/navigation";
import {
  type DatasetFilters,
  DATASET_FILTER_DEFAULTS,
  parseFiltersFromURLSearchParams,
  filtersToQueryString,
  hasActiveFilters,
} from "@/lib/utils/dataset-filter-utils";

// Re-export shared utilities so existing client code can still import from here
export type { DatasetFilters };
export {
  filtersToApiFilter,
  filtersFromSearchParams,
  hasActiveFilters,
} from "@/lib/utils/dataset-filter-utils";

export interface UseDatasetFiltersReturn {
  filters: DatasetFilters;
  setFilter: <K extends keyof DatasetFilters>(
    key: K,
    value: DatasetFilters[K],
  ) => void;
  clearAll: () => void;
  toQueryString: () => string;
  hasActive: boolean;
}

export function useDatasetFilters(): UseDatasetFiltersReturn {
  const searchParams = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();

  const filters = useMemo(
    () => parseFiltersFromURLSearchParams(searchParams),
    [searchParams],
  );

  const pushFilters = useCallback(
    (next: DatasetFilters) => {
      const qs = filtersToQueryString(next);
      router.push(`${pathname}${qs}` as Parameters<typeof router.push>[0]);
    },
    [router, pathname],
  );

  const setFilter = useCallback(
    <K extends keyof DatasetFilters>(key: K, value: DatasetFilters[K]) => {
      // When filter changes (other than page), reset to page 1
      const resetPage = key !== "page" && key !== "page_size" && key !== "sort";
      pushFilters({
        ...filters,
        [key]: value,
        page: resetPage ? 1 : key === "page" ? (value as number) : filters.page,
      });
    },
    [filters, pushFilters],
  );

  const clearAll = useCallback(() => {
    pushFilters(DATASET_FILTER_DEFAULTS);
  }, [pushFilters]);

  const toQueryString = useCallback(
    () => filtersToQueryString(filters),
    [filters],
  );

  const hasActive = useMemo(() => hasActiveFilters(filters), [filters]);

  return { filters, setFilter, clearAll, toQueryString, hasActive };
}
