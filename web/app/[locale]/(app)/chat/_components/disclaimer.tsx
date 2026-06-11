"use client";

import { useState } from "react";
import { AlertTriangle, X } from "lucide-react";
import { useTranslations } from "next-intl";

export function Disclaimer() {
  const t = useTranslations("chat");
  const [dismissed, setDismissed] = useState(false);

  if (dismissed) return null;

  return (
    <div
      role="note"
      className="sticky bottom-0 z-10 flex items-center justify-between gap-3 border-t border-warning/30 bg-warning/10 px-4 py-2.5 text-sm"
    >
      <div className="flex items-center gap-2 min-w-0">
        <AlertTriangle
          className="h-4 w-4 shrink-0 text-warning"
          aria-hidden="true"
        />
        <span className="text-foreground/80">{t("disclaimer")}</span>
      </div>
      <button
        type="button"
        onClick={() => setDismissed(true)}
        className="shrink-0 rounded-md p-1 text-foreground/60 transition-colors hover:bg-warning/20 hover:text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
        aria-label="Bildirimi kapat"
      >
        <X className="h-4 w-4" aria-hidden="true" />
      </button>
    </div>
  );
}
