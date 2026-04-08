"""
core/models/audit_log.py
------------------------
Immutable audit trail for every workflow transition and manual change.

Design notes
~~~~~~~~~~~~
* Uses ``GenericForeignKey`` so any document model (SaleOrder, PurchaseOrder,
  StockMove, …) can point to the same audit table without foreign-key coupling.
* The record is intentionally append-only: no ``updated_at``, no ``save()``
  override that modifies existing rows.
* ``detail`` is a plain text field for human-readable context; ``metadata``
  is a JSON bag for machine-readable snapshots (e.g., a diff of changed fields).
"""

from __future__ import annotations

from django.conf import settings
from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models

import uuid


class AuditLog(models.Model):
    """
    Append-only audit record.

    Every ``BaseWorkflowModel.transition()`` call writes exactly one row.
    Manual field changes can also be logged by calling ``AuditLog.log_change()``.
    """

    class Action(models.TextChoices):
        TRANSITION = "transition", "State Transition"
        CREATE     = "create",     "Document Created"
        UPDATE     = "update",     "Field Updated"
        DELETE     = "delete",     "Document Deleted"
        LOGIN      = "login",      "User Login"
        EXPORT     = "export",     "Data Export"

    # ------------------------------------------------------------------
    # Primary key
    # ------------------------------------------------------------------
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # ------------------------------------------------------------------
    # Generic relation — points to any document model
    # ------------------------------------------------------------------
    content_type   = models.ForeignKey(
        ContentType,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        db_index=True,
    )
    object_id      = models.UUIDField(null=True, blank=True, db_index=True)
    content_object = GenericForeignKey("content_type", "object_id")

    # ------------------------------------------------------------------
    # Who / when / what
    # ------------------------------------------------------------------
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="audit_logs",
        db_index=True,
    )
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    action = models.CharField(max_length=20, choices=Action.choices, db_index=True)

    # Workflow-specific columns (blank for non-transition actions)
    from_state = models.CharField(max_length=50, blank=True)
    to_state   = models.CharField(max_length=50, blank=True)

    # Human-readable context
    detail = models.TextField(blank=True)

    # Machine-readable diff / snapshot
    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="JSON diff or snapshot of changed fields.",
    )

    class Meta:
        ordering = ["-timestamp"]
        indexes  = [
            # Efficiently fetch all logs for a specific document
            models.Index(fields=["content_type", "object_id", "-timestamp"]),
            # Fetch all actions by a specific user
            models.Index(fields=["actor", "-timestamp"]),
        ]
        verbose_name      = "Audit Log"
        verbose_name_plural = "Audit Logs"

    def __str__(self) -> str:
        return (
            f"[{self.timestamp:%Y-%m-%d %H:%M}] "
            f"{self.actor} → {self.action} "
            f"({self.from_state or '-'} → {self.to_state or '-'})"
        )

    # ------------------------------------------------------------------
    # Convenience factory — call from non-workflow code paths
    # ------------------------------------------------------------------

    @classmethod
    def log_change(cls, instance, actor, action: "AuditLog.Action" = Action.UPDATE,
        detail: str = "", metadata: dict | None = None) -> "AuditLog":
        """
        Create an audit log entry for a manual field change or other action.

        Usage::

            AuditLog.log_change(
                instance=my_order,
                actor=request.user,
                action=AuditLog.Action.UPDATE,
                detail="Discount changed from 5% to 10%",
                metadata={"discount_pct": {"old": 5, "new": 10}},
            )
        """
        return cls.objects.create(
            content_object=instance,
            actor=actor,
            action=action,
            detail=detail,
            metadata=metadata or {},
        )
