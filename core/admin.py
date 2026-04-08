"""
core/admin.py
-------------
Django admin registrations for core models.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin
from django.utils.translation import gettext_lazy as _

from core.models import AuditLog, User


# ---------------------------------------------------------------------------
# User
# ---------------------------------------------------------------------------

@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    ordering       = ["email"]
    list_display   = ["email", "full_name", "role", "is_active", "is_staff", "date_joined"]
    list_filter    = ["role", "is_active", "is_staff"]
    search_fields  = ["email", "full_name"]
    readonly_fields = ["id", "date_joined", "last_login"]

    # Replace username-centric fieldsets with email-centric ones.
    fieldsets = (
        (None,              {"fields": ("id", "email", "password")}),
        (_("Personal"),     {"fields": ("full_name",)}),
        (_("ERP Role"),     {"fields": ("role", "extra_permissions")}),
        (_("Permissions"),  {"fields": ("is_active", "is_staff", "is_superuser",
                                        "groups", "user_permissions")}),
        (_("Timestamps"),   {"fields": ("date_joined", "last_login")}),
    )

    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "full_name", "role", "password1", "password2"),
        }),
    )


# ---------------------------------------------------------------------------
# AuditLog  (read-only)
# ---------------------------------------------------------------------------

@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    list_display   = ["timestamp", "actor", "action", "from_state", "to_state",
                      "content_type", "object_id"]
    list_filter    = ["action", "content_type"]
    search_fields  = ["actor__email", "detail", "object_id"]
    readonly_fields = [f.name for f in AuditLog._meta.get_fields()
                       if hasattr(f, "name")]
    ordering       = ["-timestamp"]

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
