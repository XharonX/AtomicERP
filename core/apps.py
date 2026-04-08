"""
core/apps.py
------------
AppConfig for the Atomic ERP core application.
"""

from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name  = "core"
    label = "core"
    verbose_name = "Atomic ERP — Core"

    def ready(self):
        # Import signals so they register with Django's signal dispatcher.
        import core.signals  # noqa: F401
