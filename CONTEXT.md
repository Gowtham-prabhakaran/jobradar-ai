# Project Context: JobRadar AI
> Antigravity Knowledge Item — place at `<project-root>/CONTEXT.md`

## What This App Does
JobRadar AI is a personal, single-user tool that finds newly posted jobs matching the owner's resume. A daily GitHub Actions pipeline pulls jobs from public ATS job-board APIs (Greenhouse, Lever, Ashby) and Adzuna. It filters them with rules and local embeddings, re-ranks the best candidates with Gemini (score + reasons + missing skills) and sends a Telegram digest. A private Next.js dashboard lets the owner triage matches, see skill-gap trends, get resume-tailoring suggestions and draft referral-request messages that the owner sends manually. It also serves as a portfolio project for AI engineer roles, demonstrating RAG-style matching, structured LLM output, LangGraph orchestration and LLM evaluation.

## Tech Stack
- **Pipeline:** Python 3.12, uv, LangGraph, google-genai, sentence-transformers (`BAAI/bge-small-en-v1.5`, 384-dim), httpx, tenacity, pydantic
- **LLM:** Gemini API free tier; models set via `GEMINI_FAST_MODEL` / `GEMINI_SMART_MODEL`
- **Database:** Supabase Postgres + pgvector (free tier)
- **Frontend:** Next.js 15 App Router, TypeScript strict, Tailwind CSS, shadcn/ui, `@supabase/ssr`, `@google/genai`, Zod
- **Auth:** Supabase Auth magic link, single allowed email, RLS
- **Scheduler:** GitHub Actions cron, 08:00 IST (`30 2 * * *` UTC)
- **Notifications:** Telegram Bot API
- **Observability:** Langfuse cloud free tier
- **Deployment:** Vercel Hobby (web), GitHub Actions (pipeline), Supabase cloud

## Project Conventions
- Python: snake_case modules and functions, PascalCase Pydantic models, type hints everywhere (`mypy --strict`)
- TS components: PascalCase (`ScoreBadge.tsx`); utilities camelCase (`formatScore.ts`)
- API routes: kebab-case (`/api/outreach`, `/api/tailor-resume`)
- DB tables and columns: snake_case
- Prompts: `pipeline/src/jobradar/llm/prompts/<name>.v<N>.md`; bump the version when changing a prompt, and store `prompt_version` with every LLM output
- Branches: `phase-<n>/<feature-name>`; commits: `[phase-N] description`

## Key Files
- `PLAN.md` — implementation plan (source of truth)
- `pipeline/src/jobradar/config.py` — all settings
- `pipeline/src/jobradar/graph/build.py` — LangGraph pipeline definition
- `pipeline/src/jobradar/llm/gemini_client.py` — the only place Gemini is called from Python
- `pipeline/src/jobradar/llm/schemas.py` — ResumeProfile, JobRequirements, FitAssessment
- `supabase/migrations/` — schema
- `web/src/lib/supabase/server.ts` — server Supabase client
- `companies.yaml` — tracked companies, Adzuna queries, title/location filters

## Important Constraints
- **Budget: ₹0.** Free tiers only. Repo must stay public for free Actions minutes.
- **Gemini free-tier limits:** ≤ 61 Gemini calls per run (1 resume parse only if changed, ≤ 40 normalise, ≤ 20 rerank); 4 s delay between calls; retry 429 with backoff; on quota exhaustion, save partial results and do not fail the run. Daily quota resets at midnight Pacific time (~1:30 PM IST).
- **Embeddings are local**, never via API, to save quota.
- **Privacy:** strip PII from resume text before sending it to Gemini (free-tier prompts may be used by Google to improve products). Never commit the resume or `.env`.
- **Ethics:** no scraping of LinkedIn or personal emails; outreach is draft-only and always sent manually by the owner.
- **Supabase free projects pause after inactivity.** The daily run keeps it active.
- **Pipeline must finish in < 10 min** on a GitHub Actions ubuntu-latest runner (cache the HuggingFace model).

