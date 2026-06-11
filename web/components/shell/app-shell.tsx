"use client";

import { useCallback, useEffect, useState } from "react";
import { useTranslations } from "next-intl";
import { useRouter } from "@/i18n/navigation";
import { SidebarProvider, SidebarInset } from "@/components/ui/sidebar";
import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
} from "@/components/ui/command";
import { AppSidebar } from "@/components/shell/app-sidebar";
import { AppHeader } from "@/components/shell/app-header";
import { NAV_ITEMS } from "@/components/shell/nav-items";
import { MessageSquareText } from "lucide-react";

interface AppShellProps {
  children: React.ReactNode;
  defaultOpen?: boolean;
}

export function AppShell({ children, defaultOpen = true }: AppShellProps) {
  const t = useTranslations();
  const router = useRouter();
  const [commandOpen, setCommandOpen] = useState(false);

  // Cmd/Ctrl+K to open command palette
  useEffect(() => {
    function handleKeyDown(e: KeyboardEvent) {
      if (e.key === "k" && (e.metaKey || e.ctrlKey)) {
        e.preventDefault();
        setCommandOpen((prev) => !prev);
      }
    }
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  const openCommand = useCallback(() => setCommandOpen(true), []);

  function navigate(href: string) {
    setCommandOpen(false);
    if (href === "/") {
      router.push("/");
    } else {
      router.push(
        href as "/chat" | "/dataset" | "/evaluation" | "/admin"
      );
    }
  }

  return (
    <SidebarProvider defaultOpen={defaultOpen}>
      {/* Skip to main content */}
      <a
        href="#main-content"
        className="focus:bg-primary focus:text-primary-foreground focus:ring-ring sr-only focus:not-sr-only focus:absolute focus:top-4 focus:left-4 focus:z-50 focus:rounded-md focus:px-4 focus:py-2 focus:ring-2"
      >
        {t("shell.skipToContent")}
      </a>

      <AppSidebar />

      <SidebarInset>
        <AppHeader onOpenCommand={openCommand} />
        <main
          id="main-content"
          className="flex flex-1 flex-col px-4 py-6 md:px-6 md:py-8"
          tabIndex={-1}
        >
          {children}
        </main>
      </SidebarInset>

      {/* Command palette */}
      <CommandDialog
        open={commandOpen}
        onOpenChange={setCommandOpen}
        title={t("header.openCommand")}
        description={t("header.command.placeholder")}
      >
        <CommandInput placeholder={t("header.command.placeholder")} />
        <CommandList>
          <CommandEmpty>{t("common.empty")}</CommandEmpty>

          <CommandGroup heading={t("nav.group.main")}>
            {NAV_ITEMS.filter((i) => i.group === "main").map((item) => {
              const Icon = item.icon;
              return (
                <CommandItem
                  key={item.id}
                  onSelect={() => navigate(item.href)}
                  value={t(item.labelKey)}
                >
                  <Icon className="mr-2 h-4 w-4" aria-hidden="true" />
                  {t(item.labelKey)}
                </CommandItem>
              );
            })}
          </CommandGroup>

          <CommandSeparator />

          <CommandGroup heading={t("nav.group.data")}>
            {NAV_ITEMS.filter((i) => i.group === "data").map((item) => {
              const Icon = item.icon;
              return (
                <CommandItem
                  key={item.id}
                  onSelect={() => navigate(item.href)}
                  value={t(item.labelKey)}
                >
                  <Icon className="mr-2 h-4 w-4" aria-hidden="true" />
                  {t(item.labelKey)}
                </CommandItem>
              );
            })}
          </CommandGroup>

          <CommandSeparator />

          <CommandGroup heading={t("nav.group.admin")}>
            {NAV_ITEMS.filter((i) => i.group === "admin").map((item) => {
              const Icon = item.icon;
              return (
                <CommandItem
                  key={item.id}
                  onSelect={() => navigate(item.href)}
                  value={t(item.labelKey)}
                >
                  <Icon className="mr-2 h-4 w-4" aria-hidden="true" />
                  {t(item.labelKey)}
                </CommandItem>
              );
            })}
          </CommandGroup>

          <CommandSeparator />

          <CommandGroup heading={t("header.command.newQuery")}>
            <CommandItem
              onSelect={() => navigate("/chat")}
              value={t("header.command.newQuery")}
            >
              <MessageSquareText
                className="mr-2 h-4 w-4"
                aria-hidden="true"
              />
              {t("header.command.newQuery")} → /chat
            </CommandItem>
          </CommandGroup>
        </CommandList>
      </CommandDialog>
    </SidebarProvider>
  );
}
