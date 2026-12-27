"use client";

import { Code2, Home, Mic, PlaySquare, Zap } from "lucide-react";
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import type { ReactNode } from "react";
import { buttonVariants } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { VideoCategory } from "@/types/video";

type GuideItem = {
  label: string;
  shortLabel: string;
  href: string;
  category: VideoCategory;
  icon: ReactNode;
};

const guideItems: GuideItem[] = [
  {
    label: "Home",
    shortLabel: "Home",
    href: "/",
    category: "all",
    icon: <Home className="size-4" />,
  },
  {
    label: "Tutorials",
    shortLabel: "Tutorials",
    href: "/?category=tutorials",
    category: "tutorials",
    icon: <PlaySquare className="size-4" />,
  },
  {
    label: "Pronunciation",
    shortLabel: "Speak",
    href: "/?category=pronunciation",
    category: "pronunciation",
    icon: <Mic className="size-4" />,
  },
  {
    label: "Tech",
    shortLabel: "Tech",
    href: "/?category=tech",
    category: "tech",
    icon: <Code2 className="size-4" />,
  },
  {
    label: "Short Clips",
    shortLabel: "Shorts",
    href: "/?category=short-clips",
    category: "short-clips",
    icon: <Zap className="size-4" />,
  },
];

export interface GuideSidebarProps {
  expanded?: boolean | null;
}

export function GuideSidebar({ expanded = null }: GuideSidebarProps) {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const activeCategory =
    pathname === "/" ? (searchParams.get("category") ?? "all") : null;

  const isAuto = expanded === null;
  const showExpanded = expanded === true;
  const showMini = expanded === false;

  return (
    <>
      {/* Expanded 240px guide */}
      <aside
        aria-label="Primary navigation"
        className={cn(
          "fixed top-14 bottom-0 left-0 z-40 w-[240px] overflow-y-auto border-r border-border bg-background p-3",
          isAuto
            ? "hidden min-[1440px]:block"
            : showExpanded
              ? "block"
              : "hidden"
        )}
      >
        <nav aria-label="Feed topics">
          <ul className="flex flex-col gap-1">
            {guideItems.map((item) => {
              const isActive = activeCategory === item.category;
              return (
                <li key={item.category}>
                  <Link
                    href={item.href}
                    aria-current={isActive ? "page" : undefined}
                    className={cn(
                      buttonVariants({
                        variant: isActive ? "secondary" : "ghost",
                        size: "lg",
                      }),
                      "w-full justify-start gap-3 px-3"
                    )}
                  >
                    {item.icon}
                    <span className="truncate">{item.label}</span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
      </aside>

      {/* Mini 72px guide */}
      <aside
        aria-label="Compact navigation"
        className={cn(
          "fixed top-14 bottom-0 left-0 z-40 w-[72px] overflow-y-auto border-r border-border bg-background px-2 py-3",
          isAuto
            ? "block min-[1440px]:hidden"
            : showMini
              ? "block"
              : "hidden"
        )}
      >
        <nav aria-label="Feed topics compact">
          <ul className="flex flex-col items-center gap-1">
            {guideItems.map((item) => {
              const isActive = activeCategory === item.category;
              return (
                <li key={item.category} className="w-full">
                  <Link
                    href={item.href}
                    aria-current={isActive ? "page" : undefined}
                    title={item.label}
                    className={cn(
                      buttonVariants({
                        variant: isActive ? "secondary" : "ghost",
                      }),
                      "h-auto w-full flex-col gap-1 px-1 py-2 text-[10px] leading-tight"
                    )}
                  >
                    {item.icon}
                    <span className="max-w-full truncate font-normal">
                      {item.shortLabel}
                    </span>
                  </Link>
                </li>
              );
            })}
          </ul>
        </nav>
      </aside>
    </>
  );
}
