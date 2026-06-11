"use client";

import { useCallback, useEffect, useRef, useSyncExternalStore } from "react";
import { ChevronDown } from "lucide-react";
import { cn } from "@/lib/utils";
import type { LogLine } from "@/lib/hooks/use-job-logs";
import { Button } from "@/components/ui/button";

interface LogViewerProps {
  lines: LogLine[];
  doneEvent: { status: string; exit_code: number | null } | null;
  newLinesLabel: string;
  atBottomLabel: string;
  completedLabel: (exit: number | null) => string;
  emptyLabel: string;
}

const LEVEL_CLASS: Record<string, string> = {
  INFO: "text-muted-foreground",
  WARN: "text-[hsl(var(--warning))]",
  ERROR: "text-[hsl(var(--destructive))]",
};

function formatTs(ts: string): string {
  try {
    return new Date(ts).toLocaleTimeString("tr-TR", {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
  } catch {
    return ts;
  }
}

// Tiny mutable store so we can update scroll/line state without setState-in-effect.
function makeScrollStore() {
  let isAtBottom = true;
  let hasNewLines = false;
  const listeners = new Set<() => void>();
  const notify = () => listeners.forEach((l) => l());
  const getSnapshot = () => ({ isAtBottom, hasNewLines });
  const subscribe = (l: () => void) => {
    listeners.add(l);
    return () => listeners.delete(l);
  };
  return {
    subscribe,
    getSnapshot,
    setAtBottom(v: boolean) {
      isAtBottom = v;
      if (v) hasNewLines = false;
      notify();
    },
    setHasNewLines(v: boolean) {
      hasNewLines = v;
      notify();
    },
  };
}

export function LogViewer({
  lines,
  doneEvent,
  newLinesLabel,
  atBottomLabel,
  completedLabel,
  emptyLabel,
}: LogViewerProps) {
  const scrollRef = useRef<HTMLDivElement>(null);
  const storeRef = useRef<ReturnType<typeof makeScrollStore> | null>(null);
  const getStore = useCallback(() => {
    if (storeRef.current === null) storeRef.current = makeScrollStore();
    return storeRef.current;
  }, []);

  const subscribe = useCallback(
    (l: () => void) => getStore().subscribe(l),
    [getStore],
  );
  const getSnapshot = useCallback(() => getStore().getSnapshot(), [getStore]);

  const { isAtBottom, hasNewLines } = useSyncExternalStore(
    subscribe,
    getSnapshot,
    getSnapshot,
  );

  const prevLinesLenRef = useRef(0);

  // Detect if user is at bottom — called from scroll event handler, not effect.
  const handleScroll = useCallback(() => {
    const el = scrollRef.current;
    if (!el) return;
    const threshold = 32;
    const atBottom =
      el.scrollHeight - el.scrollTop - el.clientHeight <= threshold;
    getStore().setAtBottom(atBottom);
  }, [getStore]);

  // Auto-scroll when lines arrive — only touches DOM and store (no setState).
  useEffect(() => {
    if (lines.length === prevLinesLenRef.current) return;
    prevLinesLenRef.current = lines.length;

    const store = getStore();
    const snapshot = store.getSnapshot();
    if (snapshot.isAtBottom) {
      const el = scrollRef.current;
      if (el) {
        const prefersReduced = window.matchMedia(
          "(prefers-reduced-motion: reduce)",
        ).matches;
        el.scrollTo({
          top: el.scrollHeight,
          behavior: prefersReduced ? "auto" : "smooth",
        });
      }
    } else {
      store.setHasNewLines(true);
    }
  }, [lines, getStore]);

  const scrollToBottom = useCallback(() => {
    const el = scrollRef.current;
    if (!el) return;
    el.scrollTo({ top: el.scrollHeight, behavior: "smooth" });
    getStore().setAtBottom(true);
  }, [getStore]);

  return (
    <div className="relative flex flex-col">
      <div
        ref={scrollRef}
        onScroll={handleScroll}
        className="bg-muted/40 border-border max-h-96 min-h-48 overflow-y-auto rounded-lg border font-mono text-xs"
        aria-live="polite"
        aria-label={atBottomLabel}
      >
        {lines.length === 0 && !doneEvent ? (
          <div className="text-muted-foreground flex h-full items-center justify-center p-6">
            {emptyLabel}
          </div>
        ) : (
          <div className="space-y-0.5 p-3">
            {lines.map((line, i) => (
              <div key={i} className="flex gap-2 leading-relaxed">
                <span className="text-muted-foreground shrink-0 select-none">
                  {formatTs(line.ts)}
                </span>
                <span
                  className={cn(
                    "shrink-0 select-none font-semibold",
                    LEVEL_CLASS[line.level] ?? "text-muted-foreground",
                  )}
                >
                  [{line.level}]
                </span>
                <span className="text-foreground break-all">
                  {line.message}
                </span>
              </div>
            ))}
            {doneEvent && (
              <div className="text-muted-foreground mt-2 border-t pt-2 text-center select-none">
                {completedLabel(doneEvent.exit_code)}
              </div>
            )}
          </div>
        )}
      </div>

      {hasNewLines && !isAtBottom && (
        <div className="absolute right-3 bottom-3">
          <Button
            size="sm"
            variant="secondary"
            onClick={scrollToBottom}
            className="gap-1.5 shadow-sm"
          >
            <ChevronDown className="h-3.5 w-3.5" />
            {newLinesLabel}
          </Button>
        </div>
      )}
    </div>
  );
}
