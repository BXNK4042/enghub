"use client";

import { Code2, Home, Mic, PlaySquare, Zap } from "lucide-react";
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
      <SidebarHeader className="h-14 justify-center border-b px-4 py-0 group-data-[collapsible=icon]:px-2">
        <SidebarMenu>
          <SidebarMenuItem>
            <SidebarMenuButton
              size="lg"
              tooltip="EngHub"
              render={<Link href="/" />}
            >
              <svg
                xmlns="http://www.w3.org/2000/svg"
                viewBox="115 380 765 245"
                role="img"
                aria-label="EngHub"
                className="h-6! w-auto! shrink-0 group-data-[collapsible=icon]:hidden"
              >
                <rect x="478" y="388" width="392" height="224" rx="28" fill="#4F46E5" />
                <text
                  x="458"
                  y="565"
                  textAnchor="end"
                  fill="currentColor"
                  fontFamily="Arial, Helvetica, 'Liberation Sans', sans-serif"
                  fontSize="186"
                  fontWeight="900"
                  letterSpacing="-3"
                >
                  Eng
                </text>
                <text
                  x="674"
                  y="565"
                  textAnchor="middle"
                  fill="#FFFFFF"
                  fontFamily="Arial, Helvetica, 'Liberation Sans', sans-serif"
                  fontSize="186"
                  fontWeight="900"
                  letterSpacing="-3"
                >
                  hub
                </text>
              </svg>
              <span
                aria-hidden="true"
                className="hidden aspect-square size-8 items-center justify-center rounded-lg bg-[#4F46E5] text-xs font-black tracking-tight text-white group-data-[collapsible=icon]:flex"
              >
                Eh
              </span>
            </SidebarMenuButton>
          </SidebarMenuItem>
        </SidebarMenu>
      </SidebarHeader>

      <SidebarContent className="gap-6 py-4">
        <SidebarGroup className="px-4 py-0 group-data-[collapsible=icon]:px-2">
          <SidebarGroupLabel className="mb-2 h-auto py-0">
            Browse
          </SidebarGroupLabel>
          <SidebarGroupContent>
            <SidebarMenu className="gap-1">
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
