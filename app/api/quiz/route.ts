import { generateQuiz } from "@/lib/quiz";

export async function POST(request: Request) {
  const body: unknown = await request.json();
  const videoId =
    typeof body === "object" &&
    body !== null &&
    "videoId" in body &&
    typeof body.videoId === "string"
      ? body.videoId
      : "";

  if (!videoId) {
    return Response.json({ error: "videoId is required" }, { status: 400 });
  }

  const quiz = generateQuiz(videoId);

  if (!quiz) {
    return Response.json({ error: "Video not found" }, { status: 404 });
  }

  return Response.json({ quiz });
}
