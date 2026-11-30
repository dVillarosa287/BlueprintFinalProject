"""
auth.py
-------
Figures out WHO is making a request.

How login works in our app (start to finish):
  1. The user signs up or logs in on the website with a username + password.
  2. routers/auth_routes.py checks the password against users.json and
     gives back a random token (saved in sessions.json).
  3. The website sends that token with every request in the header:
         Authorization: Bearer <token>
  4. get_current_user() below looks the token up. If it's missing,
     made up, or expired -> 401 error.

FastAPI "dependencies" (the Depends(...) stuff) let any route just ask
for the current user instead of repeating this code everywhere.
"""

from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from .accounts.session_store import get_session_user

# auto_error=False so WE control the error message instead of FastAPI's default
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class CurrentUser:
    """Small object holding the info we need about the logged-in user."""
    id: str
    username: str
    token: str


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> CurrentUser:
    """Reads the Bearer token from the request and checks it in sessions.json."""
    if credentials is None or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="You need to be logged in.")

    token = credentials.credentials
    user = get_session_user(token)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Your session is invalid or expired. Please log in again.",
        )

    return CurrentUser(id=user["id"], username=user["username"], token=token)
