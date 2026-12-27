"use client";

import { Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

export function SearchBar({
  defaultQuery = "",
}: {
  defaultQuery?: string;
}) {
  return (
    <form
      action="/search"
      method="get"
      role="search"
      className="flex w-full max-w-[560px] items-center gap-1.5"
    >
      <Input
        name="q"
        type="search"
        defaultValue={defaultQuery}
        placeholder="Search English videos..."
        aria-label="Search English videos"
        className="h-9 flex-1"
      />
      <Button
        type="submit"
        variant="secondary"
        size="icon-lg"
        aria-label="Search"
      >
        <Search className="size-4" />
      </Button>
    </form>
  );
}
