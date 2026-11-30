import Link from "next/link";

import {
  type MatchFilters,
  type MatchStatus,
  type Region,
  type StatusFilter,
  filtersToQuery,
} from "@/lib/matches/filters";
import { cn } from "@/lib/utils";

type Props = { filters: MatchFilters; counts: Record<MatchStatus, number> };

function href(filters: MatchFilters): string {
  const query = filtersToQuery(filters);
  return query ? `/matches?${query}` : "/matches";
}

function Chip({
  to,
  active,
  children,
}: {
  to: MatchFilters;
  active: boolean;
  children: React.ReactNode;
}) {
  return (
    <Link
      href={href(to)}
      scroll={false}
      aria-current={active ? "true" : undefined}
      className={cn(
        "inline-flex h-8 shrink-0 items-center gap-1.5 rounded-full border px-3 text-sm whitespace-nowrap transition-colors focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-1 focus-visible:outline-none",
        active
          ? "border-foreground bg-foreground text-background"
          : "border-input bg-card text-foreground hover:border-foreground/40",
      )}
    >
      {children}
    </Link>
  );
}

function Count({ n, active }: { n: number; active: boolean }) {
  return (
    <span className={cn("tabular-nums", active ? "text-background/70" : "text-muted-foreground")}>
      {n}
    </span>
  );
}

const STATUS_CHIPS: { value: StatusFilter; label: string }[] = [
  { value: "open", label: "Open" },
  { value: "interested", label: "Interested" },
  { value: "applied", label: "Applied" },
  { value: "not_relevant", label: "Not relevant" },
  { value: "all", label: "All" },
];

const REGION_CHIPS: { value: Region; label: string }[] = [
  { value: "all", label: "Everywhere" },
  { value: "india", label: "India" },
  { value: "abroad", label: "Abroad" },
];

// Phones: two rows (status, then score and place), each scrolling sideways. md+: one wrapping row.
const ROW =
  "-mx-4 flex min-w-0 items-center gap-1.5 overflow-x-auto px-4 [scrollbar-width:none] sm:mx-0 sm:px-0 md:contents [&::-webkit-scrollbar]:hidden";

/** URL-driven filters as chips; every chip is a link. */
export function FilterBar({ filters, counts }: Props) {
  const open = counts.new + counts.interested + counts.applied;
  const countFor = (value: StatusFilter) =>
    value === "open"
      ? open
      : value === "all"
        ? Object.values(counts).reduce((a, b) => a + b, 0)
        : counts[value as MatchStatus];

  return (
    <nav
      aria-label="Filter matches"
      className="flex flex-col gap-2 md:flex-row md:flex-wrap md:items-center md:gap-1.5"
    >
      <div className={ROW}>
        {STATUS_CHIPS.map(({ value, label }) => {
          const active = filters.status === value;
          return (
            <Chip key={value} to={{ ...filters, status: value }} active={active}>
              {label}
              <Count n={countFor(value)} active={active} />
            </Chip>
          );
        })}
      </div>
      <span aria-hidden className="mx-1 hidden h-5 w-px shrink-0 bg-border md:block" />
      <div className={ROW}>
        <Chip
          to={{ ...filters, minScore: filters.minScore === 60 ? 0 : 60 }}
          active={filters.minScore === 60}
        >
          Score 60+
        </Chip>
        <Chip
          to={{ ...filters, minScore: filters.minScore === 75 ? 0 : 75 }}
          active={filters.minScore === 75}
        >
          Strong 75+
        </Chip>
        <span aria-hidden className="mx-1 h-5 w-px shrink-0 bg-border" />
        {REGION_CHIPS.map(({ value, label }) => (
          <Chip key={value} to={{ ...filters, region: value }} active={filters.region === value}>
            {label}
          </Chip>
        ))}
        <Chip to={{ ...filters, remoteOnly: !filters.remoteOnly }} active={filters.remoteOnly}>
          Remote
        </Chip>
      </div>
    </nav>
  );
}
