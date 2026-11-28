import { ExternalLink, Star } from "lucide-react";
import Link from "next/link";

import { ScoreBadge } from "@/components/features/ScoreBadge";
import { SkillChips } from "@/components/features/SkillChips";
import type { MatchSummary } from "@/lib/data/matches";
import { formatAgo, sourceCredit } from "@/lib/format";

import { STATUS_LABEL } from "./status";

export function MatchRow({ match }: { match: MatchSummary }) {
  const { job, reasons } = match;
  const posted = formatAgo(job.postedAt);
  const credit = sourceCredit(job.source);
  return (
    <li className="flex gap-4 py-5">
      <div className="w-16 shrink-0 pt-0.5">
        <ScoreBadge llmScore={match.llmScore} />
      </div>
      <div className="min-w-0 flex-1">
        <h2 className="text-base leading-snug font-medium">
          <Link
            href={`/matches/${match.id}`}
            className="rounded-sm hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
          >
            {job.isWatchlist && (
              <Star
                className="mr-1 inline size-4 -translate-y-px fill-score-possible text-score-possible"
                aria-label="Watchlist company"
              />
            )}
            {job.title}
          </Link>
        </h2>
        <p className="mt-0.5 text-sm text-muted-foreground">
          {job.company}
          {job.location && <>, {job.location}</>}
          {job.remote && <span className="ml-2 text-foreground/80">Remote</span>}
        </p>
        {reasons.summary && <p className="mt-2 line-clamp-2 text-sm">{reasons.summary}</p>}
        <SkillChips
          matched={reasons.matchedSkills}
          missing={reasons.missingSkills}
          limit={3}
          className="mt-3"
        />
        <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-muted-foreground">
          {match.status !== "new" && (
            <span className="font-medium text-foreground">{STATUS_LABEL[match.status]}</span>
          )}
          {posted && <span>Posted {posted}</span>}
          {job.url && (
            <a
              href={job.url}
              target="_blank"
              rel="noopener"
              className="inline-flex items-center gap-1 rounded-sm text-primary hover:underline focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
            >
              Apply
              <ExternalLink className="size-3.5" aria-hidden />
              <span className="sr-only">(opens in a new tab)</span>
            </a>
          )}
          {credit && <span>{credit}</span>}
        </div>
      </div>
    </li>
  );
}
