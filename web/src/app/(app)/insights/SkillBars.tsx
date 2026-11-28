import type { SkillCount } from "@/lib/data/matches";

/** Horizontal bars, one hue (magnitude only). Name and count are always printed, so the list
 *  doubles as its own table; the bar adds the comparison. Hover shows the full sentence. */
export function SkillBars({ items, unit }: { items: SkillCount[]; unit: string }) {
  const max = Math.max(1, ...items.map((i) => i.matches));
  return (
    <ol className="space-y-2.5">
      {items.map((item) => {
        const label = `${item.skill}: ${item.matches} ${unit}${item.matches === 1 ? "" : "es"}`;
        return (
          <li key={item.skill} title={label} className="group">
            <div className="flex items-baseline justify-between gap-3 text-sm">
              <span className="truncate capitalize">{item.skill}</span>
              <span className="shrink-0 text-muted-foreground tabular-nums">{item.matches}</span>
            </div>
            <div className="mt-1 h-1.5 w-full rounded-full bg-muted" aria-hidden>
              <div
                className="h-full rounded-full bg-primary transition-opacity group-hover:opacity-80"
                style={{ width: `${(item.matches / max) * 100}%` }}
              />
            </div>
            <span className="sr-only">{label}</span>
          </li>
        );
      })}
    </ol>
  );
}
