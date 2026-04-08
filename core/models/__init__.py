"""
core/models
-----------
Public surface of the core data layer.

Import from here in other apps:

    from core.models import User, UserRole, BaseAuditModel, BaseWorkflowModel, AuditLog
"""

from core.models.user import User, UserManager, UserRole
from core.models.base import BaseAuditModel, BaseWorkflowModel
from core.models.audit_log import AuditLog

__all__ = [
    "User",
    "UserManager",
    "UserRole",
    "BaseAuditModel",
    "BaseWorkflowModel",
    "AuditLog",
]
