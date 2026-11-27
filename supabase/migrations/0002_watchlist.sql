-- 0002_watchlist: new job sources (Remotive, RemoteOK, Jooble, Workday) and the watchlist flag.

-- New job sources.
alter table public.jobs drop constraint jobs_source_check;
alter table public.jobs add constraint jobs_source_check check (
  source in ('greenhouse', 'lever', 'ashby', 'adzuna', 'remotive', 'remoteok', 'jooble', 'workday')
);

-- Company kinds: Workday boards, and aggregator-only companies (no public board; matched by name).
alter table public.companies drop constraint companies_source_check;
alter table public.companies add constraint companies_source_check check (
  source in ('greenhouse', 'lever', 'ashby', 'workday', 'aggregator_only')
);

-- Aggregator jobs whose company fuzzy-matches companies.yaml > aggregator_company_watchlist.
-- Adding a NOT NULL column with a constant default is a metadata-only change (no table rewrite).
alter table public.jobs add column is_watchlist boolean not null default false;

-- insert_new_jobs now also writes is_watchlist. CREATE OR REPLACE keeps the existing
-- grants (service_role only), so they are not repeated here.
create or replace function public.insert_new_jobs(new_jobs jsonb)
returns setof uuid
language sql
volatile
set search_path = ''
as $$
  insert into public.jobs (
    source, external_id, company_name, title, location, remote, url,
    description_text, posted_at, dedupe_hash, is_watchlist
  )
  select r.source, r.external_id, r.company_name, r.title, coalesce(r.location, ''),
         coalesce(r.remote, false), r.url, coalesce(r.description_text, ''),
         r.posted_at, r.dedupe_hash, coalesce(r.is_watchlist, false)
  from jsonb_to_recordset(new_jobs) as r (
    source text, external_id text, company_name text, title text, location text,
    remote boolean, url text, description_text text, posted_at timestamptz, dedupe_hash text,
    is_watchlist boolean
  )
  on conflict do nothing
  returning id;
$$;
