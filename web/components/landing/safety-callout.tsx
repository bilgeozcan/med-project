import { useTranslations } from "next-intl";
import { AlertTriangle } from "lucide-react";
import { Alert, AlertTitle, AlertDescription } from "@/components/ui/alert";

export function SafetyCallout() {
  const t = useTranslations("landing");

  return (
    <section
      className="px-4 py-6 md:px-6 lg:px-8"
      aria-label={t("safety.title")}
    >
      <div className="mx-auto max-w-6xl">
        <Alert
          className="border-l-4 border-l-warning bg-warning/10"
          role="note"
          aria-live="polite"
        >
          <AlertTriangle
            className="h-4 w-4 text-warning"
            aria-hidden="true"
          />
          <AlertTitle className="font-semibold text-foreground">
            {t("safety.title")}
          </AlertTitle>
          <AlertDescription className="text-foreground/80">
            {t("safety.body")}
          </AlertDescription>
        </Alert>
      </div>
    </section>
  );
}
