import type { Video } from "@/types/video";

export function VideoCard({ video }: { video: Video }) {
  return (
    <article>
      <h2>{video.title}</h2>
    </article>
  );
}
