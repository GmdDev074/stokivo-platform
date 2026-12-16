-- Employee invitation lifecycle, role administration and owner-only branch management.
-- Employees create their own Auth account; the invitation code grants business membership.
-- No service-role key or Auth Admin API is used by the Streamlit application.

create table public.business_invitations (
  id uuid primary key default gen_random_uuid(),
  business_id uuid not null references public.businesses(id) on delete cascade,
  email text not null,
  role public.business_role not null,
  token_hash bytea not null unique,
  invited_by uuid not null references auth.users(id),
  expires_at timestamptz not null,
  accepted_at timestamptz,
  revoked_at timestamptz,
  created_at timestamptz not null default now(),
  constraint business_invitations_email_format check (position('@' in email) > 1),
  constraint business_invitations_role_check check (role in ('manager','cashier'))
);

create index business_invitations_business_idx
  on public.business_invitations(business_id, created_at desc);
create index business_invitations_email_idx
  on public.business_invitations(lower(email));

alter table public.business_invitations enable row level security;
revoke all on public.business_invitations from public, anon, authenticated;

-- Branch creation and maintenance are owner-only.
drop policy if exists "Managers manage branches" on public.branches;
create policy "Owners manage branches"
  on public.branches for all to authenticated
  using (private.has_business_role(business_id, array['owner']::public.business_role[]))
  with check (private.has_business_role(business_id, array['owner']::public.business_role[]));

create or replace function public.create_business_invitation(
  p_business_id uuid,
  p_email text,
  p_role public.business_role,
  p_token text
)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
  actor uuid := auth.uid();
  invitation_id uuid;
  actor_role public.business_role;
  normalized_email text := lower(trim(coalesce(p_email, '')));
begin
  if actor is null then raise exception 'Authentication required'; end if;
  select bm.role into actor_role
  from public.business_members bm
  where bm.business_id = p_business_id and bm.user_id = actor and bm.is_active;
  if actor_role is null then raise exception 'Active business membership required'; end if;
  if actor_role not in ('owner','manager') then
    raise exception 'Only owners and managers can invite employees';
  end if;
  if p_role not in ('manager','cashier') then
    raise exception 'Employees cannot be assigned the owner role';
  end if;
  if actor_role = 'manager' and p_role <> 'cashier' then
    raise exception 'Managers can invite cashiers only';
  end if;
  if normalized_email !~ '^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$' then
    raise exception 'Enter a valid employee email address';
  end if;
  if p_token is null or length(p_token) < 32 then
    raise exception 'A valid invitation token is required';
  end if;
  if exists (
    select 1 from public.business_members bm
    join auth.users u on u.id = bm.user_id
    where bm.business_id = p_business_id and lower(u.email) = normalized_email and bm.is_active
  ) then
    raise exception 'This person is already an active business member';
  end if;

  update public.business_invitations
  set revoked_at = now()
  where business_id = p_business_id and lower(email) = normalized_email
    and accepted_at is null and revoked_at is null;

  insert into public.business_invitations(
    business_id, email, role, token_hash, invited_by, expires_at
  ) values (
    p_business_id, normalized_email, p_role,
    extensions.digest(p_token, 'sha256'), actor, now() + interval '7 days'
  ) returning id into invitation_id;

  insert into public.audit_logs(
    business_id, actor_id, action, entity_type, entity_id, details
  ) values (
    p_business_id, actor, 'employee.invited', 'business_invitation', invitation_id,
    jsonb_build_object('email', normalized_email, 'role', p_role)
  );
  return invitation_id;
end;
$$;

create or replace function public.accept_business_invitation(p_token text)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
  actor uuid := auth.uid();
  actor_email text;
  invitation public.business_invitations%rowtype;
begin
  if actor is null then raise exception 'Sign in before accepting an invitation'; end if;
  if p_token is null or length(p_token) < 32 then
    raise exception 'Invitation code is invalid';
  end if;

  select lower(u.email) into actor_email
  from auth.users u
  where u.id = actor and u.email_confirmed_at is not null;
  if actor_email is null then
    raise exception 'Confirm your account email before accepting an invitation';
  end if;

  select * into invitation
  from public.business_invitations i
  where i.token_hash = extensions.digest(p_token, 'sha256')
    and lower(i.email) = actor_email
    and i.accepted_at is null
    and i.revoked_at is null
    and i.expires_at > now()
  for update;

  if not found then
    raise exception 'Invitation is invalid, expired, already used, or belongs to another email';
  end if;

  insert into public.business_members(business_id, user_id, role, is_active)
  values (invitation.business_id, actor, invitation.role, true)
  on conflict (business_id, user_id) do update
    set role = excluded.role, is_active = true;

  update public.business_invitations set accepted_at = now() where id = invitation.id;

  insert into public.audit_logs(
    business_id, actor_id, action, entity_type, entity_id, details
  ) values (
    invitation.business_id, actor, 'employee.joined', 'business_member', actor,
    jsonb_build_object('role', invitation.role, 'invitation_id', invitation.id)
  );
  return invitation.business_id;
