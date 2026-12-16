-- Apply least-privilege defaults to objects created by the postgres role in public.
alter default privileges for role postgres in schema public
  revoke all on tables from anon, authenticated;
alter default privileges for role postgres in schema public
  revoke execute on functions from public, anon, authenticated;
alter default privileges for role postgres in schema public
  revoke usage, select on sequences from anon, authenticated;

-- Stokivo multi-tenant PostgreSQL foundation. Review SECURITY.md before production.
create extension if not exists pgcrypto;
create type public.business_role as enum ('owner','manager','cashier');
create type public.stock_movement_type as enum ('opening','purchase','sale','adjustment','damage','return');

create table public.profiles (
 id uuid primary key references auth.users(id) on delete cascade,
 full_name text not null default '',
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now()
);
create table public.businesses (
 id uuid primary key default gen_random_uuid(),
 name text not null,
 currency_code char(3) not null default 'PKR',
 timezone text not null default 'Asia/Karachi',
 created_by uuid not null references auth.users(id),
 created_at timestamptz not null default now(),
 updated_at timestamptz not null default now()
);
create table public.business_members (
 business_id uuid not null references public.businesses(id) on delete cascade,
 user_id uuid not null references auth.users(id) on delete cascade,
 role public.business_role not null default 'cashier',
 is_active boolean not null default true,
 created_at timestamptz not null default now(),
 primary key(business_id,user_id)
);
create table public.branches (
 id uuid primary key default gen_random_uuid(),
 business_id uuid not null references public.businesses(id) on delete cascade,
 name text not null,address text,is_active boolean not null default true,created_at timestamptz not null default now(),
 unique(business_id,name),unique(business_id,id)
);
create table public.categories (
 id uuid primary key default gen_random_uuid(),
 business_id uuid not null references public.businesses(id) on delete cascade,
 name text not null,created_at timestamptz not null default now(),
 unique(business_id,name),unique(business_id,id)
);
create table public.products (
 id uuid primary key default gen_random_uuid(),
 business_id uuid not null references public.businesses(id) on delete cascade,
 category_id uuid,sku text not null,barcode text,name text not null,description text,
 cost_price numeric(14,2) not null default 0 check(cost_price>=0),
 selling_price numeric(14,2) not null default 0 check(selling_price>=0),
 reorder_level numeric(14,3) not null default 0 check(reorder_level>=0),
 is_active boolean not null default true,created_at timestamptz not null default now(),updated_at timestamptz not null default now(),
 unique(business_id,sku),unique(business_id,id),
 foreign key(business_id,category_id) references public.categories(business_id,id)
);
create table public.inventory (
 business_id uuid not null references public.businesses(id) on delete cascade,
 branch_id uuid not null,product_id uuid not null,quantity numeric(14,3) not null default 0 check(quantity>=0),
 updated_at timestamptz not null default now(),primary key(branch_id,product_id),
 foreign key(business_id,branch_id) references public.branches(business_id,id),
 foreign key(business_id,product_id) references public.products(business_id,id)
);
create table public.stock_movements (
 id uuid primary key default gen_random_uuid(),business_id uuid not null references public.businesses(id) on delete cascade,
 branch_id uuid not null,product_id uuid not null,movement_type public.stock_movement_type not null,
 quantity_delta numeric(14,3) not null check(quantity_delta<>0),reference_id uuid,note text,
 created_by uuid references auth.users(id),created_at timestamptz not null default now(),
 foreign key(business_id,branch_id) references public.branches(business_id,id),
 foreign key(business_id,product_id) references public.products(business_id,id)
);
create table public.sales (
 id uuid primary key default gen_random_uuid(),business_id uuid not null references public.businesses(id) on delete cascade,
 branch_id uuid not null,receipt_number text not null,idempotency_key uuid not null,
 subtotal numeric(14,2) not null check(subtotal>=0),discount numeric(14,2) not null default 0 check(discount>=0),
 tax numeric(14,2) not null default 0 check(tax>=0),total numeric(14,2) not null check(total>=0),
 payment_method text not null default 'cash',status text not null default 'completed' check(status in ('completed','voided','refunded')),
 created_by uuid references auth.users(id),created_at timestamptz not null default now(),
 unique(business_id,id),unique(business_id,idempotency_key),unique(business_id,receipt_number),
 foreign key(business_id,branch_id) references public.branches(business_id,id)
);
create table public.sale_items (
 id uuid primary key default gen_random_uuid(),business_id uuid not null references public.businesses(id) on delete cascade,
 sale_id uuid not null,product_id uuid not null,product_name text not null,sku text not null,
 quantity numeric(14,3) not null check(quantity>0),unit_price numeric(14,2) not null check(unit_price>=0),
 unit_cost numeric(14,2) not null check(unit_cost>=0),line_total numeric(14,2) not null check(line_total>=0),
 foreign key(business_id,sale_id) references public.sales(business_id,id) on delete cascade,
 foreign key(business_id,product_id) references public.products(business_id,id)
);
create table public.expenses (
 id uuid primary key default gen_random_uuid(),business_id uuid not null references public.businesses(id) on delete cascade,
 branch_id uuid not null,category text not null,description text not null,amount numeric(14,2) not null check(amount>0),
 expense_date date not null default current_date,created_by uuid references auth.users(id),created_at timestamptz not null default now(),
 foreign key(business_id,branch_id) references public.branches(business_id,id)
);
create table public.suppliers (
 id uuid primary key default gen_random_uuid(),business_id uuid not null references public.businesses(id) on delete cascade,
 name text not null,phone text,email text,notes text,created_at timestamptz not null default now(),unique(business_id,id)
);
create table public.purchase_orders (
 id uuid primary key default gen_random_uuid(),business_id uuid not null references public.businesses(id) on delete cascade,
 branch_id uuid not null,supplier_id uuid,reference_number text,
 status text not null default 'draft' check(status in ('draft','received','cancelled')),
 total numeric(14,2) not null default 0 check(total>=0),created_by uuid references auth.users(id),created_at timestamptz not null default now(),
 foreign key(business_id,branch_id) references public.branches(business_id,id),
 foreign key(business_id,supplier_id) references public.suppliers(business_id,id)
);
create table public.audit_logs (
 id bigint generated always as identity primary key,business_id uuid not null references public.businesses(id) on delete cascade,
 actor_id uuid references auth.users(id),action text not null,entity_type text not null,entity_id uuid,
 details jsonb not null default '{}'::jsonb,created_at timestamptz not null default now()
);

