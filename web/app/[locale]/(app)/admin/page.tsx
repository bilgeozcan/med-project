import { getTranslations } from "next-intl/server";
import { AdminClient } from "@/components/admin/admin-client";
import { getBranches } from "@/lib/api/meta";

export default async function AdminPage() {
  const t = await getTranslations("admin");

  // Prefetch branches for the generate-job form (best effort — fallback to empty)
  let branches: Awaited<ReturnType<typeof getBranches>>["branches"] = [];
  try {
    const data = await getBranches();
    branches = data.branches;
  } catch {
    // Backend may not be running; the form still works with no branch options
  }

  return (
    <div className="space-y-6">
      {/* Page header */}
      <div>
        <h1 className="text-foreground text-2xl font-semibold leading-snug">
          {t("page.title")}
        </h1>
        <p className="text-muted-foreground mt-1 text-sm">
          {t("page.subtitle")}
        </p>
      </div>

      {/* Client-side orchestrator */}
      <AdminClient branches={branches} />
    </div>
  );
}
