# Stokivo

**A clearer way to run your shop.**

Stokivo is a Streamlit-based business workspace backed by Supabase. It is being developed for small and growing retailers that need a single place to manage products, branch-level stock, sales, operating expenses and business reporting.

> **Project status: working MVP foundation / active development.** Authentication, business onboarding, core inventory operations, POS checkout, expenses, reporting and workspace settings are connected to Supabase. Complete the production verification checklist below before using this deployment for live business transactions.

## What is implemented

### Application and authentication
- Streamlit application entry point: `app.py`.
- Supabase email/password sign-up, sign-in and sign-out.
- Encrypted browser-cookie session persistence restores Supabase sessions after a full browser refresh; the cookie is cleared on explicit sign-out.
- Profile row provisioning from the Supabase Auth user-created trigger.
- Email confirmation is handled according to the Supabase Auth project configuration.
- Authenticated users can create a business workspace.
- Workspace creation assigns the creator the owner role and creates a Main branch.
- Users can select from businesses and branches where they have active membership.

### Platform administration

- A trusted `profiles.is_platform_admin` flag routes an administrator to a separate platform interface before organization discovery or onboarding.
- Platform administrators with the flag enabled see global overview, organization search and details, users, and audit activity. This replaces the normal organization workspace UI; there is no workspace-switch control.
- Global analytics are exposed through read-only database RPCs that independently verify the caller's platform-admin flag. RPC execution is denied to anonymous users and granted to authenticated users, with authorization enforced inside each function.
- Platform revenue and expenses are grouped by organization currency and are not incorrectly summed across different currencies.
- Organization detail screens show up to the latest 500 rows for products, sales, expenses, stock movements and audit events. The current organizations/users RPCs return matching rows without server-side pagination; this should be paginated before the platform grows substantially.
- The platform admin dashboard does not provide customer-data mutation or account administration controls.

### Business operations
- **Dashboard:** live branch-scoped sales, order count, expenses, inventory cost value, seven-day revenue trend and low-stock indicators.
- **Inventory:** live product/category/branch stock listing, product creation with opening stock, stock adjustments and stock movement audit trail.
- **Point of sale:** product search, basket management, discounts, tax, payment method, transactional checkout and recent sales.
- **Expenses:** record and review branch-scoped operating expenses (owner/manager write access).
- **Reports:** date-range sales and expense reporting, inventory valuation and Excel export.
- **Settings:** persist business name, currency and timezone; owner-managed branches; employee invitations, role changes and access deactivation.

The app uses Supabase as the persistent source of truth. Streamlit session state is used for transient UI selections and the POS basket, not as the business database. The interface is designed to stop when Supabase configuration is missing rather than silently showing demo records.

## Technology

| Area | Technology |
| --- | --- |
| Runtime | Python 3.11+ |
| UI | Streamlit |
| Database | Supabase PostgreSQL |
| Authentication | Supabase Auth |
| Authorization | PostgreSQL Row Level Security and role-checking RPCs |
| Data / reports | Pandas, Plotly, openpyxl |
| Currency metadata | Babel |
| Hosting target | Streamlit Community Cloud |

## Run locally

1. Create and activate a virtual environment.
2. Install dependencies.
3. Configure Supabase secrets.
4. Start Streamlit.

```bash
python -m venv .venv
# Windows PowerShell:
.venv\\Scripts\\Activate.ps1
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## Supabase configuration

The app expects the following Streamlit secrets (or equivalent environment variables):

```toml
[supabase]
url = "https://YOUR_PROJECT_REF.supabase.co"
anon_key = "YOUR_SUPABASE_PUBLISHABLE_KEY"

[auth]
cookie_secret = "YOUR_LONG_RANDOM_SECRET"
```

Supported environment variables:
- `SUPABASE_URL`
- `SUPABASE_ANON_KEY`

Use the Supabase publishable/anon key only. **Never place the Supabase service-role or secret key in Streamlit secrets, source control, or client-side code.** Database policies and RPC authorization are responsible for access control.

Generate `cookie_secret` with `python -c "import secrets; print(secrets.token_urlsafe(48))"` and add it directly to Streamlit Cloud → App settings → Secrets. Keep it private and stable; do not commit it or paste it into chat. The app encrypts the Supabase access/refresh token pair before storing it in the browser cookie. The cookie is marked Secure and SameSite=Lax; the cookie component does not provide HttpOnly, so this is encrypted client-readable storage rather than an HttpOnly server session. Changing the secret invalidates saved browser sessions.

#### Streamlit Community Cloud keep-alive

The GitHub Actions workflow at `.github/workflows/streamlit-keepalive.yml` opens the deployed app with headless Chromium every six hours (UTC). It runs the app's JavaScript, clicks Streamlit's wake-up button when shown, and requires a Streamlit application WebSocket connection before reporting success. It can also be started manually from the repository's Actions tab using **Streamlit keep-alive → Run workflow**.

The target is `https://stokivo-platform.streamlit.app/`. The browser check is implemented in `scripts/streamlit_keepalive.py`; it does not need Supabase credentials or any GitHub secrets. This workflow is a best-effort availability measure, not a guarantee against Streamlit platform sleep or hosting limits.

