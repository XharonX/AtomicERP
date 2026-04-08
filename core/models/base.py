"""
core/models/base.py
-------------------
Abstract base classes shared by every ERP document model.

Hierarchy
~~~~~~~~~

    BaseAuditModel          (timestamps + created_by / updated_by)
        └── BaseWorkflowModel   (state machine + atomic transitions + audit trail)

Design notes
~~~~~~~~~~~~
* ``BaseAuditModel`` is kept intentionally thin — it adds only the four
  audit columns every table benefits from.
* ``BaseWorkflowModel`` owns the state machine.  Subclasses declare:
      WORKFLOW_TRANSITIONS: dict[str, list[str]]  — adjacency list
      INITIAL_STATE: str
  The ``transition()`` method wraps everything in ``transaction.atomic()``
  and writes an ``AuditLog`` entry on success, rolling back the whole
  unit of work (including any stock movements or GL entries the caller
  might have already performed inside the same block) if anything fails.
* ``metadata`` (JSONField) is the migration-light escape hatch — store
  document-specific volatile data here rather than adding columns.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from core.exceptions import InvalidTransitionError, TransitionConditionError

if TYPE_CHECKING:
    from core.models.audit_log import AuditLog


# ---------------------------------------------------------------------------
# BaseAuditModel
# ---------------------------------------------------------------------------

class BaseAuditModel(models.Model):
    """
    Abstract mixin that adds four audit columns to any concrete model.

    Columns
    -------
    id          UUID PK — consistent with the User model.
    created_at  Set once on INSERT; never changed.
    updated_at  Updated on every SAVE.
    created_by  FK → settings.AUTH_USER_MODEL (nullable for system-generated rows).
    updated_by  Same — last user who touched the record.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="%(app_label)s_%(class)s_created",
        db_index=True,
    )
    updated_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="%(app_label)s_%(class)s_updated",
    )

    class Meta:
        abstract = True
        ordering = ["-created_at"]


# ---------------------------------------------------------------------------
# BaseWorkflowModel
# ---------------------------------------------------------------------------

class BaseWorkflowModel(BaseAuditModel):
    """
    Abstract base for all ERP documents that follow a lifecycle.

    Subclass contract
    -----------------
    Required class attributes:

        INITIAL_STATE = "draft"

        WORKFLOW_TRANSITIONS: dict[str, list[str]] = {
            "draft":     ["confirmed"],
            "confirmed": ["shipped", "canceled"],
            "shipped":   ["invoiced"],
            "invoiced":  [],
            "canceled": [],
        }

    Optional hook methods (override to add pre/post logic):

        def _pre_transition(self, from_state, to_state, user, **kwargs) -> None:
            \"\"\"Raise TransitionConditionError to abort the transition.\"\"\"

        def _post_transition(self, from_state, to_state, user, **kwargs) -> None:
            \"\"\"Side-effects guaranteed to run inside the same atomic block.\"\"\"

    Columns
    -------
    state       Current workflow state.
    metadata    JSON bag for doc-specific volatile data (migration-light).
    notes       Free-text field visible in the UI timeline.
    """

    # Subclasses must override these two.
    INITIAL_STATE: str = "draft"
    WORKFLOW_TRANSITIONS: dict[str, list[str]] = {}

    # ------------------------------------------------------------------
    # Columns
    # ------------------------------------------------------------------

    state = models.CharField(
        max_length=50,
        db_index=True,
        # default is set dynamically in save() from INITIAL_STATE
    )

    metadata = models.JSONField(
        default=dict,
        blank=True,
        help_text="Migration-light bag for document-specific volatile attributes.",
    )

    notes = models.TextField(
        blank=True,
        help_text="Internal notes visible in the document timeline.",
    )

    class Meta:
        abstract = True

    # ------------------------------------------------------------------
    # Model lifecycle
    # ------------------------------------------------------------------

    def save(self, *args, **kwargs):
        if not self.state:
            self.state = self.INITIAL_STATE
        super().save(*args, **kwargs)

    # ------------------------------------------------------------------
    # State-machine helpers
    # ------------------------------------------------------------------

    @property
    def available_transitions(self) -> list[str]:
        """States reachable from the current state."""
        return self.WORKFLOW_TRANSITIONS.get(self.state, [])

    def can_transition_to(self, target_state: str) -> bool:
        return target_state in self.available_transitions

    # ------------------------------------------------------------------
    # Core transition method — the heart of the workflow engine
    # ------------------------------------------------------------------

    def transition(
        self,
        target_state: str,
        user,
        reason: str = "",
        **kwargs,
    ) -> "AuditLog":
        """
        Attempt a state transition wrapped in a single atomic block.

        Guarantees
        ----------
        * The state change + AuditLog write are committed together or
          rolled back together.  Any database work done inside
          ``_post_transition()`` is part of the same transaction.
        * Raises ``InvalidTransitionError`` before touching the DB if the
          target state is not reachable from the current state.
        * Raises ``TransitionConditionError`` (from ``_pre_transition``)
          if a guard condition fails — still no DB changes.

        Parameters
        ----------
        target_state : str
            The desired next state.
        user : settings.AUTH_USER_MODEL instance
            The actor performing the transition (written to AuditLog).
        reason : str
            Optional human-readable reason stored in AuditLog.detail.
        **kwargs
            Forwarded to _pre_transition and _post_transition hooks.

        Returns
        -------
        AuditLog
            The newly created audit log entry.
        """
        from core.models.audit_log import AuditLog  # local import avoids circular

        if not self.can_transition_to(target_state):
            raise InvalidTransitionError(
                f"Cannot transition '{self.state}' → '{target_state}' "
                f"on {self.__class__.__name__} (pk={self.pk}).",
                current_state=self.state,
                target_state=target_state,
            )

        from_state = self.state

        # Guard hook — may raise TransitionConditionError
        self._pre_transition(from_state, target_state, user, **kwargs)

        with transaction.atomic():
            self.state    = target_state
            self.updated_by = user
            self.updated_at = timezone.now()
            self.save(update_fields=["state", "updated_by", "updated_at"])

            # Side-effects (stock reservation, GL entries, etc.)
            self._post_transition(from_state, target_state, user, **kwargs)

            log = AuditLog.objects.create(
                content_object=self,
                actor=user,
                action=AuditLog.Action.TRANSITION,
                from_state=from_state,
                to_state=target_state,
                detail=reason or f"{from_state} → {target_state}",
            )

        return log

    # ------------------------------------------------------------------
    # Hook stubs — subclasses override as needed
    # ------------------------------------------------------------------

    def _pre_transition(self, from_state: str, to_state: str, user, **kwargs) -> None:
        """
        Guard hook called BEFORE the atomic block opens.
        Raise ``TransitionConditionError`` to abort.
        """

    def _post_transition(self, from_state: str, to_state: str, user, **kwargs) -> None:
        """
        Side-effect hook called INSIDE the atomic block, after state is saved.
        Any DB writes here are rolled back if an exception is raised.
        """
