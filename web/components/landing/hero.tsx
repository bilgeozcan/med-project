import { useTranslations } from "next-intl";
import { ArrowRight } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { buttonVariants } from "@/components/ui/button";
import { Link } from "@/i18n/navigation";
import { cn } from "@/lib/utils";

export function Hero() {
  const t = useTranslations("landing");

  return (
    <section
      className="relative overflow-hidden px-4 py-20 md:px-6 md:py-28 lg:px-8 lg:py-32"
      aria-labelledby="hero-heading"
    >
      {/* Subtle dotted-grid background flourish */}
      <div
        className="pointer-events-none absolute inset-0 -z-10"
        aria-hidden="true"
        style={{
          backgroundImage:
            "radial-gradient(circle, hsl(var(--border)) 1px, transparent 1px)",
          backgroundSize: "24px 24px",
          opacity: 0.5,
        }}
      />

      <div className="mx-auto max-w-6xl space-y-8">
        {/* Version badge */}
        <div className="flex justify-start">
          <Badge variant="secondary" className="text-xs font-medium">
            {t("badge.version")}
          </Badge>
        </div>

        {/* Headline */}
        <div className="space-y-4">
          <h1
            id="hero-heading"
            className="max-w-3xl text-4xl font-semibold leading-snug tracking-tight text-foreground md:text-5xl"
          >
            {t("hero.title")}
          </h1>
          <p className="max-w-2xl text-lg leading-relaxed text-muted-foreground md:text-xl">
            {t("hero.subtitle")}
          </p>
        </div>

        {/* CTAs */}
        <div className="flex flex-col gap-3 sm:flex-row">
          <Link
            href="/chat"
            className={cn(
              buttonVariants({ variant: "default", size: "lg" }),
              "min-h-[44px] gap-2 focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
            )}
          >
            {t("hero.cta.primary")}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
          <Link
            href="/dataset"
            className={cn(
              buttonVariants({ variant: "outline", size: "lg" }),
              "min-h-[44px] focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
            )}
          >
            {t("hero.cta.secondary")}
          </Link>
        </div>
      </div>
    </section>
  );
}
