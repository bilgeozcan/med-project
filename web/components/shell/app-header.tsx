"use client";

import { useTranslations } from "next-intl";
import { Search, User } from "lucide-react";
import { SidebarTrigger } from "@/components/ui/sidebar";
import { Button } from "@/components/ui/button";
import { Separator } from "@/components/ui/separator";
import { Breadcrumbs } from "@/components/shell/breadcrumbs";
import { ThemeToggle } from "@/components/shell/theme-toggle";
import { LangSwitcher } from "@/components/shell/lang-switcher";

interface AppHeaderProps {
  onOpenCommand: () => void;
}

export function AppHeader({ onOpenCommand }: AppHeaderProps) {
  const t = useTranslations();

  return (
    <header className="bg-background/80 border-border sticky top-0 z-20 flex h-14 w-full shrink-0 items-center gap-2 border-b px-4 backdrop-blur">
      {/* Left: sidebar trigger + separator */}
      <SidebarTrigger
        className="focus-visible:ring-ring -ml-1 h-11 w-11 focus-visible:ring-2 focus-visible:ring-offset-2"
        aria-label={t("header.toggleSidebar")}
      />
      <Separator orientation="vertical" className="h-4" />

      {/* Middle: breadcrumbs */}
      <div className="flex flex-1 items-center overflow-hidden">
        <Breadcrumbs />
      </div>

      {/* Right: command palette trigger + theme + language + user */}
      <div className="flex items-center gap-1">
        <Button
          variant="ghost"
          size="icon"
          aria-label={t("header.openCommand")}
          onClick={onOpenCommand}
          className="focus-visible:ring-ring h-11 w-11 focus-visible:ring-2 focus-visible:ring-offset-2"
        >
          <Search className="h-5 w-5" aria-hidden="true" />
        </Button>

        <ThemeToggle />

        <LangSwitcher />

        <Button
          variant="ghost"
          size="icon"
          aria-label={t("header.userMenu")}
          className="focus-visible:ring-ring h-11 w-11 focus-visible:ring-2 focus-visible:ring-offset-2"
        >
          <User className="h-5 w-5" aria-hidden="true" />
        </Button>
      </div>
    </header>
  );
}
