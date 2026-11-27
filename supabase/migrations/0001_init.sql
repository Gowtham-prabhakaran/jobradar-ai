-- 0001_init: JobRadar AI schema (PLAN.md › Data Models).
-- The pipeline connects with the service-role key, which bypasses RLS.

create extension if not exists vector with schema extensions;

-- ---------------------------------------------------------------------------
-- runs: pipeline audit log
-- ---------------------------------------------------------------------------
create table public.runs (
  id            uuid primary key default gen_random_uuid(),
  started_at    timestamptz not null default now(),
  finished_at   timestamptz,
  jobs_fetched  integer not null default 0,
  jobs_new      integer not null default 0,
  jobs_reranked integer not null default 0,
  gemini_calls  integer not null default 0,
  status        text not null default 'running'
                check (status in ('running', 'success', 'failed')),
  error         text
);

-- ---------------------------------------------------------------------------
-- profile: the owner's parsed resume (single row)
-- ---------------------------------------------------------------------------
create table public.profile (
  id             uuid primary key default gen_random_uuid(),
  -- DECISION: constant unique column enforces the single-row rule and gives upserts a target.
  singleton      boolean not null default true unique check (singleton),
  raw_text_hash  text not null,
  parsed         jsonb not null,
  summary_text   text not null,
  embedding      extensions.vector(384),
  prompt_version text not null,
  updated_at     timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- companies: tracked ATS job boards
-- ---------------------------------------------------------------------------
create table public.companies (
  id          uuid primary key default gen_random_uuid(),
  name        text not null,
  source      text not null check (source in ('greenhouse', 'lever', 'ashby')),
  board_token text not null,
  active      boolean not null default true,
  created_at  timestamptz not null default now(),
  unique (source, board_token)
);

-- ---------------------------------------------------------------------------
-- jobs
-- ---------------------------------------------------------------------------
create table public.jobs (
  id               uuid primary key default gen_random_uuid(),
  source           text not null check (source in ('greenhouse', 'lever', 'ashby', 'adzuna')),
  external_id      text not null,
  company_name     text not null,
  title            text not null,
  location         text not null default '',
  remote           boolean not null default false,
  url              text not null,
  description_text text not null default '',
  posted_at        timestamptz,
  dedupe_hash      text not null unique,
  normalized       jsonb,
  embedding        extensions.vector(384),
  first_seen_at    timestamptz not null default now(),
  created_at       timestamptz not null default now(),
  unique (source, external_id)
);

create index jobs_embedding_idx on public.jobs
  using hnsw (embedding extensions.vector_cosine_ops);
create index jobs_first_seen_at_idx on public.jobs (first_seen_at);

-- ---------------------------------------------------------------------------
-- matches: one per job
-- ---------------------------------------------------------------------------
create table public.matches (
  id             uuid primary key default gen_random_uuid(),
  job_id         uuid not null unique references public.jobs (id) on delete cascade,
  run_id         uuid references public.runs (id) on delete set null,
  vector_score   double precision not null,
  llm_score      integer check (llm_score between 0 and 100),
  verdict        text check (verdict in ('strong', 'possible', 'weak')),
  reasons        jsonb,
  status         text not null default 'new'
                 check (status in ('new', 'interested', 'applied', 'rejected', 'not_relevant')),
  notified       boolean not null default false,
  prompt_version text,
  created_at     timestamptz not null default now()
);

create index matches_run_id_idx on public.matches (run_id);
create index matches_status_idx on public.matches (status);
create index matches_llm_score_idx on public.matches (llm_score);

-- ---------------------------------------------------------------------------
-- outreach_drafts: referral-request drafts (never sent by the tool)
-- ---------------------------------------------------------------------------
create table public.outreach_drafts (
  id               uuid primary key default gen_random_uuid(),
  match_id         uuid not null references public.matches (id) on delete cascade,
  contact_name     text not null,
  contact_relation text not null
                   check (contact_relation in ('alumni', 'ex-colleague', 'same-role', 'other')),
  channel          text not null check (channel in ('linkedin', 'email')),
  draft            text not null,
  created_at       timestamptz not null default now()
);

create index outreach_drafts_match_id_idx on public.outreach_drafts (match_id);

-- ---------------------------------------------------------------------------
-- eval_labels: owner's ground-truth ratings
-- ---------------------------------------------------------------------------
create table public.eval_labels (
  job_id      uuid primary key references public.jobs (id) on delete cascade,
  human_score integer not null check (human_score between 0 and 100),
  created_at  timestamptz not null default now()
);

-- ---------------------------------------------------------------------------
-- RLS
-- DECISION: enable RLS now with no policies (deny-all for anon/authenticated) so the
-- public anon key cannot read or write anything. Phase 5 adds the owner-only policies.
-- ---------------------------------------------------------------------------
alter table public.runs            enable row level security;
alter table public.profile         enable row level security;
alter table public.companies       enable row level security;
alter table public.jobs            enable row level security;
alter table public.matches         enable row level security;
alter table public.outreach_drafts enable row level security;
alter table public.eval_labels     enable row level security;

-- ---------------------------------------------------------------------------
-- match_jobs: cosine-similarity candidates for the profile embedding
-- ---------------------------------------------------------------------------
create function public.match_jobs(
  query_embedding extensions.vector(384),
  since           timestamptz,
  match_count     integer
)
returns table (job_id uuid, similarity double precision)
language sql
stable
set search_path = ''
as $$
  select j.id,
         1 - (j.embedding operator(extensions.<=>) query_embedding)
  from public.jobs j
  where j.embedding is not null
    and j.first_seen_at >= since
  order by j.embedding operator(extensions.<=>) query_embedding
  limit match_count;
$$;

-- ---------------------------------------------------------------------------
-- insert_new_jobs: insert a batch, skip any row that conflicts on ANY unique key
-- (dedupe_hash or (source, external_id)), and return ids of newly inserted rows only.
-- DECISION: an RPC instead of a PostgREST upsert, because PostgREST's on_conflict
-- targets a single constraint and a clash on the other one would fail the whole batch.
-- ---------------------------------------------------------------------------
create function public.insert_new_jobs(new_jobs jsonb)
returns setof uuid
language sql
volatile
set search_path = ''
as $$
  insert into public.jobs (
    source, external_id, company_name, title, location, remote, url,
    description_text, posted_at, dedupe_hash
  )
  select r.source, r.external_id, r.company_name, r.title, coalesce(r.location, ''),
         coalesce(r.remote, false), r.url, coalesce(r.description_text, ''),
         r.posted_at, r.dedupe_hash
  from jsonb_to_recordset(new_jobs) as r (
    source text, external_id text, company_name text, title text, location text,
    remote boolean, url text, description_text text, posted_at timestamptz, dedupe_hash text
  )
  on conflict do nothing
  returning id;
$$;

-- Pipeline-only RPCs: not callable with the public anon key or by signed-in users.
revoke execute on function public.match_jobs(extensions.vector, timestamptz, integer)
  from public, anon, authenticated;
revoke execute on function public.insert_new_jobs(jsonb) from public, anon, authenticated;
grant execute on function public.match_jobs(extensions.vector, timestamptz, integer)
  to service_role;
grant execute on function public.insert_new_jobs(jsonb) to service_role;
