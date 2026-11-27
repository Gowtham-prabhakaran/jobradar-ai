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
