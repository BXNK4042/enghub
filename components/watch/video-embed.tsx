import type { Video } from "@/types/video";

export function VideoEmbed({ video }: { video: Video }) {
  return (
    <div>
      Embed placeholder for {video.platform}:{video.embedId}
    </div>
  );
}
