import { videos } from "@/data/videos";
import type { Video, VideoCategory } from "@/types/video";

export function listVideos(): Video[] {
  return videos;
}

export function getVideoById(id: string): Video | undefined {
  return videos.find((video) => video.id === id);
}

export function filterVideosByCategory(category: VideoCategory): Video[] {
  if (category === "all") {
    return videos;
  }

  return videos.filter((video) => video.category === category);
}
