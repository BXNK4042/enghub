import { Badge } from "@/components/ui/badge";
import { formatDuration } from "@/lib/format";

export function DurationBadge({ durationSeconds }: { durationSeconds: number }) {
  return (
    <Badge
      variant="secondary"
      className="absolute right-2 bottom-2 rounded-sm bg-black/75 px-1.5 py-0.5 text-xs font-medium text-white"
    >
      {formatDuration(durationSeconds)}
    </Badge>
  );
}
