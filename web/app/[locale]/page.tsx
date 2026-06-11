import type { Metadata } from "next";
import { getTranslations } from "next-intl/server";
import { getStatsLanding } from "@/lib/api/meta";
import { LandingHeader } from "@/components/landing/landing-header";
import { Hero } from "@/components/landing/hero";
import { StatStrip } from "@/components/landing/stat-strip";
import { HowItWorks } from "@/components/landing/how-it-works";
import { Abstract } from "@/components/landing/abstract";
import { SafetyCallout } from "@/components/landing/safety-callout";
import { LandingFooter } from "@/components/landing/landing-footer";

export async function generateMetadata(): Promise<Metadata> {
  const t = await getTranslations("app");
  return {
    title: `${t("title")} — ${t("tagline")}`,
    description: t("description"),
    openGraph: {
      title: `${t("title")} — ${t("tagline")}`,
      description: t("description"),
      images: [{ url: "/og-default.png", width: 1200, height: 630 }],
    },
  };
}

export default async function HomePage() {
  const tCommon = await getTranslations("common");

  // Fetch stats server-side with 60-second revalidation.
  // Returns null if the backend is down — StatStrip renders "—" in that case.
  const stats = await getStatsLanding();

  return (
    <>
      {/* Skip-to-content for keyboard / screen-reader users */}
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:absolute focus:top-4 focus:left-4 focus:z-50 focus:rounded-md focus:bg-primary focus:px-4 focus:py-2 focus:text-primary-foreground focus:ring-2 focus:ring-ring focus:outline-none"
      >
        {tCommon("skipToContent")}
      </a>

      <div className="flex min-h-screen flex-col bg-background">
        <LandingHeader />

        <main id="main-content" className="flex-1">
          <Hero />
          <StatStrip stats={stats} />
          <HowItWorks />
          <Abstract />
          <SafetyCallout />
        </main>

        <LandingFooter />
      </div>
    </>
  );
}
