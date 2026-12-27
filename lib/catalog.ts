import { videos } from "@/data/videos";
import type { Video, VideoCategory } from "@/types/video";

export function listVideos(): Video[] {
  return videos.filter((video) => video.englishVerified);
}

export function getVideoById(id: string): Video | undefined {
  return videos.find((video) => video.id === id && video.englishVerified);
}

export function filterVideosByCategory(category: VideoCategory): Video[] {
  const verified = listVideos();
  if (category === "all") {
    return verified;
  }

  return verified.filter((video) => video.category === category);
}
