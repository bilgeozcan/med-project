"use client";

import { useState, useCallback } from "react";
import { useTranslations } from "next-intl";
import { useQuery, useMutation } from "@tanstack/react-query";
import {
  Sparkles,
  Search,
  ChevronLeft,
  ChevronRight,
  AlertCircle,
  Layers,
  Database,
  Eye,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { Alert, AlertTitle, AlertDescription } from "@/components/ui/alert";
import { Skeleton } from "@/components/ui/skeleton";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog";
import { cn } from "@/lib/utils";
import {
  getEmbeddingStats,
  searchEmbeddings,
  listEmbeddingChunks,
} from "@/lib/api/embeddings";
import type {
  EmbeddingStats,
  EmbeddingSearchResponse,
  EmbeddingChunksResponse,
  EmbeddingChunk,
} from "@/lib/api/embeddings";
import type { ApiError } from "@/lib/api/client";

type SearchMode = "hybrid" | "dense" | "sparse";
type DetailItem = {
  id: string;
  text: string;
  score?: number;
  rank?: number;
  metadata: Record<string, unknown>;
};

function isPipelineUnavailable(err: ApiError | Error): boolean {
  return "code" in err && (err as ApiError).code === "pipeline_unavailable";
}

function isDenseAvailable(stats?: EmbeddingStats): boolean {
  return Boolean(
    stats &&
      stats.vector_backend !== "bm25" &&
      (stats.embedding_loaded || stats.chroma_loaded),
  );
}

function stringifyMeta(value: unknown): string {
  if (Array.isArray(value)) return value.map(String).join(", ");
  if (typeof value === "object" && value !== null) return JSON.stringify(value);
  return String(value);
}

function DetailDialog({
  item,
  trigger,
}: {
  item: DetailItem;
  trigger: React.ReactElement;
}) {
  const hiddenMetaKeys = new Set(["normalized_text", "normalized_source_text"]);
  const metaEntries = Object.entries(item.metadata).filter(
    ([key, value]) =>
      !hiddenMetaKeys.has(key) && value !== null && value !== undefined && value !== "",
  );

  return (
    <Dialog>
      <DialogTrigger render={trigger} />
      <DialogContent className="max-h-[88svh] overflow-hidden sm:max-w-3xl">
        <DialogHeader>
          <DialogTitle className="pr-8 font-mono text-sm">{item.id}</DialogTitle>
          <DialogDescription>
            {item.rank ? `Rank #${item.rank}` : "Indexed chunk"}
            {item.score !== undefined ? ` - score ${item.score.toFixed(4)}` : ""}
          </DialogDescription>
        </DialogHeader>
        <div className="grid max-h-[68svh] gap-4 overflow-y-auto pr-1">
          <div className="rounded-lg border bg-muted/30 p-4">
            <p className="whitespace-pre-wrap text-sm leading-6 text-foreground">
              {item.text}
            </p>
          </div>
          {metaEntries.length > 0 && (
            <div className="grid gap-2 sm:grid-cols-2">
              {metaEntries.map(([key, value]) => (
                <div key={key} className="min-w-0 rounded-md border bg-card px-3 py-2">
                  <div className="text-[11px] font-medium uppercase tracking-wide text-muted-foreground">
                    {key}
                  </div>
                  <div className="mt-1 break-words text-xs text-foreground">
                    {stringifyMeta(value)}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </DialogContent>
    </Dialog>
  );
}

// ---------------------------------------------------------------------------
// Stats strip
// ---------------------------------------------------------------------------

function StatsStrip({ stats }: { stats: EmbeddingStats }) {
  const t = useTranslations("embeddings");
  const sourceEntries = Object.entries(stats.sources).sort((a, b) => b[1] - a[1]);
  const denseAvailable = isDenseAvailable(stats);

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-3">
        <div className="bg-card border rounded-lg px-4 py-3 flex flex-col gap-0.5 min-w-[120px]">
          <span className="text-2xl font-semibold text-foreground">
            {stats.total_chunks.toLocaleString()}
          </span>
          <span className="text-xs text-muted-foreground">{t("stats.totalChunks")}</span>
        </div>
        <div className="bg-card border rounded-lg px-4 py-3 flex flex-col gap-0.5 min-w-[200px]">
          <span className="text-sm font-medium text-foreground truncate max-w-[240px]">
            {stats.embedding_model}
          </span>
          <span className="text-xs text-muted-foreground">{t("stats.embeddingModel")}</span>
        </div>
        <div className="bg-card border rounded-lg px-4 py-3 flex flex-col gap-0.5 min-w-[180px]">
          <span className="text-sm font-medium uppercase text-foreground">
            {stats.vector_backend}
          </span>
          <span className="text-xs text-muted-foreground">active retrieval backend</span>
        </div>
        <div className="bg-card border rounded-lg px-4 py-3 flex flex-col gap-1">
          <div className="flex items-center gap-2">
            <span
              className={cn(
                "inline-block h-2 w-2 rounded-full",
                stats.bm25_loaded ? "bg-green-500" : "bg-red-400",
              )}
            />
            <span className="text-sm text-foreground">BM25</span>
          </div>
          <div className="flex items-center gap-2">
            <span
              className={cn(
                "inline-block h-2 w-2 rounded-full",
                denseAvailable ? "bg-green-500" : "bg-amber-400",
              )}
            />
            <span className="text-sm text-foreground">
              {denseAvailable ? t("stats.dense") : "Dense inactive"}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <span
              className={cn(
                "inline-block h-2 w-2 rounded-full",
                stats.chroma_loaded ? "bg-green-500" : "bg-muted-foreground/40",
              )}
            />
            <span className="text-sm text-foreground">Chroma files</span>
          </div>
        </div>
      </div>

      {!denseAvailable && (
        <Alert>
          <Database className="h-4 w-4" />
          <AlertTitle>Dense retrieval is not active</AlertTitle>
          <AlertDescription>
            Chroma files exist, but the running API is using BM25-only mode to avoid the
            backend crash we saw on Windows. Dense search is disabled until a stable dense
            backend is enabled.
          </AlertDescription>
        </Alert>
      )}

      {sourceEntries.length > 0 && (
        <div className="flex flex-wrap gap-2">
          {sourceEntries.map(([src, count]) => (
            <Badge key={src} variant="secondary" className="gap-1 text-xs">
              {src}
              <span className="text-muted-foreground">- {count.toLocaleString()}</span>
            </Badge>
          ))}
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Search result item
// ---------------------------------------------------------------------------

function ResultItem({
  result,
  rank,
  mode,
}: {
  result: EmbeddingSearchResponse["results"][number];
  rank: number;
  mode: string;
}) {
  const MAX_LEN = 200;
  const text = result.text;
  const truncated = text.length > MAX_LEN;
  const displayText = truncated ? text.slice(0, MAX_LEN) + "..." : text;

  const HIDDEN_META_KEYS = new Set(["normalized_text", "normalized_source_text"]);
  const metaEntries = Object.entries(result.metadata).filter(
    ([k, v]) => !HIDDEN_META_KEYS.has(k) && v !== null && v !== undefined && v !== "",
  );

  const scoreLabel =
    mode === "dense" ? "cosine" : mode === "sparse" ? "BM25" : "RRF";

  return (
    <div className="bg-card border rounded-lg p-4 space-y-3 overflow-hidden">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2 shrink-0 flex-wrap">
          <span className="text-xs font-mono text-muted-foreground bg-muted rounded px-1.5 py-0.5">
            #{rank}
          </span>
          <span className="text-xs font-mono tabular-nums text-foreground">
            <span className="text-muted-foreground">{scoreLabel}:</span>{" "}
            {result.score.toFixed(4)}
          </span>
          {mode === "hybrid" && result.cosine_score != null && (
            <span className="text-xs font-mono tabular-nums text-muted-foreground">
              cosine: {result.cosine_score.toFixed(4)}
            </span>
          )}
          {mode === "hybrid" && result.bm25_rank != null && (
            <span className="text-xs font-mono tabular-nums text-muted-foreground">
              bm25 rank: {result.bm25_rank}
            </span>
          )}
        </div>
        <span className="text-xs text-muted-foreground font-mono truncate">{result.id}</span>
      </div>

      <p className="min-h-[4.5rem] text-sm text-foreground leading-relaxed line-clamp-3">
        {displayText}
      </p>

      {metaEntries.length > 0 && (
        <div className="flex max-h-16 flex-wrap gap-1.5 overflow-hidden pt-1">
          {metaEntries.slice(0, 6).map(([key, val]) => (
            <Badge key={key} variant="outline" className="text-xs gap-1">
              <span className="text-muted-foreground">{key}:</span>
              <span className="max-w-[14rem] truncate">{stringifyMeta(val)}</span>
            </Badge>
          ))}
        </div>
      )}
      <DetailDialog
        item={result}
        trigger={
          <Button type="button" variant="outline" size="sm" className="mt-1 gap-2">
            <Eye className="h-3.5 w-3.5" aria-hidden="true" />
            View details
          </Button>
        }
      />
    </div>
  );
}

// ---------------------------------------------------------------------------
// Search panel
// ---------------------------------------------------------------------------

function SearchPanel({ stats }: { stats?: EmbeddingStats }) {
  const t = useTranslations("embeddings");
  const [query, setQuery] = useState("");
  const [topK, setTopK] = useState(10);
  const [mode, setMode] = useState<SearchMode>("hybrid");
  const denseAvailable = isDenseAvailable(stats);

  const {
    data,
    isPending,
    isError,
    error,
    mutate: runSearch,
    reset,
  } = useMutation<EmbeddingSearchResponse, ApiError | Error>({
    mutationFn: () => searchEmbeddings({ q: query, topK, mode }),
  });

  const handleSubmit = useCallback(
    (e: React.FormEvent) => {
      e.preventDefault();
      if (!query.trim()) return;
      reset();
      runSearch();
    },
    [query, runSearch, reset],
  );

  const modes: SearchMode[] = ["hybrid", "dense", "sparse"];

  return (
    <div className="space-y-4">
      <form onSubmit={handleSubmit} className="flex flex-col gap-3 sm:flex-row sm:items-end">
        <div className="flex-1 space-y-1">
          <label className="text-xs font-medium text-muted-foreground" htmlFor="emb-query">
            {t("search.queryLabel")}
          </label>
          <Input
            id="emb-query"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder={t("search.placeholder")}
            className="h-9"
          />
        </div>
        <div className="space-y-1">
          <label className="text-xs font-medium text-muted-foreground" htmlFor="emb-topk">
            {t("search.topK")}
          </label>
          <Input
            id="emb-topk"
            type="number"
            min={1}
            max={50}
            value={topK}
            onChange={(e) => setTopK(Math.max(1, Math.min(50, Number(e.target.value))))}
            className="h-9 w-20"
          />
        </div>
        <Button type="submit" disabled={isPending || !query.trim()} className="h-9 gap-2">
          <Search className="h-4 w-4" aria-hidden="true" />
          {isPending ? t("search.searching") : t("search.submit")}
        </Button>
      </form>

      {/* Mode selector */}
      <div className="flex gap-1">
        {modes.map((m) => {
          const disabled = m === "dense" && !denseAvailable;
          return (
          <button
            key={m}
            type="button"
            onClick={() => {
              if (!disabled) setMode(m);
            }}
            disabled={disabled}
            title={disabled ? "Dense index is not active in the running backend" : undefined}
            className={cn(
              "rounded-md px-3 py-1 text-xs font-medium transition-colors",
              mode === m
                ? "bg-primary text-primary-foreground"
                : "bg-muted text-muted-foreground hover:bg-muted/70",
              disabled && "cursor-not-allowed opacity-45 hover:bg-muted",
            )}
          >
            {t(`search.mode.${m}`)}
          </button>
          );
        })}
      </div>

      {/* Results */}
      {isError && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>{t("search.error.title")}</AlertTitle>
          <AlertDescription>
            {isPipelineUnavailable(error)
              ? t("error.notBuilt")
              : (error as Error).message}
          </AlertDescription>
        </Alert>
      )}

      {isPending && (
        <div className="space-y-3">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-20 w-full rounded-lg" />
          ))}
        </div>
      )}

      {data && (
        <div className="space-y-3">
          <p className="text-xs text-muted-foreground">
            {t("search.resultCount", { count: data.results.length, mode: data.mode })}
          </p>
          {data.results.length === 0 ? (
            <p className="text-sm text-muted-foreground">{t("search.noResults")}</p>
          ) : (
            data.results.map((r) => (
              <ResultItem key={r.id} result={r} rank={r.rank} mode={data.mode} />
            ))
          )}
        </div>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Browse panel
// ---------------------------------------------------------------------------

function BrowsePanel({ sources }: { sources: string[] }) {
  const t = useTranslations("embeddings");
  const [offset, setOffset] = useState(0);
  const [source, setSource] = useState("");
  const PAGE = 25;

  const { data, isPending, isError, error } = useQuery<
    EmbeddingChunksResponse,
    ApiError | Error
  >({
    queryKey: ["embeddings", "chunks", offset, source],
    queryFn: () =>
      listEmbeddingChunks({
        offset,
        limit: PAGE,
        source: source || undefined,
      }),
    staleTime: 60_000,
  });

  const total = data?.total ?? 0;
  const hasPrev = offset > 0;
  const hasNext = offset + PAGE < total;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center gap-3">
        <div className="space-y-1">
          <label className="text-xs font-medium text-muted-foreground" htmlFor="browse-source">
            {t("browse.sourceFilter")}
          </label>
          <select
            id="browse-source"
            value={source}
            onChange={(e) => {
              setSource(e.target.value);
              setOffset(0);
            }}
            className="h-8 rounded-md border bg-background px-2 text-sm text-foreground focus:outline-none focus:ring-1 focus:ring-ring"
          >
            <option value="">{t("browse.allSources")}</option>
            {sources.map((s) => (
              <option key={s} value={s}>
                {s}
              </option>
            ))}
          </select>
        </div>
        {data && (
          <span className="text-xs text-muted-foreground self-end pb-1">
            {t("browse.showing", {
              from: offset + 1,
              to: Math.min(offset + PAGE, total),
              total,
            })}
          </span>
        )}
      </div>

      {isError && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>{t("browse.error.title")}</AlertTitle>
          <AlertDescription>
            {isPipelineUnavailable(error)
              ? t("error.notBuilt")
              : (error as Error).message}
          </AlertDescription>
        </Alert>
      )}

      {isPending && (
        <div className="space-y-2">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-14 w-full rounded-md" />
          ))}
        </div>
      )}

      {data?.chunks && (
        <div className="space-y-2">
          {data.chunks.map((chunk) => {
            const metaEntries = Object.entries(chunk.metadata).filter(
              ([, v]) => v !== null && v !== undefined && v !== "",
            );
            return (
              <div key={chunk.id} className="bg-muted/40 rounded-md px-3 py-2 space-y-2">
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-mono text-muted-foreground truncate">
                    {chunk.id}
                  </span>
                  {metaEntries.slice(0, 2).map(([k, v]) => (
                    <Badge key={k} variant="outline" className="text-xs shrink-0">
                      {stringifyMeta(v)}
                    </Badge>
                  ))}
                </div>
                <p className="min-h-10 text-xs text-foreground line-clamp-2">{chunk.text}</p>
                <DetailDialog
                  item={chunk as EmbeddingChunk}
                  trigger={
                    <Button type="button" variant="ghost" size="sm" className="h-7 px-2 text-xs">
                      View full chunk
                    </Button>
                  }
                />
              </div>
            );
          })}
        </div>
      )}

      <div className="flex items-center gap-2 pt-1">
        <Button
          variant="outline"
          size="sm"
          onClick={() => setOffset((p) => Math.max(0, p - PAGE))}
          disabled={!hasPrev || isPending}
          className="gap-1"
        >
          <ChevronLeft className="h-4 w-4" aria-hidden="true" />
          {t("browse.prev")}
        </Button>
        <Button
          variant="outline"
          size="sm"
          onClick={() => setOffset((p) => p + PAGE)}
          disabled={!hasNext || isPending}
          className="gap-1"
        >
          {t("browse.next")}
          <ChevronRight className="h-4 w-4" aria-hidden="true" />
        </Button>
      </div>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Root client component
// ---------------------------------------------------------------------------

export function EmbeddingsClient() {
  const t = useTranslations("embeddings");
  const [browseOpen, setBrowseOpen] = useState(false);

  const {
    data: stats,
    isPending: statsLoading,
    isError: statsError,
    error: statsErr,
  } = useQuery<EmbeddingStats, ApiError | Error>({
    queryKey: ["embeddings", "stats"],
    queryFn: getEmbeddingStats,
    staleTime: 60_000,
  });

  const sources = stats ? Object.keys(stats.sources) : [];

  return (
    <div className="space-y-8">
      {/* Page header */}
      <div className="flex items-start gap-3">
        <Sparkles className="mt-0.5 h-5 w-5 shrink-0 text-muted-foreground" aria-hidden="true" />
        <div>
          <h1 className="text-2xl font-semibold leading-snug text-foreground">
            {t("page.title")}
          </h1>
          <p className="mt-0.5 text-sm text-muted-foreground">{t("page.subtitle")}</p>
        </div>
      </div>

      {/* Stats strip */}
      {statsLoading && (
        <div className="flex gap-3">
          {[1, 2, 3].map((i) => (
            <Skeleton key={i} className="h-16 w-40 rounded-lg" />
          ))}
        </div>
      )}

      {statsError && isPipelineUnavailable(statsErr) && (
        <Alert>
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>{t("error.notBuiltTitle")}</AlertTitle>
          <AlertDescription>{t("error.notBuilt")}</AlertDescription>
        </Alert>
      )}

      {statsError && !isPipelineUnavailable(statsErr) && (
        <Alert variant="destructive">
          <AlertCircle className="h-4 w-4" />
          <AlertTitle>{t("error.statsTitle")}</AlertTitle>
          <AlertDescription>{(statsErr as Error).message}</AlertDescription>
        </Alert>
      )}

      {stats && <StatsStrip stats={stats} />}

      {/* Search panel */}
      <section className="bg-card border rounded-lg p-5 space-y-4">
        <h2 className="flex items-center gap-2 text-base font-medium text-foreground">
          <Search className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
          {t("search.title")}
        </h2>
        <SearchPanel stats={stats} />
      </section>

      {/* Browse panel */}
      <section className="bg-card border rounded-lg p-5 space-y-4">
        <button
          type="button"
          onClick={() => setBrowseOpen((v) => !v)}
          className="flex w-full items-center justify-between gap-2 text-base font-medium text-foreground"
        >
          <span className="flex items-center gap-2">
            <Layers className="h-4 w-4 text-muted-foreground" aria-hidden="true" />
            {t("browse.title")}
          </span>
          <ChevronRight
            className={cn("h-4 w-4 text-muted-foreground transition-transform", browseOpen && "rotate-90")}
            aria-hidden="true"
          />
        </button>

        {browseOpen && <BrowsePanel sources={sources} />}
      </section>
    </div>
  );
}
