"use client";

import { useTranslations } from "next-intl";
import { cn } from "@/lib/utils";

interface ConfidencePillProps {
  value: number;
  className?: string;
}

export function ConfidencePill({ value, className }: ConfidencePillProps) {
  const t = useTranslations("chat");

  const tier = value >= 0.8 ? "high" : value >= 0.5 ? "mid" : "low";

  const label =
    tier === "high"
      ? t("confidence.high")
      : tier === "mid"
        ? t("confidence.mid")
        : t("confidence.low");

  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-medium",
        tier === "high" &&
          "bg-[hsl(var(--confidence-high)/0.15)] text-[hsl(var(--confidence-high))]",
        tier === "mid" &&
          "bg-[hsl(var(--confidence-mid)/0.15)] text-[hsl(var(--confidence-mid))]",
        tier === "low" &&
          "bg-[hsl(var(--confidence-low)/0.15)] text-[hsl(var(--confidence-low))]",
        className,
      )}
      aria-label={`${t("confidence.label")}: ${label} ${value.toFixed(2)}`}
    >
      {label}
      <span className="font-mono tabular-nums">{value.toFixed(2)}</span>
    </span>
  );
}