create index products_business_name_idx on public.products(business_id,name);
create index products_business_barcode_idx on public.products(business_id,barcode);
create index stock_movements_business_created_idx on public.stock_movements(business_id,created_at desc);
create index sales_business_created_idx on public.sales(business_id,created_at desc);
create index expenses_business_date_idx on public.expenses(business_id,expense_date desc);
create index members_user_active_idx on public.business_members(user_id,is_active);

-- Internal authorization helpers live outside the exposed Data API schema.
create schema if not exists private;
revoke all on schema private from public, anon;
grant usage on schema private to authenticated;
create or replace function private.is_business_member(target_business uuid)
returns boolean language sql stable security definer set search_path=''
as $
 select exists(select 1 from public.business_members bm where bm.business_id=target_business
 and bm.user_id=(select auth.uid()) and bm.is_active=true);
$;
create or replace function private.has_business_role(target_business uuid, allowed_roles public.business_role[])
returns boolean language sql stable security definer set search_path=''
as $
 select exists(select 1 from public.business_members bm where bm.business_id=target_business
 and bm.user_id=(select auth.uid()) and bm.is_active=true and bm.role=any(allowed_roles));
$;
revoke all on function private.is_business_member(uuid) from public, anon;
revoke all on function private.has_business_role(uuid, public.business_role[]) from public, anon;
grant execute on function private.is_business_member(uuid) to authenticated;
grant execute on function private.has_business_role(uuid, public.business_role[]) to authenticated;

-- Automatically provision a profile when Supabase Auth creates a user.
create or replace function private.handle_new_user()
returns trigger language plpgsql security definer set search_path=''
as $
begin
  insert into public.profiles(id, full_name)
  values (new.id, coalesce(new.raw_user_meta_data ->> 'full_name', ''))
  on conflict (id) do nothing;
  return new;
