"""
core/exceptions.py
------------------
Exception hierarchy for the Atomic ERP workflow engine.

All domain exceptions inherit from AtomicERPException so callers can
catch either the base class or a specific subclass.
"""


class AtomicERPException(Exception):
    """Root exception for all Atomic ERP domain errors."""


# ---------------------------------------------------------------------------
# Workflow / State-machine exceptions
# ---------------------------------------------------------------------------

class WorkflowException(AtomicERPException):
    """Raised when a state-machine transition is invalid or blocked."""

    def __init__(self, message: str, current_state: str = "", target_state: str = ""):
        self.current_state = current_state
        self.target_state = target_state
        super().__init__(message)


class InvalidTransitionError(WorkflowException):
    """The requested transition does not exist in the transition map."""


class TransitionPermissionError(WorkflowException):
    """The current user does not have permission to perform this transition."""


class TransitionConditionError(WorkflowException):
    """A guard condition (pre-condition) for the transition was not satisfied."""


# ---------------------------------------------------------------------------
# Business-logic exceptions
# ---------------------------------------------------------------------------

class InsufficientStockError(AtomicERPException):
    """Raised when a stock movement would push quantity below zero."""


class DocumentLockError(AtomicERPException):
    """Raised when a confirmed/locked document is edited without cancel first."""
