"use client";

import { CheckCircle2, AlertTriangle } from "lucide-react";
import { useTranslations } from "next-intl";
import {
  Tooltip,
  TooltipContent,
  TooltipTrigger,
} from "@/components/ui/tooltip";
import { cn } from "@/lib/utils";

interface IcdBadgeProps {
  code: string | null;
  isValid: boolean;
  officialName: string;
  note: string;
}

export function IcdBadge({ code, isValid, officialName, note }: IcdBadgeProps) {
  const t = useTranslations("chat");

  if (!code) return null;

  const tooltipText =
    note.trim()
      ? note
      : isValid
        ? officialName
        : t("result.icd10Invalid");

  return (
    <Tooltip>
      <TooltipTrigger
        className={cn(
          "inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-sm font-mono transition-colors",
          isValid
            ? "border-[hsl(var(--success)/0.4)] bg-[hsl(var(--success)/0.08)] text-[hsl(var(--success))]"
            : "border-[hsl(var(--warning)/0.4)] bg-[hsl(var(--warning)/0.08)] text-[hsl(var(--warning))]",
        )}
        aria-label={`ICD-10 ${code} — ${isValid ? t("result.icd10Valid") : t("result.icd10Invalid")}`}
      >
        {isValid ? (
          <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
        ) : (
          <AlertTriangle className="h-3.5 w-3.5" aria-hidden="true" />
        )}
        {code}
        {officialName && (
          <span className="font-sans font-normal text-xs opacity-75">
            {officialName}
          </span>
        )}
      </TooltipTrigger>
      <TooltipContent>
        <p>{tooltipText}</p>
      </TooltipContent>
    </Tooltip>
  );
}
