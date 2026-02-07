"""
Audit Logger - Comprehensive audit trail for compliance and regulatory review.

Logs all:
- Simulations and what-if scenarios
- Recommendations made to users
- Self-prescription detections
- System decisions with explanations

Supports:
- Structured logging with provenance
- Consent tracking hooks
- Regulatory export format
"""
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
from pathlib import Path
import json
import uuid
import hashlib
import logging
import asyncio

logger = logging.getLogger(__name__)


# =============================================================================
# Audit Event Types
# =============================================================================

class AuditEventType(str, Enum):
    """Types of auditable events."""
    # Simulations
    SIMULATION_STARTED = "simulation_started"
    SIMULATION_COMPLETED = "simulation_completed"
    SIMULATION_FAILED = "simulation_failed"
    
    # Recommendations
    RECOMMENDATION_GENERATED = "recommendation_generated"
    RECOMMENDATION_VIEWED = "recommendation_viewed"
    RECOMMENDATION_ACTED = "recommendation_acted"
    RECOMMENDATION_DISMISSED = "recommendation_dismissed"
    
    # Self-Prescription
    SELF_PRESCRIPTION_DETECTED = "self_prescription_detected"
    SELF_PRESCRIPTION_WARNING_SHOWN = "self_prescription_warning_shown"
    SELF_PRESCRIPTION_ACKNOWLEDGED = "self_prescription_acknowledged"
    
    # Risk Assessment
    RISK_ASSESSMENT_PERFORMED = "risk_assessment_performed"
    RISK_ALERT_GENERATED = "risk_alert_generated"
    RISK_ALERT_DISMISSED = "risk_alert_dismissed"
    
    # Data Access
    DATA_ACCESSED = "data_accessed"
    DATA_MODIFIED = "data_modified"
    DATA_EXPORTED = "data_exported"
    
    # Consent
    CONSENT_GIVEN = "consent_given"
    CONSENT_WITHDRAWN = "consent_withdrawn"
    CONSENT_REQUIRED = "consent_required"
    
    # System
    GUARDRAIL_APPLIED = "guardrail_applied"
    EXPLANATION_GENERATED = "explanation_generated"
    API_REQUEST = "api_request"


class AuditSeverity(str, Enum):
    """Severity levels for audit events."""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


class ConsentStatus(str, Enum):
    """Consent status for data processing."""
    GRANTED = "granted"
    PENDING = "pending"
    DENIED = "denied"
    EXPIRED = "expired"
    NOT_REQUIRED = "not_required"


# =============================================================================
# Audit Event Schema
# =============================================================================

