import { AspectRatio } from "@/components/ui/aspect-ratio";
import { Skeleton } from "@/components/ui/skeleton";

const SKELETON_CARD_COUNT = 9;
const SKELETON_CHIP_WIDTHS = ["w-12", "w-20", "w-28", "w-14", "w-24"];

export function FeedSkeleton() {
  return (
    <div
      aria-busy="true"
      aria-label="Loading English video feed"
      className="flex flex-col gap-8 pt-6 pb-12"
    >
      <div className="flex items-center gap-2 overflow-hidden">
        {SKELETON_CHIP_WIDTHS.map((widthClass, index) => (
          <Skeleton key={index} className={`h-8 shrink-0 ${widthClass}`} />
        ))}
      </div>

      <div className="grid grid-cols-1 gap-x-4 gap-y-8 sm:grid-cols-2 lg:grid-cols-3 2xl:grid-cols-4">
        {Array.from({ length: SKELETON_CARD_COUNT }).map((_, index) => (
          <div key={index}>
            <AspectRatio ratio={16 / 9}>
              <Skeleton className="size-full rounded-xl" />
            </AspectRatio>
            <div className="mt-4 space-y-2">
              <Skeleton className="h-5 w-11/12" />
              <Skeleton className="h-4 w-1/2" />
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
