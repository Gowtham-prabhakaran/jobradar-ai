# Implementation Plan: JobRadar AI
> Antigravity Task List Artifact — place at `<project-root>/PLAN.md` or `.agent/plan.md`

**Project:** JobRadar AI (AI-powered resume-to-job matcher with referral outreach assistant)
**Stack:** Python 3.12 (uv) + LangGraph + Gemini API (free tier) + sentence-transformers · Supabase (Postgres + pgvector) · Next.js 15 App Router + Tailwind + shadcn/ui · GitHub Actions · Telegram Bot API · Langfuse
**Platform:** Web dashboard + scheduled pipeline + Telegram notifications
**Generated:** 2026-11-27
**Total Phases:** 7
**Budget constraint:** ₹0 — every service must stay on a free tier.

---

## Project Overview

JobRadar AI runs a daily pipeline that collects newly posted jobs from public ATS job-board APIs (Greenhouse, Lever, Ashby) and Adzuna. It filters them with rules and local embeddings, then uses Gemini to re-rank the top candidates against the owner's parsed resume, with a written fit explanation for each. The best matches go to Telegram, and a Next.js dashboard lets the owner review matches, give feedback, view skill-gap analysis and generate personalised referral-request drafts. The owner sends those drafts manually.

**Core User Flow:**
1. Owner uploads their resume once → pipeline parses it into a structured profile.
2. Every day GitHub Actions fetches new jobs → dedupes → embeds → filters → Gemini re-ranks top 20.
3. Owner receives a Telegram digest of top matches with fit scores and reasons.
4. Owner opens the dashboard → marks jobs (interested / applied / not relevant) → generates a referral message draft for a contact they found → copies and sends it themselves.

**Hard rules:**
- No scraping of personal emails or LinkedIn. Only public job-board APIs.
- The tool never sends outreach messages automatically; it only drafts them.
- Resume PII (phone, address, email) is stripped before any text is sent to Gemini.
- The resume file is never committed to the repo (the repo is public so Actions minutes are free).

---

## Architecture Decisions

| Concern | Decision | Rationale |
|---------|----------|-----------|
| Pipeline language | Python 3.12, managed with `uv` | Best AI/ML ecosystem; fast installs in CI |
| Orchestration | LangGraph `StateGraph` | Each pipeline stage is a node; resume-worthy agentic pattern |
| LLM | Gemini via `google-genai` SDK (Python) and `@google/genai` (Next.js) | Free tier; native JSON-schema structured output |
| Model selection | `GEMINI_FAST_MODEL` (current Flash-Lite) for parsing; `GEMINI_SMART_MODEL` (current Flash) for ranking and drafting — set via env, never hardcoded | Model names change; free-tier limits differ per model |
| Embeddings | Local `BAAI/bge-small-en-v1.5` via sentence-transformers (384-dim) | Zero API quota used; runs fine on GitHub Actions CPU |
| Database | Supabase Postgres + `pgvector` (free tier) | Relational + vector search in one place |
| Scheduler / compute | GitHub Actions cron (public repo) | Free; no always-on server needed |
| Frontend | Next.js 15 App Router + TypeScript strict | Owner's existing skill set |
| Styling | Tailwind CSS + shadcn/ui | Fast, consistent UI |
| Data access (web) | `@supabase/ssr` server client | Server components read DB directly; no separate API server |
| Auth | Supabase Auth email magic link, single allowed email + RLS | Free, private dashboard |
| Notifications | Telegram Bot API via `httpx` | Free, mobile-friendly |
| Observability / eval | Langfuse cloud free tier (`langfuse` Python SDK `@observe`) | LLM traces, cost and latency, eval scores |
| Retries | `tenacity` exponential backoff on HTTP 429 / 5xx | Free-tier rate limits |
| Deployment | Vercel Hobby (web), GitHub Actions (pipeline), Supabase cloud (DB) | All free |

