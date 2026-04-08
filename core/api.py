"""
core/api.py
-----------
Authentication endpoints: login, logout, and current-user profile.
Uses Django's session auth (backed by django_auth on the root NinjaAPI).
"""

from __future__ import annotations

from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from ninja import Router, Schema
from ninja.errors import HttpError

from core.models import User

router = Router()


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class LoginIn(Schema):
    email:    str
    password: str


class UserOut(Schema):
    id:         str
    email:      str
    full_name:  str
    role:       str
    is_staff:   bool

    @staticmethod
    def from_orm(user: User) -> "UserOut":
        return UserOut(
            id=str(user.id),
            email=user.email,
            full_name=user.full_name,
            role=user.role,
            is_staff=user.is_staff,
        )


class MessageOut(Schema):
    detail: str


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/login", response=UserOut, auth=None, summary="Session login")
def api_login(request, payload: LoginIn):
    """Authenticate with email + password; returns the user profile on success."""
    user = authenticate(request, username=payload.email, password=payload.password)
    if user is None:
        raise HttpError(401, "Invalid credentials.")
    if not user.is_active:
        raise HttpError(403, "Account is disabled.")
    login(request, user)
    get_token(request)  # ensure CSRF cookie is set
    return UserOut.from_orm(user)


@router.post("/logout", response=MessageOut, summary="Session logout")
def api_logout(request):
    logout(request)
    return MessageOut(detail="Logged out.")


@router.get("/me", response=UserOut, summary="Current user profile")
def api_me(request):
    return UserOut.from_orm(request.auth)
