import { notFound } from "next/navigation";
import { Suspense } from "react";
import { getVideoById, listVideos } from "@/lib/catalog";
import { getTranscriptByVideoId } from "@/lib/transcripts";

export function generateStaticParams() {
  return listVideos().map((video) => ({ id: video.id }));
}

async function WatchContent({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const video = getVideoById(id);

  if (!video) {
    notFound();
  }

  const transcript = getTranscriptByVideoId(video.id);

  return (
    <main>
      <h1>{video.title}</h1>
      <p>Watch and practice placeholder for {video.id}.</p>
      <p>
        Transcript lines: {transcript ? transcript.lines.length : 0}. Quiz stays
        on this page as a panel.
      </p>
    </main>
  );
}

export default function WatchPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  return (
    <Suspense fallback={<p>Loading video...</p>}>
      <WatchContent params={params} />
    </Suspense>
  );
}
