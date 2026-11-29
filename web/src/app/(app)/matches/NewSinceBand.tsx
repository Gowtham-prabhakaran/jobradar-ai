import Link from "next/link";

import type { MatchSummary } from "@/lib/data/matches";
import { type MatchFilters, filtersToQuery } from "@/lib/matches/filters";
import { cn } from "@/lib/utils";

import { MarkSeenButton } from "./MarkSeenButton";

const VISIT = new Intl.DateTimeFormat("en-IN", {
  timeZone: "Asia/Kolkata",
  weekday: "short",
  hour: "numeric",
  minute: "2-digit",
});

type Props = { fresh: MatchSummary[]; cutoff: string | null; filters: MatchFilters };

/** What arrived since the previous visit: the first thing the owner reads on Matches. */
export function NewSinceBand({ fresh, cutoff, filters }: Props) {
  const since = cutoff ? VISIT.format(new Date(cutoff)) : null;

  if (fresh.length === 0) {
    return (
      <p className="flex items-center gap-2 text-sm text-muted-foreground">
        <span aria-hidden className="size-2 rounded-full bg-border" />
        Nothing new since your last visit{since && <>, {since}</>}.
      </p>
    );
  }

  const best = fresh[0];
  const query = filtersToQuery({ ...filters, newOnly: !filters.newOnly });
  const strong = fresh.filter((m) => (m.llmScore ?? 0) >= 75).length;

  return (
    <section
      aria-label="New since your last visit"
      className="flex flex-col gap-3 rounded-lg bg-band px-4 py-3.5 text-band-foreground sm:flex-row sm:items-center sm:gap-5 sm:px-5"
    >
      <div className="flex min-w-0 items-start gap-3">
        <span aria-hidden className="radar-dot radar-dot-on-band mt-2" />
        <div className="min-w-0">
          <p className="text-base font-semibold text-balance">
            {fresh.length} new since your last visit
            {strong > 0 && (
              <span className="font-normal text-band-foreground/85">
                {" "}
                · {strong} strong {strong === 1 ? "fit" : "fits"}
              </span>
            )}
          </p>
          <p className="line-clamp-2 text-sm text-band-foreground/85 sm:line-clamp-1">
            Best:{" "}
            <Link
              href={`/matches/${best.id}`}
              className="rounded-sm underline-offset-2 hover:underline focus-visible:ring-2 focus-visible:ring-band-foreground focus-visible:outline-none"
            >
              <span className="font-medium text-band-foreground">
                {best.job.company}
                {best.llmScore !== null && ` (${best.llmScore})`}
              </span>{" "}
              · {best.job.title}
            </Link>
            {since && <span className="max-sm:hidden"> · since {since}</span>}
          </p>
        </div>
      </div>
      <div className="flex shrink-0 items-center gap-2 sm:ml-auto">
        <Link
          href={query ? `/matches?${query}` : "/matches"}
          scroll={false}
          aria-current={filters.newOnly ? "true" : undefined}
          className={cn(
            "inline-flex h-8 items-center rounded-md px-3 text-sm font-medium transition-colors focus-visible:ring-2 focus-visible:ring-band-foreground focus-visible:ring-offset-2 focus-visible:ring-offset-band focus-visible:outline-none",
            filters.newOnly
              ? "bg-band-foreground/15 text-band-foreground ring-1 ring-band-foreground/50 ring-inset"
              : "bg-band-foreground text-band hover:bg-band-foreground/90",
          )}
        >
          {filters.newOnly ? "Show all matches" : "Show new only"}
        </Link>
        <MarkSeenButton />
      </div>
    </section>
  );
}
