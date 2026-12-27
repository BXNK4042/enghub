export type VideoPlatform = "youtube" | "facebook" | "tiktok";

export type VideoCategory =
  | "all"
  | "tutorials"
  | "pronunciation"
  | "tech"
  | "short-clips"
  | "daily-conversation"
  | "listening-prep";

export type Video = {
  id: string;
  title: string;
  platform: VideoPlatform;
  embedId: string;
  durationSeconds: number;
  category: Exclude<VideoCategory, "all">;
  thumbnailUrl: string;
  englishVerified: boolean;
};
