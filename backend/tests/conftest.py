"""
conftest.py
-----------
pytest runs this file automatically before any test.
config.py crashes if the Supabase settings are missing, so we fill in
fake ones here. The tests never actually talk to Supabase.
"""

import os

os.environ.setdefault("SUPABASE_URL", "https://example.supabase.co")
os.environ.setdefault("SUPABASE_SECRET_KEY", "test-key")
