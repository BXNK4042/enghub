import { formatPlatformLabel } from "@/lib/format";
import type { VideoPlatform } from "@/types/video";

export function PlatformBadge({ platform }: { platform: VideoPlatform }) {
  return <span>{formatPlatformLabel(platform)}</span>;
}
