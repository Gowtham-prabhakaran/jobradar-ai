import { ArrowLeft, ExternalLink, Star } from "lucide-react";
import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";

import { ScoreBadge } from "@/components/features/ScoreBadge";
import { SkillChips } from "@/components/features/SkillChips";
import { buttonVariants } from "@/components/ui/button";
import { getEvalLabel, getMatch } from "@/lib/data/matches";
import { formatAgo, sourceCredit } from "@/lib/format";
import { cn } from "@/lib/utils";

import { OutreachDialog } from "./OutreachDialog";
import { RateJob } from "./RateJob";
import { StatusActions } from "./StatusActions";
import { TailorPanel } from "./TailorPanel";

export const dynamic = "force-dynamic";

type Props = { params: Promise<{ id: string }> };

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

async function load(id: string) {
  return UUID.test(id) ? getMatch(id) : null;
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const match = await load((await params).id);
  return { title: match ? `${match.job.title}, ${match.job.company}` : "Match not found" };
}

const VERDICT: Record<string, string> = {
  strong: "Strong fit",
  possible: "Possible fit",
  weak: "Weak fit",
};

export default async function MatchPage({ params }: Props) {
  const match = await load((await params).id);
  if (!match) notFound();
  const label = await getEvalLabel(match.id);
  const { job, reasons } = match;
  const posted = formatAgo(job.postedAt);
  const credit = sourceCredit(job.source);

  return (
    <article className="mx-auto max-w-3xl">
      <Link
        href="/matches"
        className="inline-flex items-center gap-1 rounded-sm text-sm text-muted-foreground hover:text-foreground focus-visible:ring-2 focus-visible:ring-ring focus-visible:outline-none"
      >
        <ArrowLeft className="size-4" aria-hidden />
        All matches
      </Link>

      <header className="mt-5 flex items-start gap-5">
        <ScoreBadge llmScore={match.llmScore} size="lg" className="shrink-0 pt-1" />
        <div className="min-w-0">
          <h1 className="text-2xl leading-tight font-semibold tracking-tight text-balance">
            {job.isWatchlist && (
              <Star
                className="mr-1.5 inline size-5 -translate-y-0.5 fill-score-possible text-score-possible"
                aria-label="Watchlist company"
              />
            )}
            {job.title}
          </h1>
          <p className="mt-1 text-muted-foreground">
            {job.company}
            {job.location && <>, {job.location}</>}
            {job.remote && <span className="ml-2 text-foreground/80">Remote</span>}
          </p>
          <p className="mt-1 text-sm text-muted-foreground">
            {[
              match.verdict && VERDICT[match.verdict],
              posted && `posted ${posted}`,
              match.llmScore === null && "not scored by Gemini yet",
            ]
              .filter(Boolean)
              .join(", ")}
          </p>
        </div>
      </header>

      <div className="mt-6 flex flex-wrap items-center gap-3">
        {job.url && (
          <a
            href={job.url}
            target="_blank"
            rel="noopener"
            className={cn(buttonVariants({ variant: "default" }), "gap-1.5")}
          >
            Apply on the company site
            <ExternalLink className="size-4" aria-hidden />
            <span className="sr-only">(opens in a new tab)</span>
          </a>
        )}
        {credit && <span className="text-sm text-muted-foreground">{credit}</span>}
      </div>

      <section className="mt-8" aria-labelledby="fit">
        <h2 id="fit" className="text-lg font-semibold">
          Why it fits
        </h2>
        {reasons.summary ? (
          <p className="mt-2 max-w-prose leading-relaxed">{reasons.summary}</p>
        ) : (
          <p className="mt-2 text-sm text-muted-foreground">
            Gemini hasn&apos;t assessed this job yet. It was matched on similarity to your resume.
          </p>
        )}
        {reasons.matchedSkills.length > 0 && (
          <div className="mt-4">
            <h3 className="text-sm text-muted-foreground">You have</h3>
            <SkillChips matched={reasons.matchedSkills} missing={[]} className="mt-1.5" />
          </div>
        )}
        {reasons.missingSkills.length > 0 && (
          <div className="mt-4">
            <h3 className="text-sm text-muted-foreground">Gaps to cover</h3>
            <SkillChips matched={[]} missing={reasons.missingSkills} className="mt-1.5" />
          </div>
        )}
      </section>

      <section className="mt-8" aria-labelledby="act">
        <h2 id="act" className="text-lg font-semibold">
          Act on it
        </h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Drafts and suggestions are for you to review. Nothing is sent or changed automatically.
        </p>
        <div className="mt-3 flex flex-col gap-4">
          <div>
            <OutreachDialog matchId={match.id} company={job.company} />
          </div>
          <TailorPanel matchId={match.id} />
        </div>
      </section>

      <section className="mt-8 sm:mt-10" aria-labelledby="status">
        <h2 id="status" className="sr-only sm:not-sr-only sm:text-lg sm:font-semibold">
          Your status
        </h2>
        <div className="sm:mt-3">
          <StatusActions id={match.id} status={match.status} />
        </div>
        <div className="mt-6">
          <RateJob matchId={match.id} humanScore={label.humanScore} rated={label.rated} />
        </div>
      </section>

      <section className="mt-10" aria-labelledby="description">
        <h2 id="description" className="text-lg font-semibold">
          Job description
        </h2>
        <div className="mt-3 max-w-prose text-[0.9375rem] leading-relaxed whitespace-pre-line text-foreground/90">
          {job.description || "The job board didn't include a description."}
        </div>
      </section>
    </article>
  );
}
