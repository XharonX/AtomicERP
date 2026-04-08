"""
core/models/user.py
-------------------
Custom User model for Atomic ERP.

Design decisions
~~~~~~~~~~~~~~~~
* Replaces the built-in auth.User via AUTH_USER_MODEL = 'core.User'.
* Uses ``email`` as the unique identifier / username field.
* Stores the ERP role in a plain CharField backed by TextChoices so it is
  queryable without a JOIN, while ``extra_permissions`` (JSONField) allows
  fine-grained per-user overrides without schema migrations.
* Avatar / profile fields kept lightweight — real file storage is wired at
  the deployment level (e.g. django-storages + S3).
"""

from __future__ import annotations

import uuid

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models


# ---------------------------------------------------------------------------
# Role vocabulary
# ---------------------------------------------------------------------------

class UserRole(models.TextChoices):
    ADMIN       = "admin",     "Administrator"
    SALES       = "sales",     "Sales Representative"
    PURCHASE    = "purchase",  "Purchasing Officer"
    INVENTORY   = "inventory", "Inventory Manager"
    ACCOUNTANT  = "account",   "Accountant"
    VIEWER      = "viewer",    "Read-Only Viewer"


# ---------------------------------------------------------------------------
# Manager
# ---------------------------------------------------------------------------

class UserManager(BaseUserManager["User"]):
    """Custom manager that uses email as the unique identifier."""

    def _create_user(self, email: str, password: str | None, **extra_fields):
        if not email:
            raise ValueError("The Email field must be set.")
        email = self.normalize_email(email)
        user: User = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("is_staff", False)
        extra_fields.setdefault("is_superuser", False)
        extra_fields.setdefault("role", UserRole.VIEWER)
        return self._create_user(email, password, **extra_fields)

    def create_superuser(self, email: str, password: str | None = None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        extra_fields.setdefault("role", UserRole.ADMIN)

        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")

        return self._create_user(email, password, **extra_fields)


# ---------------------------------------------------------------------------
# Model
# ---------------------------------------------------------------------------

class User(AbstractBaseUser, PermissionsMixin):
    """
    ERP-aware user.

    Fields
    ------
    id              UUID primary key — safe for API exposure, no enumeration risk.
    email           Login identifier (unique).
    full_name       Display name shown in the UI.
    role            Primary ERP role driving the ViewRegistry on the frontend.
    extra_permissions
                    JSON bag for one-off overrides, e.g.
                    {"can_approve_po": true, "max_discount_pct": 15}
                    Avoids schema migrations for minor permission tweaks.
    is_active / is_staff
                    Standard Django flags.
    date_joined     Set once at creation; never mutated.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    email     = models.EmailField(unique=True, db_index=True)
    full_name = models.CharField(max_length=255, blank=True)

    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.VIEWER,
        db_index=True,
    )

    extra_permissions = models.JSONField(
        default=dict,
        blank=True,
        help_text=(
            "Key/value bag for granular permission overrides. "
            "Example: {\"can_approve_po\": true, \"max_discount_pct\": 15}"
        ),
    )

    is_active  = models.BooleanField(default=True)
    is_staff   = models.BooleanField(default=False)
    date_joined = models.DateTimeField(auto_now_add=True)

    objects = UserManager()

    USERNAME_FIELD  = "email"
    REQUIRED_FIELDS = ["full_name"]

    class Meta:
        verbose_name      = "User"
        verbose_name_plural = "Users"
        ordering          = ["full_name", "email"]

    def __str__(self) -> str:
        return f"{self.full_name} <{self.email}> [{self.role}]"

    # ------------------------------------------------------------------
    # Helpers used by the frontend ViewRegistry / permission checks
    # ------------------------------------------------------------------

    def has_extra_permission(self, key: str) -> bool:
        """Return the boolean value of an extra permission key, default False."""
        return bool(self.extra_permissions.get(key, False))

    def get_extra_value(self, key: str, default=None):
        """Return the raw value of an extra permission key."""
        return self.extra_permissions.get(key, default)
