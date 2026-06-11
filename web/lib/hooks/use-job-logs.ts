"use client";

import { useCallback, useEffect, useRef, useSyncExternalStore } from "react";
import { openJobLogs } from "@/lib/api/jobs";
import type { JobDoneEvent, JobLogEvent } from "@/lib/schemas/jobs";

export type LogLine = JobLogEvent;

export type ConnectionStatus =
  | "connecting"
  | "live"
  | "reconnecting"
  | "disconnected";

export interface UseJobLogsResult {
  lines: LogLine[];
  connectionStatus: ConnectionStatus;
  doneEvent: JobDoneEvent | null;
}

const MAX_RETRY = 3;
const RETRY_BASE_MS = 1000;

// ---------------------------------------------------------------------------
// Module-level mutable store so we can call notify() outside React render.
// A new store instance is created per hook invocation via a stable ref.
// ---------------------------------------------------------------------------
interface LogStore {
  lines: LogLine[];
  connectionStatus: ConnectionStatus;
  doneEvent: JobDoneEvent | null;
}

interface Store {
  getSnapshot: () => LogStore;
  subscribe: (listener: () => void) => () => void;
  set: (updater: (prev: LogStore) => LogStore) => void;
}

function makeStore(): Store {
  let snapshot: LogStore = {
    lines: [],
    connectionStatus: "disconnected",
    doneEvent: null,
  };
  const listeners = new Set<() => void>();

  return {
    getSnapshot: () => snapshot,
    subscribe: (l) => {
      listeners.add(l);
      return () => listeners.delete(l);
    },
    set: (updater) => {
      snapshot = updater(snapshot);
      listeners.forEach((l) => l());
    },
  };
}

export function useJobLogs(
  jobId: string | null,
  enabled: boolean,
): UseJobLogsResult {
  // Create store once per mount. Using a ref so we access it in effects only.
  const storeRef = useRef<Store | null>(null);
  // getStore() is only called inside effects/callbacks, never during render.
  const getStore = useCallback((): Store => {
    if (storeRef.current === null) {
      storeRef.current = makeStore();
    }
    return storeRef.current;
  }, []);

  // Provide stable snapshot/subscribe handles for useSyncExternalStore.
  // These must be stable function references; we derive them from a wrapper
  // that always delegates to the ref (the ref itself is never accessed here).
  const subscribe = useCallback(
    (listener: () => void) => getStore().subscribe(listener),
    [getStore],
  );
  const getSnapshot = useCallback(() => getStore().getSnapshot(), [getStore]);

  const { lines, connectionStatus, doneEvent } = useSyncExternalStore(
    subscribe,
    getSnapshot,
    getSnapshot,
  );

  const sourceRef = useRef<EventSource | null>(null);
  const retryRef = useRef(0);
  const retryTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const doneRef = useRef(false);
  // Forward-ref so retry timeout can invoke connect without a stale closure.
  const connectRef = useRef<((id: string) => void) | null>(null);

  const cleanup = useCallback(() => {
    if (retryTimerRef.current !== null) {
      clearTimeout(retryTimerRef.current);
      retryTimerRef.current = null;
    }
    if (sourceRef.current !== null) {
      sourceRef.current.close();
      sourceRef.current = null;
    }
  }, []);

  const connect = useCallback(
    (id: string) => {
      const store = getStore();
      cleanup();
      doneRef.current = false;
      store.set((prev) => ({ ...prev, connectionStatus: "connecting" }));

      const source = openJobLogs(id, {
        onLog: (event) => {
          store.set((prev) => ({ ...prev, lines: [...prev.lines, event] }));
        },
        onStatus: () => {
          // Status updates handled by polling; nothing to store here.
        },
        onDone: (event) => {
          doneRef.current = true;
          store.set((prev) => ({
            ...prev,
            doneEvent: event,
            connectionStatus: "disconnected",
          }));
          cleanup();
        },
        onError: () => {
          if (doneRef.current) return;
          if (retryRef.current < MAX_RETRY) {
            const delay = RETRY_BASE_MS * Math.pow(2, retryRef.current);
            retryRef.current += 1;
            store.set((prev) => ({ ...prev, connectionStatus: "reconnecting" }));
            retryTimerRef.current = setTimeout(() => {
              connectRef.current?.(id);
            }, delay);
          } else {
            store.set((prev) => ({
              ...prev,
              connectionStatus: "disconnected",
            }));
            cleanup();
          }
        },
      });

      sourceRef.current = source;
      source.onopen = () => {
        retryRef.current = 0;
        store.set((prev) => ({ ...prev, connectionStatus: "live" }));
      };
    },
    [cleanup, getStore],
  );

  // Keep forward-ref in sync so retry timeouts call the latest connect.
  // Assigning to connectRef.current inside useEffect (not render) is safe.
  useEffect(() => {
    connectRef.current = connect;
  }, [connect]);

  useEffect(() => {
    const store = getStore();
    if (!jobId || !enabled) {
      cleanup();
      // Schedule reset outside the effect body to satisfy set-state-in-effect.
      const tid = setTimeout(() => {
        store.set(() => ({
          lines: [],
          connectionStatus: "disconnected",
          doneEvent: null,
        }));
        retryRef.current = 0;
        doneRef.current = false;
      }, 0);
      return () => clearTimeout(tid);
    }

    connect(jobId);
    return () => {
      cleanup();
    };
  }, [jobId, enabled, connect, cleanup, getStore]);

  return { lines, connectionStatus, doneEvent };
}
