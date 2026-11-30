// Server-only data access for the dashboard, through the signed-in owner's session: the database's
// owner-only RLS policies (migration 0003) decide what is visible. No service-role key in the web app.
import { createClient } from "@/lib/supabase/server";
import { type MatchFilters, type MatchStatus, statusesFor } from "@/lib/matches/filters";
import { finalScore } from "@/lib/matches/scoring";
import type { Json, Tables } from "@/types/db";

export type Reasons = { matchedSkills: string[]; missingSkills: string[]; summary: string };

export type MatchSummary = {
  id: string;
  status: MatchStatus;
  llmScore: number | null;
  vectorScore: number;
  finalScore: number;
  verdict: string | null;
  reasons: Reasons;
  createdAt: string;
  job: {
    title: string;
    company: string;
    location: string;
    remote: boolean;
    url: string;
    source: string;
    isWatchlist: boolean;
    postedAt: string | null;
  };
};

export type MatchDetail = MatchSummary & { job: MatchSummary["job"] & { description: string } };

const LIST_LIMIT = 500;

function parseReasons(value: Json | null): Reasons {
  const obj = value && typeof value === "object" && !Array.isArray(value) ? value : {};
  const strings = (v: Json | undefined) =>
    Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : [];
  return {
    matchedSkills: strings(obj.matched_skills),
    missingSkills: strings(obj.missing_skills),
    summary: typeof obj.summary === "string" ? obj.summary : "",
  };
}

type JobColumns = Pick<
  Tables<"jobs">,
  "title" | "company_name" | "location" | "remote" | "url" | "source" | "is_watchlist" | "posted_at"
> & { description_text?: string };

type MatchRow = Pick<
  Tables<"matches">,
  "id" | "status" | "llm_score" | "vector_score" | "verdict" | "reasons" | "created_at"
> & { jobs: JobColumns | null };

function toSummary(row: MatchRow): MatchSummary {
  const job = row.jobs;
  return {
    id: row.id,
    status: row.status as MatchStatus,
    llmScore: row.llm_score,
    vectorScore: row.vector_score,
    finalScore: finalScore(row.llm_score, row.vector_score),
    verdict: row.verdict,
    reasons: parseReasons(row.reasons),
    createdAt: row.created_at,
    job: {
      title: job?.title ?? "Untitled job",
      company: job?.company_name ?? "",
      location: job?.location ?? "",
      remote: job?.remote ?? false,
      url: job?.url ?? "",
      source: job?.source ?? "",
      isWatchlist: job?.is_watchlist ?? false,
      postedAt: job?.posted_at ?? null,
    },
  };
}

const MATCH_COLUMNS =
  "id, status, llm_score, vector_score, verdict, reasons, created_at, " +
  "jobs!inner(title, company_name, location, remote, url, source, is_watchlist, posted_at)";

export async function listMatches(filters: MatchFilters): Promise<MatchSummary[]> {
  let query = (await createClient())
    .from("matches")
    .select(MATCH_COLUMNS)
    .in("status", statusesFor(filters.status))
    .limit(LIST_LIMIT);
  if (filters.minScore > 0) query = query.gte("llm_score", filters.minScore);
  if (filters.remoteOnly) query = query.eq("jobs.remote", true);
  if (filters.days !== null) {
    const since = new Date(Date.now() - filters.days * 86_400_000).toISOString();
    query = query.gte("created_at", since);
  }
  const { data, error } = await query.returns<MatchRow[]>();
  if (error) throw new Error(`Could not load matches: ${error.message}`);
  return data.map(toSummary).sort((a, b) => b.finalScore - a.finalScore);
}

export async function getMatch(id: string): Promise<MatchDetail | null> {
  const { data, error } = await (
    await createClient()
  )
    .from("matches")
    .select(MATCH_COLUMNS.replace("posted_at)", "posted_at, description_text)"))
    .eq("id", id)
    .returns<MatchRow[]>()
    .maybeSingle();
  if (error) throw new Error(`Could not load match: ${error.message}`);
  if (!data) return null;
  const summary = toSummary(data);
  return { ...summary, job: { ...summary.job, description: data.jobs?.description_text ?? "" } };
}

/** Everything the AI features need about one match: the job, its requirements and the profile. */
export async function getAiContext(matchId: string) {
  const match = await getMatch(matchId);
  if (!match) return null;
  const supabase = await createClient();
  const [{ data: job }, { data: profile }] = await Promise.all([
    supabase.from("matches").select("jobs!inner(normalized)").eq("id", matchId).maybeSingle(),
    supabase.from("profile").select("summary_text, resume_text").limit(1).maybeSingle(),
  ]);
  const jobs = (job as { jobs?: { normalized?: unknown } } | null)?.jobs;
  return {
    match,
    requirements: jobs?.normalized ?? null,
    profileSummary: profile?.summary_text ?? "",
    resumeText: profile?.resume_text ?? null,
  };
}

export async function saveOutreachDraft(row: {
  match_id: string;
  contact_name: string;
  contact_relation: string;
  channel: string;
  draft: string;
}): Promise<void> {
  const supabase = await createClient();
  const { error } = await supabase.from("outreach_drafts").insert(row);
  if (error) throw new Error(`Could not save the draft: ${error.message}`);
}

