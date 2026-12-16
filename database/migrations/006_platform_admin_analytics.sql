-- Read-only cross-organization analytics for explicitly flagged platform admins.
-- Each SECURITY DEFINER RPC checks the trusted profile flag. No write RPCs are provided.

create or replace function public.platform_admin_overview()
returns jsonb
language plpgsql stable security definer
set search_path = ''
as $$
declare result jsonb;
begin
  if not private.is_platform_admin() then
    raise exception 'Platform administrator access required' using errcode = '42501';
  end if;
  select jsonb_build_object(
    'organizations', (select count(*) from public.businesses),
    'users', (select count(*) from public.profiles),
    'branches', (select count(*) from public.branches),
    'products', (select count(*) from public.products),
    'sales_count', (select count(*) from public.sales),
    'expenses_count', (select count(*) from public.expenses),
    'organizations_30d', (select count(*) from public.businesses where created_at >= now() - interval '30 days'),
    'users_30d', (select count(*) from public.profiles where created_at >= now() - interval '30 days'),
    'monthly_organizations', coalesce((
      select jsonb_agg(jsonb_build_object('month', m.month_start, 'count', m.total) order by m.month_start)
      from (
        select date_trunc('month', created_at)::date month_start, count(*)::bigint total
        from public.businesses
        where created_at >= date_trunc('month', now()) - interval '11 months'
        group by 1
      ) m
    ), '[]'::jsonb),
    'sales_by_currency', coalesce((
      select jsonb_agg(jsonb_build_object('currency', x.currency_code, 'transactions', x.transactions, 'revenue', x.revenue))
      from (
        select b.currency_code, count(s.id)::bigint transactions, coalesce(sum(s.total),0) revenue
        from public.sales s join public.businesses b on b.id=s.business_id
        where s.status='completed' group by b.currency_code order by b.currency_code
      ) x
    ), '[]'::jsonb),
    'expenses_by_currency', coalesce((
      select jsonb_agg(jsonb_build_object('currency', x.currency_code, 'records', x.records, 'amount', x.amount))
      from (
        select b.currency_code, count(e.id)::bigint records, coalesce(sum(e.amount),0) amount
        from public.expenses e join public.businesses b on b.id=e.business_id
        group by b.currency_code order by b.currency_code
      ) x
    ), '[]'::jsonb)
  ) into result;
  return result;
end;
$$;

create or replace function public.platform_admin_organizations(p_search text default null)
returns table(
  id uuid, name text, currency_code character, timezone text, created_at timestamptz,
  member_count bigint, active_member_count bigint, branch_count bigint, product_count bigint,
  sales_count bigint, sales_total numeric, expense_total numeric, last_activity_at timestamptz
)
language plpgsql stable security definer
set search_path = ''
as $$
begin
  if not private.is_platform_admin() then
    raise exception 'Platform administrator access required' using errcode = '42501';
  end if;
  return query
  select b.id, b.name, b.currency_code, b.timezone, b.created_at,
    coalesce(m.member_count,0), coalesce(m.active_member_count,0),
    coalesce(br.branch_count,0), coalesce(pr.product_count,0),
    coalesce(sa.sales_count,0), coalesce(sa.sales_total,0),
    coalesce(ex.expense_total,0),
    greatest(b.updated_at, m.last_member_at, br.last_branch_at, pr.last_product_at, sa.last_sale_at, ex.last_expense_at)
  from public.businesses b
  left join lateral (
    select count(*)::bigint member_count,
      count(*) filter(where bm.is_active)::bigint active_member_count, max(bm.created_at) last_member_at
    from public.business_members bm where bm.business_id=b.id
  ) m on true
  left join lateral (
    select count(*)::bigint branch_count, max(x.created_at) last_branch_at
    from public.branches x where x.business_id=b.id
  ) br on true
  left join lateral (
    select count(*)::bigint product_count, max(x.created_at) last_product_at
    from public.products x where x.business_id=b.id
  ) pr on true
  left join lateral (
    select count(*) filter(where x.status='completed')::bigint sales_count,
      coalesce(sum(x.total) filter(where x.status='completed'),0) sales_total, max(x.created_at) last_sale_at
    from public.sales x where x.business_id=b.id
  ) sa on true
  left join lateral (
    select coalesce(sum(x.amount),0) expense_total, max(x.created_at) last_expense_at
    from public.expenses x where x.business_id=b.id
  ) ex on true
  where p_search is null or b.name ilike '%' || trim(p_search) || '%'
  order by b.created_at desc;
end;
$$;

