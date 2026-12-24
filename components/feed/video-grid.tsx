import { VideoCard } from "@/components/feed/video-card";
import type { Video } from "@/types/video";

export function VideoGrid({ videos }: { videos: Video[] }) {
  return (
    <section>
      {videos.map((video) => (
        <VideoCard key={video.id} video={video} />
      ))}
    </section>
  );
}