### Free-tier budget rules
- Max **20 Gemini re-rank calls per run** (`MAX_RERANK=20`), plus resume parsing only when the resume changes.
- Job normalisation uses Gemini **only for jobs that pass the rule + vector filter** (cap `MAX_NORMALIZE=40`).
- Sleep `GEMINI_CALL_DELAY_SEC=4` between Gemini calls.
- Cache all LLM outputs in DB keyed by `job_id` + `prompt_version`; never reprocess.

---

## Data Models

### profile (single row — the owner's parsed resume)
```
profile {
  id: uuid (PK)
  raw_text_hash: text            -- sha256 of PII-stripped resume text
  parsed: jsonb                  -- ResumeProfile schema (skills, years_by_skill, domains, seniority, titles, education)
  summary_text: text             -- text used for embedding
  embedding: vector(384)
  prompt_version: text
  updated_at: timestamptz
}
```

### companies (tracked job boards)
```
companies {
  id: uuid (PK)
  name: text
  source: text                   -- 'greenhouse' | 'lever' | 'ashby' | 'workday' | 'aggregator_only'
  board_token: text              -- e.g. greenhouse board token / lever company slug
  active: boolean default true
  created_at: timestamptz
  UNIQUE(source, board_token)
}
```

### jobs
```
jobs {
  id: uuid (PK)
  source: text                   -- 'greenhouse' | 'lever' | 'ashby' | 'adzuna' | 'remotive' | 'remoteok' | 'jooble' | 'workday'
  external_id: text
  company_name: text
  title: text
  location: text
  remote: boolean
  url: text
  description_text: text         -- HTML stripped
  posted_at: timestamptz
  dedupe_hash: text UNIQUE       -- sha256(lower(company|title|location))
  normalized: jsonb null         -- JobRequirements schema (Gemini)
  is_watchlist: boolean default false  -- aggregator job from a companies.yaml watchlist company (0002)
  embedding: vector(384)
  first_seen_at: timestamptz
  created_at: timestamptz
  UNIQUE(source, external_id)
}
INDEX jobs_embedding_idx USING hnsw (embedding vector_cosine_ops)
```

### matches
```
matches {
  id: uuid (PK)
  job_id: uuid FK -> jobs.id
  run_id: uuid FK -> runs.id
  vector_score: float
  llm_score: int null            -- 0–100
  verdict: text null             -- 'strong' | 'possible' | 'weak'
  reasons: jsonb null            -- { matched_skills[], missing_skills[], summary }
  status: text default 'new'     -- 'new' | 'interested' | 'applied' | 'rejected' | 'not_relevant'
  notified: boolean default false
  prompt_version: text
  created_at: timestamptz
  UNIQUE(job_id)
}
```

### outreach_drafts
```
outreach_drafts {
  id: uuid (PK)
  match_id: uuid FK -> matches.id
  contact_name: text             -- typed by owner, never scraped
  contact_relation: text         -- 'alumni' | 'ex-colleague' | 'same-role' | 'other'
  channel: text                  -- 'linkedin' | 'email'
  draft: text
  created_at: timestamptz
}
```

### runs (pipeline audit log)
```
runs {
  id: uuid (PK)
  started_at: timestamptz
  finished_at: timestamptz null
  jobs_fetched: int
  jobs_new: int
  jobs_reranked: int
  gemini_calls: int
  status: text                   -- 'running' | 'success' | 'failed'
  error: text null
}
```

### eval_labels
```
eval_labels {
  job_id: uuid PK FK -> jobs.id
  human_score: int               -- owner's 0–100 rating
  created_at: timestamptz
}
```

**Relationships:**
- jobs has one matches (1:1 via UNIQUE job_id)
- runs has many matches
- matches has many outreach_drafts
- eval_labels belongs to jobs

---

## Phase 1: Project Setup & Architecture

**Goal:** Monorepo scaffolded with Python pipeline, Next.js web app, Supabase migrations and CI skeleton.
**Agent Prompt Hint:** "Set up the monorepo structure, install dependencies, and configure the dev environment exactly as specified."

### Tasks

