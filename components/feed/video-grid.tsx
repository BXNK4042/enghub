import Link from "next/link";
import { VideoCard } from "@/components/feed/video-card";
import { buttonVariants } from "@/components/ui/button";
import type { Video } from "@/types/video";

export function VideoGrid({ videos }: { videos: Video[] }) {
  if (videos.length === 0) {
    return (
      <section className="flex flex-col items-start gap-3 pt-6 pb-12">
        <p className="text-sm text-muted-foreground">
          No English videos match this category yet.
        </p>
        <Link href="/" className={buttonVariants({ variant: "outline" })}>
          View all videos
        </Link>
      </section>
    );
  }

  return (
    <section
      aria-label="English video feed"
      className="grid grid-cols-1 gap-x-4 gap-y-8 pt-6 pb-12 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4"
    >
      {videos.map((video) => (
        <VideoCard key={video.id} video={video} />
      ))}
    </section>
  );
}
