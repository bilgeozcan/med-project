import { useTranslations } from "next-intl";
import type { StatsResponse } from "@/lib/api/meta";

interface StatStripProps {
  stats: StatsResponse | null;
}

export function StatStrip({ stats }: StatStripProps) {
  const t = useTranslations("landing");

  const items = [
    {
      value: stats?.datasets_count ?? null,
      label: t("stats.datasets"),
    },
    {
      value: stats?.raw_count ?? null,
      label: t("stats.rawRecords"),
    },
    {
      value: stats?.chunks_count ?? null,
      label: t("stats.chunks"),
    },
    {
      value: stats?.examples_count ?? null,
      label: t("stats.examples"),
    },
    {
      value: stats?.branches_count ?? null,
      label: t("stats.branches"),
    },
  ] as const;

  return (
    <section
      className="border-y border-border bg-muted/40 px-4 py-8 md:px-6 lg:px-8"
      aria-label="İstatistikler"
    >
      <div className="mx-auto max-w-6xl">
        <dl className="grid grid-cols-3 gap-4 text-center md:grid-cols-5">
          {items.map((item) => (
            <div key={item.label}>
              <dd
                className="font-mono text-2xl font-semibold tabular-nums text-foreground"
                aria-label={
                  item.value !== null
                    ? `${item.value} ${item.label}`
                    : `${item.label}: ${t("stats.serverDown")}`
                }
              >
                {item.value !== null
                  ? item.value.toLocaleString("tr-TR")
                  : "—"}
              </dd>
              <dt className="mt-1 text-sm text-muted-foreground">
                {item.label}
              </dt>
            </div>
          ))}
        </dl>
        {stats === null && (
          <p className="mt-4 text-center text-xs text-muted-foreground" role="status">
            {t("stats.serverDown")}
          </p>
        )}
      </div>
    </section>
  );
}
