"""
accounts/user_store.py
----------------------
Saves accounts in users.json and checks logins against it.

What the file looks like:
{
  "alice": {
    "id": "6f1c...-uuid",
    "username": "alice",
    "password_hash": "pbkdf2_sha256$200000$<salt>$<hash>",
    "created_at": "2026-11-29T20:15:00+00:00"
  }
}

Each user gets a random "id" (a UUID). That id is what we save in the
Supabase reports table as user_id, so reports belong to the right person.
"""

import re
import uuid
from datetime import datetime, timezone

from ..config import settings
from .json_file import JsonFile
from .passwords import hash_password, verify_password

# 3-30 characters: letters, numbers and underscores only
USERNAME_PATTERN = re.compile(r"^[a-z0-9_]{3,30}$")
MIN_PASSWORD_LENGTH = 8

users_file = JsonFile(settings.data_dir / "users.json")


class AccountError(Exception):
    """Raised for sign-up/login problems (username taken, wrong password, etc.).
    main.py turns these into a 400 or 401 error for the user."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def normalize_username(username: str) -> str:
    """Makes usernames case-insensitive, so 'Alice' and 'alice' are the same account."""
    return username.strip().lower()


def create_user(username: str, password: str) -> dict:
    """
    Signs up a new user: checks the username and password are OK,
    hashes the password, and adds them to users.json.
    Returns the new user's public info (never the hash).
    """
    username = normalize_username(username)

    if not USERNAME_PATTERN.match(username):
        raise AccountError("Username must be 3-30 characters: letters, numbers, or _.")
    if len(password) < MIN_PASSWORD_LENGTH:
        raise AccountError(f"Password must be at least {MIN_PASSWORD_LENGTH} characters.")

    # the lock makes sure two people can't grab the same username at the same time
    with users_file.lock:
        users = users_file.read()
        if username in users:
            raise AccountError("That username is already taken.")

        users[username] = {
            "id": str(uuid.uuid4()),
            "username": username,
            "password_hash": hash_password(password),
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        users_file.write(users)

    return public_user(users[username])


def check_login(username: str, password: str) -> dict:
    """
    Login check: is this username in the file, and does the password match?
    We give the SAME error for "no such user" and "wrong password" so
    nobody can use the login form to find out which usernames exist.
    """
    username = normalize_username(username)
    user = users_file.read().get(username)

    if user is None or not verify_password(password, user["password_hash"]):
        raise AccountError("Incorrect username or password.", status_code=401)

    return public_user(user)


def public_user(user: dict) -> dict:
    """Returns only the safe fields of a user (leaves out password_hash)."""
    return {"id": user["id"], "username": user["username"]}
