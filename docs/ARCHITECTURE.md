# Architecture

Stokivo is a multi-tenant inventory and POS workspace. A business can own multiple branches and have multiple individual user accounts.

## Layers
- Presentation: Streamlit pages and shared HTML/CSS design tokens.
- Application services: validation and use-case orchestration.
- Repositories: persistence access scoped to the active business and branch.
- Persistence: Supabase PostgreSQL, Auth and Row Level Security.
- Reporting: Pandas and Plotly.

## Tenant ownership
Every tenant-owned row carries business_id. Branch-specific records also carry branch_id. business_members stores role assignments. PostgreSQL RLS is the security boundary; hiding controls in the UI is not authorization.

## Inventory integrity
stock_movements is the auditable ledger. inventory stores current per-branch balances. A production sale must update the sale header, sale lines, inventory balances and stock movement ledger in one PostgreSQL transaction.

## POS transaction requirements
The production checkout RPC must validate membership and role, validate branch ownership, lock stock rows in stable order, check available quantity, enforce a unique idempotency key, write immutable sale-line snapshots, update inventory and append movements atomically. Do not implement checkout as independent client writes.

## Streamlit constraints
Streamlit reruns scripts after interactions. Session state is transient UI state only, not persistent storage. Keep credentials server-side and never expose a service-role key.

## Demo mode
Without Supabase configuration, show clearly labelled illustrative data. Do not imply demo actions were saved.