@dataclass
class AuditEvent:
    """
    Structured audit event for logging and compliance.
    
    Designed to be:
    - Immutable once created
    - Self-contained with all context
    - Exportable for regulatory review
    """
    # Identity
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    event_type: AuditEventType = AuditEventType.API_REQUEST
    severity: AuditSeverity = AuditSeverity.INFO
    
    # Timestamp
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    # Context
    patient_id: Optional[str] = None
    user_id: Optional[str] = None  # Could be patient, doctor, or system
    session_id: Optional[str] = None
    
    # Event details
    action: str = ""
    resource: str = ""
    resource_id: Optional[str] = None
    
    # Payload
    details: Dict[str, Any] = field(default_factory=dict)
    
    # Provenance
    source_system: str = "human_digital_twin"
    source_version: str = "1.0.0"
    source_component: str = ""
    
    # References
    explanation_id: Optional[str] = None  # Link to CausalExplanationTree
    related_events: List[str] = field(default_factory=list)  # IDs of related events
    
    # Consent tracking
    consent_status: ConsentStatus = ConsentStatus.NOT_REQUIRED
    consent_reference: Optional[str] = None
    
    # Integrity
    checksum: str = field(default="")
    
    def __post_init__(self):
        """Calculate checksum after initialization."""
        if not self.checksum:
            self.checksum = self._calculate_checksum()
    
    def _calculate_checksum(self) -> str:
        """Calculate integrity checksum for the event."""
        content = {
            "event_id": self.event_id,
            "event_type": self.event_type.value if isinstance(self.event_type, Enum) else self.event_type,
            "timestamp": self.timestamp.isoformat() if isinstance(self.timestamp, datetime) else self.timestamp,
            "patient_id": self.patient_id,
            "action": self.action,
            "details": self.details,
        }
        content_str = json.dumps(content, sort_keys=True, default=str)
        return hashlib.sha256(content_str.encode()).hexdigest()[:16]
    
    def verify_integrity(self) -> bool:
        """Verify the event has not been tampered with."""
        return self.checksum == self._calculate_checksum()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        result = asdict(self)
        result["event_type"] = self.event_type.value
        result["severity"] = self.severity.value
        result["consent_status"] = self.consent_status.value
        result["timestamp"] = self.timestamp.isoformat()
        return result
    
    def to_json_ld(self) -> Dict[str, Any]:
        """Convert to JSON-LD format for regulatory export."""
        return {
            "@context": {
                "@vocab": "https://schema.org/",
                "hdtp": "https://humandigitaltwin.org/ontology/",
                "audit": "https://humandigitaltwin.org/audit/"
            },
            "@type": "audit:AuditEvent",
            "@id": f"audit:event/{self.event_id}",
            "audit:eventType": self.event_type.value,
            "audit:severity": self.severity.value,
            "dateCreated": self.timestamp.isoformat(),
            "audit:patient": f"hdtp:patient/{self.patient_id}" if self.patient_id else None,
            "audit:action": self.action,
            "audit:resource": self.resource,
            "audit:details": self.details,
            "audit:provenance": {
                "source": self.source_system,
                "version": self.source_version,
                "component": self.source_component,
            },
            "audit:consent": {
                "status": self.consent_status.value,
                "reference": self.consent_reference,
            },
            "audit:integrity": {
                "checksum": self.checksum,
                "algorithm": "sha256",
            }
        }


# =============================================================================
# Consent Record
# =============================================================================

@dataclass
class ConsentRecord:
    """Record of user consent for data processing."""
    consent_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    patient_id: str = ""
    
    # Consent details
    purpose: str = ""  # What the consent is for
    scope: List[str] = field(default_factory=list)  # What data/actions covered
    
    # Status
    status: ConsentStatus = ConsentStatus.PENDING
    granted_at: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    withdrawn_at: Optional[datetime] = None
    
    # Legal
    version: str = "1.0"
    legal_basis: str = ""  # GDPR/HIPAA basis
    
    def is_valid(self) -> bool:
        """Check if consent is currently valid."""
        if self.status != ConsentStatus.GRANTED:
            return False
        if self.expires_at and datetime.utcnow() > self.expires_at:
            return False
        return True
    
    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result["status"] = self.status.value
        if self.granted_at:
            result["granted_at"] = self.granted_at.isoformat()
        if self.expires_at:
            result["expires_at"] = self.expires_at.isoformat()
        if self.withdrawn_at:
            result["withdrawn_at"] = self.withdrawn_at.isoformat()
        return result


# =============================================================================
# Audit Logger
# =============================================================================

