"use client";

import { useRouter } from "next/navigation";

import { DAY_OPTIONS, type MatchFilters, filtersToQuery } from "@/lib/matches/filters";

export function PeriodSelect({ filters }: { filters: MatchFilters }) {
  const router = useRouter();
  return (
    <>
      <label htmlFor="f-days" className="sr-only">
        Matched within
      </label>
      <select
        id="f-days"
        value={filters.days ?? "all"}
        onChange={(e) => {
          const value = e.target.value;
          const query = filtersToQuery({
            ...filters,
            days: value === "all" ? null : Number(value),
          });
          router.replace(query ? `/matches?${query}` : "/matches", { scroll: false });
        }}
        className="h-8 shrink-0 rounded-md border border-input bg-card px-2 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
      >
        {DAY_OPTIONS.map((days) => (
          <option key={days} value={days}>
            {days} days
          </option>
        ))}
        <option value="all">Any time</option>
      </select>
    </>
  );
}
