import { getVideoById } from "@/lib/catalog";
import type { Transcript } from "@/types/transcript";

export function getTranscriptByVideoId(videoId: string): Transcript | undefined {
  const video = getVideoById(videoId);

  if (!video) {
    return undefined;
  }

  return {
    videoId: video.id,
    language: "en",
    lines: [
      {
        startSeconds: 0,
        endSeconds: 4,
        text: "Placeholder English transcript line.",
      },
    ],
  };
}
