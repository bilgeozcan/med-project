"use client";

import { useState } from "react";
import { useTranslations } from "next-intl";
import { Info, Wifi, WifiOff } from "lucide-react";
import { Alert, AlertDescription } from "@/components/ui/alert";
import { JobLauncher } from "@/components/admin/job-launcher";
import { JobConfigSheet } from "@/components/admin/job-config-sheet";
import { JobList } from "@/components/admin/job-list";
import { JobDetail } from "@/components/admin/job-detail";
import { useHealth } from "@/lib/hooks/use-health";
import type { JobKind } from "@/lib/schemas/jobs";
import type { BranchItem } from "@/lib/api/meta";

interface AdminClientProps {
  branches: BranchItem[];
}

export function AdminClient({ branches }: AdminClientProps) {
  const t = useTranslations();

  // Health
  const { data: health, isError: healthError, isPending: healthPending } = useHealth();
  const isServerDown = healthError || (!healthPending && !health);

  // Config sheet state
  const [configKind, setConfigKind] = useState<JobKind | null>(null);
  const [configOpen, setConfigOpen] = useState(false);

  // Detail sheet state
  const [selectedJobId, setSelectedJobId] = useState<string | null>(null);
  const [detailOpen, setDetailOpen] = useState(false);

  const handleSelectKind = (kind: JobKind) => {
    setConfigKind(kind);
    setConfigOpen(true);
  };

  const handleSelectJob = (jobId: string) => {
    setSelectedJobId(jobId);
    setDetailOpen(true);
  };

  const handleConfigOpenChange = (open: boolean) => {
    setConfigOpen(open);
    if (!open) setConfigKind(null);
  };

  const handleDetailOpenChange = (open: boolean) => {
    setDetailOpen(open);
    if (!open) setSelectedJobId(null);
  };

  return (
    <div className="space-y-8">
      {/* Health indicator */}
      <div className="flex items-center justify-between">
        <div /> {/* spacer */}
        <div
          className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold ${
            isServerDown
              ? "border-destructive/30 bg-destructive/10 text-destructive"
              : "border-border bg-muted text-foreground"
          }`}
          role="status"
          aria-live="polite"
        >
          {isServerDown ? (
            <>
              <WifiOff className="h-3.5 w-3.5" aria-hidden="true" />
              {t("admin.health.disconnected")}
            </>
          ) : (
            <>
              <Wifi className="h-3.5 w-3.5" aria-hidden="true" />
              {t("admin.health.connected")}
            </>
          )}
        </div>
      </div>

      {/* Localhost-only warning — always visible per spec */}
      <Alert>
        <Info className="h-4 w-4" aria-hidden="true" />
        <AlertDescription>
          Bu sayfa yerel kullanım içindir; yetkilendirme yoktur.
        </AlertDescription>
      </Alert>

      {/* Job launcher tiles */}
      <JobLauncher
        onSelectKind={handleSelectKind}
        serverDown={!!isServerDown}
        serverDownLabel={t("admin.health.disconnected")}
      />

      {/* Job list */}
      <JobList onSelectJob={handleSelectJob} />

      {/* Config sheet */}
      <JobConfigSheet
        kind={configKind}
        open={configOpen}
        onOpenChange={handleConfigOpenChange}
        branches={branches}
      />

      {/* Detail sheet */}
      <JobDetail
        jobId={selectedJobId}
        open={detailOpen}
        onOpenChange={handleDetailOpenChange}
      />
    </div>
  );
}
