# JobRadar AI

A personal, single-user tool that finds newly posted jobs matching my resume. It runs every morning and costs ₹0.

A daily GitHub Actions pipeline pulls jobs from public job-board APIs: company boards on Greenhouse, Lever, Ashby and Workday, plus the Adzuna, Jooble, Remotive and Remote OK aggregators. Remotive and Remote OK jobs are always linked back and credited to their source, as their API terms require. It filters them with rules and **local embeddings**, re-ranks the best candidates with **Gemini** (score + reasons + missing skills) and sends a **Telegram** digest. A private **Next.js** dashboard is for triaging matches, viewing skill-gap trends, getting resume-tailoring suggestions and drafting referral-request messages. I send those drafts myself.

> **Status:** live. The pipeline runs daily on GitHub Actions and the dashboard is deployed on Vercel at https://jobradar-ai-beryl.vercel.app (owner sign-in only). See [`PLAN.md`](PLAN.md) for the roadmap and [`CONTEXT.md`](CONTEXT.md) for conventions and constraints.

## Architecture

```mermaid
flowchart LR
    subgraph Sources["Public job sources"]
        GH[Greenhouse]
        LV[Lever]
        AS[Ashby]
        AZ[Adzuna]
    end

    subgraph Pipeline["Daily pipeline · GitHub Actions cron 08:00 IST · LangGraph"]
        direction LR
        F[fetch] --> D[dedupe_store] --> R[rule_filter] --> E[embed_and_vector_filter]
        E --> N[normalize] --> RR[rerank] --> T[notify] --> FR[finalize_run]
    end

    Sources --> F
    E -. "bge-small-en-v1.5<br/>(local, CPU)" .- EMB[(Embeddings)]
    N -- "GEMINI_FAST_MODEL" --> GEM[[Gemini API]]
    RR -- "GEMINI_SMART_MODEL" --> GEM
    D & E & N & RR & FR --> DB[(Supabase Postgres<br/>+ pgvector)]
    T --> TG[Telegram bot]
    Pipeline -. traces .-> LF[Langfuse]

    DB <--> WEB["Next.js dashboard<br/>(Vercel, magic-link auth + RLS)"]
    WEB -- "outreach drafts,<br/>resume tailoring" --> GEM
```

| Layer | Tech |
|---|---|
| Pipeline | Python 3.12, uv, LangGraph, google-genai, sentence-transformers (`BAAI/bge-small-en-v1.5`, 384-dim), httpx, tenacity, pydantic |
| Database | Supabase Postgres + pgvector (free tier) |
| Web | Next.js 15 App Router, TypeScript strict, Tailwind CSS v4, shadcn/ui, `@supabase/ssr`, `@google/genai`, Zod |
| Auth | Supabase magic link, single allowed email, RLS |
| Scheduling | GitHub Actions cron (`30 2 * * *` UTC = 08:00 IST) |
| Notifications / observability | Telegram Bot API · Langfuse cloud |
| Hosting | Vercel Hobby · GitHub Actions · Supabase cloud |

## Repository layout

```
pipeline/            Python package (uv)
  src/jobradar/
    sources/         Greenhouse, Lever, Ashby, Adzuna fetchers
    llm/             Gemini client, versioned prompts/, schemas
    embed/           local embedder
    graph/           LangGraph state, nodes, graph build
    notify/          Telegram digest
    db/              Supabase client + repository
    config.py        all settings (pydantic-settings)
    main.py          CLI: --fetch-only | --dry-run
  scripts/           upload_resume.py, seed_companies.py, run_eval.py
  tests/
web/                 Next.js dashboard
supabase/migrations/ SQL schema
.github/workflows/   daily pipeline + CI
companies.yaml       tracked companies, Adzuna queries, filters
```

## Setup

### Prerequisites