end;
$;
revoke all on function private.handle_new_user() from public, anon, authenticated;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function private.handle_new_user();

alter table public.profiles enable row level security;
alter table public.businesses enable row level security;
alter table public.business_members enable row level security;
alter table public.branches enable row level security;
alter table public.categories enable row level security;
alter table public.products enable row level security;
alter table public.inventory enable row level security;
alter table public.stock_movements enable row level security;
alter table public.sales enable row level security;
alter table public.sale_items enable row level security;
alter table public.expenses enable row level security;
alter table public.suppliers enable row level security;
alter table public.purchase_orders enable row level security;
alter table public.audit_logs enable row level security;

create policy "Read own profile" on public.profiles for select to authenticated using(id=(select auth.uid()));
create policy "Insert own profile" on public.profiles for insert to authenticated with check(id=(select auth.uid()));
create policy "Update own profile" on public.profiles for update to authenticated using(id=(select auth.uid())) with check(id=(select auth.uid()));
create policy "Members read businesses" on public.businesses for select to authenticated using(private.is_business_member(id));
create policy "Owners update businesses" on public.businesses for update to authenticated using(private.has_business_role(id,array['owner']::public.business_role[])) with check(private.has_business_role(id,array['owner']::public.business_role[]));
create policy "Members read memberships" on public.business_members for select to authenticated using(private.is_business_member(business_id) or user_id=(select auth.uid()));
-- Direct writes are intentionally withheld; stock and checkout changes will use audited transactional RPCs.
create policy "Members read branches" on public.branches for select to authenticated using(private.is_business_member(business_id));
create policy "Managers manage branches" on public.branches for all to authenticated using(private.has_business_role(business_id,array['owner','manager']::public.business_role[])) with check(private.has_business_role(business_id,array['owner','manager']::public.business_role[]));
create policy "Members read categories" on public.categories for select to authenticated using(private.is_business_member(business_id));
create policy "Managers manage categories" on public.categories for all to authenticated using(private.has_business_role(business_id,array['owner','manager']::public.business_role[])) with check(private.has_business_role(business_id,array['owner','manager']::public.business_role[]));
create policy "Members read products" on public.products for select to authenticated using(private.is_business_member(business_id));
create policy "Managers manage products" on public.products for all to authenticated using(private.has_business_role(business_id,array['owner','manager']::public.business_role[])) with check(private.has_business_role(business_id,array['owner','manager']::public.business_role[]));
create policy "Members read inventory" on public.inventory for select to authenticated using(private.is_business_member(business_id));
-- Direct writes are intentionally withheld; stock and checkout changes will use audited transactional RPCs.
create policy "Members read movements" on public.stock_movements for select to authenticated using(private.is_business_member(business_id));
-- Direct writes are intentionally withheld; stock and checkout changes will use audited transactional RPCs.
create policy "Members read sales" on public.sales for select to authenticated using(private.is_business_member(business_id));
-- Direct writes are intentionally withheld; stock and checkout changes will use audited transactional RPCs.
create policy "Members read sale lines" on public.sale_items for select to authenticated using(private.is_business_member(business_id));
create policy "Managers read expenses" on public.expenses for select to authenticated using(private.has_business_role(business_id,array['owner','manager']::public.business_role[]));
create policy "Managers create expenses" on public.expenses for insert to authenticated with check(private.has_business_role(business_id,array['owner','manager']::public.business_role[]) and created_by=(select auth.uid()));
create policy "Members read suppliers" on public.suppliers for select to authenticated using(private.is_business_member(business_id));
create policy "Managers manage suppliers" on public.suppliers for all to authenticated using(private.has_business_role(business_id,array['owner','manager']::public.business_role[])) with check(private.has_business_role(business_id,array['owner','manager']::public.business_role[]));
create policy "Managers read purchase orders" on public.purchase_orders for select to authenticated using(private.has_business_role(business_id,array['owner','manager']::public.business_role[]));
create policy "Managers manage purchase orders" on public.purchase_orders for all to authenticated using(private.has_business_role(business_id,array['owner','manager']::public.business_role[])) with check(private.has_business_role(business_id,array['owner','manager']::public.business_role[]));
create policy "Owners read audit logs" on public.audit_logs for select to authenticated using(private.has_business_role(business_id,array['owner']::public.business_role[]));
create policy "Members append audit logs" on public.audit_logs for insert to authenticated with check(private.is_business_member(business_id) and actor_id=(select auth.uid()));