#### Repository & Tooling
- [x] Create the repo `jobradar-ai` (public) with this structure: *(local git repo created; GitHub remote + public visibility pending owner)*
  ```
  /pipeline
    /src/jobradar
      /sources       ← greenhouse.py, lever.py, ashby.py, adzuna.py
      /llm           ← gemini_client.py, prompts/, schemas.py
      /embed         ← embedder.py
      /graph         ← state.py, nodes.py, build.py
      /notify        ← telegram.py
      /db            ← supabase_client.py, repo.py
      config.py
      main.py
    /scripts         ← upload_resume.py, seed_companies.py, run_eval.py
    /tests
    pyproject.toml
  /web               ← Next.js app
  /supabase/migrations
  /.github/workflows
  companies.yaml
  .env.example
  README.md
  ```
- [x] In `/pipeline`: `uv init --package jobradar` then `uv add google-genai langgraph sentence-transformers supabase httpx tenacity pydantic pydantic-settings langfuse beautifulsoup4 pyyaml python-dotenv pypdf` and `uv add --dev pytest pytest-asyncio respx ruff mypy`
- [x] Configure `ruff` (line length 100) and `mypy --strict` in `pyproject.toml`
- [x] In `/web`: `npx create-next-app@latest web --ts --tailwind --eslint --app --src-dir --import-alias "@/*"` then `npx shadcn@latest init` and `npm i @supabase/supabase-js @supabase/ssr @google/genai zod`
- [x] Enable `"strict": true` in `web/tsconfig.json`
- [x] Add Prettier with `prettier-plugin-tailwindcss` to `/web`

#### Config & Secrets
- [x] Create `.env.example`:
  ```
  GEMINI_API_KEY=
  GEMINI_FAST_MODEL=
  GEMINI_SMART_MODEL=
  GEMINI_CALL_DELAY_SEC=4
  MAX_NORMALIZE=40
  MAX_RERANK=20
  SUPABASE_URL=
  SUPABASE_SERVICE_ROLE_KEY=
  NEXT_PUBLIC_SUPABASE_URL=
  NEXT_PUBLIC_SUPABASE_ANON_KEY=
  ALLOWED_EMAIL=
  TELEGRAM_BOT_TOKEN=
  TELEGRAM_CHAT_ID=
  ADZUNA_APP_ID=
  ADZUNA_APP_KEY=
  ADZUNA_COUNTRY=in
  LANGFUSE_PUBLIC_KEY=
  LANGFUSE_SECRET_KEY=
  LANGFUSE_HOST=https://cloud.langfuse.com
  ```
- [x] Implement `pipeline/src/jobradar/config.py` with `pydantic-settings` `Settings` class loading all vars above
- [x] `.gitignore`: `.env*` (except `.env.example`), `resume/`, `*.pdf`, `.venv/`, `node_modules/`, `.next/`

#### Dev Environment
- [ ] [BLOCKED: needs owner to create the account] Create a Supabase project (free) → enable `vector` extension → copy URL and keys to `.env`
- [ ] [BLOCKED: needs owner to create the bot] Create a Telegram bot via @BotFather, get `TELEGRAM_CHAT_ID` by messaging the bot and calling `getUpdates`
- [ ] [BLOCKED: needs owner to create the key] Create a Gemini API key in Google AI Studio; set model env vars to the current Flash-Lite and Flash model IDs shown there
- [ ] [BLOCKED: needs owner to register] Register for a free Adzuna developer key
- [ ] [BLOCKED: needs owner to create the project] Create a Langfuse cloud project (free) and copy the keys
- [x] Verify `uv run python -c "import jobradar"` and `npm run dev` (in `/web`) both work
- [x] Write a README covering project purpose, architecture diagram (Mermaid), setup steps and env vars

**✅ Deliverable:** `npm run dev` serves the Next.js starter at localhost:3000; `uv run pytest` runs (0 tests); all env vars documented.

---

## Phase 2: Backend & Database

**Goal:** Schema, migrations, DB repository layer and job-source ingestion.
**Agent Prompt Hint:** "Implement the Supabase schema from the Data Models section and the four job-source fetchers. No LLM calls in this phase."

### Tasks

