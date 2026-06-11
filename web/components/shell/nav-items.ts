import type { LucideIcon } from "lucide-react";
import { Home, MessageSquareText, Database, BarChart3, Workflow, Sparkles } from "lucide-react";

export interface NavItem {
  id: string;
  href: string;
  labelKey: string;
  icon: LucideIcon;
  group: "main" | "data" | "admin";
}

export const NAV_ITEMS: NavItem[] = [
  {
    id: "home",
    href: "/",
    labelKey: "nav.home",
    icon: Home,
    group: "main",
  },
  {
    id: "chat",
    href: "/chat",
    labelKey: "nav.chat",
    icon: MessageSquareText,
    group: "main",
  },
  {
    id: "dataset",
    href: "/dataset",
    labelKey: "nav.dataset",
    icon: Database,
    group: "data",
  },
  {
    id: "evaluation",
    href: "/evaluation",
    labelKey: "nav.evaluation",
    icon: BarChart3,
    group: "data",
  },
  {
    id: "embeddings",
    href: "/embeddings",
    labelKey: "nav.embeddings",
    icon: Sparkles,
    group: "data",
  },
  {
    id: "admin",
    href: "/admin",
    labelKey: "nav.admin",
    icon: Workflow,
    group: "admin",
  },
];

export const NAV_GROUPS = [
  { id: "main", labelKey: "nav.group.main" },
  { id: "data", labelKey: "nav.group.data" },
  { id: "admin", labelKey: "nav.group.admin" },
] as const;
