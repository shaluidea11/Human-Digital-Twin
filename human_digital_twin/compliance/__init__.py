"""
Compliance Package.

HIPAA/FDA compliance scaffolding.
"""
from .scaffolding import (
    AuditLogEntry,
    AuditEventType,
    AuditSeverity,
    RetentionPolicy,
    DATA_RETENTION_POLICIES,
    AdverseEventReport,
    get_compliance_summary
)

__all__ = [
    "AuditLogEntry",
    "AuditEventType", 
    "AuditSeverity",
    "RetentionPolicy",
    "DATA_RETENTION_POLICIES",
    "AdverseEventReport",
    "get_compliance_summary"
]
