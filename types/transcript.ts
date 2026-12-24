export type TranscriptLine = {
  startSeconds: number;
  endSeconds: number;
  text: string;
};

export type Transcript = {
  videoId: string;
  language: "en";
  lines: TranscriptLine[];
};
