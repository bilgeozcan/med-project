"use client";

import { MessageSquareText } from "lucide-react";
import { useTranslations } from "next-intl";

const EXAMPLE_COMPLAINTS = [
  "baş ağrısı",
  "göğüs ağrısı",
  "mide bulantısı",
  "boğaz ağrısı",
  "eklem ağrısı",
];

interface ResultEmptyProps {
  onExampleClick: (complaint: string) => void;
}

export function ResultEmpty({ onExampleClick }: ResultEmptyProps) {
  const t = useTranslations("chat");

  return (
    <div className="flex flex-col items-center gap-6 rounded-xl border border-dashed border-border py-12 px-6 text-center">
      <div className="flex h-16 w-16 items-center justify-center rounded-full bg-muted">
        <MessageSquareText
          className="h-8 w-8 text-muted-foreground"
          aria-hidden="true"
        />
      </div>
      <div className="space-y-1">
        <h2 className="text-lg font-medium text-foreground">
          {t("empty.title")}
        </h2>
        <p className="text-sm text-muted-foreground max-w-sm">
          {t("empty.body")}
        </p>
      </div>
      <div className="flex flex-wrap justify-center gap-2">
        {EXAMPLE_COMPLAINTS.map((complaint) => (
          <button
            key={complaint}
            type="button"
            onClick={() => onExampleClick(complaint)}
            className="inline-flex items-center rounded-full border border-border bg-background px-3 py-1 text-sm text-foreground transition-colors hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
          >
            {complaint}
          </button>
        ))}
      </div>
    </div>
  );
}
