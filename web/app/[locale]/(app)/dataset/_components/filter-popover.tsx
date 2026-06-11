"use client";

import { ChevronDown, Check } from "lucide-react";
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from "@/components/ui/popover";
import { cn } from "@/lib/utils";
import type { FacetValue } from "@/lib/schemas/dataset";

interface FilterPopoverProps {
  label: string;
  options: Array<{ value: string; label: string; count?: number }>;
  selected: string[];
  onToggle: (value: string) => void;
  facets?: FacetValue[];
}

export function FilterPopover({
  label,
  options,
  selected,
  onToggle,
  facets,
}: FilterPopoverProps) {
  const facetMap = new Map(facets?.map((f) => [f.value, f.count]) ?? []);
  const hasSelection = selected.length > 0;

  return (
    <Popover>
      <PopoverTrigger
        className={cn(
          "border-input focus-visible:border-ring focus-visible:ring-ring/50 dark:bg-input/30 dark:hover:bg-input/50 inline-flex h-8 min-h-[2rem] items-center gap-1.5 rounded-lg border bg-transparent px-2.5 py-1 text-sm whitespace-nowrap transition-colors outline-none select-none focus-visible:ring-3",
          hasSelection && "border-primary bg-primary/5 text-primary",
        )}
        aria-label={`${label} filtresi${hasSelection ? ` — ${selected.length} seçili` : ""}`}
      >
        {label}
        {hasSelection && (
          <span className="bg-primary text-primary-foreground flex h-4 w-4 items-center justify-center rounded-full text-[10px] font-bold">
            {selected.length}
          </span>
        )}
        <ChevronDown className="text-muted-foreground h-3 w-3" aria-hidden="true" />
      </PopoverTrigger>
      <PopoverContent className="w-56 p-1" align="start">
        <ul role="listbox" aria-multiselectable="true" className="space-y-0.5">
          {options.map((opt) => {
            const isSelected = selected.includes(opt.value);
            const count = facetMap.get(opt.value) ?? opt.count;
            return (
              <li key={opt.value}>
                <button
                  role="option"
                  aria-selected={isSelected}
                  onClick={() => onToggle(opt.value)}
                  className={cn(
                    "hover:bg-muted focus-visible:ring-ring/50 flex w-full items-center gap-2 rounded-md px-2 py-1.5 text-sm outline-none focus-visible:ring-2",
                    isSelected && "bg-primary/10 text-primary",
                  )}
                >
                  <span
                    className={cn(
                      "border-input flex h-4 w-4 shrink-0 items-center justify-center rounded border",
                      isSelected &&
                        "border-primary bg-primary text-primary-foreground",
                    )}
                    aria-hidden="true"
                  >
                    {isSelected && <Check className="h-2.5 w-2.5" />}
                  </span>
                  <span className="flex-1 truncate text-left">{opt.label}</span>
                  {count !== undefined && (
                    <span className="text-muted-foreground tabular-nums text-xs">
                      {count.toLocaleString("tr-TR")}
                    </span>
                  )}
                </button>
              </li>
            );
          })}
        </ul>
      </PopoverContent>
    </Popover>
  );
}
