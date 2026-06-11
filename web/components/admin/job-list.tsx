"use client";

import { useTranslations } from "next-intl";
import { RefreshCw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { JobRow } from "@/components/admin/job-row";
import { JobSkeleton } from "@/components/admin/job-skeleton";
import { AdminEmpty } from "@/components/admin/admin-empty";
import { useJobs } from "@/lib/hooks/use-jobs";

interface JobListProps {
  onSelectJob: (jobId: string) => void;
}

export function JobList({ onSelectJob }: JobListProps) {
  const t = useTranslations();
  const { data: jobs, isLoading, isError, refetch, isFetching } = useJobs({
    limit: 50,
  });

  return (
    <section aria-labelledby="job-list-title">
      <div className="mb-4 flex items-center justify-between">
        <h2
          id="job-list-title"
          className="text-foreground text-base font-semibold"
        >
          {t("admin.list.title")}
        </h2>
        <Button
          variant="outline"
          size="sm"
          onClick={() => void refetch()}
          disabled={isFetching}
          aria-label={t("admin.list.refresh")}
          className="gap-1.5"
        >
          <RefreshCw
            className={`h-3.5 w-3.5 ${isFetching ? "animate-spin" : ""}`}
            aria-hidden="true"
          />
          {t("admin.list.refresh")}
        </Button>
      </div>

      {isLoading && <JobSkeleton />}

      {!isLoading && isError && (
        <div className="border-border bg-destructive/5 flex flex-col items-center gap-3 rounded-lg border p-6 text-center">
          <p className="text-destructive text-sm">{t("common.errorTitle")}</p>
          <Button
            variant="outline"
            size="sm"
            onClick={() => void refetch()}
          >
            {t("common.retry")}
          </Button>
        </div>
      )}

      {!isLoading && !isError && (!jobs || jobs.length === 0) && (
        <AdminEmpty
          title={t("admin.list.empty.title")}
          body={t("admin.list.empty.body")}
        />
      )}

      {!isLoading && !isError && jobs && jobs.length > 0 && (
        <div className="border-border overflow-hidden rounded-lg border">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-border bg-muted/50 border-b text-xs">
                  <th className="px-4 py-3 text-left font-medium text-muted-foreground">
                    {t("admin.list.col.id")}
                  </th>
                  <th className="px-4 py-3 text-left font-medium text-muted-foreground">
                    {t("admin.list.col.kind")}
                  </th>
                  <th className="px-4 py-3 text-left font-medium text-muted-foreground">
                    {t("admin.list.col.status")}
                  </th>
                  <th className="px-4 py-3 text-left font-medium text-muted-foreground">
                    {t("admin.list.col.progress")}
                  </th>
                  <th className="px-4 py-3 text-left font-medium text-muted-foreground">
                    {t("admin.list.col.startedAt")}
                  </th>
                  <th className="px-4 py-3 text-left font-medium text-muted-foreground">
                    {t("admin.list.col.duration")}
                  </th>
                </tr>
              </thead>
              <tbody>
                {jobs.map((job) => (
                  <JobRow
                    key={job.job_id}
                    job={job}
                    onClick={() => onSelectJob(job.job_id)}
                  />
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </section>
  );
}
