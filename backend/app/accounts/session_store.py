"""
accounts/session_store.py
-------------------------
Remembers who is logged in, using sessions.json.

Why do we need this? If we didn't have sessions, the browser would have
to send the username + password with EVERY request. Instead:
  1. you log in once with your password
  2. we make a long random "token" and save {token -> your user} here
  3. the browser sends that token with each request
  4. we look the token up to know who you are
Logging out deletes the token. Tokens also expire after a few days.

What the file looks like:
{
  "kQ3x...random...": {"user_id": "...", "username": "alice", "expires_at": "2026-12-06T..."}
}
"""

import secrets
from datetime import datetime, timedelta, timezone

from ..config import settings
from .json_file import JsonFile

sessions_file = JsonFile(settings.data_dir / "sessions.json")


def _now() -> datetime:
    """Current time in UTC (so it's the same no matter where the server is)."""
    return datetime.now(timezone.utc)


def create_session(user: dict) -> str:
    """Makes a new login token for a user and saves it. Returns the token."""
    token = secrets.token_urlsafe(32)  # 32 random bytes = basically impossible to guess
    expires_at = _now() + timedelta(days=settings.session_days)

    with sessions_file.lock:
        sessions = _remove_expired(sessions_file.read())
        sessions[token] = {
            "user_id": user["id"],
            "username": user["username"],
            "expires_at": expires_at.isoformat(),
        }
        sessions_file.write(sessions)

    return token


def get_session_user(token: str) -> dict | None:
    """Looks up a token. Returns {"id", "username"} if it's valid, or None
    if the token doesn't exist or has expired."""
    session = sessions_file.read().get(token)
    if session is None:
        return None
    if datetime.fromisoformat(session["expires_at"]) < _now():
        return None
    return {"id": session["user_id"], "username": session["username"]}


def delete_session(token: str) -> None:
    """Logs a token out by removing it from the file."""
    with sessions_file.lock:
        sessions = sessions_file.read()
        if sessions.pop(token, None) is not None:
            sessions_file.write(sessions)


def _remove_expired(sessions: dict) -> dict:
    """Cleans out old tokens so the file doesn't grow forever.
    We run this every time someone logs in."""
    now = _now()
    return {
        token: info
        for token, info in sessions.items()
        if datetime.fromisoformat(info["expires_at"]) > now
    }
