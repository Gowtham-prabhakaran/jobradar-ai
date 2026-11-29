import { ArrowDown } from "lucide-react";
import Link from "next/link";

import {
  type MatchFilters,
  type MatchStatus,
  type Sort,
  filtersToQuery,
} from "@/lib/matches/filters";
import { cn } from "@/lib/utils";

import { type TriageItem, TriageRow } from "./TriageRow";

type Props = { items: TriageItem[]; filters: MatchFilters; visible: MatchStatus[] };

function SortHeader({
  filters,
  sort,
  children,
  className,
}: {
  filters: MatchFilters;
  sort: Sort;
  children: React.ReactNode;
  className?: string;
}) {
  const active = filters.sort === sort;
  const query = filtersToQuery({ ...filters, sort });
  return (
    <th scope="col" aria-sort={active ? "descending" : "none"} className={className}>
      <Link
        href={query ? `/matches?${query}` : "/matches"}
        scroll={false}
        className={cn(
          "inline-flex items-center gap-1 rounded-sm hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none",
          active && "text-foreground",
        )}
      >
        {children}
        <ArrowDown className={cn("size-3", !active && "opacity-0")} aria-hidden />
      </Link>
    </th>
  );
}

/** One row per match; status is set in place. A real table from the md breakpoint up. */
export function TriageTable({ items, filters, visible }: Props) {
  return (
    <div className="-mx-4 overflow-clip border-y bg-card sm:mx-0 sm:rounded-lg sm:border">
      <table className="block w-full border-collapse text-left md:table md:table-fixed">
        <caption className="sr-only">
          Matches, sorted by {filters.sort === "fit" ? "best fit" : "most recent"}
        </caption>
        <thead className="hidden text-xs font-medium text-muted-foreground md:table-header-group [&_th]:sticky [&_th]:top-14 [&_th]:z-10 [&_th]:border-b [&_th]:bg-secondary">
          <tr>
            <SortHeader filters={filters} sort="fit" className="w-24 py-2.5 pr-2 pl-5 font-medium">
              Fit
            </SortHeader>
            <th scope="col" className="py-2.5 pr-4 font-medium">
              Role
            </th>
            <th scope="col" className="w-36 py-2.5 pr-4 font-medium xl:w-44">
              Where
            </th>
            <SortHeader filters={filters} sort="recent" className="w-24 py-2.5 pr-4 font-medium">
              Matched
            </SortHeader>
            <th scope="col" className="w-[17.5rem] py-2.5 pr-4 font-medium">
              Status
            </th>
            <th scope="col" className="w-20 py-2.5 pr-5 text-right font-medium">
              <span className="sr-only">Apply link</span>
            </th>
          </tr>
        </thead>
        <tbody className="block md:table-row-group">
          {items.map((item) => (
            <TriageRow key={item.id} item={item} visible={visible} />
          ))}
        </tbody>
      </table>
    </div>
  );
}