class AuditLogger:
    """
    Central audit logging service.
    
    Handles:
    - Event creation and logging
    - Consent verification
    - Regulatory export
    """
    
    def __init__(
        self,
        log_dir: Optional[Path] = None,
        enable_file_logging: bool = True,
        enable_console_logging: bool = False,
    ):
        self.log_dir = log_dir or Path("./audit_logs")
        self.enable_file_logging = enable_file_logging
        self.enable_console_logging = enable_console_logging
        
        # Consent cache
        self._consent_cache: Dict[str, List[ConsentRecord]] = {}
        
        # Event handlers for extensibility
        self._event_handlers: List[Callable[[AuditEvent], None]] = []
        
        # Ensure log directory exists
        if self.enable_file_logging:
            self.log_dir.mkdir(parents=True, exist_ok=True)
    
    # -------------------------------------------------------------------------
    # Event Logging
    # -------------------------------------------------------------------------
    
    async def log(self, event: AuditEvent) -> str:
        """
        Log an audit event.
        
        Returns the event ID.
        """
        # Console logging
        if self.enable_console_logging:
            log_msg = f"[AUDIT] {event.event_type.value}: {event.action}"
            if event.severity == AuditSeverity.CRITICAL:
                logger.critical(log_msg)
            elif event.severity == AuditSeverity.WARNING:
                logger.warning(log_msg)
            else:
                logger.info(log_msg)
        
        # File logging
        if self.enable_file_logging:
            await self._write_to_file(event)
        
        # Custom handlers
        for handler in self._event_handlers:
            try:
                handler(event)
            except Exception as e:
                logger.error(f"Audit handler error: {e}")
        
        return event.event_id
    
    async def _write_to_file(self, event: AuditEvent):
        """Write event to audit log file."""
        date_str = event.timestamp.strftime("%Y-%m-%d")
        log_file = self.log_dir / f"audit_{date_str}.jsonl"
        
        async def _write():
            with open(log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(event.to_dict(), default=str) + "\n")
        
        await asyncio.get_event_loop().run_in_executor(None, lambda: None)
        # Sync write for simplicity - in production, use async file I/O
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(event.to_dict(), default=str) + "\n")
    
    def add_handler(self, handler: Callable[[AuditEvent], None]):
        """Add a custom event handler."""
        self._event_handlers.append(handler)
    
    # -------------------------------------------------------------------------
    # Convenience Methods
    # -------------------------------------------------------------------------
    
    async def log_simulation(
        self,
        patient_id: str,
        simulation_id: str,
        actions: List[Dict[str, Any]],
        results: Dict[str, Any],
        user_id: Optional[str] = None,
        explanation_id: Optional[str] = None,
    ) -> str:
        """Log a simulation event."""
        event = AuditEvent(
            event_type=AuditEventType.SIMULATION_COMPLETED,
            patient_id=patient_id,
            user_id=user_id,
            action="what_if_simulation",
            resource="simulation",
            resource_id=simulation_id,
            details={
                "actions_count": len(actions),
                "actions": actions[:10],  # Limit for log size
                "outcome": results.get("overall_outcome"),
                "confidence": results.get("confidence"),
                "warnings_count": len(results.get("warnings", [])),
            },
            source_component="simulation_mode",
            explanation_id=explanation_id,
        )
        return await self.log(event)
    
    async def log_recommendation(
        self,
        patient_id: str,
        recommendation_type: str,
        recommendation_text: str,
        source_model: str,
        confidence: float,
        user_id: Optional[str] = None,
        explanation_id: Optional[str] = None,
    ) -> str:
        """Log a recommendation event."""
        event = AuditEvent(
            event_type=AuditEventType.RECOMMENDATION_GENERATED,
            patient_id=patient_id,
            user_id=user_id,
            action="generate_recommendation",
            resource="recommendation",
            details={
                "type": recommendation_type,
                "text": recommendation_text[:500],  # Limit length
                "source_model": source_model,
                "confidence": confidence,
            },
            source_component="recommendation_engine",
            explanation_id=explanation_id,
        )
        return await self.log(event)
    
    async def log_self_prescription(
        self,
        patient_id: str,
        item_name: str,
        item_type: str,
        flag_type: str,
        warning_shown: str,
        user_id: Optional[str] = None,
    ) -> str:
        """Log a self-prescription detection."""
        event = AuditEvent(
            event_type=AuditEventType.SELF_PRESCRIPTION_DETECTED,
            severity=AuditSeverity.WARNING,
            patient_id=patient_id,
            user_id=user_id,
            action="detect_self_prescription",
            resource=item_type,
            resource_id=item_name,
            details={
                "item_name": item_name,
                "item_type": item_type,
                "flag_type": flag_type,
                "warning_shown": warning_shown,
            },
            source_component="safety_guardrails",
        )
        return await self.log(event)
    
    async def log_risk_assessment(
        self,
        patient_id: str,
        risk_type: str,
        risk_value: float,
        severity: str,
        contributing_factors: List[str],
        user_id: Optional[str] = None,
        explanation_id: Optional[str] = None,
    ) -> str:
        """Log a risk assessment."""
        event = AuditEvent(
            event_type=AuditEventType.RISK_ASSESSMENT_PERFORMED,
            patient_id=patient_id,
            user_id=user_id,
            action="assess_risk",
            resource="risk",
            resource_id=risk_type,
            details={
                "risk_type": risk_type,
                "risk_value": risk_value,
                "severity": severity,
                "contributing_factors": contributing_factors[:5],
            },
            source_component="risk_prediction",
            explanation_id=explanation_id,
        )
        return await self.log(event)
    
    async def log_guardrail_applied(
        self,
        patient_id: str,
        guardrail_type: str,
        original_content: str,
        modified_content: str,
        reason: str,
    ) -> str:
        """Log when a safety guardrail modifies content."""
        event = AuditEvent(
            event_type=AuditEventType.GUARDRAIL_APPLIED,
            patient_id=patient_id,
            action="apply_guardrail",
            resource="guardrail",
            resource_id=guardrail_type,
            details={
                "guardrail_type": guardrail_type,
                "reason": reason,
                "original_length": len(original_content),
                "modified_length": len(modified_content),
            },
            source_component="safety_guardrails",
        )
        return await self.log(event)
    
    # -------------------------------------------------------------------------
    # Consent Management
    # -------------------------------------------------------------------------
    
    def register_consent(self, consent: ConsentRecord):
        """Register a consent record."""
        if consent.patient_id not in self._consent_cache:
            self._consent_cache[consent.patient_id] = []
        self._consent_cache[consent.patient_id].append(consent)
    
    def check_consent(self, patient_id: str, purpose: str) -> ConsentStatus:
        """Check if valid consent exists for a purpose."""
        if patient_id not in self._consent_cache:
            return ConsentStatus.PENDING
        
        for consent in self._consent_cache[patient_id]:
            if purpose in consent.scope or consent.purpose == purpose:
                if consent.is_valid():
                    return ConsentStatus.GRANTED
        
        return ConsentStatus.PENDING
    
    # -------------------------------------------------------------------------
    # Regulatory Export
    # -------------------------------------------------------------------------
    
    async def export_for_regulatory_review(
        self,
        patient_id: str,
        start_date: datetime,
        end_date: datetime,
        output_path: Path,
    ) -> Dict[str, Any]:
        """
        Export audit trail for regulatory review.
        
        Returns summary of exported data.
        """
        events = []
        
        # Read all log files in date range
        for log_file in sorted(self.log_dir.glob("audit_*.jsonl")):
            file_date_str = log_file.stem.replace("audit_", "")
            try:
                file_date = datetime.strptime(file_date_str, "%Y-%m-%d")
                if start_date.date() <= file_date.date() <= end_date.date():
                    with open(log_file, "r", encoding="utf-8") as f:
                        for line in f:
                            event = json.loads(line)
                            if event.get("patient_id") == patient_id:
                                events.append(event)
            except ValueError:
                continue
        
        # Create export
        export = {
            "@context": {
                "@vocab": "https://schema.org/",
                "hdtp": "https://humandigitaltwin.org/ontology/",
                "audit": "https://humandigitaltwin.org/audit/"
            },
            "@type": "audit:RegulatoryExport",
            "exportDate": datetime.utcnow().isoformat(),
            "patient": f"hdtp:patient/{patient_id}",
            "dateRange": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
            },
            "eventCount": len(events),
            "events": events,
            "integrity": {
                "checksum": hashlib.sha256(
                    json.dumps(events, sort_keys=True, default=str).encode()
                ).hexdigest(),
                "algorithm": "sha256",
            }
        }
        
        # Write export
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(export, f, indent=2, default=str)
        
        return {
            "events_exported": len(events),
            "output_path": str(output_path),
            "checksum": export["integrity"]["checksum"],
        }


# =============================================================================
# Global Instance
# =============================================================================

# Default audit logger instance
_audit_logger: Optional[AuditLogger] = None


def get_audit_logger() -> AuditLogger:
    """Get the global audit logger instance."""
    global _audit_logger
    if _audit_logger is None:
        _audit_logger = AuditLogger()
    return _audit_logger


def configure_audit_logger(
    log_dir: Optional[Path] = None,
    enable_file_logging: bool = True,
    enable_console_logging: bool = False,
) -> AuditLogger:
    """Configure the global audit logger."""
    global _audit_logger
    _audit_logger = AuditLogger(
        log_dir=log_dir,
        enable_file_logging=enable_file_logging,
        enable_console_logging=enable_console_logging,
    )
    return _audit_logger