## Known Issues / Decisions
<!-- Agent: append decisions and issues here as you work -->
- **[phase-1] Next.js pinned to 15** (`create-next-app@15` → `next@15.5.x`) to match the stack; `@latest` now installs a newer major.
- **[phase-1] Known audit finding:** `next@15` bundles a vulnerable `postcss` (GHSA-qx2v-qp2m-jg93 et al.). The only fix is `next@16` (breaking). Accepted for now because it only processes our own CSS at build time. Revisit if we move to Next 16.
- **[phase-1] shadcn/ui** initialised with the Radix base, `nova` preset and neutral base colour. The CLI now uses its own `cn` package (from `shadcn-ui/cn`) in place of clsx + tailwind-merge.
- **[phase-1] Extra dev dependency `types-pyyaml`** (type stubs only), so `mypy --strict` passes on `import yaml`.
- **[phase-1] `pyproject.toml` has no `authors`.** uv copied a personal email from git config, and the repo is public.
- **[phase-1] Python pinned `>=3.12,<3.13`** via `.python-version` + `requires-python`.
- **[phase-1] Settings load lazily** via `get_settings()`, so importing `jobradar` never needs secrets. Gemini and Supabase vars are required; Telegram, Adzuna and Langfuse are optional, and their features are skipped when unset.
- **[phase-1] Env files:** the pipeline reads the repo-root `.env`; Next.js reads `web/.env.local` (web subset only).
- **[phase-3 TODO] CPU-only torch in CI:** sentence-transformers pulls `torch`, and on Linux PyPI that means CUDA wheels (several GB). When writing `daily.yml`, pin torch to the PyTorch CPU index (`[tool.uv.sources]`) to stay under the 10-min budget. This makes `torch` a direct dependency, so flag it first.
- **[phase-2] RLS is on for every table, with no policies yet**, so the public anon key gets nothing. The pipeline uses the service-role key, which bypasses RLS. Phase 5 adds the owner-only policies.
- **[phase-2] `profile.singleton`** (a constant unique boolean) enforces the single-row rule and is the upsert target.
- **[phase-2] Jobs are inserted via the `insert_new_jobs(jsonb)` RPC** (`on conflict do nothing returning id`). It skips clashes on *either* unique key (`dedupe_hash` or `(source, external_id)`) and duplicates inside a batch, without failing the batch. A PostgREST upsert can only target one constraint. `match_jobs` and `insert_new_jobs` can only be executed by `service_role`.
- **[phase-2] Gemini settings are now optional at load**, so `--fetch-only` runs without Gemini keys. The Gemini client (Phase 3) must check they're set and raise a clear error if not.
- **[phase-2] `company_name` for board jobs comes from `companies.yaml`**, not the API, so the dedupe hash stays stable. Multi-location postings (Lever `allLocations`, Ashby `secondaryLocations`) join their locations with `"; "`.
- **[phase-2] `strip_html`** unescapes entity-encoded HTML (Greenhouse sends it escaped) and only breaks lines at block-level tags, so `<strong>AI</strong> Engineer` stays on one line.
- **[phase-2] Adzuna:** `where: remote` becomes a keyword search (`what="... remote"` with no `where`), because `where` is a place filter. Max 2 pages × 50 results per search, so 12 searches use ≤ 24 API calls a day. **Not tested live yet** because no Adzuna key is set; the parser is tested against a fixture built from Adzuna's documented response shape.
- **[phase-2] Baseline numbers (2026-11-27):** 30 boards return 6,471 jobs, and 6,340 unique are stored (131 same-title re-posts collapse). Fetching takes ~36 s; a full `--fetch-only` run takes ~90 s. The `jobs` table is 29 MB.
- **[phase-3 TODO] Storage retention:** the plan stores every fetched job *before* the rule filter. At ~1 MB a day of new descriptions, that reaches the 500 MB Supabase free limit in about a year. Add a retention step in `finalize_run`, e.g. delete jobs older than 60 days that have no match or eval label. This is a new behaviour, so flag it first.
- **[phase-2b] More job sources:** Remotive, Remote OK, Jooble (optional key) and a generic Workday fetcher. Adzuna and Jooble each log a "disabled" message and return `[]` when their keys are missing. `companies.yaml` now has `search_queries`, `locations`, `exclude_title_keywords`, `allowed_locations` and `aggregator_company_watchlist`. Company `source` can also be `workday` (tenant/wd_host/site, stored as `board_token = "tenant/wd_host/site"`) or `aggregator_only` (name slug).
- **[phase-2b] Workday tenants were verified from official careers pages (2026-11-27), not guessed.** Accenture uses `accenture` / `wd103` / `AccentureCareers`, and its POST returns `jobPostings`. Walmart's site uses its own GraphQL API with no Workday link, and Deloitte India/USI use SuccessFactors and `usijobs.deloitte.com`. Both are `aggregator_only` (see the `# DECISION:` comments in `companies.yaml`).
- **[phase-2b] Workday cost:** the first Accenture fetch took about 8 minutes (15 search pages + 194 detail requests, 1 s apart). Postings are skipped before their detail request when their `workday.posting_key` (title + location slug from `externalPath`) matches a stored job. That covers both stored postings and re-posts: Accenture re-lists one role under new requisition ids, the DB dedupe hash drops those copies, and so their ids are never stored. Measured on 2026-11-27: run 1 took 501 s (233 new jobs), and a later run took 79 s with 0 Workday detail requests. Searches are global (`appliedFacets: {}`), and only ~60% of Accenture results are India-based. A per-tenant country facet would cut requests further.
- **[phase-2b] Remotive is called once per category** (`software-dev`, `data`) rather than once per search query. Its API terms ask for at most ~4 requests a day and threaten blocking. Remotive and Remote OK both require a link back to their job URL and a credit; that's now a Phase 3/4 task in PLAN.md.
- **[phase-2b] API keys never reach logs.** Adzuna (query string) and Jooble (URL path) carry keys in the URL. `sources/http.py` silences httpx's request-URL log, and failures are logged via `safe_error()` (status code or exception type only). Run logs are public on Actions.
- **[phase-2b] Watchlist tagging** applies only to Jooble, Remotive and Remote OK results, as specified. Adzuna and Workday results are not tagged. Matching ignores legal suffixes (Ltd, Pvt, LLP…) and accepts word containment, space-insensitive equality, or similarity ≥ 0.9. Without a Jooble key, Infosys/HCLTech jobs will rarely appear, because Remotive and Remote OK list remote startup roles.
- **[phase-2b] The existing 30 Greenhouse/Lever/Ashby boards were kept** alongside the new companies. The requested `companies:` list showed only the 5 new companies, so this is a judgement call; removing entries and re-running the seed script deactivates them.
- **[phase-3] Gemini client** (`llm/gemini_client.py`): pipeline runs get a budget of `MAX_NORMALIZE + MAX_RERANK` requests, and retries count against it because they count against the free-tier quota. Requests are spaced by `GEMINI_CALL_DELAY_SEC`. A 429 is retried with backoff (10/20/40 s); if it persists, `GeminiQuotaExhaustedError` opens a circuit-breaker and no further calls are made, so normalise stops and rerank saves the rest with `llm_score = null`. Missing Gemini settings raise `GeminiNotConfiguredError` naming the variable.
- **[phase-3] `ResumeProfile.years_by_skill` is a list of `{skill, years}`**, not a dict. Gemini response schemas don't support free-form object keys reliably.
- **[phase-3] Resume privacy (owner-approved):** besides email, phone, address and URLs, the **name** is stripped. It is detected in the first 3 lines, because PDF extraction order varies, and a heading-word guard stops lines like "PROFESSIONAL SUMMARY" being taken as a name. GitHub/LinkedIn URLs become `[GITHUB_PROFILE]`/`[LINKEDIN_PROFILE]` because they contain the name. Verified on the real resume: no name, email, phone, PIN or handle remains. `upload_resume.py --preview` prints exactly what Gemini would see.
- **[phase-3] Langfuse is optional:** `@traced` only applies Langfuse's `observe` when both keys are set, so there are no warnings or initialisation without them.
- **[phase-3] Final score** (`0.7 * llm_score + 30 * vector_score`) is computed at query time (`scoring.final_score`), not stored. The dashboard must use the same formula.
- **[phase-3] `--dry-run`** still stores jobs, embeddings and normalised requirements (job data and caches). It writes no matches, sends no Telegram, deletes no old jobs, and prints the digest instead.
- **[phase-3] Retention (owner-approved):** `finalize_run` deletes jobs first seen more than 60 days ago that have no match and no eval label, using plain queries (no migration needed).
- **[phase-3] CPU-only torch on Linux (owner-approved):** `torch` is now a direct dependency, sourced from the PyTorch CPU index on Linux only. The lockfile has no `nvidia-*` or `triton` packages.
- **[phase-3] Vector threshold needs calibrating:** with bge-small, unrelated texts still score ~0.52 (measured: LLM engineer vs accountant = 0.518), so `>= 0.45` filters almost nothing and the top-`MAX_NORMALIZE` cap does the work. Once the profile exists, measure the real similarity distribution and propose a threshold.
- **[phase-3] When a run has no new jobs**, it skips straight to `finalize_run` as PLAN.md specifies, so no digest is sent that day.
- **[phase-3] Gemini 403 resolved (2026-11-28):** the cause was an old Windows *user-level* `GEMINI_API_KEY` variable overriding the new key in `.env` (pydantic-settings gives environment variables priority over `.env`, which CI relies on). The variable was removed with the owner's OK. If keys ever "don't change", check the environment first.
- **[phase-3] Gemini latency (measured 2026-11-28):** normalise (Flash-Lite) ~1 s; rerank (Flash) ~8 s with default thinking, ~7 s with LOW; one call took 143 s. The client now has a **60 s request timeout**, retries timeouts and network errors like a 429 and then raises `GeminiError` (never a crash), and paces by **request start time**, so slow responses count towards the 4 s gap. Estimated Gemini time per full run: ~5.3 min (40 × 4 s + 20 × 8 s).
- **[phase-3] Measured similarity distribution** (300 random rule-passing jobs vs the real profile): min 0.50, p25 0.63, median 0.67, p75 0.71, p90 0.73, max 0.80. Engineering roles matching the profile score 0.75–0.80; account executives and consultants still score ~0.64. The 0.45 threshold passes 100%.
- **[phase-3] First live dry run (2026-11-28):** 6,604 fetched, 11 new, 1 passed the rules, 2 Gemini calls, 358 s; the digest said "No strong matches today" (score < 60). Profile: mid level, 2.8 years, 38 skills. Only jobs that are new in a run get ranked, so the 6,576 jobs stored by Phase 2 `--fetch-only` runs will never be ranked without a backfill.
- **[phase-3] Threshold 0.68 and the extra exclusions are live (owner-approved):** `VECTOR_MIN_SIMILARITY` defaults to 0.68, and `exclude_title_keywords` again covers account executive, client partner, people partner, recruiter, consultant and lead generation.
- **[phase-3] `--backfill-days N` (owner-approved):** also ranks stored jobs from the last N days that have no match yet. Cosine similarity is computed locally over exactly this run's candidates, so earlier runs' jobs are never re-ranked. 7-day backfill on 2026-11-28: 6,626 unmatched jobs → rule filter kept 1,455 → top 40 at ≥ 0.68.
- **[phase-3] Embedding speed (this laptop's CPU):** 1,440 texts in 445 s (~3/s), ~7.5 min. That matters only for the one-time backfill; daily runs embed tens of jobs.
- **[phase-3] Threaded DB writes:** sharing one Supabase HTTP/2 connection across threads dropped requests (5 of 300 in a test). Each writer thread now has its own client, and transport errors are retried. An idle connection (6 min) was tested and is not a problem. One earlier run hung for ~17 h with no output after the rule filter; it couldn't be reproduced (two full runs since passed in the same step). If it recurs, run with `faulthandler.dump_traceback_later` (see the 2026-11-28 session) to capture stacks.
- **[phase-3] Gemini Flash free-tier daily cap ≈ 20 requests:** on 2026-11-28 a dry run used 20 rerank calls; the next run got 429s after 3 more, still failing after 70 s of retries, so it's a daily limit, not a per-minute one. `MAX_RERANK=20` uses the whole day, so ad-hoc testing on the same day starves the scheduled run. The quota resets at midnight Pacific (~13:30 IST). The circuit-breaker worked: the remaining jobs were kept without `llm_score` and the run succeeded.
- **[phase-3] Windows output:** stdout and stderr are switched to UTF-8 (`use_utf8_stdout`), because cp1252 can't print the digest's 🎯 and a successful dry run crashed on it.
- **[phase-3] Remote rule tightened (owner-approved, 2026-11-28):** a job passes if its location names an `allowed_locations` place, or if it is remote **and** open to the owner (location blank, "Remote" or "Anywhere", or naming a `remote_regions` entry: india, apac, asia, worldwide, anywhere, global). Matching is whole-word, so "Indiana" is not India. `remote` was removed from `allowed_locations`, because "Remote - US" contains it. This was prompted by the first digest's top match, an OpenAI backend role based in New York and marked `isRemote`. Effect on stored jobs: 1,455 → 462 pass; the 993 dropped are mostly SF, NYC and "US only" remote roles. Remaining gap: a bare "Remote" can still be US-only (e.g. some Stripe postings) because the listing doesn't say.
- **[phase-4] Dashboard data access:** until Phase 5 adds owner sign-in, RLS (no policies) blocks the anon key, so all reads and writes go through `web/src/lib/supabase/admin.ts` (service role, **server-only**) via `web/src/lib/data/matches.ts`. **Phase 5 must switch `lib/data` to the session client and add owner-only RLS policies before any deployment.** Checked: no secret (service-role key, Gemini key, Telegram token) appears in the `.next/static` browser bundle.
- **[phase-4] Env loading:** `web/next.config.ts` reads the repo-root `.env` (Node's `util.parseEnv`) and registers it with `@next/env`'s `updateInitialEnv`, so nothing is copied into `web/.env.local` and the values survive Next's dev reloads. Variables already set (Vercel, CI) win. `loadEnvConfig` doesn't work here because it caches the first directory it loads.
- **[phase-4] Web unit tests** use Node 26's built-in `node --test` with native TypeScript (`npm test`), so there's no new dependency. Tested modules (`lib/matches/*`, `lib/format.ts`) import only `.ts` files with explicit extensions; `tsconfig` has `allowImportingTsExtensions`.
- **[phase-4] Design:** one family (Instrument Sans, tabular numerals), cool neutral palette with one accent (teal `#0f6b6b` light / `#4fb7b0` dark), score tiers green ≥ 75 / amber 60–74 / grey. The signature element is `ScoreBadge`, a 4-bar signal glyph plus numeral. The list is rows separated by thin dividers, not cards. On phones the detail page pins its status buttons to the bottom. Dark mode uses the `class` on `<html>` via `next-themes`, following the system theme by default.
- **[phase-4] UX choices:** `/matches` filters live in the URL (`status`, `min`, `remote`, `days`; default = open statuses, any score, last 30 days) and apply on change. Tapping the active status again clears it back to "new". Job links use `rel="noopener"` (not `noreferrer`) so Remotive and Remote OK still receive referral traffic, which their terms ask for.
- **[phase-4] Verified in the browser (2026-11-28):** phone width (375 px) and desktop, light and dark: empty state, list row, detail page, 404, runs table (scrolls inside its own frame), status change with a toast that persists after refresh, and no console errors. `npm run build` passes.
- **[phase-4] OPEN: temporary verification row.** To test the list, detail and status UI before any real matches existed, one match was inserted for the OpenAI "Software Engineer, Backend — Dots" job (`prompt_version = 'ui-verification-temp'`, llm_score 88, status set to `applied` by the test). The owner declined the clean-up delete. Until it's removed, it will appear in the next Telegram digest and the backfill will skip that job.
- **[phase-1] npm 11 blocked the `protobufjs` postinstall script** (a transitive dependency of `@google/genai`). It only prints a version notice, so it is not needed.
