"use client";

import { useCallback, useRef, useState } from "react";
import { ArrowUp, ArrowDown, ArrowUpDown, AlertCircle } from "lucide-react";
import { useTranslations } from "next-intl";
import {
  Table,
  TableBody,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { Button } from "@/components/ui/button";
import { DatasetRow } from "./dataset-row";
import { DatasetEmpty } from "./dataset-empty";
import { DatasetDetailDrawer } from "./dataset-detail-drawer";
import type { MedCallExample } from "@/lib/schemas/example";
import type { DatasetListResponse } from "@/lib/schemas/dataset";

type SortField = "branch" | "confidence" | "created_at";
type SortDir = "asc" | "desc" | "off";

interface SortState {
  field: SortField | null;
  dir: SortDir;
}

function nextSort(current: SortDir): SortDir {
  if (current === "off") return "asc";
  if (current === "asc") return "desc";
  return "off";
}

interface SortableHeadProps {
  field: SortField;
  label: string;
  sort: SortState;
  onSort: (field: SortField, dir: SortDir) => void;
  className?: string;
}

function SortableHead({
  field,
  label,
  sort,
  onSort,
  className,
}: SortableHeadProps) {
  const isActive = sort.field === field;
  const dir = isActive ? sort.dir : "off";

  const handleClick = useCallback(() => {
    const next = nextSort(dir);
    onSort(field, next);
  }, [dir, field, onSort]);

  const Icon =
    isActive && dir === "asc"
      ? ArrowUp
      : isActive && dir === "desc"
        ? ArrowDown
        : ArrowUpDown;

  const ariaSort: React.AriaAttributes["aria-sort"] = isActive
    ? dir === "asc"
      ? "ascending"
      : dir === "desc"
        ? "descending"
        : "none"
    : "none";

  return (
    <TableHead className={className} aria-sort={ariaSort}>
      <button
        type="button"
        onClick={handleClick}
        className="hover:text-foreground focus-visible:ring-ring/50 text-foreground inline-flex items-center gap-1 rounded text-sm font-medium focus-visible:ring-2 focus-visible:outline-none"
      >
        {label}
        <Icon
          className={`h-3 w-3 ${isActive ? "opacity-100" : "opacity-40"}`}
          aria-hidden="true"
        />
      </button>
    </TableHead>
  );
}

interface DatasetTableProps {
  data: DatasetListResponse | undefined;
  isError: boolean;
  onRetry: () => void;
  onClearFilters: () => void;
  sort: string;
  onSort: (sort: string) => void;
  page: number;
  pageSize: number;
}

function parseSort(sort: string): SortState {
  const parts = sort.split(":");
  if (parts.length !== 2) return { field: null, dir: "off" };
  const [field, dir] = parts;
  if (!["branch", "confidence", "created_at"].includes(field ?? ""))
    return { field: null, dir: "off" };
  if (!["asc", "desc", "off"].includes(dir ?? ""))
    return { field: null, dir: "off" };
  return {
    field: field as SortField,
    dir: dir as SortDir,
  };
}

export function DatasetTable({
  data,
  isError,
  onRetry,
  onClearFilters,
  sort,
  onSort,
  page,
  pageSize,
}: DatasetTableProps) {
  const t = useTranslations("dataset");
  const sortState = parseSort(sort);

  const [selectedExample, setSelectedExample] = useState<MedCallExample | null>(
    null,
  );
  const [drawerOpen, setDrawerOpen] = useState(false);
  const lastRowRef = useRef<HTMLTableRowElement | null>(null);

  const handleSort = useCallback(
    (field: SortField, dir: SortDir) => {
      if (dir === "off") {
        onSort("confidence:desc");
      } else {
        onSort(`${field}:${dir}`);
      }
    },
    [onSort],
  );

  const handleRowClick = useCallback(
    (example: MedCallExample, rowEl: HTMLTableRowElement) => {
      lastRowRef.current = rowEl;
      setSelectedExample(example);
      setDrawerOpen(true);
    },
    [],
  );

  const handleDrawerOpenChange = useCallback(
    (open: boolean) => {
      setDrawerOpen(open);
      if (!open && lastRowRef.current) {
        // Return focus to the row when drawer closes
        lastRowRef.current.focus();
        lastRowRef.current = null;
      }
    },
    [],
  );

  if (isError) {
    return (
      <div className="flex flex-col items-center gap-4 px-6 py-16 text-center">
        <AlertCircle
          className="text-destructive h-8 w-8"
          aria-hidden="true"
        />
        <div className="space-y-1">
          <p className="text-foreground text-base font-medium">
            {t("table.error.title")}
          </p>
          <p className="text-muted-foreground text-sm">{t("table.error.body")}</p>
        </div>
        <Button variant="outline" onClick={onRetry} className="min-h-11">
          {t("table.error.cta")}
        </Button>
      </div>
    );
  }

  const items = data?.items ?? [];
  const isEmpty = items.length === 0;
  const startIndex = (page - 1) * pageSize + 1;

  return (
    <>
      <div className="border-border rounded-lg border">
        <Table>
          <TableHeader className="sticky top-0 z-10 bg-card">
            <TableRow>
              <TableHead className="hidden w-10 sm:table-cell">
                {t("table.col.index")}
              </TableHead>
              <TableHead>{t("table.col.complaint")}</TableHead>
              <TableHead>{t("table.col.term")}</TableHead>
              <SortableHead
                field="branch"
                label={t("table.col.branch")}
                sort={sortState}
                onSort={handleSort}
              />
              <TableHead className="hidden md:table-cell">
                {t("table.col.icd10")}
              </TableHead>
              <SortableHead
                field="confidence"
                label={t("table.col.confidence")}
                sort={sortState}
                onSort={handleSort}
              />
              <TableHead className="hidden lg:table-cell">
                {t("table.col.label")}
              </TableHead>
              <SortableHead
                field="created_at"
                label={t("table.col.createdAt")}
                sort={sortState}
                onSort={handleSort}
                className="hidden lg:table-cell"
              />
            </TableRow>
          </TableHeader>
          <TableBody>
            {isEmpty ? (
              <tr>
                <td colSpan={8}>
                  <DatasetEmpty onClearFilters={onClearFilters} />
                </td>
              </tr>
            ) : (
              items.map((example, idx) => (
                <DatasetRow
                  key={example.sample_id}
                  example={example}
                  index={startIndex + idx}
                  onClick={handleRowClick}
                />
              ))
            )}
          </TableBody>
        </Table>
      </div>

      <DatasetDetailDrawer
        example={selectedExample}
        open={drawerOpen}
        onOpenChange={handleDrawerOpenChange}
      />
    </>
  );
}
