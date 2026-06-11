"use client";

import { useState } from "react";
import { ExternalLink, BookOpenText } from "lucide-react";
import { useTranslations } from "next-intl";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import type { RetrievedChunk } from "@/lib/schemas/rag";

const MAX_VISIBLE = 3;

interface EvidenceListProps {
  chunks: RetrievedChunk[];
  evidenceIdsUsed: string[];
}

export function EvidenceList({ chunks, evidenceIdsUsed }: EvidenceListProps) {
  const t = useTranslations("chat");
  const [showAll, setShowAll] = useState(false);

  if (chunks.length === 0) return null;

  const visibleChunks = showAll ? chunks : chunks.slice(0, MAX_VISIBLE);
  const hasMore = chunks.length > MAX_VISIBLE;

  return (
    <section aria-label={t("evidence.title")}>
      <h3 className="mb-3 text-sm font-medium text-muted-foreground uppercase tracking-wide">
        {t("evidence.title")}
      </h3>
      <div className="space-y-3">
        {visibleChunks.map((chunk) => {
          const isUsed = evidenceIdsUsed.includes(chunk.chunk_id);
          return (
            <Card
              key={chunk.chunk_id}
              className={cn(
                "relative overflow-hidden transition-shadow hover:shadow-sm",
                isUsed && "border-l-4 border-l-primary",
              )}
            >
              <CardHeader className="pb-2">
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div className="flex items-center gap-2 min-w-0">
                    <BookOpenText
                      className="h-4 w-4 shrink-0 text-muted-foreground"
                      aria-hidden="true"
                    />
                    {chunk.source_url ? (
                      <a
                        href={chunk.source_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="truncate text-sm font-medium text-foreground underline-offset-4 hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 rounded-sm"
                      >
                        {chunk.source_title ?? chunk.source_dataset}
                        <ExternalLink
                          className="ml-1 inline h-3 w-3 align-middle"
                          aria-label="(yeni sekmede aç)"
                        />
                      </a>
                    ) : (
                      <span className="truncate text-sm font-medium text-foreground">
                        {chunk.source_title ?? chunk.source_dataset}
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2 shrink-0">
                    {isUsed && (
                      <span className="text-xs text-primary font-medium">
                        {t("evidence.usedAsEvidence")}
                      </span>
                    )}
                    <Badge variant="secondary" className="text-xs">
                      {chunk.source_dataset}
                    </Badge>
                  </div>
                </div>
              </CardHeader>
              <CardContent>
                <p className="text-sm text-muted-foreground leading-relaxed line-clamp-4">
                  {chunk.text}
                </p>
              </CardContent>
            </Card>
          );
        })}
      </div>
      {hasMore && (
        <div className="mt-3 text-center">
          <Button
            type="button"
            variant="ghost"
            size="sm"
            onClick={() => setShowAll((v) => !v)}
          >
            {showAll
              ? t("evidence.showLess")
              : t("evidence.showAll", { count: chunks.length - MAX_VISIBLE })}
          </Button>
        </div>
      )}
    </section>
  );
}
