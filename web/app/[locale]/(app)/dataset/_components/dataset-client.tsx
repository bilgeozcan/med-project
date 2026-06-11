"use client";

import { useCallback } from "react";
import { useQuery } from "@tanstack/react-query";
import { useTranslations } from "next-intl";
import { Database } from "lucide-react";
import { DatasetToolbar } from "./dataset-toolbar";
import { DatasetTable } from "./dataset-table";
import { DatasetSkeleton } from "./dataset-skeleton";
import { DatasetPagination } from "./dataset-pagination";
import { useDatasetFilters, filtersToApiFilter } from "@/lib/hooks/use-dataset-filters";
import { listDataset } from "@/lib/api/dataset";
import { getBranches } from "@/lib/api/meta";
import type { DatasetListResponse } from "@/lib/schemas/dataset";

interface DatasetClientProps {
  initialData?: DatasetListResponse;
}

export function DatasetClient({ initialData }: DatasetClientProps) {
  const t = useTranslations("dataset");
  const { filters, setFilter, clearAll, hasActive } = useDatasetFilters();

  const apiFilter = filtersToApiFilter(filters);

  const { data, isPending, isError, refetch } = useQuery({
    queryKey: ["dataset", apiFilter],
    queryFn: () => listDataset(apiFilter),
    initialData: initialData,
    placeholderData: (prev) => prev, // keepPreviousData equivalent in v5
    staleTime: 30_000,
  });

  const { data: branchesData } = useQuery({
    queryKey: ["meta", "branches"],
    queryFn: getBranches,
    staleTime: 5 * 60 * 1000,
  });

  const branches =
    branchesData?.branches.map((b) => ({
      value: b.label_tr,
      label: b.label_tr,
    })) ?? [];

  // Extract unique source datasets from facets
  const sourceOptions = data?.facets.source_dataset.map((f) => f.value) ?? [];

  const handleSetFilter = useCallback(
    <K extends keyof typeof filters>(key: K, value: (typeof filters)[K]) => {
      setFilter(key, value);
    },
    [setFilter],
  );

  const handleSort = useCallback(
    (sort: string) => {
      setFilter("sort", sort);
    },
    [setFilter],
  );

  const handleRetry = useCallback(() => {
    void refetch();
  }, [refetch]);

  const totalCount = data?.total ?? 0;

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div className="flex items-start justify-between gap-4">
        <div className="flex items-center gap-2">
          <Database className="text-muted-foreground h-5 w-5 mt-0.5 shrink-0" aria-hidden="true" />
          <div>
            <h1 className="text-foreground text-2xl font-semibold leading-snug">
              {t("page.title")}
            </h1>
            <p className="text-muted-foreground mt-0.5 text-sm">
              {t("page.subtitle")}
            </p>
          </div>
        </div>
        {/* Total count badge — reserve space to avoid CLS */}
        <div
          className="text-muted-foreground shrink-0 text-sm tabular-nums"
          aria-live="polite"
          aria-atomic="true"
          style={{ minWidth: "7rem", textAlign: "right" }}
        >
          {!isPending && data
            ? t("page.total", { count: totalCount.toLocaleString("tr-TR") })
            : " "}
        </div>
      </div>

      {/* Toolbar */}
      <DatasetToolbar
        filters={filters}
        onSetFilter={handleSetFilter}
        onClearAll={clearAll}
        hasActive={hasActive}
        branches={branches}
        facets={data?.facets}
        sourceOptions={sourceOptions}
      />

      {/* Table or skeleton */}
      {isPending && !data ? (
        <DatasetSkeleton />
      ) : (
        <>
          <DatasetTable
            data={data}
            isError={isError}
            onRetry={handleRetry}
            onClearFilters={clearAll}
            sort={filters.sort}
            onSort={handleSort}
            page={filters.page}
            pageSize={filters.page_size}
          />

          {/* Pagination — only when we have data and more than zero items */}
          {data && data.total > 0 && (
            <DatasetPagination
              page={filters.page}
              pageSize={filters.page_size}
              total={data.total}
              onPageChange={(p) => setFilter("page", p)}
              onPageSizeChange={(s) => {
                setFilter("page_size", s);
                setFilter("page", 1);
              }}
            />
          )}
        </>
      )}
    </div>
  );
}
