import { useTranslations } from "next-intl";
import { Stethoscope } from "lucide-react";
import { Link } from "@/i18n/navigation";

export function LandingHeader() {
  const t = useTranslations("landing");

  return (
    <header className="sticky top-0 z-40 border-b border-border bg-background/80 backdrop-blur-sm">
      <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4 md:px-6 lg:px-8">
        {/* Brand */}
        <Link
          href="/"
          className="flex items-center gap-2 font-semibold text-foreground transition-colors duration-150 hover:text-primary focus-visible:rounded-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
          aria-label={t("brand")}
        >
          <Stethoscope className="h-5 w-5 text-primary" aria-hidden="true" />
          <span>{t("brand")}</span>
        </Link>

        {/* Nav links */}
        <nav aria-label="Ana gezinti">
          <ul className="flex items-center gap-1 text-sm">
            <li>
              <Link
                href="/chat"
                className="inline-flex h-9 min-w-[44px] items-center rounded-md px-3 text-muted-foreground transition-colors duration-150 hover:text-foreground focus-visible:rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                {t("nav.chat")}
              </Link>
            </li>
            <li>
              <Link
                href="/dataset"
                className="inline-flex h-9 min-w-[44px] items-center rounded-md px-3 text-muted-foreground transition-colors duration-150 hover:text-foreground focus-visible:rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                {t("nav.dataset")}
              </Link>
            </li>
            <li>
              <Link
                href="/evaluation"
                className="inline-flex h-9 min-w-[44px] items-center rounded-md px-3 text-muted-foreground transition-colors duration-150 hover:text-foreground focus-visible:rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                {t("nav.evaluation")}
              </Link>
            </li>
            <li>
              <a
                href="https://github.com"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex h-9 min-w-[44px] items-center rounded-md px-3 text-muted-foreground transition-colors duration-150 hover:text-foreground focus-visible:rounded-md focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                {t("nav.repo")}
              </a>
            </li>
          </ul>
        </nav>
      </div>
    </header>
  );
}
