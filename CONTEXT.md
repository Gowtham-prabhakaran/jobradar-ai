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
- **[phase-1] npm 11 blocked the `protobufjs` postinstall script** (a transitive dependency of `@google/genai`). It only prints a version notice, so it is not needed.
