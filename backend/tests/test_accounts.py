"""
test_accounts.py
----------------
Tests for the username/password system (accounts/ folder).

Each test points users.json and sessions.json at a temporary folder,
so running the tests never touches the real accounts.

Run with:   ./run.sh test
"""

import json

import pytest

from app.accounts import session_store, user_store
from app.accounts.json_file import JsonFile
from app.accounts.passwords import hash_password, verify_password


@pytest.fixture(autouse=True)
def temp_files(tmp_path, monkeypatch):
    """Runs before every test: swaps the real JSON files for temporary ones."""
    monkeypatch.setattr(user_store, "users_file", JsonFile(tmp_path / "users.json"))
    monkeypatch.setattr(session_store, "sessions_file", JsonFile(tmp_path / "sessions.json"))
    return tmp_path


def test_password_hash_round_trip():
    """The right password matches its hash, a wrong one doesn't."""
    stored = hash_password("correct horse")
    assert verify_password("correct horse", stored)
    assert not verify_password("wrong horse", stored)


def test_same_password_gets_different_hashes():
    """Thanks to the random salt, two users with the same password get different hashes."""
    assert hash_password("samepassword") != hash_password("samepassword")


def test_signup_saves_hash_not_password(temp_files):
    """The real password must never show up in users.json."""
    user_store.create_user("Alice", "supersecret123")
    file_text = (temp_files / "users.json").read_text()

    assert "supersecret123" not in file_text
    assert "alice" in json.loads(file_text)  # usernames are saved lowercase


def test_login_works_and_is_case_insensitive():
    """You can log in with 'ALICE' after signing up as 'alice'."""
    created = user_store.create_user("alice", "supersecret123")
    logged_in = user_store.check_login("ALICE", "supersecret123")
    assert logged_in["id"] == created["id"]


def test_wrong_password_and_unknown_user_give_same_error():
    """Both cases say the same thing so nobody can find out which usernames exist."""
    user_store.create_user("alice", "supersecret123")

    with pytest.raises(user_store.AccountError) as wrong_password:
        user_store.check_login("alice", "nope-nope-nope")
    with pytest.raises(user_store.AccountError) as no_user:
        user_store.check_login("bob", "nope-nope-nope")

    assert str(wrong_password.value) == str(no_user.value)
    assert wrong_password.value.status_code == 401


def test_duplicate_username_rejected():
    user_store.create_user("alice", "supersecret123")
    with pytest.raises(user_store.AccountError, match="taken"):
        user_store.create_user("Alice", "anotherpassword")


@pytest.mark.parametrize("username, password", [
    ("ab", "longenough"),             # username too short
    ("has space", "longenough"),      # invalid character
    ("goodname", "short"),            # password too short
])
def test_bad_signups_rejected(username, password):
    with pytest.raises(user_store.AccountError):
        user_store.create_user(username, password)


def test_session_create_lookup_and_logout():
    """A token works after login and stops working after logout."""
    user = user_store.create_user("alice", "supersecret123")
    token = session_store.create_session(user)

    assert session_store.get_session_user(token) == {"id": user["id"], "username": "alice"}

    session_store.delete_session(token)
    assert session_store.get_session_user(token) is None


def test_made_up_token_is_rejected():
    assert session_store.get_session_user("not-a-real-token") is None
