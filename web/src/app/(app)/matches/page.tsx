import type { Metadata } from "next";
import Link from "next/link";

import { listMatches } from "@/lib/data/matches";
import { DEFAULT_FILTERS, filtersToQuery, parseFilters } from "@/lib/matches/filters";

import { MatchFiltersForm } from "./MatchFiltersForm";
import { MatchRow } from "./MatchRow";

export const metadata: Metadata = { title: "Matches" };
export const dynamic = "force-dynamic";

type Props = { searchParams: Promise<Record<string, string | string[] | undefined>> };

export default async function MatchesPage({ searchParams }: Props) {
  const filters = parseFilters(await searchParams);
  const matches = await listMatches(filters);
  const filtered = filtersToQuery(filters) !== filtersToQuery(DEFAULT_FILTERS);

  return (
    <>
      <div className="mb-5 flex items-baseline justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight">Matches</h1>
        {matches.length > 0 && (
          <p className="text-sm text-muted-foreground">
            {matches.length} {matches.length === 1 ? "job" : "jobs"}, best fit first
          </p>
        )}
      </div>
      <MatchFiltersForm filters={filters} />

      {matches.length === 0 ? (
        <div className="mt-10 rounded-lg border border-dashed px-5 py-10 text-center">
          {filtered ? (
            <>
              <p className="font-medium">No matches for these filters.</p>
              <p className="mt-1 text-sm text-muted-foreground">
                Widen the date range or lower the minimum score.
              </p>
              <Link
                href="/matches"
                className="mt-4 inline-block text-sm text-primary hover:underline"
              >
                Clear filters
              </Link>
            </>
          ) : (
            <>
              <p className="font-medium">No matches yet</p>
              <p className="mt-1 text-sm text-muted-foreground">
                The pipeline runs daily at 8 AM IST. New matches appear here and in Telegram.
              </p>
            </>
          )}
        </div>
      ) : (
        <ul className="mt-2 divide-y">
          {matches.map((match) => (
            <MatchRow key={match.id} match={match} />
          ))}
        </ul>
      )}
    </>
  );
}
