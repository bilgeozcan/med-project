"use client";

import React from "react";
import { useTranslations } from "next-intl";
import { usePathname } from "@/i18n/navigation";
import {
  Breadcrumb,
  BreadcrumbItem,
  BreadcrumbLink,
  BreadcrumbList,
  BreadcrumbPage,
  BreadcrumbSeparator,
  BreadcrumbEllipsis,
} from "@/components/ui/breadcrumb";
import { Link } from "@/i18n/navigation";

// Map pathname segments to i18n keys
const SEGMENT_KEYS: Record<string, string> = {
  chat: "nav.chat",
  dataset: "nav.dataset",
  evaluation: "nav.evaluation",
  admin: "nav.admin",
};

interface Crumb {
  label: string;
  href?: string; // undefined = current page (no link)
}

export function Breadcrumbs() {
  const t = useTranslations();
  // usePathname from @/i18n/navigation returns pathname without locale prefix
  const pathname = usePathname();

  const segments = pathname.split("/").filter(Boolean);

  // Build crumb list: always start with Home
  const crumbs: Crumb[] = [{ label: t("nav.home"), href: "/" }];

  segments.forEach((seg, i) => {
    const key = SEGMENT_KEYS[seg];
    if (!key) return;
    const label = t(key);
    if (i === segments.length - 1) {
      crumbs.push({ label });
    } else {
      crumbs.push({ label, href: "/" + segments.slice(0, i + 1).join("/") });
    }
  });

  // For paths with >2 crumbs, collapse middle items on mobile
  const hasMiddle = crumbs.length > 2;
  const firstCrumb = crumbs[0];
  const lastCrumb = crumbs[crumbs.length - 1];
  const middleCrumbs = crumbs.slice(1, -1);

  return (
    <Breadcrumb>
      <BreadcrumbList>
        {/* First crumb (Home) — always visible */}
        {firstCrumb && (
          <BreadcrumbItem>
            <BreadcrumbLink render={<Link href={(firstCrumb.href ?? "/") as "/"} />}>
              {firstCrumb.label}
            </BreadcrumbLink>
          </BreadcrumbItem>
        )}

        {/* Middle crumbs — hidden on mobile when there are >2 total */}
        {middleCrumbs.map((crumb, i) => (
          <React.Fragment key={`mid-${i}`}>
            <BreadcrumbSeparator className={hasMiddle ? "hidden sm:flex" : undefined} />
            <BreadcrumbItem className={hasMiddle ? "hidden sm:flex" : undefined}>
              {crumb.href != null ? (
                <BreadcrumbLink render={<Link href={crumb.href as "/"} />}>
                  {crumb.label}
                </BreadcrumbLink>
              ) : (
                <BreadcrumbPage>{crumb.label}</BreadcrumbPage>
              )}
            </BreadcrumbItem>
          </React.Fragment>
        ))}

        {/* Mobile ellipsis shown when middle items are hidden */}
        {hasMiddle && (
          <>
            <BreadcrumbSeparator className="sm:hidden" />
            <BreadcrumbItem className="sm:hidden">
              <BreadcrumbEllipsis />
            </BreadcrumbItem>
          </>
        )}

        {/* Last crumb (current page) */}
        {crumbs.length > 1 && lastCrumb && (
          <>
            <BreadcrumbSeparator />
            <BreadcrumbItem>
              {lastCrumb.href != null ? (
                <BreadcrumbLink render={<Link href={lastCrumb.href as "/"} />}>
                  {lastCrumb.label}
                </BreadcrumbLink>
              ) : (
                <BreadcrumbPage>{lastCrumb.label}</BreadcrumbPage>
              )}
            </BreadcrumbItem>
          </>
        )}
      </BreadcrumbList>
    </Breadcrumb>
  );
}
