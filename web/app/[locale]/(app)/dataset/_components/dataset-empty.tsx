"use client";

import { SearchX } from "lucide-react";
import { useTranslations } from "next-intl";
import { Button } from "@/components/ui/button";

interface DatasetEmptyProps {
  onClearFilters: () => void;
}

export function DatasetEmpty({ onClearFilters }: DatasetEmptyProps) {
  const t = useTranslations("dataset");

  return (
    <div className="flex flex-col items-center gap-4 px-6 py-16 text-center">
      <SearchX
        className="text-muted-foreground h-8 w-8"
        aria-hidden="true"
      />
      <div className="space-y-1">
        <p className="text-foreground text-base font-medium">
          {t("table.empty.title")}
        </p>
        <p className="text-muted-foreground text-sm">{t("table.empty.body")}</p>
      </div>
      <Button variant="outline" onClick={onClearFilters} className="min-h-11">
        {t("table.empty.cta")}
      </Button>
    </div>
  );
}