export type SkillCount = { skill: string; matches: number };

/** Skill-gap insights over strong (>= 60) matches from the last `days` days. */
export async function getSkillInsights(days = 30) {
  const supabase = await createClient();
  const since = new Date(Date.now() - 8 * 7 * 86_400_000).toISOString();
  const [{ data: skills, error }, { data: recent, error: recentError }] = await Promise.all([
    supabase.rpc("skill_insights", { days, min_score: 60 }),
    supabase.from("matches").select("created_at").gte("created_at", since),
  ]);
  if (error || recentError) throw new Error("Could not load insights.");
  const pick = (kind: string): SkillCount[] =>
    (skills ?? [])
      .filter((row) => row.kind === kind)
      .slice(0, 15)
      .map((row) => ({ skill: row.skill, matches: Number(row.matches) }));
  return {
    missing: pick("missing"),
    matched: pick("matched"),
    matchDates: (recent ?? []).map((row) => row.created_at),
  };
}

export type RunRow = Pick<
  Tables<"runs">,
  | "id"
  | "started_at"
  | "finished_at"
  | "status"
  | "jobs_fetched"
  | "jobs_new"
  | "jobs_reranked"
  | "gemini_calls"
  | "error"
>;

export async function listRuns(limit = 30): Promise<RunRow[]> {
  const { data, error } = await (
    await createClient()
  )
    .from("runs")
    .select(
      "id, started_at, finished_at, status, jobs_fetched, jobs_new, jobs_reranked, gemini_calls, error",
    )
    .order("started_at", { ascending: false })
    .limit(limit);
  if (error) throw new Error(`Could not load runs: ${error.message}`);
  return data;
}

export type EvalLabel = { humanScore: number | null; rated: number };

/** The owner's rating for this match's job, plus how many jobs are rated so far. */
export async function getEvalLabel(matchId: string): Promise<EvalLabel> {
  const supabase = await createClient();
  const [{ data: match }, { count }] = await Promise.all([
    supabase.from("matches").select("job_id").eq("id", matchId).maybeSingle(),
    supabase.from("eval_labels").select("job_id", { count: "exact", head: true }),
  ]);
  let humanScore: number | null = null;
  if (match) {
    const { data } = await supabase
      .from("eval_labels")
      .select("human_score")
      .eq("job_id", match.job_id)
      .maybeSingle();
    humanScore = data?.human_score ?? null;
  }
  return { humanScore, rated: count ?? 0 };
}

/** Save (or replace) the owner's 0–100 rating for the job behind a match. */
export async function saveEvalLabel(matchId: string, humanScore: number): Promise<void> {
  const supabase = await createClient();
  const { data: match, error: findError } = await supabase
    .from("matches")
    .select("job_id")
    .eq("id", matchId)
    .maybeSingle();
  if (findError || !match) throw new Error("Could not find that match.");
  const { error } = await supabase
    .from("eval_labels")
    .upsert({ job_id: match.job_id, human_score: humanScore }, { onConflict: "job_id" });
  if (error) throw new Error(`Could not save the rating: ${error.message}`);
}

/**
 * Record this visit to Matches and return the "new since" cutoff (the previous visit, or a day
 * ago on the first visit). Null when it could not be recorded; then nothing is marked new.
 */
export async function touchMatchesVisit(): Promise<string | null> {
  const { data, error } = await (await createClient()).rpc("touch_matches_visit", {});
  if (error) {
    console.error("touch_matches_visit failed:", error.message);
    return null;
  }
  return data ?? null;
}

/** "Mark all as seen": nothing before now counts as new. */
export async function markMatchesSeen(): Promise<void> {
  const { error } = await (await createClient()).rpc("mark_matches_seen", {});
  if (error) throw new Error(`Could not mark matches as seen: ${error.message}`);
}

/** Untriaged matches created after `cutoff`, best fit first (for the new-since band). */
export async function listNewSince(cutoff: string): Promise<MatchSummary[]> {
  const { data, error } = await (
    await createClient()
  )
    .from("matches")
    .select(MATCH_COLUMNS)
    .eq("status", "new")
    .gt("created_at", cutoff)
    .limit(LIST_LIMIT)
    .returns<MatchRow[]>();
  if (error) throw new Error(`Could not load new matches: ${error.message}`);
  return data.map(toSummary).sort((a, b) => b.finalScore - a.finalScore);
}

/** How many matches sit in each status (all time), for the status filter counts. */
export async function countByStatus(): Promise<Record<MatchStatus, number>> {
  const { data, error } = await (await createClient()).from("matches").select("status").limit(5000);
  if (error) throw new Error(`Could not count matches: ${error.message}`);
  const counts: Record<MatchStatus, number> = {
    new: 0,
    interested: 0,
    applied: 0,
    rejected: 0,
    not_relevant: 0,
  };
  for (const row of data) {
    if (row.status in counts) counts[row.status as MatchStatus] += 1;
  }
  return counts;
}

export async function setMatchStatus(id: string, status: MatchStatus): Promise<void> {
  const { error } = await (await createClient()).from("matches").update({ status }).eq("id", id);
  if (error) throw new Error(`Could not update match: ${error.message}`);
}