#### Database Schema
- [x] `supabase/migrations/0001_init.sql`: `create extension if not exists vector;` + all tables from Data Models with FKs, UNIQUE constraints and defaults
- [x] Add HNSW index on `jobs.embedding` and btree indexes on `jobs.first_seen_at`, `matches.status`, `matches.llm_score`
- [x] Add SQL function `match_jobs(query_embedding vector(384), since timestamptz, match_count int)` returning job ids + `1 - (embedding <=> query_embedding)` as similarity
- [x] Apply migration via Supabase SQL editor (or `supabase db push` if CLI installed) *(applied via Supabase MCP)*

#### DB Repository (`pipeline/src/jobradar/db/repo.py`)
- [x] `get_supabase()` singleton using service role key
- [x] `upsert_jobs(jobs: list[JobIn]) -> list[str]` — upsert on `dedupe_hash`, return ids of **newly inserted** jobs only
- [x] `get_profile()`, `upsert_profile(...)`
- [x] `get_active_companies()`
- [x] `vector_candidates(embedding, since, k)` calling the `match_jobs` RPC
- [x] `save_match(...)`, `mark_notified(ids)`, `start_run()`, `finish_run(...)`

#### Job Sources (`pipeline/src/jobradar/sources/`)
Each fetcher returns `list[JobIn]` (Pydantic model: source, external_id, company_name, title, location, remote, url, description_text, posted_at).
- [x] `greenhouse.py` — `GET https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true`
- [x] `lever.py` — `GET https://api.lever.co/v0/postings/{slug}?mode=json`
- [x] `ashby.py` — `GET https://api.ashbyhq.com/posting-api/job-board/{name}`
- [x] `adzuna.py` — `GET https://api.adzuna.com/v1/api/jobs/{country}/search/{page}?app_id=&app_key=&what=&where=&max_days_old=2&results_per_page=50` for each query in `companies.yaml > adzuna_queries`
- [x] Shared `http.py`: `httpx.Client(timeout=20)` wrapped with `tenacity` retry (3 tries, exponential backoff, retry on 429/5xx)
- [x] Strip HTML from descriptions with BeautifulSoup; truncate to 8,000 chars
- [x] `dedupe_hash = sha256(f"{company}|{title}|{location}".lower())`
- [x] Unknown or failing company board: log a warning and continue; never crash the run

#### Seed Data
- [x] `companies.yaml` with 20–30 target companies (AI / product / Indian tech firms known to use Greenhouse, Lever or Ashby) and `adzuna_queries: ["AI engineer", "LLM engineer", "GenAI developer", "machine learning engineer"]` with `where: Chennai`, `Bengaluru`, `remote`
- [x] `scripts/seed_companies.py` upserts `companies.yaml` into `companies`

**✅ Deliverable:** `uv run python -m jobradar.main --fetch-only` inserts real jobs into Supabase; re-running inserts 0 duplicates.

---

## Phase 3: Core MVP Features

**Goal:** The working AI pipeline end to end.
**Agent Prompt Hint:** "Implement the three MVP features in order as LangGraph nodes. Do not add features not in this list."

**MVP Feature List:**
1. Resume profile + semantic candidate filtering
2. Gemini re-ranking with explained fit scores
3. Daily Telegram digest via scheduled GitHub Action

### Tasks: Feature 1 — Resume Profile & Semantic Filtering
- [x] `llm/schemas.py`: Pydantic `ResumeProfile` (skills: list[str], years_by_skill: dict[str, float], domains, seniority: Literal['junior','mid','senior'], target_titles, total_years) and `JobRequirements` (must_have, nice_to_have, min_years, seniority, location_type: Literal['remote','hybrid','onsite','unknown'], domain)
- [x] `llm/gemini_client.py`: wrapper around `genai.Client` exposing `structured(prompt, schema, model)` using `GenerateContentConfig(response_mime_type="application/json", response_schema=schema, temperature=0.2)`; `tenacity` retry on 429; sleep `GEMINI_CALL_DELAY_SEC`; increment a call counter; decorated with Langfuse `@observe`
- [x] `llm/prompts/parse_resume.v1.md`, `normalize_job.v1.md` — prompts stored as versioned files; `prompt_version` = filename stem
- [x] `scripts/upload_resume.py <path.pdf>`: extract text with `pypdf` → strip PII with regex (emails, phone numbers, URLs except GitHub/LinkedIn handles, street addresses) → hash → if hash changed, Gemini parse → build `summary_text` → embed → `upsert_profile`
- [x] `embed/embedder.py`: load `BAAI/bge-small-en-v1.5` once; `embed(texts) -> list[list[float]]`, normalised; batch size 32
- [x] Rule filter (`graph/nodes.py::rule_filter`): drop jobs whose title matches `exclude_title_keywords` from `companies.yaml` (e.g. "senior staff", "principal", "director", "intern", "sales") or location not in allowed list / not remote
- [x] Vector filter: embed new jobs (`title + first 2,000 chars`), store embedding, take top `MAX_NORMALIZE` by cosine similarity to the profile embedding with similarity ≥ 0.45
- [x] Normalise those jobs with `GEMINI_FAST_MODEL` → `jobs.normalized` (skip if already present)

