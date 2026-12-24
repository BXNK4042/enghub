import { listVideos } from "@/lib/catalog";
import type { Video } from "@/types/video";

export function searchVideos(query: string): Video[] {
  const normalized = query.trim().toLowerCase();

  if (!normalized) {
    return listVideos();
  }

  return listVideos().filter((video) =>
    video.title.toLowerCase().includes(normalized),
  );
}
