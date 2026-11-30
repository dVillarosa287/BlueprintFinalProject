"""
database.py
-----------
Creates the Supabase client we use to talk to Postgres.

How security works now that we have our own logins:
  - The frontend NEVER talks to Supabase. Only this backend does.
  - The backend uses the secret key, which skips Row Level Security.
  - RLS is turned on with no policies (see 002_row_level_security.sql),
    so the public anon key can't read anything at all.
  - Because the secret key can see every row, report_service.py ALWAYS
    adds .eq("user_id", ...) so users only ever get their own reports.
"""

from supabase import Client, create_client

from .config import settings

# one shared client for the whole app
_client: Client = create_client(settings.supabase_url, settings.supabase_secret_key)


def get_db() -> Client:
    """Returns the Supabase client. Routes get it with Depends(get_db)."""
    return _client
