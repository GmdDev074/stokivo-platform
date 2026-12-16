# Deployment

## Streamlit Community Cloud
1. Create an app at https://share.streamlit.io/.
2. Select repository GmdDev074/stokivo-platform, branch main, entry point app.py.
3. Add secrets in Advanced settings:

    [supabase]
    url = "https://YOUR_PROJECT.supabase.co"
    anon_key = "YOUR_SUPABASE_ANON_KEY"

4. Deploy and verify the app.

## Operations
- Community Cloud is suitable for an MVP and public preview, not durable local database storage.
- Supabase is the persistent source of truth.
- Configure backups for the selected Supabase plan.
- Set allowed redirect URLs in Supabase Auth before enabling email auth.
- Keep production and test Supabase projects separate.
- Never use sample data for real sales or financial statements.
