export type WeekCount = { weekStart: string; count: number };

const DAY_MS = 86_400_000;

function mondayUtc(date: Date): Date {
  const d = new Date(Date.UTC(date.getUTCFullYear(), date.getUTCMonth(), date.getUTCDate()));
  const offset = (d.getUTCDay() + 6) % 7; // Monday = 0
  return new Date(d.getTime() - offset * DAY_MS);
}

/** Matches per Monday-starting week (UTC) for the last `weeks` weeks, oldest first. */
export function weeklyCounts(
  isoDates: string[],
  weeks: number,
  now: Date = new Date(),
): WeekCount[] {
  const current = mondayUtc(now);
  const buckets = Array.from({ length: weeks }, (_, i) => {
    const start = new Date(current.getTime() - (weeks - 1 - i) * 7 * DAY_MS);
    return { weekStart: start.toISOString().slice(0, 10), count: 0 };
  });
  const first = new Date(buckets[0].weekStart).getTime();
  for (const iso of isoDates) {
    const index = Math.floor((mondayUtc(new Date(iso)).getTime() - first) / (7 * DAY_MS));
    if (index >= 0 && index < weeks) buckets[index].count += 1;
  }
  return buckets;
}
