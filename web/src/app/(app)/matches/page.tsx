import type { Metadata } from "next";
import Link from "next/link";

import {
  type MatchSummary,
  countByStatus,
  listMatches,
  listNewSince,
  touchMatchesVisit,
} from "@/lib/data/matches";
import { formatMatchedDay, sourceCredit } from "@/lib/format";
import { DEFAULT_FILTERS, filtersToQuery, parseFilters, statusesFor } from "@/lib/matches/filters";
import { isAbroad, isNewMatch, shortLocation } from "@/lib/matches/triage";

import { FilterBar } from "./FilterBar";
import { NewSinceBand } from "./NewSinceBand";
import { PeriodSelect } from "./PeriodSelect";
import type { TriageItem } from "./TriageRow";
import { TriageTable } from "./TriageTable";

export const metadata: Metadata = { title: "Matches" };
export const dynamic = "force-dynamic";

type Props = { searchParams: Promise<Record<string, string | string[] | undefined>> };

function toItem(match: MatchSummary, cutoff: string | null): TriageItem {
  const { job, reasons } = match;
  return {
    id: match.id,
    title: job.title,
    company: job.company,
    where: shortLocation(job.location, job.remote),
    matched: formatMatchedDay(match.createdAt),
    url: job.url,
    credit: sourceCredit(job.source),
    isWatchlist: job.isWatchlist,
    isNew: isNewMatch(match.createdAt, match.status, cutoff),
    llmScore: match.llmScore,
    status: match.status,
    has: reasons.matchedSkills,
    missing: reasons.missingSkills,
  };
}

export default async function MatchesPage({ searchParams }: Props) {
  const filters = parseFilters(await searchParams);
  // Record the visit first so the cutoff is settled before anything is marked new.
  const cutoff = await touchMatchesVisit();
  const [matches, fresh, counts] = await Promise.all([
    listMatches(filters),
    cutoff ? listNewSince(cutoff) : Promise.resolve([]),
    countByStatus(),
  ]);

  let items = matches.map((m) => toItem(m, cutoff));
  if (filters.region !== "all") {
    const abroad = new Set(matches.filter((m) => isAbroad(m.job.location)).map((m) => m.id));
    items = items.filter((i) => abroad.has(i.id) === (filters.region === "abroad"));
  }
  if (filters.newOnly) items = items.filter((i) => i.isNew);
  if (filters.sort === "recent") {
    const created = new Map(matches.map((m) => [m.id, m.createdAt]));
    items.sort((a, b) => created.get(b.id)!.localeCompare(created.get(a.id)!));
  }

  const filtered = filtersToQuery(filters) !== filtersToQuery(DEFAULT_FILTERS);

  return (
    <div className="flex flex-col gap-4">
      <div className="flex items-center justify-between gap-3">
        <div className="flex min-w-0 items-baseline gap-3">
          <h1 className="text-2xl font-semibold tracking-tight">Matches</h1>
          <p className="truncate text-sm text-muted-foreground tabular-nums">
            {items.length} {items.length === 1 ? "job" : "jobs"} ·{" "}
            {filters.sort === "fit" ? "best fit" : "newest"}
            <span className="max-sm:hidden"> first</span>
          </p>
        </div>
        <PeriodSelect filters={filters} />
      </div>

      <NewSinceBand fresh={fresh} cutoff={cutoff} filters={filters} />
      <FilterBar filters={filters} counts={counts} />

      {items.length === 0 ? (
        <div className="rounded-lg border border-dashed px-5 py-12 text-center">
          {filtered ? (
            <>
              <p className="font-medium">No matches for these filters.</p>
              <p className="mt-1 text-sm text-muted-foreground">
                Widen the period, lower the score, or include every region.
              </p>
              <Link
                href="/matches"
                className="mt-4 inline-block rounded-sm text-sm font-medium text-primary hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
              >
                Clear filters
              </Link>
            </>
          ) : (
            <>
              <p className="font-medium">No matches yet</p>
              <p className="mt-1 text-sm text-muted-foreground">
                The pipeline runs every morning. New matches appear here and in Telegram.
              </p>
            </>
          )}
        </div>
      ) : (
        <TriageTable items={items} filters={filters} visible={statusesFor(filters.status)} />
      )}
    </div>
  );
}
