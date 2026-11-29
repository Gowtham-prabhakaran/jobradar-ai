import { Skeleton } from "@/components/ui/skeleton";

export default function Loading() {
  return (
    <div aria-busy="true" aria-label="Loading matches" className="flex flex-col gap-4">
      <div className="flex items-baseline justify-between">
        <Skeleton className="h-8 w-32" />
        <Skeleton className="h-4 w-36" />
      </div>
      <Skeleton className="h-16 w-full rounded-lg" />
      <div className="flex gap-1.5 overflow-hidden">
        {[18, 26, 22, 28, 12, 22, 26].map((w, i) => (
          <Skeleton key={i} className="h-8 shrink-0 rounded-full" style={{ width: `${w * 4}px` }} />
        ))}
      </div>
      <div className="-mx-4 overflow-hidden border-y bg-card sm:mx-0 sm:rounded-lg sm:border">
        {Array.from({ length: 7 }, (_, i) => (
          <div
            key={i}
            className="flex items-center gap-4 border-t px-4 py-4 first:border-t-0 md:px-5"
          >
            <Skeleton className="h-6 w-14 shrink-0" />
            <div className="min-w-0 flex-1 space-y-2">
              <Skeleton className="h-4 w-2/3" />
              <Skeleton className="h-3.5 w-1/3" />
            </div>
            <Skeleton className="hidden h-8 w-72 shrink-0 md:block" />
          </div>
        ))}
      </div>
    </div>
  );
}
