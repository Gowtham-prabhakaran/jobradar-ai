-- 0004: remember when the owner last looked at Matches, so the dashboard can mark jobs that are
-- new since the previous visit, consistently on every device.
--
-- matches_seen_at      last time the Matches page was opened (slides forward on every visit)
-- matches_seen_cutoff  the "new since" line: the previous visit's matches_seen_at. It only moves
--                      when a visit starts after a 30-minute gap, so refreshing or opening a job
--                      and coming back does not wipe the "new" markers mid-session.

alter table public.profile
  add column matches_seen_at timestamptz,
  add column matches_seen_cutoff timestamptz;

-- The owner may update their own profile row (until now only the pipeline wrote it).
create policy owner_update_profile on public.profile
  for update to authenticated
  using ((select public.is_owner())) with check ((select public.is_owner()));

-- Called once per Matches page load. Returns the cutoff to use for "new".
-- SECURITY INVOKER: runs under the caller's RLS, so only the owner can read or move it.
create or replace function public.touch_matches_visit(gap interval default interval '30 minutes')
returns timestamptz
language plpgsql
security invoker
set search_path = ''
as $$
declare
  v_seen timestamptz;
  v_cutoff timestamptz;
begin
  select matches_seen_at, matches_seen_cutoff
    into v_seen, v_cutoff
    from public.profile
   where singleton;
  if not found then
    return null;
  end if;
  if v_seen is null then
    v_cutoff := now() - interval '1 day'; -- first visit ever: the last day counts as new
  elsif now() - v_seen > gap then
    v_cutoff := v_seen;                   -- a new session: everything since the last visit is new
  end if;
  update public.profile
     set matches_seen_at = now(), matches_seen_cutoff = v_cutoff
   where singleton;
  return v_cutoff;
end;
$$;

-- "Mark all as seen": nothing before now counts as new any more.
create or replace function public.mark_matches_seen()
returns void
language sql
security invoker
set search_path = ''
as $$
  update public.profile
     set matches_seen_at = now(), matches_seen_cutoff = now()
   where singleton;
$$;

revoke all on function public.touch_matches_visit(interval) from public, anon;
revoke all on function public.mark_matches_seen() from public, anon;
grant execute on function public.touch_matches_visit(interval) to authenticated;
grant execute on function public.mark_matches_seen() to authenticated;
