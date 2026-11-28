// /matches filters live in the URL (?status=&min=&remote=&days=) so they survive refreshes and
// can be bookmarked. Anything invalid falls back to the default.

export const MATCH_STATUSES = ["new", "interested", "applied", "rejected", "not_relevant"] as const;
export type MatchStatus = (typeof MATCH_STATUSES)[number];

/** "open" = everything still in play (new, interested, applied). */
export type StatusFilter = MatchStatus | "open" | "all";
const STATUS_FILTERS: readonly StatusFilter[] = ["open", "all", ...MATCH_STATUSES];

export const MIN_SCORE_OPTIONS = [0, 60, 75] as const;
export const DAY_OPTIONS = [7, 30, 90] as const;

export type MatchFilters = {
  status: StatusFilter;
  minScore: number;
  remoteOnly: boolean;
  /** null = no date limit */
  days: number | null;
};

export const DEFAULT_FILTERS: MatchFilters = {
  status: "open",
  minScore: 0,
  remoteOnly: false,
  days: 30,
};

type Params = Record<string, string | string[] | undefined>;

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

export function parseFilters(params: Params): MatchFilters {
  const status = first(params.status);
  const min = Number(first(params.min));
  const days = first(params.days);
  return {
    status: STATUS_FILTERS.includes(status as StatusFilter)
      ? (status as StatusFilter)
      : DEFAULT_FILTERS.status,
    minScore: (MIN_SCORE_OPTIONS as readonly number[]).includes(min)
      ? min
      : DEFAULT_FILTERS.minScore,
    remoteOnly: first(params.remote) === "1",
    days:
      days === "all"
        ? null
        : (DAY_OPTIONS as readonly number[]).includes(Number(days))
          ? Number(days)
          : DEFAULT_FILTERS.days,
  };
}

export function filtersToQuery(filters: MatchFilters): string {
  const query = new URLSearchParams();
  if (filters.status !== DEFAULT_FILTERS.status) query.set("status", filters.status);
  if (filters.minScore !== DEFAULT_FILTERS.minScore) query.set("min", String(filters.minScore));
  if (filters.remoteOnly) query.set("remote", "1");
  if (filters.days !== DEFAULT_FILTERS.days)
    query.set("days", filters.days === null ? "all" : String(filters.days));
  return query.toString();
}

/** Statuses a filter selects. */
export function statusesFor(filter: StatusFilter): MatchStatus[] {
  if (filter === "all") return [...MATCH_STATUSES];
  if (filter === "open") return ["new", "interested", "applied"];
  return [filter];
}
