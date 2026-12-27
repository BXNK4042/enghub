"use client";

import { SearchBar } from "@/components/feed/search-bar";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { Separator } from "@/components/ui/separator";
import { SidebarTrigger } from "@/components/ui/sidebar";

export function SiteHeader() {
  return (
    <header className="sticky top-0 z-40 flex h-14 shrink-0 items-center justify-between gap-4 border-b bg-background px-4">
      <div className="flex shrink-0 items-center gap-2">
        <SidebarTrigger />
        <Separator orientation="vertical" className="h-4" />
      </div>

      <div className="flex flex-1 justify-center">
        <SearchBar />
      </div>

      <div className="flex shrink-0 items-center">
        <ThemeToggle />
      </div>
    </header>
  );
}
