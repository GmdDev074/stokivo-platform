-- Authenticated workspace defaults and transactional inventory/POS operations.
-- All privileged RPCs verify auth.uid() and business membership/role internally.

create or replace function public.create_business(
  business_name text,
  business_currency char(3) default 'PKR',
  business_timezone text default 'Asia/Karachi'
)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
  new_id uuid;
begin
  if auth.uid() is null then
    raise exception 'Authentication required';
  end if;
  if length(trim(business_name)) < 2 then
    raise exception 'Business name is too short';
  end if;
  if business_currency is null or business_currency !~ '^[A-Z]{3}$' then
    raise exception 'A valid ISO currency code is required';
  end if;
  if business_timezone is null or not exists (
    select 1 from pg_catalog.pg_timezone_names where name = business_timezone
  ) then
    raise exception 'A valid IANA timezone is required';
  end if;

  insert into public.businesses(name, currency_code, timezone, created_by)
  values (trim(business_name), business_currency, business_timezone, auth.uid())
  returning id into new_id;

  insert into public.business_members(business_id, user_id, role)
  values (new_id, auth.uid(), 'owner');

  insert into public.branches(business_id, name)
  values (new_id, 'Main branch');

  return new_id;
end;
$$;

revoke all on function public.create_business(text, char, text) from public, anon;
grant execute on function public.create_business(text, char, text) to authenticated;

create or replace function public.adjust_stock(
  p_business_id uuid,
  p_branch_id uuid,
  p_product_id uuid,
  p_quantity_delta numeric,
  p_movement_type public.stock_movement_type default 'adjustment',
  p_note text default null
)
returns numeric
language plpgsql
security definer
set search_path = ''
as $$
declare
  current_quantity numeric(14,3);
  next_quantity numeric(14,3);
  actor uuid := auth.uid();
begin
  if actor is null then
    raise exception 'Authentication required';
  end if;
  if not private.has_business_role(
    p_business_id, array['owner','manager']::public.business_role[]
  ) then
    raise exception 'Only business owners and managers can adjust stock';
  end if;
  if p_quantity_delta is null or p_quantity_delta = 0 then
    raise exception 'Stock adjustment must be non-zero';
  end if;
  if p_movement_type not in ('opening','purchase','adjustment','damage','return') then
    raise exception 'Unsupported stock movement type';
  end if;
  if not exists (
    select 1 from public.branches
    where id = p_branch_id and business_id = p_business_id and is_active
  ) then
    raise exception 'Branch not found';
  end if;
  if not exists (
    select 1 from public.products
    where id = p_product_id and business_id = p_business_id and is_active
  ) then
    raise exception 'Product not found';
  end if;

  select quantity into current_quantity
  from public.inventory
  where business_id = p_business_id
    and branch_id = p_branch_id
    and product_id = p_product_id
  for update;

  if not found then
    current_quantity := 0;
  end if;

  next_quantity := current_quantity + p_quantity_delta;
  if next_quantity < 0 then
    raise exception 'Insufficient stock. Available quantity: %', current_quantity;
  end if;

  insert into public.inventory(business_id, branch_id, product_id, quantity, updated_at)
  values (p_business_id, p_branch_id, p_product_id, next_quantity, now())
  on conflict (branch_id, product_id)
  do update set quantity = excluded.quantity, updated_at = now();

  insert into public.stock_movements(
    business_id, branch_id, product_id, movement_type,
    quantity_delta, note, created_by
  )
  values (
    p_business_id, p_branch_id, p_product_id, p_movement_type,
    p_quantity_delta, nullif(trim(coalesce(p_note, '')), ''), actor
  );

  insert into public.audit_logs(
    business_id, actor_id, action, entity_type, entity_id, details
  )
  values (
    p_business_id, actor, 'stock.adjusted', 'product', p_product_id,
    jsonb_build_object(
      'branch_id', p_branch_id,
      'quantity_delta', p_quantity_delta,
      'quantity_after', next_quantity,
      'movement_type', p_movement_type,
      'note', p_note
    )
  );

  return next_quantity;
end;
$$;

revoke all on function public.adjust_stock(uuid, uuid, uuid, numeric, public.stock_movement_type, text)
  from public, anon;
grant execute on function public.adjust_stock(uuid, uuid, uuid, numeric, public.stock_movement_type, text)
  to authenticated;

create or replace function public.complete_sale(
  p_business_id uuid,
  p_branch_id uuid,
  p_items jsonb,
  p_discount numeric default 0,
  p_tax numeric default 0,
  p_payment_method text default 'cash',
  p_idempotency_key uuid default gen_random_uuid()
)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
  actor uuid := auth.uid();
  existing_sale uuid;
  new_sale_id uuid;
  receipt text;
  item record;
  product_name text;
  product_sku text;
  product_price numeric(14,2);
  product_cost numeric(14,2);
  available_quantity numeric(14,3);
  line_total numeric(14,2);
  subtotal_value numeric(14,2) := 0;
  total_value numeric(14,2);
  lines jsonb := '[]'::jsonb;
