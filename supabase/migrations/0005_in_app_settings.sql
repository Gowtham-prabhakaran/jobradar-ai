-- 0005: let the owner edit search settings, company boards and profile corrections in the app.
--
-- search_settings  one row; the pipeline reads it on every run (companies.yaml only seeds it).
-- profile.overrides  the owner's corrections on top of Gemini's parse:
--                    {"add_skills": [...], "remove_skills": [...], "target_titles": [...] | null,
--                     "years": {"Python": 4, ...}}
--                    The pipeline re-embeds the profile when overrides_updated_at > embedded_at.
-- companies        the owner may add boards and switch them on or off (never delete: jobs keep
--                  their history, and deactivating is reversible).

create table public.search_settings (
  id                           uuid primary key default gen_random_uuid(),
  singleton                    boolean not null default true unique check (singleton),
  search_queries               text[] not null default '{}',
  locations                    text[] not null default '{}',
  exclude_title_keywords       text[] not null default '{}',
  allowed_locations            text[] not null default '{}',
  remote_regions               text[] not null default '{}',
  aggregator_company_watchlist text[] not null default '{}',
  updated_at                   timestamptz not null default now()
);

alter table public.search_settings enable row level security;

create policy owner_read_search_settings on public.search_settings
  for select to authenticated using ((select public.is_owner()));
create policy owner_update_search_settings on public.search_settings
  for update to authenticated
  using ((select public.is_owner())) with check ((select public.is_owner()));

alter table public.profile
  add column overrides jsonb not null default '{}'::jsonb,
  add column overrides_updated_at timestamptz,
  add column embedded_at timestamptz;

-- The current embedding was built from the unedited parse when the resume was uploaded.
update public.profile set embedded_at = updated_at where embedded_at is null;

create policy owner_insert_companies on public.companies
  for insert to authenticated with check ((select public.is_owner()));
create policy owner_update_companies on public.companies
  for update to authenticated
  using ((select public.is_owner())) with check ((select public.is_owner()));