end;
$$;

create or replace function public.list_business_members(p_business_id uuid)
returns table (
  user_id uuid,
  email text,
  full_name text,
  role public.business_role,
  is_active boolean,
  joined_at timestamptz
)
language plpgsql
stable
security definer
set search_path = ''
as $$
declare actor_role public.business_role;
begin
  select bm.role into actor_role
  from public.business_members bm
  where bm.business_id = p_business_id
    and bm.user_id = auth.uid()
    and bm.is_active;
  if actor_role not in ('owner','manager') then
    raise exception 'Only owners and managers can view employee administration';
  end if;

  return query
  select bm.user_id, u.email::text, p.full_name, bm.role, bm.is_active, bm.created_at
  from public.business_members bm
  join auth.users u on u.id = bm.user_id
  left join public.profiles p on p.id = bm.user_id
  where bm.business_id = p_business_id
  order by case bm.role when 'owner' then 0 when 'manager' then 1 else 2 end, bm.created_at;
end;
$$;

create or replace function public.set_business_member_role(
  p_business_id uuid,
  p_user_id uuid,
  p_role public.business_role
)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  actor_role public.business_role;
  target_role public.business_role;
begin
  select bm.role into actor_role from public.business_members bm
  where bm.business_id = p_business_id and bm.user_id = auth.uid() and bm.is_active;
  if actor_role not in ('owner','manager') then
    raise exception 'Only owners and managers can manage employee roles';
  end if;
  if p_role not in ('manager','cashier') then
    raise exception 'The owner role cannot be assigned';
  end if;

  select bm.role into target_role from public.business_members bm
  where bm.business_id = p_business_id and bm.user_id = p_user_id and bm.is_active
  for update;
  if target_role is null then raise exception 'Active employee not found'; end if;
  if target_role = 'owner' then raise exception 'The owner role cannot be changed'; end if;
  if actor_role = 'manager' and (target_role <> 'cashier' or p_role <> 'cashier') then
    raise exception 'Managers can manage cashier accounts only';
  end if;

  update public.business_members set role = p_role
  where business_id = p_business_id and user_id = p_user_id;
  insert into public.audit_logs(business_id, actor_id, action, entity_type, entity_id, details)
  values (p_business_id, auth.uid(), 'employee.role_changed', 'business_member', p_user_id,
    jsonb_build_object('from', target_role, 'to', p_role));
end;
$$;

create or replace function public.set_business_member_active(
  p_business_id uuid,
  p_user_id uuid,
  p_is_active boolean
)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  actor_role public.business_role;
  target_role public.business_role;
begin
  select bm.role into actor_role from public.business_members bm
  where bm.business_id = p_business_id and bm.user_id = auth.uid() and bm.is_active;
  if actor_role not in ('owner','manager') then
    raise exception 'Only owners and managers can manage employees';
  end if;
  select bm.role into target_role from public.business_members bm
  where bm.business_id = p_business_id and bm.user_id = p_user_id
  for update;
  if target_role is null then raise exception 'Employee not found'; end if;
  if target_role = 'owner' or p_user_id = auth.uid() then
    raise exception 'The owner and your own membership cannot be deactivated here';
  end if;
  if actor_role = 'manager' and target_role <> 'cashier' then
    raise exception 'Managers can manage cashier accounts only';
  end if;

  update public.business_members set is_active = p_is_active
  where business_id = p_business_id and user_id = p_user_id;
  insert into public.audit_logs(business_id, actor_id, action, entity_type, entity_id, details)
  values (p_business_id, auth.uid(),
    case when p_is_active then 'employee.activated' else 'employee.deactivated' end,
    'business_member', p_user_id, jsonb_build_object('role', target_role));
end;
$$;

revoke all on function public.create_business_invitation(uuid,text,public.business_role,text) from public, anon;
revoke all on function public.accept_business_invitation(text) from public, anon;
revoke all on function public.list_business_members(uuid) from public, anon;
revoke all on function public.set_business_member_role(uuid,uuid,public.business_role) from public, anon;
revoke all on function public.set_business_member_active(uuid,uuid,boolean) from public, anon;

grant execute on function public.create_business_invitation(uuid,text,public.business_role,text) to authenticated;
grant execute on function public.accept_business_invitation(text) to authenticated;
grant execute on function public.list_business_members(uuid) to authenticated;
grant execute on function public.set_business_member_role(uuid,uuid,public.business_role) to authenticated;
grant execute on function public.set_business_member_active(uuid,uuid,boolean) to authenticated;
