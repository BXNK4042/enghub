import { getTranscriptByVideoId } from "@/lib/transcripts";

export async function GET(
  _request: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  const { id } = await params;
  const transcript = getTranscriptByVideoId(id);

  if (!transcript) {
    return Response.json({ error: "Transcript not found" }, { status: 404 });
  }

  return Response.json({ transcript });
}
