"use client";

import { BarChart3, Boxes, ShieldCheck, Sparkles } from "lucide-react";
import { useTranslations } from "next-intl";
import {
  Card,
  CardHeader,
  CardTitle,
  CardDescription,
  CardContent,
} from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import type { JobKind } from "@/lib/schemas/jobs";

interface JobLauncherProps {
  onSelectKind: (kind: JobKind) => void;
  serverDown: boolean;
  serverDownLabel: string;
}

const TILES: {
  kind: JobKind;
  icon: React.ElementType;
  titleKey: "admin.launcher.generate.title" | "admin.launcher.validate.title" | "admin.launcher.index.title" | "admin.launcher.evaluate.title";
  bodyKey: "admin.launcher.generate.body" | "admin.launcher.validate.body" | "admin.launcher.index.body" | "admin.launcher.evaluate.body";
}[] = [
  {
    kind: "generate",
    icon: Sparkles,
    titleKey: "admin.launcher.generate.title",
    bodyKey: "admin.launcher.generate.body",
  },
  {
    kind: "validate",
    icon: ShieldCheck,
    titleKey: "admin.launcher.validate.title",
    bodyKey: "admin.launcher.validate.body",
  },
  {
    kind: "index",
    icon: Boxes,
    titleKey: "admin.launcher.index.title",
    bodyKey: "admin.launcher.index.body",
  },
  {
    kind: "evaluate",
    icon: BarChart3,
    titleKey: "admin.launcher.evaluate.title",
    bodyKey: "admin.launcher.evaluate.body",
  },
];

export function JobLauncher({
  onSelectKind,
  serverDown,
  serverDownLabel,
}: JobLauncherProps) {
  const t = useTranslations();

  return (
    <section aria-labelledby="launcher-title">
      <h2
        id="launcher-title"
        className="text-foreground mb-4 text-base font-semibold"
      >
        {t("admin.launcher.title")}
      </h2>
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
        {TILES.map(({ kind, icon: Icon, titleKey, bodyKey }) => (
          <Card
            key={kind}
            className="cursor-pointer transition-shadow duration-200 hover:shadow-md"
          >
            <CardHeader>
              <div className="flex items-center gap-3">
                <div className="bg-primary/10 flex h-10 w-10 items-center justify-center rounded-lg">
                  <Icon className="text-primary h-5 w-5" aria-hidden="true" />
                </div>
                <CardTitle className="text-base">{t(titleKey)}</CardTitle>
              </div>
            </CardHeader>
            <CardContent className="space-y-3">
              <CardDescription>{t(bodyKey)}</CardDescription>
              <Button
                variant="outline"
                size="sm"
                className="w-full"
                disabled={serverDown}
                title={serverDown ? serverDownLabel : undefined}
                onClick={() => onSelectKind(kind)}
              >
                {t(titleKey)}
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>
    </section>
  );
}
