"use client";

import { useTranslations } from "next-intl";
import { usePathname } from "@/i18n/navigation";
import { Stethoscope } from "lucide-react";
import {
  Sidebar,
  SidebarContent,
  SidebarFooter,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarSeparator,
} from "@/components/ui/sidebar";
import { Link } from "@/i18n/navigation";
import { NAV_ITEMS, NAV_GROUPS } from "@/components/shell/nav-items";
import { ThemeToggle } from "@/components/shell/theme-toggle";
import { LangSwitcher } from "@/components/shell/lang-switcher";

export function AppSidebar() {
  const t = useTranslations();
  const pathname = usePathname();

  function isActive(href: string): boolean {
    if (href === "/") {
      return pathname === "/";
    }
    // usePathname from @/i18n/navigation already strips the locale prefix
    return pathname === href || pathname.startsWith(href + "/");
  }

  const groupedItems = NAV_GROUPS.map((group) => ({
    ...group,
    items: NAV_ITEMS.filter((item) => item.group === group.id),
  }));

  return (
    <Sidebar collapsible="icon">
      {/* Header: brand */}
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton
              size="lg"
              render={
                <Link href="/" aria-label={t("common.brand")} />
              }
              tooltip={t("common.brand")}
            >
              <div className="bg-primary/10 flex aspect-square size-8 items-center justify-center rounded-lg">
                <Stethoscope
                  className="text-primary size-4"
                  aria-hidden="true"
                />
              </div>
              <div className="flex flex-col gap-0.5 leading-none">
                <span className="text-sidebar-foreground font-semibold">
                  {t("common.brand")}
                </span>
              </div>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>

      <SidebarContent>
        {groupedItems.map((group, i) => (
          <SidebarGroup key={group.id}>
            <SidebarGroupLabel>{t(group.labelKey)}</SidebarGroupLabel>
            <SidebarGroupContent>
              <SidebarMenu>
                {group.items.map((item) => {
                  const Icon = item.icon;
                  const active = isActive(item.href);
                  return (
                    <SidebarMenuItem key={item.id}>
                      <SidebarMenuButton
                        isActive={active}
                        tooltip={t(item.labelKey)}
                        render={
                          <Link
                            href={
                              item.href === "/"
                                ? "/"
                                : (item.href as "/chat" | "/dataset" | "/evaluation" | "/admin")
                            }
                            aria-current={active ? "page" : undefined}
                          />
                        }
                      >
                        <Icon aria-hidden="true" />
                        <span>{t(item.labelKey)}</span>
                      </SidebarMenuButton>
                    </SidebarMenuItem>
                  );
                })}
              </SidebarMenu>
            </SidebarGroupContent>
            {i < groupedItems.length - 1 && <SidebarSeparator />}
          </SidebarGroup>
        ))}
      </SidebarContent>

      {/* Footer: theme + language + copyright */}
      <SidebarFooter>
        <SidebarSeparator />
        <div className="flex items-center gap-2 px-2 py-1">
          <ThemeToggle compact />
          <LangSwitcher compact />
        </div>
        <p className="text-sidebar-foreground px-2 pb-1 text-xs">
          © 2026 Bozok Üniversitesi
        </p>
      </SidebarFooter>
    </Sidebar>
  );
}
