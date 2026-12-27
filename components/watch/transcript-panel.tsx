import { TranscriptLine } from "@/components/watch/transcript-line";
import type { Transcript } from "@/types/transcript";

export function TranscriptPanel({ transcript }: { transcript: Transcript }) {
  return (
    <section>
      {transcript.lines.map((line) => (
        <TranscriptLine
          key={`${line.startSeconds}-${line.endSeconds}`}
          line={line}
        />
      ))}
    </section>
  );
}
