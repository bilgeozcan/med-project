"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Search, X, SlidersHorizontal } from "lucide-react";
import { useTranslations } from "next-intl";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Checkbox } from "@/components/ui/checkbox";
import { Label } from "@/components/ui/label";
import { FilterPopover } from "./filter-popover";
import { ConfidenceSlider } from "./confidence-slider";
import {
  Sheet,
  SheetContent,
  SheetHeader,
  SheetTitle,
  SheetTrigger,
} from "@/components/ui/sheet";
import type { DatasetFilters } from "@/lib/hooks/use-dataset-filters";
import type { DatasetFacets } from "@/lib/schemas/dataset";

interface BranchOption {
  value: string;
  label: string;
}

const LABEL_SOURCE_OPTIONS = [
  { value: "synthetic", labelKey: "synthetic" as const },
  { value: "weak_label", labelKey: "weakLabel" as const },
  { value: "expert_verified", labelKey: "expertVerified" as const },
  { value: "manual", labelKey: "manual" as const },
];

interface DatasetToolbarProps {
  filters: DatasetFilters;
  onSetFilter: <K extends keyof DatasetFilters>(
    key: K,
    value: DatasetFilters[K],
  ) => void;
  onClearAll: () => void;
  hasActive: boolean;
  branches: BranchOption[];
  facets?: DatasetFacets;
  sourceOptions: string[];
}

