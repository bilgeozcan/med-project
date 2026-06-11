import { useTranslations } from "next-intl";
import { ExternalLink } from "lucide-react";

export function LandingFooter() {
  const t = useTranslations("landing");

  return (
    <footer className="border-t border-border py-12 px-4 md:px-6 lg:px-8">
      <div className="mx-auto max-w-6xl space-y-4 text-center">
        <nav aria-label="Dış bağlantılar">
          <ul className="flex flex-wrap items-center justify-center gap-4">
            <li>
              <a
                href="https://github.com"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-sm text-muted-foreground transition-colors duration-150 hover:text-foreground focus-visible:rounded-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                {t("footer.repo")}
                <ExternalLink className="h-3 w-3" aria-hidden="true" />
              </a>
            </li>
            <li>
              <a
                href="https://github.com"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-sm text-muted-foreground transition-colors duration-150 hover:text-foreground focus-visible:rounded-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                {t("footer.readme")}
                <ExternalLink className="h-3 w-3" aria-hidden="true" />
              </a>
            </li>
            <li>
              <a
                href="https://github.com"
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-sm text-muted-foreground transition-colors duration-150 hover:text-foreground focus-visible:rounded-sm focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
              >
                {t("footer.datacard")}
                <ExternalLink className="h-3 w-3" aria-hidden="true" />
              </a>
            </li>
          </ul>
        </nav>

        <p className="text-xs text-muted-foreground">
          {t("footer.copyright")}
        </p>
      </div>
    </footer>
  );
}
