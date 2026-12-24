"use client";

export function SearchBar({
  defaultQuery = "",
}: {
  defaultQuery?: string;
}) {
  return (
    <form action="/search" method="get">
      <input name="q" defaultValue={defaultQuery} aria-label="Search videos" />
      <button type="submit">Search</button>
    </form>
  );
}
