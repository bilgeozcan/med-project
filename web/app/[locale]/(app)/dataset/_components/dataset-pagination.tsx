"use client";

import { useTranslations } from "next-intl";
import {
  Pagination,
  PaginationContent,
  PaginationEllipsis,
  PaginationItem,
  PaginationLink,
  PaginationNext,
  PaginationPrevious,
} from "@/components/ui/pagination";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

const PAGE_SIZES = [10, 25, 50, 100] as const;

interface DatasetPaginationProps {
  page: number;
  pageSize: number;
  total: number;
  onPageChange: (page: number) => void;
  onPageSizeChange: (size: number) => void;
}

function buildPageItems(
  current: number,
  totalPages: number,
): Array<number | "ellipsis"> {
  if (totalPages <= 7) {
    return Array.from({ length: totalPages }, (_, i) => i + 1);
  }

  const items: Array<number | "ellipsis"> = [];
  const delta = 2;

  // Always include first page
  items.push(1);

  const rangeStart = Math.max(2, current - delta);
  const rangeEnd = Math.min(totalPages - 1, current + delta);

  if (rangeStart > 2) items.push("ellipsis");

  for (let i = rangeStart; i <= rangeEnd; i++) {
    items.push(i);
  }

  if (rangeEnd < totalPages - 1) items.push("ellipsis");

  // Always include last page
  items.push(totalPages);

  return items;
}

export function DatasetPagination({
  page,
  pageSize,
  total,
  onPageChange,
  onPageSizeChange,
}: DatasetPaginationProps) {
  const t = useTranslations("dataset.pagination");
  const totalPages = Math.max(1, Math.ceil(total / pageSize));
  const pageItems = buildPageItems(page, totalPages);

  const handlePageChange = (newPage: number) => {
    if (newPage >= 1 && newPage <= totalPages) {
      onPageChange(newPage);
    }
  };

  return (
    <div className="flex flex-col items-center justify-between gap-4 sm:flex-row">
      {/* Page size selector */}
      <div className="flex items-center gap-2 text-sm">
        <span className="text-muted-foreground">{t("pageSize")}</span>
        <Select
          value={String(pageSize)}
          onValueChange={(val) => {
            if (val !== null) onPageSizeChange(parseInt(val, 10));
          }}
        >
          <SelectTrigger className="h-8 w-20" size="sm" aria-label={t("pageSizeLabel")}>
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {PAGE_SIZES.map((s) => (
              <SelectItem key={s} value={String(s)}>
                {s}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {/* Pagination nav */}
      <Pagination>
        <PaginationContent>
          <PaginationItem>
            <PaginationPrevious
              text={t("previous")}
              href="#"
              onClick={(e) => {
                e.preventDefault();
                handlePageChange(page - 1);
              }}
              aria-disabled={page <= 1}
              className={page <= 1 ? "pointer-events-none opacity-50" : ""}
            />
          </PaginationItem>

          {pageItems.map((item, idx) =>
            item === "ellipsis" ? (
              <PaginationItem key={`ellipsis-${idx}`}>
                <PaginationEllipsis />
              </PaginationItem>
            ) : (
              <PaginationItem key={item}>
                <PaginationLink
                  href="#"
                  isActive={item === page}
                  onClick={(e) => {
                    e.preventDefault();
                    handlePageChange(item);
                  }}
                  aria-label={`${item}. sayfaya git`}
                >
                  {item}
                </PaginationLink>
              </PaginationItem>
            ),
          )}

          <PaginationItem>
            <PaginationNext
              text={t("next")}
              href="#"
              onClick={(e) => {
                e.preventDefault();
                handlePageChange(page + 1);
              }}
              aria-disabled={page >= totalPages}
              className={page >= totalPages ? "pointer-events-none opacity-50" : ""}
            />
          </PaginationItem>
        </PaginationContent>
      </Pagination>

      {/* Spacer for centering on sm+ */}
      <div className="hidden w-32 sm:block" aria-hidden="true" />
    </div>
  );
}
