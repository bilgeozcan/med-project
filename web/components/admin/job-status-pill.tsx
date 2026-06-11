"use client";

import {
  Ban,
  CheckCircle2,
  Clock,
  Loader2,
  XCircle,
} from "lucide-react";
import { cn } from "@/lib/utils";
import type { JobStatus } from "@/lib/schemas/jobs";

interface JobStatusPillProps {
  status: JobStatus;
  label: string;
  className?: string;
}

const STATUS_CONFIG: Record<
  JobStatus,
  {
    icon: React.ElementType;
    className: string;
    spin: boolean;
  }
> = {
  queued: {
    icon: Clock,
    className: "bg-muted text-muted-foreground",
    spin: false,
  },
  running: {
    icon: Loader2,
    className: "bg-[hsl(var(--info)/0.15)] text-[hsl(var(--info))]",
    spin: true,
  },
  succeeded: {
    icon: CheckCircle2,
    className: "bg-[hsl(var(--success)/0.15)] text-[hsl(var(--success))]",
    spin: false,
  },
  failed: {
    icon: XCircle,
    className:
      "bg-[hsl(var(--destructive)/0.15)] text-[hsl(var(--destructive))]",
    spin: false,
  },
  canceled: {
    icon: Ban,
    className: "bg-muted text-muted-foreground",
    spin: false,
  },
};

export function JobStatusPill({ status, label, className }: JobStatusPillProps) {
  const config = STATUS_CONFIG[status];
  const Icon = config.icon;

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium",
        config.className,
        className,
      )}
    >
      <Icon
        className={cn(
          "h-3.5 w-3.5",
          // Running spinners must keep animating even under prefers-reduced-motion
          // because they convey live state (a11y exception)
          config.spin && "animate-spin",
        )}
        aria-label={label}
        aria-hidden={!config.spin}
      />
      {label}
    </span>
  );
}
