import { useTranslations } from "next-intl";
import { BarChart3 } from "lucide-react";
import { Link } from "@/i18n/navigation";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export function EvaluationEmpty() {
  const t = useTranslations("evaluation");

  return (
    <div className="flex flex-col items-center gap-4 rounded-lg border border-border bg-muted/30 px-6 py-16 text-center">
      <BarChart3
        className="h-8 w-8 text-muted-foreground"
        aria-hidden="true"
      />
      <div className="space-y-1">
        <h2 className="text-base font-semibold text-foreground">
          {t("empty.title")}
        </h2>
        <p className="text-sm text-muted-foreground">{t("empty.body")}</p>
      </div>
      <Link
        href="/admin?action=evaluate"
        className={cn(buttonVariants({ variant: "default", size: "default" }))}
      >
        {t("empty.cta")}
      </Link>
    </div>
  );
}