### Tasks: Feature 2 — Gemini Re-ranking
- [x] `llm/prompts/rerank.v1.md`: input = ResumeProfile JSON + JobRequirements JSON + title/company; output schema `FitAssessment { llm_score: int 0–100, verdict, matched_skills, missing_skills, summary (≤ 40 words) }`. Instruct the model to penalise seniority mismatch and missing must-haves and to never invent experience
- [x] Rerank node: take top `MAX_RERANK` normalised jobs by vector score → `GEMINI_SMART_MODEL` → `save_match`
- [x] Final score `= 0.7 * llm_score + 30 * vector_score`, stored in a computed column or at query time
- [x] If the Gemini daily quota is exhausted (429 after retries), save remaining matches with `llm_score = null` and continue so the run never fails on quota

### Tasks: Feature 3 — Telegram Digest + Scheduling
- [x] `graph/build.py`: LangGraph `StateGraph(PipelineState)` with nodes `fetch → dedupe_store → rule_filter → embed_and_vector_filter → normalize → rerank → notify → finalize_run`; conditional edge that skips to `finalize_run` when there are no new jobs
- [x] `notify/telegram.py`: `sendMessage` with `parse_mode=HTML`; top 10 un-notified matches with `llm_score ≥ 60`: score, title, company, location, 1-line summary, missing skills, apply link; then `mark_notified`
- [x] Send a short "no strong matches today" message when nothing qualifies
- [x] Prefix `jobs.is_watchlist` matches with ⭐ in the digest
- [x] Credit aggregator sources next to their link ("via Remotive", "via Remote OK") and link to the job URL exactly as stored — both APIs' terms require it (also on the dashboard in Phase 4)
- [x] `main.py` CLI: `--fetch-only`, `--dry-run` (no Telegram, no DB writes for matches), default = full run
- [x] `.github/workflows/daily.yml`: `on: schedule: - cron: "30 2 * * *"` (08:00 IST) + `workflow_dispatch`; steps: checkout → `astral-sh/setup-uv` → cache `~/.cache/huggingface` and uv cache → `uv sync` → `uv run python -m jobradar.main`; secrets from repo Actions secrets
- [x] On failure, the workflow sends a Telegram alert (`if: failure()` step with curl)

**✅ Deliverable:** A manual `workflow_dispatch` run completes in under 10 minutes and a Telegram digest with ranked, explained matches arrives on the phone.

---

## Phase 4: UI/UX Implementation

**Goal:** A private dashboard to review and triage matches.
**Agent Prompt Hint:** "Build reusable components first, then compose pages in user-flow order. Server components read from Supabase directly."

### Tasks

#### Design System
- [x] Tailwind theme: neutral base, one accent colour; dark mode via `class`
- [x] shadcn components: `npx shadcn@latest add button card badge input textarea select tabs dialog sonner skeleton table progress`
- [x] `components/features/ScoreBadge.tsx` (green ≥ 75, amber 60–74, grey < 60)
- [x] `components/features/SkillChips.tsx` (matched = solid, missing = outline)
- [x] Layout: `app/(app)/layout.tsx` with top nav (Matches, Insights, Runs) and mobile-friendly nav

