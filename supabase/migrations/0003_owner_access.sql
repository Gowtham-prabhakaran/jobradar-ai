-- 0003_owner_access: owner-only access for the signed-in dashboard, and stripped resume text.
--
-- The owner's email is NOT in this file (the repo is public). After applying, run once:
--   insert into private.owner (email) values ('you@example.com');
-- The pipeline keeps using the service-role key, which bypasses RLS.

-- Resume text with PII removed (same text sent to Gemini); used for resume tailoring.
alter table public.profile add column if not exists resume_text text;

-- Private schema: not exposed through the Data API, so the owner email can't be read by clients.
create schema if not exists private;
revoke all on schema private from public, anon, authenticated;

create table if not exists private.owner (
  email text primary key check (email = lower(email))
);

-- True when the request's JWT belongs to the owner. SECURITY DEFINER so policies can read
-- private.owner without granting access to it.
create or replace function public.is_owner()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select exists (
    select 1 from private.owner o
    where o.email = lower(coalesce(auth.jwt() ->> 'email', ''))
  );
$$;
revoke execute on function public.is_owner() from public, anon;
grant execute on function public.is_owner() to authenticated;

-- Owner-only policies. `(select public.is_owner())` is evaluated once per statement, not per row.
create policy owner_read_jobs on public.jobs
  for select to authenticated using ((select public.is_owner()));
create policy owner_read_companies on public.companies
  for select to authenticated using ((select public.is_owner()));
create policy owner_read_runs on public.runs
  for select to authenticated using ((select public.is_owner()));
create policy owner_read_profile on public.profile
  for select to authenticated using ((select public.is_owner()));

create policy owner_read_matches on public.matches
  for select to authenticated using ((select public.is_owner()));
create policy owner_update_matches on public.matches
  for update to authenticated
  using ((select public.is_owner())) with check ((select public.is_owner()));

create policy owner_read_outreach on public.outreach_drafts
  for select to authenticated using ((select public.is_owner()));
create policy owner_insert_outreach on public.outreach_drafts
  for insert to authenticated with check ((select public.is_owner()));

create policy owner_read_eval on public.eval_labels
  for select to authenticated using ((select public.is_owner()));
create policy owner_write_eval on public.eval_labels
  for insert to authenticated with check ((select public.is_owner()));
create policy owner_update_eval on public.eval_labels
  for update to authenticated
  using ((select public.is_owner())) with check ((select public.is_owner()));

-- Skill-gap insights (Phase 5): top missing / matched skills among strong recent matches.
create or replace function public.skill_insights(days integer default 30, min_score integer default 60)
returns table (kind text, skill text, matches bigint)
language sql
stable
security invoker
set search_path = ''
as $$
  select s.kind, s.skill, count(*) as matches
  from public.matches m
  cross join lateral (
    select 'missing'::text as kind, lower(trim(x)) as skill
      from jsonb_array_elements_text(coalesce(m.reasons -> 'missing_skills', '[]'::jsonb)) x
    union all
    select 'matched', lower(trim(x))
      from jsonb_array_elements_text(coalesce(m.reasons -> 'matched_skills', '[]'::jsonb)) x
  ) s
  where m.llm_score >= min_score
    and m.created_at >= now() - make_interval(days => days)
    and s.skill <> ''
  group by s.kind, s.skill
  order by count(*) desc, s.skill;
$$;
revoke execute on function public.skill_insights(integer, integer) from public, anon;
grant execute on function public.skill_insights(integer, integer) to authenticated, service_role;
