import { Suspense } from "react";
import {
  QueryClient,
  HydrationBoundary,
  dehydrate,
} from "@tanstack/react-query";
import { getTranslations } from "next-intl/server";
import { listDataset } from "@/lib/api/dataset";
import { getBranches } from "@/lib/api/meta";
import {
  filtersFromSearchParams,
  filtersToApiFilter,
} from "@/lib/utils/dataset-filter-utils";
import { DatasetClient } from "./_components/dataset-client";
import { DatasetSkeleton } from "./_components/dataset-skeleton";

interface DatasetPageProps {
  searchParams: Promise<Record<string, string | string[]>>;
}

export async function generateMetadata() {
  const t = await getTranslations("dataset");
  return {
    title: t("page.title"),
    description: t("page.subtitle"),
  };
}

export default async function DatasetPage({ searchParams }: DatasetPageProps) {
  const resolvedParams = await searchParams;
  const filters = filtersFromSearchParams(resolvedParams);
  const apiFilter = filtersToApiFilter(filters);

  const queryClient = new QueryClient({
    defaultOptions: { queries: { staleTime: 30_000 } },
  });

  // Prefetch data in parallel
  let initialData = undefined;
  try {
    await Promise.all([
      queryClient.prefetchQuery({
        queryKey: ["dataset", apiFilter],
        queryFn: () => listDataset(apiFilter),
      }),
      queryClient.prefetchQuery({
        queryKey: ["meta", "branches"],
        queryFn: getBranches,
      }),
    ]);
    initialData = queryClient.getQueryData<Awaited<ReturnType<typeof listDataset>>>(
      ["dataset", apiFilter],
    );
  } catch {
    // If the API is unavailable, render client-side with error state
  }

  return (
    <HydrationBoundary state={dehydrate(queryClient)}>
      <Suspense fallback={<DatasetSkeleton />}>
        <DatasetClient initialData={initialData} />
      </Suspense>
    </HydrationBoundary>
  );
}