#### Screens
- [x] `/matches` — server component; list of match cards sorted by final score; filters (status, min score, remote only, last N days) via search params; each card shows ScoreBadge, title, company, location, summary, SkillChips and an Apply link
- [x] `/matches/[id]` — job detail: full description, fit reasons, status buttons (Interested / Applied / Not relevant) via server action `updateMatchStatus`
- [x] `/runs` — table of the last 30 runs: fetched / new / reranked / Gemini calls / status
- [x] `lib/supabase/server.ts` and `lib/supabase/client.ts` using `@supabase/ssr`
- [x] `types/db.ts` generated with `npx supabase gen types typescript` (or hand-written to match the schema)

#### Polish
- [x] Responsive at 375px (primary use is mobile)
- [x] Loading skeletons for `/matches` via `loading.tsx`
- [x] Empty state: "No matches yet — the pipeline runs daily at 8 AM IST"
- [x] Toasts (sonner) on status update

**✅ Deliverable:** Dashboard lists real matches from Supabase; status changes persist after refresh; usable on a phone.

---

## Phase 5: Auth & AI Extensions

**Goal:** Lock the dashboard to the owner and add the post-MVP AI features.
**Agent Prompt Hint:** "Add auth guards and the three extension features. Do not modify pipeline ranking logic."

### Tasks

#### Authentication
- [x] Supabase Auth owner sign-in; `/login` page (DECISION: email + password instead of magic link, see CONTEXT.md)
- [x] `middleware.ts` refreshes the session and redirects unauthenticated users to `/login`
- [x] Reject sign-in for any email ≠ `ALLOWED_EMAIL` (checked in the login action and in middleware on every request)
- [x] Enable RLS on all tables; policies allow `select/update` only where `auth.jwt() ->> 'email' = '<owner email>'`; the pipeline uses the service role key, which bypasses RLS

#### Extension 1 — Referral Outreach Drafts
- [x] On `/matches/[id]`, a "Draft referral request" dialog: inputs `contact_name`, `contact_relation`, `channel`, optional note
- [x] Route handler `app/api/outreach/route.ts` (Node runtime): Zod-validate input → load match + job + profile → call Gemini (`@google/genai`, `GEMINI_SMART_MODEL`) with `prompts/outreach.v1` → save to `outreach_drafts` → return draft
- [x] Prompt rules: under 120 words for LinkedIn and 180 for email; mention the specific role and job link, the shared connection and 2 matched skills; polite, no exaggeration, no attachments
- [x] UI: editable textarea + Copy button. **No send button.**

#### Extension 2 — Skill-Gap Insights
- [x] `/insights` page: SQL aggregate over `matches.reasons->'missing_skills'` for matches with `llm_score ≥ 60` in the last 30 days → top 15 missing skills with frequency bar chart
- [x] Also show the top matched skills and match count per week

#### Extension 3 — Resume Tailoring Suggestions
- [x] On `/matches/[id]`, a "Tailor my resume" button → route handler → Gemini returns `{ reorder_suggestions[], rephrase_suggestions[{original, suggested, reason}], keywords_to_add_if_true[] }`
- [x] Prompt must only rephrase existing experience and must label keywords as "add only if true"

**✅ Deliverable:** Only the owner's email can log in; drafts, insights and tailoring suggestions work on real matches.

---

## Phase 6: Testing, QA & Evaluation

**Goal:** Confidence in the pipeline plus measurable ranking quality.
**Agent Prompt Hint:** "Write tests for critical paths only, then build the evaluation script."

### Tasks

#### Unit Tests (pytest)
- [x] PII stripper removes emails, phone numbers (Indian +91 and 10-digit formats) and addresses
- [x] `dedupe_hash` is stable and case-insensitive
- [x] Each source parser maps a saved JSON fixture (`tests/fixtures/*.json`) to correct `JobIn` objects
- [x] Rule filter keeps and drops expected titles
- [x] Final score formula

#### Integration Tests
- [x] Source fetchers with `respx` mocks, including 429 → retry → success
- [x] Gemini client with a mocked response: valid JSON parses to schema; quota error path yields `llm_score = None` without raising
- [x] LangGraph run with all external calls mocked: produces matches and a Telegram payload (`--dry-run`)

