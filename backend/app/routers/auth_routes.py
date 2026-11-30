"""
routers/auth_routes.py
----------------------
The API endpoints for accounts.

  POST /api/auth/signup  -> make a new account (and log in right away)
  POST /api/auth/login   -> check username + password, get a token
  POST /api/auth/logout  -> delete the token
  GET  /api/auth/me      -> who am I? (used to check if a saved token still works)
"""

from fastapi import APIRouter, Depends, status

from ..accounts import session_store, user_store
from ..auth import CurrentUser, get_current_user
from ..schemas import AuthResponse, Credentials, UserInfo

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/signup", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def signup(body: Credentials):
    """Creates the account in users.json, then logs the new user in."""
    user = user_store.create_user(body.username, body.password)
    token = session_store.create_session(user)
    return {"token": token, "user": user}


@router.post("/login", response_model=AuthResponse)
def login(body: Credentials):
    """Checks the username + password against users.json. Gives back a token if they match."""
    user = user_store.check_login(body.username, body.password)
    token = session_store.create_session(user)
    return {"token": token, "user": user}


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(user: CurrentUser = Depends(get_current_user)):
    """Deletes this token so it can't be used again."""
    session_store.delete_session(user.token)


@router.get("/me", response_model=UserInfo)
def who_am_i(user: CurrentUser = Depends(get_current_user)):
    """Returns the logged-in user's info."""
    return {"id": user.id, "username": user.username}
