"use client";

import type { ReactNode } from "react";
import { useState } from "react";
import { GuideSidebar } from "@/components/layout/guide-sidebar";
import { PageContainer } from "@/components/layout/page-container";
import { SiteFooter } from "@/components/layout/site-footer";
import { SiteHeader } from "@/components/layout/site-header";

export function AppShell({ children }: { children: ReactNode }) {
  // null = responsive default (mini 72px at <=1439px incl. 1280px, expanded 240px at >=1440px)
  const [guideExpanded, setGuideExpanded] = useState<boolean | null>(null);

  function handleToggleGuide() {
    setGuideExpanded((prev) => {
      if (prev === null) {
        const isDesktopWide =
          typeof window !== "undefined" && window.innerWidth >= 1440;
        return !isDesktopWide;
      }
      return !prev;
    });
  }

  const contentOffsetClass =
    guideExpanded === null
      ? "ml-[72px] min-[1440px]:ml-[240px]"
      : guideExpanded
        ? "ml-[240px]"
        : "ml-[72px]";

  return (
    <div className="min-h-screen bg-background text-foreground">
      <SiteHeader
        onToggleGuide={handleToggleGuide}
        guideExpanded={guideExpanded ?? undefined}
      />
      <GuideSidebar expanded={guideExpanded} />
      <div
        className={`flex min-h-screen flex-col pt-14 ${contentOffsetClass}`}
      >
        <PageContainer className="flex-1">{children}</PageContainer>
        <SiteFooter />
      </div>
    </div>
  );
}