begin
  if actor is null then
    raise exception 'Authentication required';
  end if;
  if not private.has_business_role(
    p_business_id, array['owner','manager','cashier']::public.business_role[]
  ) then
    raise exception 'You are not an active member of this business';
  end if;
  if not exists (
    select 1 from public.branches
    where id = p_branch_id and business_id = p_business_id and is_active
  ) then
    raise exception 'Branch not found';
  end if;
  if p_items is null or jsonb_typeof(p_items) <> 'array'
     or jsonb_array_length(p_items) = 0
     or jsonb_array_length(p_items) > 100 then
    raise exception 'A sale must contain between 1 and 100 product lines';
  end if;
  if p_idempotency_key is null then
    raise exception 'An idempotency key is required';
  end if;
  if p_discount is null or p_discount < 0 or p_tax is null or p_tax < 0 then
    raise exception 'Discount and tax must be zero or greater';
  end if;
  if p_payment_method not in ('cash','card','bank','other') then
    raise exception 'Unsupported payment method';
  end if;

  perform pg_catalog.pg_advisory_xact_lock(
    pg_catalog.hashtextextended(p_business_id::text || p_idempotency_key::text, 0)
  );

  select id into existing_sale
  from public.sales
  where business_id = p_business_id and idempotency_key = p_idempotency_key;

  if existing_sale is not null then
    return existing_sale;
  end if;

  -- Aggregate duplicate product lines and lock inventory in a stable order.
  for item in
    select
      (entry.value ->> 'product_id')::uuid as product_id,
      sum((entry.value ->> 'quantity')::numeric)::numeric(14,3) as quantity
    from jsonb_array_elements(p_items) as entry(value)
    group by (entry.value ->> 'product_id')::uuid
    order by (entry.value ->> 'product_id')::uuid
  loop
    if item.quantity is null or item.quantity <= 0 then
      raise exception 'Each sale quantity must be greater than zero';
    end if;

    select name, sku, selling_price, cost_price
    into product_name, product_sku, product_price, product_cost
    from public.products
    where id = item.product_id
      and business_id = p_business_id
      and is_active;

    if not found then
      raise exception 'A selected product is unavailable';
    end if;

    select quantity into available_quantity
    from public.inventory
    where business_id = p_business_id
      and branch_id = p_branch_id
      and product_id = item.product_id
    for update;

    if not found then
      available_quantity := 0;
    end if;
    if available_quantity < item.quantity then
      raise exception 'Insufficient stock for %. Available: %, requested: %',
        product_name, available_quantity, item.quantity;
    end if;

    line_total := round(product_price * item.quantity, 2);
    subtotal_value := subtotal_value + line_total;
    lines := lines || jsonb_build_array(jsonb_build_object(
      'product_id', item.product_id,
      'product_name', product_name,
      'sku', product_sku,
      'quantity', item.quantity,
      'unit_price', product_price,
      'unit_cost', product_cost,
      'line_total', line_total
    ));
  end loop;

  if p_discount > subtotal_value then
    raise exception 'Discount cannot exceed the sale subtotal';
  end if;
  total_value := subtotal_value - p_discount + p_tax;

  receipt := 'STK-' || pg_catalog.to_char(
    pg_catalog.clock_timestamp(), 'YYYYMMDDHH24MISSMS'
  ) || '-' || pg_catalog.substr(
    pg_catalog.replace(gen_random_uuid()::text, '-', ''), 1, 6
  );

  insert into public.sales(
    business_id, branch_id, receipt_number, idempotency_key,
    subtotal, discount, tax, total, payment_method, created_by
  )
  values (
    p_business_id, p_branch_id, receipt, p_idempotency_key,
    subtotal_value, p_discount, p_tax, total_value, p_payment_method, actor
  )
  returning id into new_sale_id;

  for item in select value from jsonb_array_elements(lines)
  loop
    insert into public.sale_items(
      business_id, sale_id, product_id, product_name, sku,
      quantity, unit_price, unit_cost, line_total
    )
    values (
      p_business_id, new_sale_id, (item.value ->> 'product_id')::uuid,
      item.value ->> 'product_name', item.value ->> 'sku',
      (item.value ->> 'quantity')::numeric,
      (item.value ->> 'unit_price')::numeric,
      (item.value ->> 'unit_cost')::numeric,
      (item.value ->> 'line_total')::numeric
    );

    update public.inventory
    set quantity = quantity - (item.value ->> 'quantity')::numeric,
        updated_at = now()
    where business_id = p_business_id
      and branch_id = p_branch_id
      and product_id = (item.value ->> 'product_id')::uuid;

    insert into public.stock_movements(
      business_id, branch_id, product_id, movement_type,
      quantity_delta, reference_id, note, created_by
    )
    values (
      p_business_id, p_branch_id, (item.value ->> 'product_id')::uuid,
      'sale', -((item.value ->> 'quantity')::numeric),
      new_sale_id, 'Sale ' || receipt, actor
    );
  end loop;

  insert into public.audit_logs(
    business_id, actor_id, action, entity_type, entity_id, details
  )
  values (
    p_business_id, actor, 'sale.completed', 'sale', new_sale_id,
    jsonb_build_object(
      'receipt_number', receipt,
      'subtotal', subtotal_value,
      'discount', p_discount,
      'tax', p_tax,
      'total', total_value,
      'payment_method', p_payment_method,
      'line_count', jsonb_array_length(lines)
    )
  );

  return new_sale_id;
end;
$$;

revoke all on function public.complete_sale(uuid, uuid, jsonb, numeric, numeric, text, uuid)
  from public, anon;
grant execute on function public.complete_sale(uuid, uuid, jsonb, numeric, numeric, text, uuid)
  to authenticated;
