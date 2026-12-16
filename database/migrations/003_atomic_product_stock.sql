-- Make product creation and opening stock one atomic, audited operation.
create or replace function public.create_product_with_stock(
  p_business_id uuid,
  p_branch_id uuid,
  p_sku text,
  p_name text,
  p_category_id uuid default null,
  p_cost_price numeric default 0,
  p_selling_price numeric default 0,
  p_reorder_level numeric default 0,
  p_opening_stock numeric default 0
)
returns uuid
language plpgsql
security definer
set search_path = ''
as $$
declare
  actor uuid := auth.uid();
  new_product_id uuid;
begin
  if actor is null then
    raise exception 'Authentication required';
  end if;
  if not private.has_business_role(
    p_business_id, array['owner','manager']::public.business_role[]
  ) then
    raise exception 'Only owners and managers can create products';
  end if;
  if p_sku is null or length(trim(p_sku)) = 0
     or p_name is null or length(trim(p_name)) = 0 then
    raise exception 'Product name and SKU are required';
  end if;
  if p_cost_price is null or p_cost_price < 0
     or p_selling_price is null or p_selling_price < 0
     or p_reorder_level is null or p_reorder_level < 0
     or p_opening_stock is null or p_opening_stock < 0 then
    raise exception 'Prices, reorder level and opening stock must be zero or greater';
  end if;
  if not exists (
    select 1 from public.branches
    where id = p_branch_id and business_id = p_business_id and is_active
  ) then
    raise exception 'Branch not found';
  end if;
  if p_category_id is not null and not exists (
    select 1 from public.categories
    where id = p_category_id and business_id = p_business_id
  ) then
    raise exception 'Category not found in this business';
  end if;

  insert into public.products(
    business_id, category_id, sku, name, cost_price, selling_price, reorder_level
  )
  values (
    p_business_id, p_category_id, trim(p_sku), trim(p_name),
    p_cost_price, p_selling_price, p_reorder_level
  )
  returning id into new_product_id;

  if p_opening_stock > 0 then
    insert into public.inventory(business_id, branch_id, product_id, quantity)
    values (p_business_id, p_branch_id, new_product_id, p_opening_stock);

    insert into public.stock_movements(
      business_id, branch_id, product_id, movement_type,
      quantity_delta, note, created_by
    )
    values (
      p_business_id, p_branch_id, new_product_id, 'opening',
      p_opening_stock, 'Opening stock', actor
    );
  end if;

  insert into public.audit_logs(
    business_id, actor_id, action, entity_type, entity_id, details
  )
  values (
    p_business_id, actor, 'product.created', 'product', new_product_id,
    jsonb_build_object(
      'sku', trim(p_sku), 'name', trim(p_name),
      'opening_stock', p_opening_stock, 'branch_id', p_branch_id
    )
  );

  return new_product_id;
end;
$$;

revoke all on function public.create_product_with_stock(
  uuid, uuid, text, text, uuid, numeric, numeric, numeric, numeric
) from public, anon;
grant execute on function public.create_product_with_stock(
  uuid, uuid, text, text, uuid, numeric, numeric, numeric, numeric
) to authenticated;

-- Atomic upsert prevents two simultaneous adjustments from overwriting each other.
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
  actor uuid := auth.uid();
  next_quantity numeric(14,3);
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

  insert into public.inventory(business_id, branch_id, product_id, quantity, updated_at)
  values (p_business_id, p_branch_id, p_product_id, p_quantity_delta, now())
  on conflict (branch_id, product_id)
  do update set
    quantity = public.inventory.quantity + excluded.quantity,
    updated_at = now()
  where public.inventory.quantity + excluded.quantity >= 0
  returning quantity into next_quantity;

  if next_quantity is null then
    raise exception 'Insufficient stock or stock update failed';
  end if;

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

revoke all on function public.adjust_stock(
  uuid, uuid, uuid, numeric, public.stock_movement_type, text
) from public, anon;
grant execute on function public.adjust_stock(
  uuid, uuid, uuid, numeric, public.stock_movement_type, text
) to authenticated;