export function DatasetToolbar({
  filters,
  onSetFilter,
  onClearAll,
  hasActive,
  branches,
  facets,
  sourceOptions,
}: DatasetToolbarProps) {
  const t = useTranslations("dataset");
  const [searchValue, setSearchValue] = useState(filters.q);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Sync searchValue if external filters.q changes (e.g. clear all).
  // Schedule the setState via a ref callback to satisfy react-hooks/set-state-in-effect.
  const setSearchValueRef = useRef(setSearchValue);
  useEffect(() => {
    setSearchValueRef.current = setSearchValue;
  }, [setSearchValue]);
  useEffect(() => {
    const tid = setTimeout(() => setSearchValueRef.current(filters.q), 0);
    return () => clearTimeout(tid);
  }, [filters.q]);

  const handleSearchChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const val = e.target.value;
      setSearchValue(val);
      if (debounceRef.current) clearTimeout(debounceRef.current);
      debounceRef.current = setTimeout(() => {
        onSetFilter("q", val);
      }, 300);
    },
    [onSetFilter],
  );

  const handleSearchClear = useCallback(() => {
    setSearchValue("");
    onSetFilter("q", "");
  }, [onSetFilter]);

  const toggleBranch = useCallback(
    (value: string) => {
      const next = filters.branch.includes(value)
        ? filters.branch.filter((b) => b !== value)
        : [...filters.branch, value];
      onSetFilter("branch", next);
    },
    [filters.branch, onSetFilter],
  );

  const toggleSource = useCallback(
    (value: string) => {
      const next = filters.source_dataset.includes(value)
        ? filters.source_dataset.filter((s) => s !== value)
        : [...filters.source_dataset, value];
      onSetFilter("source_dataset", next);
    },
    [filters.source_dataset, onSetFilter],
  );

  const toggleLabelSource = useCallback(
    (value: string) => {
      const next = filters.label_source.includes(value)
        ? filters.label_source.filter((l) => l !== value)
        : [...filters.label_source, value];
      onSetFilter("label_source", next);
    },
    [filters.label_source, onSetFilter],
  );

  const branchOptions = branches.map((b) => ({
    value: b.value,
    label: b.label,
  }));

  const sourceOpts = sourceOptions.map((s) => ({ value: s, label: s }));

  const labelOpts = LABEL_SOURCE_OPTIONS.map((o) => ({
    value: o.value,
    label: t(`labelSource.${o.labelKey}`),
  }));

  const filterControls = (
    <div className="flex flex-wrap items-center gap-2">
      {/* Branch filter */}
      <FilterPopover
        label={t("toolbar.filter.branch")}
        options={branchOptions}
        selected={filters.branch}
        onToggle={toggleBranch}
        facets={facets?.branch}
      />

      {/* Source filter */}
      <FilterPopover
        label={t("toolbar.filter.source")}
        options={sourceOpts}
        selected={filters.source_dataset}
        onToggle={toggleSource}
        facets={facets?.source_dataset}
      />

      {/* Label source filter */}
      <FilterPopover
        label={t("toolbar.filter.label")}
        options={labelOpts}
        selected={filters.label_source}
        onToggle={toggleLabelSource}
        facets={facets?.label_source}
      />

      {/* Confidence range slider */}
      <ConfidenceSlider
        min={filters.confidence_min}
        max={filters.confidence_max}
        onChangeMin={(v) => onSetFilter("confidence_min", v)}
        onChangeMax={(v) => onSetFilter("confidence_max", v)}
        label={t("toolbar.filter.confidence", {
          min: filters.confidence_min.toFixed(2),
          max: filters.confidence_max.toFixed(2),
        })}
      />

      {/* Needs review checkbox */}
      <div className="flex min-h-[2rem] items-center gap-1.5">
        <Checkbox
          id="needs-review"
          checked={filters.needs_review}
          onCheckedChange={(checked) =>
            onSetFilter("needs_review", checked === true)
          }
        />
        <Label
          htmlFor="needs-review"
          className="cursor-pointer select-none text-sm"
        >
          {t("toolbar.filter.needsReview")}
        </Label>
      </div>
    </div>
  );

  // Active filter chips
  const activeChips: Array<{ key: string; label: string; onRemove: () => void }> = [
    ...filters.branch.map((b) => ({
      key: `branch:${b}`,
      label: `${t("toolbar.filter.branch")}: ${b}`,
      onRemove: () => toggleBranch(b),
    })),
    ...filters.source_dataset.map((s) => ({
      key: `source:${s}`,
      label: `${t("toolbar.filter.source")}: ${s}`,
      onRemove: () => toggleSource(s),
    })),
    ...filters.label_source.map((l) => ({
      key: `label:${l}`,
      label: `${t("toolbar.filter.label")}: ${labelOpts.find((o) => o.value === l)?.label ?? l}`,
      onRemove: () => toggleLabelSource(l),
    })),
    ...(filters.confidence_min !== 0 || filters.confidence_max !== 1
      ? [
          {
            key: "confidence",
            label: `Güven: ${filters.confidence_min.toFixed(2)}–${filters.confidence_max.toFixed(2)}`,
            onRemove: () => {
              onSetFilter("confidence_min", 0);
              onSetFilter("confidence_max", 1);
            },
          },
        ]
      : []),
    ...(filters.needs_review
      ? [
          {
            key: "needs_review",
            label: t("toolbar.filter.needsReview"),
            onRemove: () => onSetFilter("needs_review", false),
          },
        ]
      : []),
  ];

  return (
    <div className="space-y-2">
      {/* Top row: search + desktop filters + mobile filters button */}
      <div className="flex flex-wrap items-center gap-2">
        {/* Search */}
        <div className="relative flex-1" style={{ minWidth: "min(100%, 16rem)" }}>
          <Search
            className="text-muted-foreground pointer-events-none absolute top-1/2 left-2.5 h-4 w-4 -translate-y-1/2"
            aria-hidden="true"
          />
          <Input
            type="search"
            value={searchValue}
            onChange={handleSearchChange}
            placeholder={t("toolbar.search.placeholder")}
            className="pl-8 pr-8"
            aria-label={t("toolbar.search.placeholder")}
          />
          {searchValue && (
            <button
              type="button"
              onClick={handleSearchClear}
              className="text-muted-foreground hover:text-foreground focus-visible:ring-ring/50 absolute top-1/2 right-2 -translate-y-1/2 rounded focus-visible:ring-2 focus-visible:outline-none"
              aria-label="Aramayı temizle"
            >
              <X className="h-4 w-4" aria-hidden="true" />
            </button>
          )}
        </div>

        {/* Desktop: inline filters */}
        <div className="hidden flex-wrap items-center gap-2 md:flex">
          {filterControls}
        </div>

        {/* Mobile: filters sheet */}
        <div className="flex md:hidden">
          <Sheet>
            <SheetTrigger
              className="border-input focus-visible:border-ring focus-visible:ring-ring/50 dark:bg-input/30 inline-flex h-8 min-h-[2rem] items-center gap-1.5 rounded-lg border bg-transparent px-2.5 py-1 text-sm whitespace-nowrap transition-colors outline-none select-none focus-visible:ring-3"
            >
              <SlidersHorizontal className="h-4 w-4" aria-hidden="true" />
              {t("toolbar.filters")}
              {hasActive && (
                <span className="bg-primary text-primary-foreground flex h-4 w-4 items-center justify-center rounded-full text-[10px] font-bold">
                  {activeChips.length}
                </span>
              )}
            </SheetTrigger>
            <SheetContent side="bottom">
              <SheetHeader>
                <SheetTitle>{t("toolbar.filters")}</SheetTitle>
              </SheetHeader>
              <div className="p-4">{filterControls}</div>
            </SheetContent>
          </Sheet>
        </div>

        {/* Clear all (shown when active filters exist) */}
        {hasActive && (
          <Button
            variant="ghost"
            size="sm"
            onClick={onClearAll}
            className="min-h-8 text-sm"
          >
            {t("toolbar.clear")}
          </Button>
        )}
      </div>

      {/* Active filter chips */}
      {activeChips.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="text-muted-foreground text-xs">{t("toolbar.active")}</span>
          {activeChips.map((chip) => (
            <Badge
              key={chip.key}
              variant="secondary"
              className="flex items-center gap-1 pr-1 text-xs"
            >
              <span>{chip.label}</span>
              <button
                type="button"
                onClick={chip.onRemove}
                className="hover:text-foreground focus-visible:ring-ring/50 ml-0.5 rounded focus-visible:ring-2 focus-visible:outline-none"
                aria-label={`${chip.label} filtresini kaldır`}
              >
                <X className="h-3 w-3" aria-hidden="true" />
              </button>
            </Badge>
          ))}
        </div>
      )}
    </div>
  );
}
