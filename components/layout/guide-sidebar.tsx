"use client";

import { Code2, Home, Mic, PlaySquare, Tv, Zap } from "lucide-react";
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import type { ReactNode } from "react";
import {
  Sidebar,
  SidebarContent,
  SidebarGroup,
  SidebarGroupContent,
  SidebarGroupLabel,
  SidebarHeader,
  SidebarMenu,
  SidebarMenuButton,
  SidebarMenuItem,
  SidebarRail,
} from "@/components/ui/sidebar";
import type { VideoCategory } from "@/types/video";

type GuideItem = {
  label: string;
  href: string;
  category: VideoCategory;
  icon: ReactNode;
};

const guideItems: GuideItem[] = [
  {
    label: "Home",
    href: "/",
    category: "all",
    icon: <Home />,
  },
  {
    label: "Tutorials",
    href: "/?category=tutorials",
    category: "tutorials",
    icon: <PlaySquare />,
  },
  {
    label: "Pronunciation",
    href: "/?category=pronunciation",
    category: "pronunciation",
    icon: <Mic />,
  },
  {
    label: "Tech",
    href: "/?category=tech",
    category: "tech",
    icon: <Code2 />,
  },
  {
    label: "Short Clips",
    href: "/?category=short-clips",
    category: "short-clips",
    icon: <Zap />,
  },
];

export function GuideSidebar() {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const activeCategory =
    pathname === "/" ? (searchParams.get("category") ?? "all") : null;

  return (
    <Sidebar collapsible="icon">
      <SidebarHeader>
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton
              size="lg"
              tooltip="EngHub"
              render={<Link href="/" />}
            >
              <div className="flex aspect-square size-8 items-center justify-center rounded-lg bg-primary text-primary-foreground">
                <Tv className="size-4" />
              </div>
              <div className="grid flex-1 text-left text-sm leading-tight">
                <span className="truncate font-semibold">EngHub</span>
                <span className="truncate text-xs text-muted-foreground">
                  English Video Feed
                </span>
              </div>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>

      <SidebarContent>
        <SidebarGroup>
          <SidebarGroupLabel>Browse</SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu>
              {guideItems.map((item) => {
                const isActive = activeCategory === item.category;
                return (
                  <SidebarMenuItem key={item.category}>
                    <SidebarMenuButton
                      isActive={isActive}
                      tooltip={item.label}
                      render={<Link href={item.href} />}
                    >
                      {item.icon}
                      <span>{item.label}</span>
                    </SidebarMenuButton>
                  </SidebarMenuItem>
                );
              })}
            </SidebarMenu>
          </SidebarGroupContent>
        </SidebarGroup>
      </SidebarContent>

      <SidebarRail />
    </Sidebar>
  );
}
