import Link from "next/link";
import { buttonVariants } from "@/components/ui/button";
import { ScrollArea, ScrollBar } from "@/components/ui/scroll-area";
import { formatCategoryLabel } from "@/lib/format";
import { cn } from "@/lib/utils";
import type { VideoCategory } from "@/types/video";

const categories: VideoCategory[] = [
  "all",
  "tutorials",
  "pronunciation",
  "tech",
  "short-clips",
];

export function CategoryPills({
  active = "all",
}: {
  active?: VideoCategory;
}) {
  return (
    <ScrollArea className="w-full whitespace-nowrap">
      <nav
        aria-label="Video categories"
        className="flex h-14 items-center gap-2"
      >
        {categories.map((category) => {
          const isSelected = category === active;
          const href = category === "all" ? "/" : `/?category=${category}`;

          return (
            <Link
              key={category}
              href={href}
              aria-current={isSelected ? "page" : undefined}
              className={cn(
                buttonVariants({
                  variant: isSelected ? "default" : "secondary",
                  size: "default",
                })
              )}
            >
              {formatCategoryLabel(category)}
            </Link>
          );
        })}
      </nav>
      <ScrollBar orientation="horizontal" />
    </ScrollArea>
  );
}
