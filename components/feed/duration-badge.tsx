import { Badge } from "@/components/ui/badge";
import { formatDuration } from "@/lib/format";

export function DurationBadge({ durationSeconds }: { durationSeconds: number }) {
  return (
    <Badge variant="secondary" className="absolute right-2 bottom-2">
      {formatDuration(durationSeconds)}
    </Badge>
  );
}
