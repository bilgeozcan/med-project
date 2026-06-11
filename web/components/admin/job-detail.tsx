"use client";

import { useCallback } from "react";
import { useTranslations } from "next-intl";
import { Download, XCircle } from "lucide-react";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetDescription,
  SheetFooter,
} from "@/components/ui/sheet";
import { Button } from "@/components/ui/button";
import {
  AlertDialog,
  AlertDialogAction,
  AlertDialogCancel,
  AlertDialogContent,
  AlertDialogDescription,
  AlertDialogFooter,
  AlertDialogHeader,
  AlertDialogTitle,
  AlertDialogTrigger,
} from "@/components/ui/alert-dialog";
import { JobStatusPill } from "@/components/admin/job-status-pill";
import { LogViewer } from "@/components/admin/log-viewer";
import { useJob, useCancelJob } from "@/lib/hooks/use-jobs";
import { useJobLogs } from "@/lib/hooks/use-job-logs";
import type { JobStatus } from "@/lib/schemas/jobs";
import { toast } from "sonner";

interface JobDetailProps {
  jobId: string | null;
  open: boolean;
  onOpenChange: (open: boolean) => void;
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

function formatDateTime(iso: string | null): string {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleString("tr-TR");
  } catch {
    return iso;
  }
}

const TERMINAL_STATUSES: JobStatus[] = ["succeeded", "failed", "canceled"];

