import { Badge } from "@/components/ui/badge";
import { formatPlatformLabel } from "@/lib/format";
import type { VideoPlatform } from "@/types/video";

export function PlatformBadge({ platform }: { platform: VideoPlatform }) {
  return <Badge variant="outline">{formatPlatformLabel(platform)}</Badge>;
}
