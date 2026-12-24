import type { VideoCategory } from "@/types/video";

const categories: VideoCategory[] = [
  "all",
  "tutorials",
  "pronunciation",
  "tech",
  "short-clips",
];

export function CategoryPills({
  active = "all",
}: {
  active?: VideoCategory;
}) {
  return (
    <ul>
      {categories.map((category) => (
        <li key={category} aria-current={category === active ? "true" : undefined}>
          {category}
        </li>
      ))}
    </ul>
  );
}