create or replace function public.platform_admin_organization_detail(p_business_id uuid)
returns jsonb
language plpgsql stable security definer
set search_path = ''
as $$
declare result jsonb;
begin
  if not private.is_platform_admin() then
    raise exception 'Platform administrator access required' using errcode = '42501';
  end if;
  if not exists(select 1 from public.businesses b where b.id=p_business_id) then
    raise exception 'Organization not found';
  end if;
  select jsonb_build_object(
    'organization', (select to_jsonb(b) from public.businesses b where b.id=p_business_id),
    'members', coalesce((
      select jsonb_agg(jsonb_build_object('user_id',bm.user_id,'email',u.email,'full_name',p.full_name,
        'role',bm.role,'is_active',bm.is_active,'joined_at',bm.created_at) order by bm.created_at)
      from public.business_members bm join auth.users u on u.id=bm.user_id
      left join public.profiles p on p.id=bm.user_id where bm.business_id=p_business_id
    ),'[]'::jsonb),
    'branches', coalesce((select jsonb_agg(to_jsonb(x) order by x.created_at)
      from public.branches x where x.business_id=p_business_id),'[]'::jsonb),
    'products', coalesce((select jsonb_agg(to_jsonb(x) order by x.created_at desc)
      from (select id,name,sku,barcode,cost_price,selling_price,reorder_level,is_active,created_at
        from public.products where business_id=p_business_id order by created_at desc limit 500) x),'[]'::jsonb),
    'sales', coalesce((select jsonb_agg(to_jsonb(x) order by x.created_at desc)
      from (select id,branch_id,receipt_number,subtotal,discount,tax,total,payment_method,status,created_by,created_at
        from public.sales where business_id=p_business_id order by created_at desc limit 500) x),'[]'::jsonb),
    'expenses', coalesce((select jsonb_agg(to_jsonb(x) order by x.created_at desc)
      from (select id,branch_id,category,description,amount,expense_date,created_by,created_at
        from public.expenses where business_id=p_business_id order by created_at desc limit 500) x),'[]'::jsonb),
    'stock_movements', coalesce((select jsonb_agg(to_jsonb(x) order by x.created_at desc)
      from (select id,branch_id,product_id,movement_type,quantity_delta,reference_id,note,created_by,created_at
        from public.stock_movements where business_id=p_business_id order by created_at desc limit 500) x),'[]'::jsonb),
    'audit_logs', coalesce((
      select jsonb_agg(jsonb_build_object('id',a.id,'actor_id',a.actor_id,'actor_email',u.email,
        'action',a.action,'entity_type',a.entity_type,'entity_id',a.entity_id,'details',a.details,'created_at',a.created_at)
        order by a.created_at desc)
      from (select * from public.audit_logs where business_id=p_business_id order by created_at desc limit 500) a
      left join auth.users u on u.id=a.actor_id
    ),'[]'::jsonb),
    'stats', jsonb_build_object(
      'members',(select count(*) from public.business_members where business_id=p_business_id),
      'active_members',(select count(*) from public.business_members where business_id=p_business_id and is_active),
      'branches',(select count(*) from public.branches where business_id=p_business_id),
      'products',(select count(*) from public.products where business_id=p_business_id and is_active),
      'sales_count',(select count(*) from public.sales where business_id=p_business_id and status='completed'),
      'sales_total',coalesce((select sum(total) from public.sales where business_id=p_business_id and status='completed'),0),
      'expenses_total',coalesce((select sum(amount) from public.expenses where business_id=p_business_id),0)
    )
  ) into result;
  return result;
end;
$$;

create or replace function public.platform_admin_users(p_search text default null)
returns table(
  id uuid, email text, full_name text, created_at timestamptz, is_platform_admin boolean,
  organization_count bigint, active_organization_count bigint
)
language plpgsql stable security definer
set search_path = ''
as $$
begin
  if not private.is_platform_admin() then
    raise exception 'Platform administrator access required' using errcode = '42501';
  end if;
  return query
  select p.id,u.email::text,p.full_name,p.created_at,p.is_platform_admin,
    count(bm.business_id)::bigint,count(bm.business_id) filter(where bm.is_active)::bigint
  from public.profiles p join auth.users u on u.id=p.id
  left join public.business_members bm on bm.user_id=p.id
  where p_search is null or coalesce(p.full_name,'') ilike '%' || trim(p_search) || '%'
    or coalesce(u.email,'') ilike '%' || trim(p_search) || '%'
  group by p.id,u.email,p.full_name,p.created_at,p.is_platform_admin
  order by p.created_at desc;
end;
$$;

create or replace function public.platform_admin_activity(p_limit integer default 100)
returns table(
  id bigint,business_id uuid,business_name text,actor_id uuid,actor_email text,
  action text,entity_type text,entity_id uuid,details jsonb,created_at timestamptz
)
language plpgsql stable security definer
set search_path = ''
as $$
begin
  if not private.is_platform_admin() then
    raise exception 'Platform administrator access required' using errcode = '42501';
  end if;
  return query
  select a.id,a.business_id,b.name,u.id,u.email::text,a.action,a.entity_type,a.entity_id,a.details,a.created_at
  from public.audit_logs a join public.businesses b on b.id=a.business_id
  left join auth.users u on u.id=a.actor_id
  order by a.created_at desc limit greatest(1,least(coalesce(p_limit,100),500));
end;
$$;

revoke all on function public.platform_admin_overview() from public, anon;
revoke all on function public.platform_admin_organizations(text) from public, anon;
revoke all on function public.platform_admin_organization_detail(uuid) from public, anon;
revoke all on function public.platform_admin_users(text) from public, anon;
revoke all on function public.platform_admin_activity(integer) from public, anon;
grant execute on function public.platform_admin_overview() to authenticated;
grant execute on function public.platform_admin_organizations(text) to authenticated;
grant execute on function public.platform_admin_organization_detail(uuid) to authenticated;
grant execute on function public.platform_admin_users(text) to authenticated;
grant execute on function public.platform_admin_activity(integer) to authenticated;