-- Atomic business onboarding: creates a tenant and its owner membership together.
create or replace function public.create_business(business_name text,business_currency char(3) default 'PKR',business_timezone text default 'Asia/Karachi')
returns uuid language plpgsql security definer set search_path=''
as $$
declare new_id uuid;
begin
 if auth.uid() is null then raise exception 'Authentication required'; end if;
 if length(trim(business_name))<2 then raise exception 'Business name is too short'; end if;
 insert into public.businesses(name,currency_code,timezone,created_by)
 values(trim(business_name),business_currency,business_timezone,auth.uid()) returning id into new_id;
 insert into public.business_members(business_id,user_id,role) values(new_id,auth.uid(),'owner');
 return new_id;
end;
$$;
revoke all on function public.create_business(text,char,text) from public, anon;
grant execute on function public.create_business(text,char,text) to authenticated;

-- Create a profile automatically when Supabase Auth creates a user.
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path=''
as $$
begin
  insert into public.profiles(id, full_name)
  values (
    new.id,
    coalesce(nullif(trim(new.raw_user_meta_data ->> 'full_name'), ''), '')
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

revoke all on function public.handle_new_user() from public, anon, authenticated;
drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

-- SECURITY DEFINER functions must not inherit PostgreSQL's default PUBLIC execute grant.
revoke all on function public.create_business(text, character, text) from public, anon;
revoke all on function private.is_business_member(uuid) from public, anon;
revoke all on function private.has_business_role(uuid, public.business_role[]) from public, anon;
grant execute on function public.create_business(text, character, text) to authenticated;
grant execute on function private.is_business_member(uuid) to authenticated;
grant execute on function private.has_business_role(uuid, public.business_role[]) to authenticated;

-- Remove the platform bootstrap helper's unnecessary Data API execution grants.
revoke all on function public.rls_auto_enable() from public, anon, authenticated;

-- Explicit minimum Data API grants. RLS policies above remain the row-level boundary.
grant usage on schema public to authenticated;
grant select, insert, update on public.profiles to authenticated;
grant select, update on public.businesses to authenticated;
grant select, insert, update, delete on public.business_members to authenticated;
grant select, insert, update, delete on public.branches to authenticated;
grant select, insert, update, delete on public.categories to authenticated;
grant select, insert, update, delete on public.products to authenticated;
grant select, insert, update, delete on public.inventory to authenticated;
grant select, insert on public.stock_movements to authenticated;
grant select, update on public.sales to authenticated;
grant select on public.sale_items to authenticated;
grant select, insert on public.expenses to authenticated;
grant select, insert, update, delete on public.suppliers to authenticated;
grant select, insert, update, delete on public.purchase_orders to authenticated;
grant select, insert on public.audit_logs to authenticated;

-- Explicit Data API grants; row access is still constrained by RLS above.
grant usage on schema public to authenticated;
grant usage on type public.business_role, public.stock_movement_type to authenticated;
grant select, insert, update on public.profiles to authenticated;
grant select, update on public.businesses to authenticated;
grant select on public.business_members to authenticated;
grant select, insert, update, delete on public.branches, public.categories, public.products to authenticated;
grant select on public.inventory, public.stock_movements to authenticated;
grant select on public.sales, public.sale_items to authenticated;
grant select, insert on public.expenses to authenticated;
grant select, insert, update, delete on public.suppliers, public.purchase_orders to authenticated;
grant select, insert on public.audit_logs to authenticated;
grant usage, select on sequence public.audit_logs_id_seq to authenticated;

-- Restrict the platform-installed helper from the exposed RPC surface.
revoke all on function public.rls_auto_enable() from public, anon, authenticated;
