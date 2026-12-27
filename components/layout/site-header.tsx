"use client";

import { Menu } from "lucide-react";
import Link from "next/link";
import { SearchBar } from "@/components/feed/search-bar";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { Button } from "@/components/ui/button";

export interface SiteHeaderProps {
  onToggleGuide?: () => void;
  guideExpanded?: boolean;
}

export function SiteHeader({
  onToggleGuide,
  guideExpanded,
}: SiteHeaderProps) {
  return (
    <header className="fixed inset-x-0 top-0 z-50 flex h-14 items-center justify-between gap-4 border-b border-border bg-background/95 px-4 backdrop-blur supports-[backdrop-filter]:bg-background/80">
      <div className="flex shrink-0 items-center gap-2">
        <Button
          variant="ghost"
          size="icon-lg"
          onClick={onToggleGuide}
          aria-label="Toggle navigation guide"
          aria-expanded={guideExpanded}
        >
          <Menu className="size-5" />
        </Button>

        <Link
          href="/"
          className="inline-flex items-center gap-2 rounded-md px-1 py-0.5 text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
          aria-label="EngHub Home"
        >
          <img
            src="/brand/enghub-mark.svg"
            alt=""
            width={28}
            height={20}
            className="h-5 w-7 shrink-0"
          />
          <span className="text-base font-semibold tracking-tight text-foreground">
            EngHub
          </span>
        </Link>
      </div>

      <div className="flex flex-1 justify-center">
        <SearchBar />
      </div>

      <div className="flex shrink-0 items-center gap-1">
        <ThemeToggle />
      </div>
    </header>
  );
}
