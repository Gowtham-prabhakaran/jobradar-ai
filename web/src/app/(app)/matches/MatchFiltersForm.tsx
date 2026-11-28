"use client";

import { useRouter } from "next/navigation";
import { useRef } from "react";

import {
  DAY_OPTIONS,
  type MatchFilters,
  MIN_SCORE_OPTIONS,
  filtersToQuery,
} from "@/lib/matches/filters";

const STATUS_LABELS = {
  open: "Open (not dismissed)",
  all: "All statuses",
  new: "New",
  interested: "Interested",
  applied: "Applied",
  rejected: "Rejected",
  not_relevant: "Not relevant",
} as const;

const selectClass =
  "h-9 rounded-md border border-input bg-card px-2.5 text-sm focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none";

/** GET form: every change updates the URL, which re-renders the server list. */
export function MatchFiltersForm({ filters }: { filters: MatchFilters }) {
  const router = useRouter();
  const form = useRef<HTMLFormElement>(null);

  function apply() {
    const data = new FormData(form.current!);
    const next: MatchFilters = {
      status: data.get("status") as MatchFilters["status"],
      minScore: Number(data.get("min")),
      remoteOnly: data.get("remote") === "1",
      days: data.get("days") === "all" ? null : Number(data.get("days")),
    };
    const query = filtersToQuery(next);
    router.replace(query ? `/matches?${query}` : "/matches", { scroll: false });
  }

  return (
    <form
      ref={form}
      onChange={apply}
      onSubmit={(e) => {
        e.preventDefault();
        apply();
      }}
      className="flex flex-wrap items-center gap-2"
      aria-label="Filter matches"
    >
      <label className="sr-only" htmlFor="f-status">
        Status
      </label>
      <select id="f-status" name="status" defaultValue={filters.status} className={selectClass}>
        {Object.entries(STATUS_LABELS).map(([value, label]) => (
          <option key={value} value={value}>
            {label}
          </option>
        ))}
      </select>

      <label className="sr-only" htmlFor="f-min">
        Minimum score
      </label>
      <select id="f-min" name="min" defaultValue={filters.minScore} className={selectClass}>
        {MIN_SCORE_OPTIONS.map((min) => (
          <option key={min} value={min}>
            {min === 0 ? "Any score" : `Score ${min}+`}
          </option>
        ))}
      </select>

      <label className="sr-only" htmlFor="f-days">
        Matched within
      </label>
      <select id="f-days" name="days" defaultValue={filters.days ?? "all"} className={selectClass}>
        {DAY_OPTIONS.map((days) => (
          <option key={days} value={days}>
            Last {days} days
          </option>
        ))}
        <option value="all">Any time</option>
      </select>

      <label className="inline-flex h-9 items-center gap-2 rounded-md px-1 text-sm">
        <input
          type="checkbox"
          name="remote"
          value="1"
          defaultChecked={filters.remoteOnly}
          className="size-4 accent-[var(--primary)]"
        />
        Remote only
      </label>
    </form>
  );
}
