import type { TranscriptLine as TranscriptLineModel } from "@/types/transcript";

export function TranscriptLine({ line }: { line: TranscriptLineModel }) {
  return <p>{line.text}</p>;
}
