# Development guide

## Requirements
- Python 3.11+
- Supabase project (optional for demo mode)

## Local setup
Create and activate a Python virtual environment, then run:

    pip install -r requirements.txt
    streamlit run app.py

Windows activation: .venv\Scripts\activate
macOS/Linux activation: source .venv/bin/activate

## Supabase setup
1. Create a Supabase project.
2. Apply database/migrations/001_initial_schema.sql in the SQL editor.
3. Copy .streamlit/secrets.toml.example to .streamlit/secrets.toml.
4. Set the project URL and anon key.
5. Never put a service-role key in this app.

For deployment, add the same values to Streamlit Community Cloud Secrets.

## Code organization
- src/stokivo/pages: page layouts and interactions.
- src/stokivo/ui: shared visual components and CSS.
- src/stokivo/services: integrations and application services.
- src/stokivo/repositories: database access.
- src/stokivo/data: illustrative sample data.
- database/migrations: ordered SQL changes.
- docs: architecture, security and operations notes.

Keep pages thin. Put business rules in services and persistence in repositories.
