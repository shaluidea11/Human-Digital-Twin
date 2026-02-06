"""
Causality - Explainability metadata for state changes.

Tracks what triggered state changes and the evidence supporting derivations.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
import uuid


class TriggerType(str, Enum):
    """Types of events that can trigger state changes."""
    NEW_DRUG = "new_drug"
    DOSE_CHANGE = "dose_change"
    DRUG_STOPPED = "drug_stopped"
    NEW_LAB = "new_lab"
    LAB_TREND = "lab_trend"
    WEARABLE_DATA = "wearable_data"
    CONDITION_ADDED = "condition_added"
    CONDITION_RESOLVED = "condition_resolved"
    SIMULATION = "simulation"
    MANUAL_UPDATE = "manual_update"
    SCHEDULED_UPDATE = "scheduled_update"
    RISK_RECALCULATION = "risk_recalculation"
    INTERACTION_DETECTED = "interaction_detected"


@dataclass(frozen=True)
class EvidenceReference:
    """
    Reference to source data supporting a state derivation.
    """
    evidence_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    evidence_type: str = ""  # "lab_result", "wearable_reading", "ehr_record", etc.
    source_system: str = ""  # "google_fit", "epic", "manual", etc.
    
    # Reference to original data
    external_id: Optional[str] = None  # ID in source system
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    # Summary
    description: str = ""
    value: Optional[str] = None  # String representation of the data
    
    # Quality
    reliability: float = 1.0  # 0.0-1.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "evidence_type": self.evidence_type,
            "source_system": self.source_system,
            "external_id": self.external_id,
            "timestamp": self.timestamp.isoformat(),
            "description": self.description,
            "value": self.value,
            "reliability": self.reliability,
        }


@dataclass(frozen=True)
class ComputationStep:
    """
    A single step in the computation trace.
    """
    step_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    model_name: str = ""
    model_version: str = ""
    input_summary: str = ""
    output_summary: str = ""
    confidence: float = 0.9
    duration_ms: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "model_name": self.model_name,
            "model_version": self.model_version,
            "input_summary": self.input_summary,
            "output_summary": self.output_summary,
            "confidence": self.confidence,
            "duration_ms": self.duration_ms,
        }


@dataclass(frozen=True)
class CausalityRecord:
    """
    Complete causality metadata for a state derivation.
    
    This provides full explainability for why a state exists.
    """
    causality_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # Trigger
    trigger_event: str = ""  # Human-readable description
    trigger_type: TriggerType = TriggerType.MANUAL_UPDATE
    trigger_timestamp: datetime = field(default_factory=datetime.utcnow)
    
    # Lineage
    derived_from_state_id: Optional[str] = None
    derivation_reason: str = ""
    
    # Evidence
    evidence: tuple = field(default_factory=tuple)  # Tuple[EvidenceReference]
    
    # Computation trace
    computation_steps: tuple = field(default_factory=tuple)  # Tuple[ComputationStep]
    total_computation_time_ms: float = 0.0
    
    # Confidence breakdown by component
    confidence_breakdown: Dict[str, float] = field(default_factory=dict)
    overall_confidence: float = 0.9
    
    # Human-readable explanation
    explanation: str = ""
    
    @classmethod
    def from_trigger(
        cls,
        trigger_type: TriggerType,
        trigger_event: str,
        parent_state_id: Optional[str] = None,
        evidence: List[EvidenceReference] = None
    ) -> "CausalityRecord":
        """Factory method to create a CausalityRecord from a trigger."""
        return cls(
            trigger_type=trigger_type,
            trigger_event=trigger_event,
            derived_from_state_id=parent_state_id,
            derivation_reason=trigger_event,
            evidence=tuple(evidence) if evidence else tuple(),
        )
    
    def with_computation(
        self,
        steps: List[ComputationStep],
        confidence_breakdown: Dict[str, float]
    ) -> "CausalityRecord":
        """Create a new CausalityRecord with computation trace added."""
        total_time = sum(s.duration_ms for s in steps)
        overall_conf = sum(confidence_breakdown.values()) / len(confidence_breakdown) if confidence_breakdown else 0.9
        
        # Since frozen, we need to create a new instance
        return CausalityRecord(
            causality_id=self.causality_id,
            trigger_event=self.trigger_event,
            trigger_type=self.trigger_type,
            trigger_timestamp=self.trigger_timestamp,
            derived_from_state_id=self.derived_from_state_id,
            derivation_reason=self.derivation_reason,
            evidence=self.evidence,
            computation_steps=tuple(steps),
            total_computation_time_ms=total_time,
            confidence_breakdown=confidence_breakdown,
            overall_confidence=overall_conf,
            explanation=self.explanation,
        )
    
    def generate_explanation(self) -> str:
        """Generate human-readable explanation of the state change."""
        parts = []
        
        # Trigger
        parts.append(f"This state was created due to: {self.trigger_event}")
        
        # Evidence
        if self.evidence:
            parts.append(f"\nBased on {len(self.evidence)} piece(s) of evidence:")
            for ev in self.evidence[:3]:
                parts.append(f"  - {ev.description}")
        
        # Computation
        if self.computation_steps:
            parts.append(f"\nComputed using {len(self.computation_steps)} model(s):")
            for step in self.computation_steps[:3]:
                parts.append(f"  - {step.model_name}: {step.output_summary}")
        
        # Confidence
        parts.append(f"\nOverall confidence: {self.overall_confidence:.0%}")
        
        return "\n".join(parts)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "causality_id": self.causality_id,
            "trigger_event": self.trigger_event,
            "trigger_type": self.trigger_type.value,
            "trigger_timestamp": self.trigger_timestamp.isoformat(),
            "derived_from_state_id": self.derived_from_state_id,
            "derivation_reason": self.derivation_reason,
            "evidence": [e.to_dict() for e in self.evidence],
            "computation_steps": [s.to_dict() for s in self.computation_steps],
            "total_computation_time_ms": self.total_computation_time_ms,
            "confidence_breakdown": self.confidence_breakdown,
            "overall_confidence": self.overall_confidence,
            "explanation": self.explanation or self.generate_explanation(),
        }
