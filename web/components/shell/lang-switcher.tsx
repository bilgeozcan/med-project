"use client";

import { useLocale, useTranslations } from "next-intl";
import { usePathname, useRouter } from "@/i18n/navigation";
import { cn } from "@/lib/utils";

interface LangSwitcherProps {
  compact?: boolean;
}

export function LangSwitcher({ compact = false }: LangSwitcherProps) {
  const locale = useLocale();
  const router = useRouter();
  const pathname = usePathname();
  const t = useTranslations("header.language");

  function switchLocale(next: "tr" | "en") {
    router.replace(pathname, { locale: next });
  }

  return (
    <div
      role="group"
      aria-label={t("label")}
      className={cn(
        "border-border flex overflow-hidden rounded-md border",
        compact ? "h-7" : "h-9"
      )}
    >
      {(["tr", "en"] as const).map((lang) => {
        const isActive = locale === lang;
        return (
          <button
            key={lang}
            type="button"
            onClick={() => switchLocale(lang)}
            aria-pressed={isActive}
            aria-label={lang === "tr" ? "Türkçe" : "English"}
            className={cn(
              "focus-visible:ring-ring min-w-[44px] cursor-pointer px-2 text-xs font-medium uppercase transition-colors duration-150 ease-out focus-visible:ring-2 focus-visible:outline-none",
              compact ? "min-w-[36px]" : "min-w-[44px]",
              isActive
                ? "bg-primary text-primary-foreground"
                : "text-foreground/70 hover:bg-muted hover:text-foreground"
            )}
          >
            {lang}
          </button>
        );
      })}
    </div>
  );
}
