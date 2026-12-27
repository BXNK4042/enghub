"use client";

import type { ReactNode } from "react";
import { GuideSidebar } from "@/components/layout/guide-sidebar";
import { PageContainer } from "@/components/layout/page-container";
import { SiteFooter } from "@/components/layout/site-footer";
import { SiteHeader } from "@/components/layout/site-header";
import { SidebarInset, SidebarProvider } from "@/components/ui/sidebar";

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <SidebarProvider>
      <GuideSidebar />
      <SidebarInset>
        <SiteHeader />
        <PageContainer className="flex-1">{children}</PageContainer>
        <SiteFooter />
      </SidebarInset>
    </SidebarProvider>
  );
}
