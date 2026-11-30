import type { Metadata } from "next";
import Link from "next/link";

import { getSkillInsights } from "@/lib/data/matches";
import { weeklyCounts } from "@/lib/insights";

import { SkillBars } from "./SkillBars";

export const metadata: Metadata = { title: "Insights" };
export const dynamic = "force-dynamic";

const weekLabel = new Intl.DateTimeFormat("en-IN", {
  day: "numeric",
  month: "short",
  timeZone: "UTC",
});

export default async function InsightsPage() {
  const { missing, matched, matchDates } = await getSkillInsights(30);
  const weeks = weeklyCounts(matchDates, 8);
  const maxWeek = Math.max(1, ...weeks.map((w) => w.count));
  const hasStrong = missing.length > 0 || matched.length > 0;

  return (
    <div className="mx-auto max-w-3xl">
      <h1 className="text-2xl font-semibold tracking-tight">Insights</h1>
      <p className="mt-2 max-w-prose text-sm text-muted-foreground">
        From matches scoring 60 or more in the last 30 days: the skills those jobs ask for that your
        resume doesn&apos;t show, and the ones you already cover.
      </p>

      {!hasStrong ? (
        <div className="mt-8 rounded-lg border border-dashed px-5 py-10 text-center">
          <p className="font-medium">Not enough strong matches yet</p>
          <p className="mt-1 text-sm text-muted-foreground">
            Insights appear once a few matches score 60 or more.
          </p>
          <Link href="/matches" className="mt-4 inline-block text-sm text-primary hover:underline">
            Review your matches
          </Link>
        </div>
      ) : (
        <div className="mt-8 grid gap-10 sm:grid-cols-2">
          <section aria-labelledby="gaps">
            <h2 id="gaps" className="text-lg font-semibold">
              Skills to build
            </h2>
            <p className="mt-1 mb-4 text-sm text-muted-foreground">Missing in this many matches</p>
            {missing.length ? (
              <SkillBars items={missing} unit="match" />
            ) : (
              <p className="text-sm text-muted-foreground">No gaps found.</p>
            )}
          </section>
          <section aria-labelledby="strengths">
            <h2 id="strengths" className="text-lg font-semibold">
              Skills you&apos;re matched on
            </h2>
            <p className="mt-1 mb-4 text-sm text-muted-foreground">Matched in this many matches</p>
            <SkillBars items={matched} unit="match" />
          </section>
        </div>
      )}

      <section className="mt-12" aria-labelledby="weekly">
        <h2 id="weekly" className="text-lg font-semibold">
          New matches per week
        </h2>
        <p className="mt-1 text-sm text-muted-foreground">
          All scores, last 8 weeks (weeks start Monday)
        </p>
        <div className="mt-4 flex h-36 items-end gap-2 border-b" role="list">
          {weeks.map((week) => {
            const label = `Week of ${weekLabel.format(new Date(week.weekStart))}: ${week.count} matches`;
            return (
              <div
                key={week.weekStart}
                role="listitem"
                aria-label={label}
                title={label}
                className="group flex h-full flex-1 flex-col items-center justify-end gap-1"
              >
                <span className="text-xs text-muted-foreground tabular-nums">
                  {week.count || ""}
                </span>
                <div
                  className="w-full max-w-10 rounded-t-[4px] bg-primary transition-opacity group-hover:opacity-80"
                  style={{
                    height: `${(week.count / maxWeek) * 100}%`,
                    minHeight: week.count ? 2 : 0,
                  }}
                />
              </div>
            );
          })}
        </div>
        <div className="mt-1 flex gap-2" aria-hidden>
          {weeks.map((week, i) => (
            <span
              key={week.weekStart}
              className="flex-1 text-center text-[11px] text-muted-foreground"
            >
              {i % 2 === weeks.length % 2 ? "" : weekLabel.format(new Date(week.weekStart))}
            </span>
          ))}
        </div>
      </section>
    </div>
  );
}
