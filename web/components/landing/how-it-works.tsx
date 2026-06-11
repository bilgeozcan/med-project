import { useTranslations } from "next-intl";
import { Database, Sparkles, ShieldCheck } from "lucide-react";
import {
  Card,
  CardHeader,
  CardTitle,
  CardContent,
} from "@/components/ui/card";

export function HowItWorks() {
  const t = useTranslations("landing");

  const steps = [
    {
      icon: Database,
      titleKey: "how.step1.title",
      bodyKey: "how.step1.body",
    },
    {
      icon: Sparkles,
      titleKey: "how.step2.title",
      bodyKey: "how.step2.body",
    },
    {
      icon: ShieldCheck,
      titleKey: "how.step3.title",
      bodyKey: "how.step3.body",
    },
  ] as const;

  return (
    <section
      className="px-4 py-12 md:px-6 md:py-16 lg:px-8 lg:py-24"
      aria-labelledby="how-it-works-heading"
    >
      <div className="mx-auto max-w-6xl space-y-10">
        <h2
          id="how-it-works-heading"
          className="text-2xl font-semibold text-foreground"
        >
          {t("how.title")}
        </h2>

        <div className="grid gap-6 lg:grid-cols-3">
          {steps.map((step, idx) => {
            const Icon = step.icon;
            return (
              <Card
                key={step.titleKey}
                className="shadow-xs"
              >
                <CardHeader className="gap-3">
                  <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                    <Icon
                      className="h-5 w-5 text-primary"
                      aria-hidden="true"
                    />
                  </div>
                  <CardTitle className="text-xl font-semibold text-foreground">
                    <span className="mr-2 text-muted-foreground">
                      {idx + 1}.
                    </span>
                    {t(step.titleKey)}
                  </CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm leading-relaxed text-muted-foreground">
                    {t(step.bodyKey)}
                  </p>
                </CardContent>
              </Card>
            );
          })}
        </div>
      </div>
    </section>
  );
}
