import { Suspense } from "react";
import { searchVideos } from "@/lib/search";

async function SearchResults({
  searchParams,
}: {
  searchParams: Promise<{ q?: string | string[] }>;
}) {
  const params = await searchParams;
  const rawQuery = params.q;
  const query = Array.isArray(rawQuery) ? (rawQuery[0] ?? "") : (rawQuery ?? "");
  const results = searchVideos(query);

  return (
    <main>
      <h1>Search</h1>
      <p>Query: {query || "(empty)"}</p>
      <p>{results.length} result(s)</p>
    </main>
  );
}

export default function SearchPage({
  searchParams,
}: {
  searchParams: Promise<{ q?: string | string[] }>;
}) {
  return (
    <Suspense fallback={<p>Loading search...</p>}>
      <SearchResults searchParams={searchParams} />
    </Suspense>
  );
}
