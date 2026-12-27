import { Suspense } from "react";
import { CategoryPills } from "@/components/feed/category-pills";
import { FeedSkeleton } from "@/components/feed/feed-skeleton";
import { VideoGrid } from "@/components/feed/video-grid";
import { filterVideosByCategory } from "@/lib/catalog";
import type { VideoCategory } from "@/types/video";

const VALID_CATEGORIES = new Set<VideoCategory>([
  "all",
  "tutorials",
  "pronunciation",
  "tech",
  "short-clips",
  "daily-conversation",
  "listening-prep",
]);

function parseCategory(raw: string | string[] | undefined): VideoCategory {
  const value = Array.isArray(raw) ? raw[0] : raw;
  if (value && VALID_CATEGORIES.has(value as VideoCategory)) {
    return value as VideoCategory;
  }
  return "all";
}

async function HomeFeed({
  searchParams,
}: {
  searchParams: Promise<{ category?: string | string[] }>;
}) {
  const params = await searchParams;
  const activeCategory = parseCategory(params.category);
  const videos = filterVideosByCategory(activeCategory);

  return (
    <main className="flex flex-col gap-8 pt-6 pb-12">
      <CategoryPills active={activeCategory} />
      <VideoGrid videos={videos} />
    </main>
  );
}

export default function HomePage({
  searchParams,
}: {
  searchParams: Promise<{ category?: string | string[] }>;
}) {
  return (
    <Suspense fallback={<FeedSkeleton />}>
      <HomeFeed searchParams={searchParams} />
    </Suspense>
  );
}