#### Web Tests
- [x] Zod schema for the outreach request
- [x] Playwright smoke test: login page renders; unauthenticated `/matches` redirects to `/login`

#### Ranking Evaluation
- [x] Add a "Rate this job (0–100)" input on `/matches/[id]` that writes to `eval_labels`
- [ ] (script built and tested; waiting for 50 labels) After labelling ≥ 50 jobs, `scripts/run_eval.py` computes Spearman correlation (llm_score vs human_score), precision@10 (human_score ≥ 70) and vector-only vs LLM-reranked comparison
- [ ] Push eval scores to Langfuse as dataset run scores; record the results table in the README

#### CI
- [x] `.github/workflows/ci.yml` on PR: `ruff check`, `mypy`, `pytest` (pipeline); `npm run lint`, `tsc --noEmit`, `npm run build` (web)

#### Manual QA Checklist
- [x] Dashboard works at 375px in Chrome and Safari (iPhone/Android) (checked at 375 px in Chromium in phase 4; Safari on a real iPhone still to do by the owner)
- [x] Telegram message renders correctly and links open
- [ ] No console errors in the production build
- [ ] A full pipeline run uses ≤ 61 Gemini calls (1 parse + 40 normalise + 20 rerank) (DECISION: now ≤ 81 with MAX_NORMALIZE=40 and MAX_RERANK=40 on Flash-Lite, 500 RPD; see CONTEXT.md)

**✅ Deliverable:** CI is green; eval metrics are published in the README.

---

## Phase 7: Deployment & Launch

**Goal:** Everything running daily in production at ₹0.
**Agent Prompt Hint:** "Deploy as specified. Only change deployment config in this phase."

### Tasks

#### Production Config
- [x] Add all pipeline secrets to GitHub → Settings → Secrets and variables → Actions
- [x] Confirm the repo is public (free Actions minutes) and contains no resume, `.env` or personal data — run `git log --all -- '*.pdf' '.env'` to verify
- [ ] Set Supabase Auth Site URL to the Vercel production domain and turn off new sign-ups (owner does this in the Supabase dashboard)

#### Deploy
- [x] Import the repo into Vercel with root directory `web`; add `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `GEMINI_API_KEY`, `GEMINI_SMART_MODEL`, `ALLOWED_EMAIL` (DECISION: no `SUPABASE_SERVICE_ROLE_KEY` on Vercel; the web app hasn't used it since phase 5)
- [x] Deploy, then verify that owner login works on the production URL (email + password since phase 5)
- [x] Run `daily.yml` via `workflow_dispatch` and verify that the Telegram digest arrives and that `/runs` shows success

#### Post-Deploy
- [ ] Langfuse dashboard shows traces for the run (latency, tokens per node)
- [ ] README additions: demo GIF, architecture diagram, eval results, "Responsible design" section (no scraping of personal data, human-in-the-loop outreach, PII stripping)
- [ ] Pin the repo on GitHub; add the project to the resume with metrics (jobs processed per day, precision@10, Spearman)

**✅ Deliverable:** The pipeline runs automatically every morning, the dashboard is live on Vercel, and the total cost is ₹0.

---

## Agent Instructions

> Read by the Antigravity agent before starting work.

- Work through phases **in order**. Do not start Phase N+1 until Phase N's deliverable is confirmed.
- If you encounter an ambiguity not covered by this plan, make the simplest reasonable choice and add a `# DECISION:` / `// DECISION:` comment.
- Never install dependencies not listed in Architecture Decisions or Phase 1 without flagging it first.
- Never hardcode Gemini model IDs, API keys or the owner's personal data.
- Never add features that scrape personal contact info or auto-send messages.
- Keep commits small and scoped to one task, in the format `[phase-N] short description`.
- If a task is blocked, mark it `[BLOCKED: reason]` and continue with the next task.

---

*Generated by app-phase-planner. Place at `<project-root>/PLAN.md` or `<project-root>/.agent/plan.md`.*
