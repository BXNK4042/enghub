import { formatDuration } from "@/lib/format";

export function DurationBadge({ durationSeconds }: { durationSeconds: number }) {
  return <span>{formatDuration(durationSeconds)}</span>;
}