export function JobDetail({ jobId, open, onOpenChange }: JobDetailProps) {
  const t = useTranslations();
  const { data: job, isLoading } = useJob(open ? jobId : null);
  const cancelMutation = useCancelJob();

  const isTerminal = job ? TERMINAL_STATUSES.includes(job.status) : false;
  const canCancel = job
    ? job.status === "queued" || job.status === "running"
    : false;

  // SSE logs — only connect when sheet is open and job is not terminal
  const { lines, connectionStatus, doneEvent } = useJobLogs(
    open && jobId ? jobId : null,
    open && !isTerminal,
  );

  const handleCancel = useCallback(async () => {
    if (!jobId) return;
    try {
      await cancelMutation.mutateAsync(jobId);
      toast.success(t("admin.detail.cancel") + " — OK");
    } catch {
      toast.error(t("common.error"));
    }
  }, [jobId, cancelMutation, t]);

  const handleDownloadLogs = useCallback(() => {
    if (!job) return;
    // Combine SSE lines + log_tail
    const content = [
      ...(job.log_tail ? [job.log_tail] : []),
      ...lines.map((l) => `[${l.ts}] [${l.level}] ${l.message}`),
    ].join("\n");

    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `job_${job.job_id}.txt`;
    a.click();
    URL.revokeObjectURL(url);
  }, [job, lines]);

  const statusLabel = job
    ? t(`admin.status.${job.status}` as Parameters<typeof t>[0])
    : "";

  const connectionPillClass = {
    connecting: "bg-muted text-muted-foreground",
    live: "bg-[hsl(var(--success)/0.15)] text-[hsl(var(--success))]",
    reconnecting: "bg-[hsl(var(--warning)/0.15)] text-[hsl(var(--warning))]",
    disconnected: "bg-muted text-muted-foreground",
  }[connectionStatus];

  return (
    <Sheet open={open} onOpenChange={onOpenChange}>
      <SheetContent
        className="sm:max-w-2xl overflow-y-auto"
        side="right"
      >
        <SheetHeader className="pr-8">
          <SheetTitle>
            {t("admin.detail.title")}
            {job && (
              <span className="text-muted-foreground ml-2 text-sm font-normal">
                #{job.job_id.slice(-8)}
              </span>
            )}
          </SheetTitle>
          {job && (
            <SheetDescription className="flex items-center gap-2">
              <JobStatusPill status={job.status} label={statusLabel} />
              {!isTerminal && (
                <span
                  className={`inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium ${connectionPillClass}`}
                >
                  {connectionStatus === "live" && (
                    <span className="h-1.5 w-1.5 rounded-full bg-current" />
                  )}
                  {connectionStatus}
                </span>
              )}
            </SheetDescription>
          )}
        </SheetHeader>

        {isLoading && (
          <div className="text-muted-foreground p-4 text-sm">
            {t("common.loading")}
          </div>
        )}

        {job && (
          <div className="space-y-6 p-4">
            {/* Metadata */}
            <div className="grid grid-cols-2 gap-4 text-sm">
              <div>
                <p className="text-muted-foreground text-xs">{t("admin.list.col.kind")}</p>
                <p className="mt-0.5 font-medium capitalize">{job.kind}</p>
              </div>
              <div>
                <p className="text-muted-foreground text-xs">{t("admin.list.col.status")}</p>
                <p className="mt-0.5">
                  <JobStatusPill status={job.status} label={statusLabel} />
                </p>
              </div>
              <div>
                <p className="text-muted-foreground text-xs">{t("admin.list.col.startedAt")}</p>
                <p className="mt-0.5">{formatDateTime(job.started_at)}</p>
              </div>
              <div>
                <p className="text-muted-foreground text-xs">{t("admin.detail.duration", { mm: "00", ss: "00" })}</p>
                <p className="mt-0.5 font-mono">
                  {formatDuration(job.started_at, job.finished_at)}
                </p>
              </div>
              {job.exit_code !== null && (
                <div>
                  <p className="text-muted-foreground text-xs">Exit code</p>
                  <p className="font-mono">{job.exit_code}</p>
                </div>
              )}
              {job.error && (
                <div className="col-span-2">
                  <p className="text-muted-foreground text-xs">{t("common.error")}</p>
                  <p className="text-destructive mt-0.5 text-xs">{job.error}</p>
                </div>
              )}
            </div>

            {/* Params */}
            <div>
              <p className="text-muted-foreground mb-2 text-xs font-medium uppercase tracking-wide">
                {t("admin.detail.tabs.params")}
              </p>
              <pre className="bg-muted overflow-auto rounded-lg p-3 text-xs leading-relaxed">
                {JSON.stringify(job.params, null, 2)}
              </pre>
            </div>

            {/* Artifacts */}
            {job.artifacts && job.artifacts.length > 0 && (
              <div>
                <p className="text-muted-foreground mb-2 text-xs font-medium uppercase tracking-wide">
                  {t("admin.detail.tabs.artifacts")}
                </p>
                <ul className="space-y-1">
                  {job.artifacts.map((a) => (
                    <li key={a.path} className="text-sm">
                      <span className="font-medium">{a.name}</span>{" "}
                      <span className="text-muted-foreground">
                        ({(a.size_bytes / 1024).toFixed(1)} KB)
                      </span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* Logs */}
            <div>
              <p className="text-muted-foreground mb-2 text-xs font-medium uppercase tracking-wide">
                {t("admin.detail.tabs.logs")}
              </p>
              <LogViewer
                lines={lines}
                doneEvent={doneEvent}
                newLinesLabel={t("admin.logs.newLines")}
                atBottomLabel={t("admin.logs.atBottom")}
                emptyLabel={t("admin.logs.empty")}
                completedLabel={(exit) =>
                  t("admin.logs.completed", { exit: String(exit ?? 0) })
                }
              />
            </div>
          </div>
        )}

        <SheetFooter className="px-4 pb-4 pt-2">
          <Button
            variant="outline"
            size="sm"
            onClick={handleDownloadLogs}
            disabled={!job || (lines.length === 0 && !job.log_tail)}
            className="gap-1.5"
          >
            <Download className="h-4 w-4" />
            {t("admin.detail.downloadLogs")}
          </Button>

          {canCancel && (
            <AlertDialog>
              <AlertDialogTrigger>
                <Button
                  variant="destructive"
                  size="sm"
                  disabled={cancelMutation.isPending}
                  className="gap-1.5"
                  type="button"
                >
                  <XCircle className="h-4 w-4" />
                  {t("admin.detail.cancel")}
                </Button>
              </AlertDialogTrigger>
              <AlertDialogContent>
                <AlertDialogHeader>
                  <AlertDialogTitle>
                    {t("admin.detail.cancel")}
                  </AlertDialogTitle>
                  <AlertDialogDescription>
                    Bu işi iptal etmek istediğinizden emin misiniz? Bu işlem geri alınamaz.
                  </AlertDialogDescription>
                </AlertDialogHeader>
                <AlertDialogFooter>
                  <AlertDialogCancel>
                    {t("admin.config.cancel")}
                  </AlertDialogCancel>
                  <AlertDialogAction
                    variant="destructive"
                    onClick={() => void handleCancel()}
                  >
                    {t("admin.detail.cancel")}
                  </AlertDialogAction>
                </AlertDialogFooter>
              </AlertDialogContent>
            </AlertDialog>
          )}
        </SheetFooter>
      </SheetContent>
    </Sheet>
  );
}
