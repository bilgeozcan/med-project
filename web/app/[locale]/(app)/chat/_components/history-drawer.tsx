"use client";

import { Clock, MessageSquareText, History } from "lucide-react";
import { useTranslations } from "next-intl";
import { Button } from "@/components/ui/button";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import { ConfidencePill } from "./confidence-pill";
import type { RagQueryResponse } from "@/lib/schemas/rag";

export interface HistoryEntry {
  id: string;
  complaint: string;
  result: RagQueryResponse;
  timestamp: Date;
}

interface HistoryDrawerProps {
  history: HistoryEntry[];
  onSelectEntry: (entry: HistoryEntry) => void;
}

export function HistoryDrawer({ history, onSelectEntry }: HistoryDrawerProps) {
  const t = useTranslations("chat");

  return (
    <Sheet>
      <SheetTrigger
        render={
          <Button variant="outline" size="sm" className="gap-2" />
        }
        aria-label={t("history.open")}
      >
        <History className="h-4 w-4" aria-hidden="true" />
        <span className="hidden sm:inline">{t("history.open")}</span>
      </SheetTrigger>
      <SheetContent side="right" className="w-full sm:max-w-md">
        <SheetHeader className="pb-4 border-b border-border">
          <SheetTitle className="flex items-center gap-2">
            <Clock className="h-4 w-4" aria-hidden="true" />
            {t("history.title")}
          </SheetTitle>
        </SheetHeader>

        {history.length === 0 ? (
          <div className="flex flex-col items-center gap-3 py-12 text-center px-4">
            <MessageSquareText
              className="h-8 w-8 text-muted-foreground"
              aria-hidden="true"
            />
            <p className="text-sm text-muted-foreground">
              {t("history.empty")}
            </p>
          </div>
        ) : (
          <ul className="mt-4 space-y-2 overflow-y-auto" role="list">
            {history.map((entry) => (
              <li key={entry.id}>
                <button
                  type="button"
                  onClick={() => onSelectEntry(entry)}
                  className="w-full rounded-lg border border-border bg-card p-3 text-left transition-colors hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                >
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-sm font-medium text-foreground line-clamp-2 flex-1">
                      {entry.complaint}
                    </p>
                    <ConfidencePill
                      value={entry.result.confidence}
                      className="shrink-0"
                    />
                  </div>
                  <div className="mt-1 flex items-center justify-between gap-2">
                    <span className="text-xs text-muted-foreground">
                      {entry.result.branch} · {entry.result.medical_term_tr}
                    </span>
                    <time
                      dateTime={entry.timestamp.toISOString()}
                      className="text-xs text-muted-foreground tabular-nums"
                    >
                      {entry.timestamp.toLocaleTimeString("tr-TR", {
                        hour: "2-digit",
                        minute: "2-digit",
                      })}
                    </time>
                  </div>
                </button>
              </li>
            ))}
          </ul>
        )}
      </SheetContent>
    </Sheet>
  );
}
