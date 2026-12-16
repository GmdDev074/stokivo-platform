-- Platform administrator flag. This flag is deliberately not writable through the client Data API.
alter table public.profiles
  add column if not exists is_platform_admin boolean not null default false;

comment on column public.profiles.is_platform_admin is
  'Trusted platform-level read-only analytics access. Must only be changed by a database administrator.';

-- Profiles are created by the trusted auth.users trigger. Prevent clients from inserting
-- their own elevated flag or updating columns other than their display name/timestamp.
revoke insert, update on table public.profiles from anon, authenticated;
grant update (full_name, updated_at) on table public.profiles to authenticated;

-- Returns only the caller's own flag, not other profile data.
create or replace function private.is_platform_admin()
returns boolean
language sql
stable
security definer
set search_path = ''
as $$
  select coalesce((
    select p.is_platform_admin
    from public.profiles p
    where p.id = (select auth.uid())
  ), false);
$$;

revoke all on function private.is_platform_admin() from public, anon;
grant execute on function private.is_platform_admin() to authenticated;
