import { Skeleton } from "@/components/ui/skeleton";

export default function Loading() {
  return (
    <div aria-busy="true" aria-label="Loading matches">
      <div className="mb-5 flex items-baseline justify-between">
        <Skeleton className="h-8 w-32" />
        <Skeleton className="h-4 w-28" />
      </div>
      <div className="flex flex-wrap gap-2">
        {[40, 28, 32].map((w) => (
          <Skeleton key={w} className="h-9" style={{ width: `${w * 4}px` }} />
        ))}
      </div>
      <ul className="mt-2 divide-y">
        {Array.from({ length: 5 }, (_, i) => (
          <li key={i} className="flex gap-4 py-5">
            <Skeleton className="h-7 w-14 shrink-0" />
            <div className="flex-1 space-y-2">
              <Skeleton className="h-5 w-3/4" />
              <Skeleton className="h-4 w-1/2" />
              <Skeleton className="h-4 w-full" />
              <div className="flex gap-1.5 pt-1">
                <Skeleton className="h-5 w-16 rounded-full" />
                <Skeleton className="h-5 w-20 rounded-full" />
              </div>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
