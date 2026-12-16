# Security checklist

- Never commit .env or .streamlit/secrets.toml.
- Use the Supabase anon/publishable key and enforce authorization with RLS.
- Never expose the service-role key in the app or browser.
- Never trust business_id, branch_id, role or price submitted by a form without validating database state.
- Enforce tenant isolation in PostgreSQL policies.
- Validate quantity, price, discount, tax and currency precision server-side.
- Keep audit events for sensitive changes.
- Do not log passwords, access tokens, refresh tokens or payment details.

## Before real customer data
1. Complete signup, login, logout and session refresh.
2. Add owner-controlled employee invitations.
3. Test RLS with two unrelated businesses and every role.
4. Add rate limiting and abuse controls.
5. Configure backups and a recovery procedure.
6. Add privacy, retention and account deletion workflows.
7. Review SECURITY DEFINER functions, fixed search_path and execute grants.
8. Test cross-tenant denial and concurrent checkout.

The initial migration is a foundation, not a completed production security audit.
