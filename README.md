# Stokivo

**A clearer way to run your shop.**

Stokivo is a cloud-based inventory and point-of-sale workspace for small and medium-sized businesses. The product is being built around multiple businesses, branches, employee roles and practical business reporting.

> Current status: early UI scaffold with illustrative sample data. Authentication, product mutations, checkout and persistent expense workflows are not enabled yet. Do not use this preview for real financial records.

## Technology

| Area | Choice |
| --- | --- |
| Application | Python 3.11+ |
| UI | Streamlit with custom HTML/CSS |
| Database | Supabase PostgreSQL |
| Authentication | Supabase Auth (integration phase) |
| Access control | PostgreSQL Row Level Security |
| Analytics | Pandas and Plotly |
| Hosting target | Streamlit Community Cloud |

## Run locally

Create and activate a Python virtual environment, then run:

    pip install -r requirements.txt
    streamlit run app.py

Windows activation: .venv\\Scripts\\activate  
macOS/Linux activation: source .venv/bin/activate

The app runs with clearly labelled sample data when Supabase credentials are absent.

## Supabase setup

1. Create a Supabase project.
2. Apply database/migrations/001_initial_schema.sql in the SQL editor.
3. Copy .streamlit/secrets.toml.example to .streamlit/secrets.toml.
4. Add the project URL and anon key.
5. Never put a service-role key in this application.

The initial migration establishes profiles, businesses, memberships, branches, categories, products, per-branch inventory, stock movements, sales, sale items, expenses, suppliers, purchase orders and audit logs.

## Documentation

- Architecture: docs/ARCHITECTURE.md
- Development: docs/DEVELOPMENT.md
- Security: docs/SECURITY.md
- Deployment: docs/DEPLOYMENT.md

## Repository layout

    .
    ├── app.py
    ├── src/stokivo/
    │   ├── config.py
    │   ├── data/
    │   ├── pages/
    │   ├── repositories/
    │   ├── services/
    │   └── ui/
    ├── database/migrations/
    ├── docs/
    ├── tests/
    ├── .streamlit/
    └── .github/workflows/

## Development principles

1. PostgreSQL is the source of truth; Streamlit session state is transient.
2. Every tenant-owned row is scoped by business_id.
3. Branch-specific stock is stored per branch.
4. Stock movement history is retained as an audit trail.
5. A sale and its inventory effects must commit atomically.
6. Demo data is labelled and never presented as persisted customer data.
7. Secrets stay out of source control.
8. Keep UI, business logic and persistence separated.

## Current status

- [x] Initial Streamlit application and navigation
- [x] Human-centred visual foundation and responsive layout
- [x] Dashboard, inventory, POS preview, expenses and reports
- [x] Sample-data mode for public preview
- [x] Supabase configuration boundary
- [x] Initial multi-tenant PostgreSQL schema and RLS foundation
- [x] Architecture, security, development and deployment documentation
- [x] Basic automated tests and GitHub Actions workflow
- [ ] Authentication and business onboarding
- [ ] Branch and employee management
- [ ] Product CRUD and stock receiving
- [ ] Transactional POS checkout RPC
- [ ] Persistent expenses and suppliers
- [ ] Production reporting and operational hardening
