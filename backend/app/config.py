"""
config.py
---------
Reads our secret settings from the .env file so we never hard-code keys
in the code (and accidentally push them to GitHub).

Every other file imports `settings` from here instead of reading
environment variables directly, so there's only ONE place to change things.
"""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# looks for a file called .env in the backend folder and loads it
load_dotenv()

# the backend/ folder (this file is backend/app/config.py, so go up two levels)
BACKEND_DIR = Path(__file__).resolve().parent.parent


def _require(name: str) -> str:
    """Gets an environment variable, or crashes with a helpful message
    if it's missing (better to fail right away than get a weird error later)."""
    value = os.getenv(name)
    if not value:
        raise RuntimeError(
            f"Missing environment variable '{name}'. "
            f"Run ./run.sh keys (or copy backend/.env.example to backend/.env and fill it in)."
        )
    return value


def _clean_supabase_url(url: str) -> str:
    """
    The Supabase dashboard shows the URL in a few forms, like
        https://abc.supabase.co/rest/v1/
    but the supabase library adds "/rest/v1" by itself. If we keep it, every
    request goes to /rest/v1/rest/v1/... and Supabase answers with error
    PGRST125 "Invalid path specified in request URL". So we cut it off here.
    """
    url = url.strip().rstrip("/")
    if url.endswith("/rest/v1"):
        url = url[: -len("/rest/v1")]
    return url


@dataclass(frozen=True)
class Settings:
    """All of our app settings in one object. frozen=True means nobody
    can accidentally change them while the app is running."""
    supabase_url: str
    supabase_secret_key: str
    frontend_url: str
    default_benchmark: str
    data_dir: Path      # where users.json and sessions.json are saved
    session_days: int   # how long you stay logged in


settings = Settings(
    supabase_url=_clean_supabase_url(_require("SUPABASE_URL")),
    # This is the SECRET (service_role) key. It can read every row, so it must
    # only ever live here on the backend - never in the frontend or on GitHub.
    # Our code makes up for that by always filtering reports by user_id.
    supabase_secret_key=_require("SUPABASE_SECRET_KEY"),
    frontend_url=os.getenv("FRONTEND_URL", "http://localhost:3000"),
    default_benchmark=os.getenv("DEFAULT_BENCHMARK", "SPY"),
    data_dir=Path(os.getenv("DATA_DIR", BACKEND_DIR / "data")),
    session_days=int(os.getenv("SESSION_DAYS", "7")),
)
