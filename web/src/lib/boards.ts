// Server-only: check that a job board exists before the pipeline starts fetching it every day.
// The token is validated by boardToken() (letters, digits, . _ -) before it reaches a URL here.
import type { BoardSource } from "@/lib/settings";

type BoardCheck = { ok: true; jobs: number; name: string | null } | { ok: false; error: string };

const ENDPOINTS: Record<BoardSource, (token: string) => string> = {
  greenhouse: (t) => `https://boards-api.greenhouse.io/v1/boards/${t}/jobs`,
  lever: (t) => `https://api.lever.co/v0/postings/${t}?mode=json`,
  ashby: (t) => `https://api.ashbyhq.com/posting-api/job-board/${t}`,
};

export async function checkBoard(source: BoardSource, token: string): Promise<BoardCheck> {
  let response: Response;
  try {
    response = await fetch(ENDPOINTS[source](encodeURIComponent(token)), {
      headers: { accept: "application/json" },
      signal: AbortSignal.timeout(8000),
      cache: "no-store",
    });
  } catch {
    return { ok: false, error: "The job board didn't answer. Try again in a minute." };
  }
  if (response.status === 404) {
    return { ok: false, error: `No ${source} board called "${token}". Check the token.` };
  }
  if (!response.ok) {
    return { ok: false, error: `The job board answered ${response.status}. Try again later.` };
  }
  try {
    const body: unknown = await response.json();
    if (source === "lever") {
      return Array.isArray(body)
        ? { ok: true, jobs: body.length, name: null }
        : { ok: false, error: "That doesn't look like a Lever board." };
    }
    const jobs = (body as { jobs?: unknown[] }).jobs;
    return Array.isArray(jobs)
      ? { ok: true, jobs: jobs.length, name: null }
      : { ok: false, error: `That doesn't look like a ${source} board.` };
  } catch {
    return { ok: false, error: "The job board sent something unexpected." };
  }
}
