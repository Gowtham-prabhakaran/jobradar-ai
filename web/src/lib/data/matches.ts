// Server-only data access for the dashboard. All reads go through here, so Phase 5 can swap the
// admin client for the signed-in session client in one place.
import { createAdminClient } from "@/lib/supabase/admin";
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
  let query = createAdminClient()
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
  const { data, error } = await createAdminClient()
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
  const { data, error } = await createAdminClient()
    .from("runs")
    .select(
      "id, started_at, finished_at, status, jobs_fetched, jobs_new, jobs_reranked, gemini_calls, error",
    )
    .order("started_at", { ascending: false })
    .limit(limit);
  if (error) throw new Error(`Could not load runs: ${error.message}`);
  return data;
}

export async function setMatchStatus(id: string, status: MatchStatus): Promise<void> {
  const { error } = await createAdminClient().from("matches").update({ status }).eq("id", id);
  if (error) throw new Error(`Could not update match: ${error.message}`);
}