- [uv](https://docs.astral.sh/uv/) (installs Python 3.12 for you)
- Node.js 20+ and npm
- Free accounts: Supabase, Google AI Studio, Telegram, Adzuna, Langfuse

### 1. Accounts and keys

1. **Supabase**: create a free project. Under *Database → Extensions*, enable `vector`. Copy the project URL, the `anon` key and the `service_role` key (or the new `sb_secret_…` secret key). Then apply [`supabase/migrations/0001_init.sql`](supabase/migrations/0001_init.sql) in the SQL editor.
2. **Gemini**: create an API key in [Google AI Studio](https://aistudio.google.com/apikey). Set `GEMINI_FAST_MODEL` to the current Flash-Lite model ID and `GEMINI_SMART_MODEL` to the current Flash model ID, as AI Studio lists them.
3. **Telegram**: create a bot with [@BotFather](https://t.me/BotFather) and copy the token. Send the bot any message, then open `https://api.telegram.org/bot<TOKEN>/getUpdates` and copy `message.chat.id`.
4. **Adzuna**: register at [developer.adzuna.com](https://developer.adzuna.com/) for an app ID and key.
5. **Langfuse**: create a free cloud project at [cloud.langfuse.com](https://cloud.langfuse.com) and copy its public and secret keys.

### 2. Environment

```bash
cp .env.example .env              # pipeline reads the repo-root .env
```

Fill in `.env`. The web app reads `web/.env.local`. Copy only the web subset there: `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `GEMINI_API_KEY`, `GEMINI_SMART_MODEL`, `ALLOWED_EMAIL`.

### 3. Pipeline

```bash
cd pipeline
uv sync
uv run python -c "import jobradar"     # sanity check
uv run python -m jobradar.main --help
uv run python scripts/seed_companies.py   # first-time seed of boards + search settings; then edit them in the dashboard's Settings page
# Put your resume in /resume (git-ignored). --preview prints exactly what Gemini will see.
uv run python scripts/upload_resume.py ../resume/<file>.pdf --preview
uv run python scripts/upload_resume.py ../resume/<file>.pdf
uv run python -m jobradar.main --fetch-only   # fetch + store new jobs; no LLM calls
uv run python -m jobradar.main --dry-run      # full pipeline, digest printed, nothing sent
uv run python -m jobradar.main                # full run (what the daily workflow does)
uv run pytest
uv run ruff check . && uv run mypy
```

### 4. Web

```bash
cd web
npm install
npm run dev                             # http://localhost:3000
npm run lint && npm run typecheck
```

## Environment variables

| Variable | Used by | Required | Purpose |
|---|---|---|---|
| `GEMINI_API_KEY` | pipeline, web | yes | Google AI Studio key |
| `GEMINI_FAST_MODEL` | pipeline | yes | Flash-Lite model ID: resume parsing and job normalisation |
| `GEMINI_SMART_MODEL` | pipeline, web | yes | Flash model ID: re-ranking, outreach, tailoring |
| `GEMINI_CALL_DELAY_SEC` | pipeline | no (4) | Pause between Gemini calls (free-tier rate limit) |
| `MAX_NORMALIZE` | pipeline | no (40) | Max jobs normalised with Gemini per run |
| `MAX_RERANK` | pipeline | no (20) | Max jobs re-ranked with Gemini per run |
| `SUPABASE_URL` | pipeline | yes | Supabase project URL |
| `SUPABASE_SERVICE_ROLE_KEY` | pipeline, web (server only) | yes | Bypasses RLS. Never expose it to the browser |
| `NEXT_PUBLIC_SUPABASE_URL` | web | yes | Supabase URL for the browser client |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | web | yes | Public anon key (RLS-protected) |
| `ALLOWED_EMAIL` | web | yes | The only email that can sign in |
| `TELEGRAM_BOT_TOKEN` | pipeline | for digest | Bot token from @BotFather |
| `TELEGRAM_CHAT_ID` | pipeline | for digest | Chat that receives the digest |
| `ADZUNA_APP_ID` / `ADZUNA_APP_KEY` | pipeline | for Adzuna | Adzuna developer credentials |
| `ADZUNA_COUNTRY` | pipeline | no (`in`) | Adzuna country code |
| `JOOBLE_API_KEY` | pipeline | for Jooble | Free key from [jooble.org/api/about](https://jooble.org/api/about) |
| `LANGFUSE_PUBLIC_KEY` / `LANGFUSE_SECRET_KEY` | pipeline | for tracing | Langfuse project keys |
| `LANGFUSE_HOST` | pipeline | no | Defaults to `https://cloud.langfuse.com` |

In GitHub Actions these are set as repository secrets; no `.env` file exists there. The daily workflow ([`.github/workflows/daily.yml`](.github/workflows/daily.yml), 08:00 IST plus manual dispatch) reads: `GEMINI_API_KEY`, `GEMINI_FAST_MODEL`, `GEMINI_SMART_MODEL`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, and optionally `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, `JOOBLE_API_KEY`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`. If a run fails, it sends a Telegram alert with a link to the run.

## Ranking evaluation

How well does the ranking match what the owner actually wants? On any match page, **Rate this job (0-100)** stores the owner's own score in `eval_labels`. Once 50 or more jobs are rated:

```bash
cd pipeline
uv run python scripts/run_eval.py --write-readme   # add --langfuse to also log a Langfuse dataset run
```

It makes no Gemini calls. It compares three rankings with the owner's ratings: vector similarity only, Gemini's score only, and the final blended score. For each it reports Spearman correlation and precision@10 (the share of the top 10 that the owner rated 70 or more).

<!-- eval:start -->
_No results yet: fewer than 50 jobs have been rated._
<!-- eval:end -->

## Responsible design

- **Only public job-board APIs.** No scraping of LinkedIn or personal contact information.
- **Human in the loop.** Outreach messages are drafts only. The tool never sends them.
- **PII stripping.** The resume's phone number, email and address are removed before any text reaches Gemini.
- **Nothing personal in the repo.** The repo is public (for free Actions minutes), so the resume and `.env` are git-ignored.
