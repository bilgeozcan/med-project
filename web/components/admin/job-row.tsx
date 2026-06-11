"use client";

import { useTranslations } from "next-intl";
import { JobStatusPill } from "@/components/admin/job-status-pill";
import { Progress, ProgressTrack, ProgressIndicator } from "@/components/ui/progress";
import type { Job } from "@/lib/schemas/jobs";

interface JobRowProps {
  job: Job;
  onClick: () => void;
}

function formatRelativeTime(iso: string | null): string {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleString("tr-TR", {
      day: "2-digit",
      month: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

function formatDuration(startedAt: string | null, finishedAt: string | null): string {
  if (!startedAt) return "—";
  const start = new Date(startedAt).getTime();
  const end = finishedAt ? new Date(finishedAt).getTime() : Date.now();
  const seconds = Math.floor((end - start) / 1000);
  const mm = String(Math.floor(seconds / 60)).padStart(2, "0");
  const ss = String(seconds % 60).padStart(2, "0");
  return `${mm}:${ss}`;
}

export function JobRow({ job, onClick }: JobRowProps) {
  const t = useTranslations();
  const statusLabel = t(`admin.status.${job.status}` as Parameters<typeof t>[0]);

  return (
    <tr
      className="border-border hover:bg-muted/50 cursor-pointer border-b transition-colors last:border-0"
      onClick={onClick}
      role="button"
      tabIndex={0}
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          onClick();
        }
      }}
      aria-label={`${t("admin.list.col.kind")}: ${job.kind} — ${statusLabel}`}
    >
      <td className="px-4 py-3 font-mono text-xs text-muted-foreground">
        #{job.job_id.slice(-8)}
      </td>
      <td className="px-4 py-3 text-sm font-medium capitalize">{job.kind}</td>
      <td className="px-4 py-3">
        <JobStatusPill status={job.status} label={statusLabel} />
      </td>
      <td className="px-4 py-3 min-w-[120px]">
        {job.progress !== null ? (
          <div className="flex items-center gap-2">
            <Progress value={job.progress * 100} className="flex-1">
              <ProgressTrack>
                <ProgressIndicator />
              </ProgressTrack>
            </Progress>
            <span className="text-muted-foreground w-10 text-right font-mono text-xs tabular-nums">
              {Math.round(job.progress * 100)}%
            </span>
          </div>
        ) : (
          <div className="flex items-center gap-2">
            <div className="bg-muted h-1 flex-1 rounded-full overflow-hidden">
              {(job.status === "running" || job.status === "queued") && (
                <div className="h-full w-1/3 bg-primary rounded-full animate-pulse" />
              )}
            </div>
            <span className="text-muted-foreground w-10 text-right font-mono text-xs">
              —
            </span>
          </div>
        )}
      </td>
      <td className="px-4 py-3 text-xs text-muted-foreground whitespace-nowrap">
        {formatRelativeTime(job.started_at ?? job.created_at)}
      </td>
      <td className="px-4 py-3 font-mono text-xs text-muted-foreground tabular-nums">
        {formatDuration(job.started_at, job.finished_at)}
      </td>
    </tr>
  );
}
