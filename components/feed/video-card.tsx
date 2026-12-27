import Link from "next/link";
import { DurationBadge } from "@/components/feed/duration-badge";
import { PlatformBadge } from "@/components/feed/platform-badge";
import { AspectRatio } from "@/components/ui/aspect-ratio";
import { formatCategoryLabel } from "@/lib/format";
import type { Video } from "@/types/video";

export function VideoCard({ video }: { video: Video }) {
  return (
    <article className="group">
      <Link
        href={`/watch/${video.id}`}
        className="block rounded-xl focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2 focus-visible:ring-offset-background"
      >
        <AspectRatio
          ratio={16 / 9}
          className="overflow-hidden rounded-xl bg-muted"
        >
          <img
            src={video.thumbnailUrl}
            alt={video.title}
            className="size-full object-cover"
          />
          <DurationBadge durationSeconds={video.durationSeconds} />
        </AspectRatio>

        <div className="mt-3 min-w-0 space-y-1.5">
          <h3 className="line-clamp-2 text-base leading-snug font-medium text-foreground">
            {video.title}
          </h3>
          <div className="flex items-center gap-2 text-xs text-muted-foreground">
            <PlatformBadge platform={video.platform} />
            <span>{formatCategoryLabel(video.category)}</span>
          </div>
        </div>
      </Link>
    </article>
  );
}
