import { Separator } from "@/components/ui/separator";

export function SiteFooter() {
  return (
    <footer className="mt-auto px-6 pb-6">
      <Separator className="mb-4" />
      <p className="text-xs text-muted-foreground">
        EngHub — Curated English-only video learning feed.
      </p>
    </footer>
  );
}
