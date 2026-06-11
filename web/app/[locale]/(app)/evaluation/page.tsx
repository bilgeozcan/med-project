import { getTranslations } from "next-intl/server";
import { getEvalSummary } from "@/lib/api/evaluation";
import { ApiError } from "@/lib/api/client";
import { EvaluationClient } from "./_components/evaluation-client";
import { EvaluationEmpty } from "./_components/evaluation-empty";

export default async function EvaluationPage() {
  const t = await getTranslations("evaluation");

  let summary;
  try {
    summary = await getEvalSummary();
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      return <EvaluationEmpty />;
    }
    // For other errors (network, 500, etc.), show a server-side error state
    return (
      <div className="space-y-4">
        <div>
          <h1 className="text-2xl font-semibold leading-snug text-foreground">
            {t("page.title")}
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            {t("page.subtitle", { count: 0 })}
          </p>
        </div>
        <div
          role="alert"
          className="rounded-lg border border-destructive/30 bg-destructive/10 px-6 py-8 text-center"
        >
          <p className="text-sm font-medium text-foreground">
            {t("error.title")}
          </p>
          <p className="mt-1 text-sm text-foreground">
            {err instanceof Error ? err.message : "Unknown error"}
          </p>
        </div>
      </div>
    );
  }

  return <EvaluationClient summary={summary} />;
}
