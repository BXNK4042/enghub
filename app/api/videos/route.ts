import { listVideos } from "@/lib/catalog";
import { searchVideos } from "@/lib/search";

export async function GET(request: Request) {
  const query = new URL(request.url).searchParams.get("q") ?? "";
  const videos = query ? searchVideos(query) : listVideos();

  return Response.json({ videos });
}
