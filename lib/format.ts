import type { VideoCategory, VideoPlatform } from "@/types/video";

export function formatDuration(durationSeconds: number): string {
  const minutes = Math.floor(durationSeconds / 60);
  const seconds = durationSeconds % 60;
  return `${minutes}:${seconds.toString().padStart(2, "0")}`;
}

export function formatPlatformLabel(platform: VideoPlatform): string {
  switch (platform) {
    case "youtube":
      return "YouTube";
    case "facebook":
      return "Facebook";
    case "tiktok":
      return "TikTok";
  }
}

export function formatCategoryLabel(category: VideoCategory): string {
  switch (category) {
    case "all":
      return "All";
    case "tutorials":
      return "Tutorials";
    case "pronunciation":
      return "Pronunciation";
    case "tech":
      return "Tech";
    case "short-clips":
      return "Short Clips";
    case "daily-conversation":
      return "Daily Conversation";
    case "listening-prep":
      return "Listening Prep";
  }
}