## Database migrations

Apply the migrations to the intended Supabase project in order:

1. `database/migrations/001_initial_schema.sql` — multi-tenant schema, roles, RLS foundation and profile trigger.
2. `database/migrations/002_authenticated_workflows.sql` — authenticated business creation, stock adjustment and transactional POS checkout.
3. `database/migrations/003_atomic_product_stock.sql` — atomic product creation with opening stock and audited stock adjustment.\n4. `database/migrations/004_employee_management.sql` — one-time employee invitations, invitation acceptance, role administration and owner-only branch management.\n5. `database/migrations/005_platform_admin_flag.sql` — protected platform administrator flag on profiles.\n6. `database/migrations/006_platform_admin_analytics.sql` — read-only, platform-admin-checked analytics RPCs for global overview, organizations, users, organization details and audit activity.

The migrations are SQL source files in this repository. Applying a migration to one Supabase project does not automatically apply it to another project.

## Deploy to Streamlit Community Cloud

1. Push the intended code to the `main` branch.
2. Create/select the app at [Streamlit Community Cloud](https://share.streamlit.io/).
3. Select repository `GmdDev074/stokivo-platform`.
4. Select branch `main`.
5. Set the main file path to `app.py`.
6. Add the Supabase secrets shown above in the app's Settings → Secrets.
7. Configure Supabase Auth email confirmation and the deployed app URL under the project's Auth URL configuration / redirect allow list.
8. Deploy and verify sign-up, sign-in and business creation.

See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for deployment notes.

## Team roles and access

- **Owner:** full business administration, branch creation/editing, employee invitations, manager/cashier role assignment, and employee activation/deactivation.
- **Manager:** operational management and employee invitations; can invite and manage cashier accounts only. Cannot create branches, grant manager/owner access, or modify owner membership.
- **Cashier:** point-of-sale checkout and read access needed for sales; cannot manage products/stock, expenses, employees, branches, or workspace settings. Cashier checkout does not expose discount/tax overrides.
- Employees sign up with their own email/password account. An owner or manager creates a one-time invitation for that exact email; the employee confirms their email when required and enters the invitation code while signed in.
- Invitation tokens are stored as SHA-256 hashes in the database, expire after seven days, are single-use, and are bound to the invited email.
- Employee role changes and access deactivation/reactivation are audited. The owner role cannot be assigned or modified through employee management.
- No service-role key or Supabase Auth Admin SDK is used to create employee accounts.

## Security model and important limitations

- Tenant-owned records carry a `business_id` and are protected by PostgreSQL RLS.
- Business membership and role are checked in the database; a UI selection is not an authorization boundary.
- Privileged database functions use `SECURITY DEFINER`, a fixed search path and explicit authenticated-user/role checks.
- Product creation and opening-stock recording are performed atomically.
- Stock changes create movement and audit records.
- POS checkout validates current product and stock data in PostgreSQL, locks inventory rows, writes sale/line items, decrements inventory, records stock movements and audit logs in one transaction.
- Checkout uses an idempotency key to protect against duplicate submissions.
- The Streamlit app must not use a service-role key.

**Not yet complete / not yet verified as production-ready:**
- End-to-end testing against real accounts, including email confirmation and browser-refresh / multi-tab session persistence.
- Cross-tenant RLS testing with multiple unrelated accounts and businesses.
- Full permission matrix testing for owner, manager and cashier.
- End-to-end employee invitation/acceptance testing with confirmed email accounts.\n- End-to-end platform administrator testing with a designated admin and a non-admin account.
- Complete supplier and purchase-order workflows.
- Password reset, account deletion, rate limiting and operational abuse controls.
- Production backup/restore exercise, monitoring and incident procedures.
- Independent security review of all policies and privileged functions.
- Concurrent checkout and stock-adjustment tests under realistic load.

Review [docs/SECURITY.md](docs/SECURITY.md) before handling real customer or financial data. Do not consider a successful deployment or database migration to be a substitute for these tests.

## Repository structure

```text
.
├── app.py
├── requirements.txt
├── src/stokivo/
│   ├── config.py
│   ├── pages/
│   ├── repositories/
│   ├── services/
│   └── ui/
├── database/migrations/
├── docs/
├── tests/
├── .streamlit/
└── .github/workflows/
```

## Development and CI

The repository includes a GitHub Actions CI workflow for dependency installation, Ruff linting and pytest. Keep development-only tools separate from runtime dependencies where practical, and run the checks locally before pushing.

## Product principles

1. PostgreSQL is the source of truth; Streamlit session state is transient.
2. Business membership and RLS—not hidden UI controls—enforce tenant boundaries.
3. Branch-specific stock is tracked independently.
4. Stock movement and audit records explain inventory changes.
5. A sale and its inventory effects must commit atomically.
6. Secrets never belong in source control.
7. UI, business logic and persistence remain separated.
8. Incomplete workflows must be clearly identified rather than presented as production-ready.
