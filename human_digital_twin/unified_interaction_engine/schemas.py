"""
Unified Interaction Engine - Data Models and Schemas.

Defines all data structures for state change events, interaction analysis,
effect computation, and clinical alerts.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any, Literal
from enum import Enum
import uuid


# =============================================================================
# Event Types
# =============================================================================

class EventType(str, Enum):
    """Types of state change events."""
    NEW_DRUG = "new_drug"
    DOSE_CHANGE = "dose_change"
    DRUG_STOPPED = "drug_stopped"
    MISSED_DOSE = "missed_dose"
    NEW_SUPPLEMENT = "new_supplement"
    NEW_LAB = "new_lab"
    WEARABLE_SIGNAL = "wearable_signal"
    LIFESTYLE_CHANGE = "lifestyle_change"
    NEW_CONDITION = "new_condition"
    CONDITION_RESOLVED = "condition_resolved"
    FOOD_CONSUMED = "food_consumed"


class EventSource(str, Enum):
    """Source of the state change event."""
    EHR = "ehr"
    USER_INPUT = "user_input"
    WEARABLE = "wearable"
    API = "api"
    DOCTOR = "doctor"
    SELF_PRESCRIBED = "self_prescribed"


@dataclass
class StateChangeEvent:
    """
    Represents a change in patient state.
    This is the primary input to the Unified Interaction Engine.
    """
    event_type: EventType
    patient_id: str
    payload: Dict[str, Any]
    source: EventSource
    timestamp: datetime = field(default_factory=datetime.utcnow)
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # Optional metadata
    confidence: float = 1.0  # How confident are we in this data? (0-1)
    requires_validation: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type.value,
            "patient_id": self.patient_id,
            "payload": self.payload,
            "source": self.source.value,
            "timestamp": self.timestamp.isoformat(),
            "confidence": self.confidence,
            "requires_validation": self.requires_validation,
        }


# =============================================================================
# Interaction Categories
# =============================================================================

class InteractionCategory(str, Enum):
    """The 8 categories of interactions analyzed by UIE."""
    DRUG_DRUG = "drug_drug"              # 1. Drug ↔ Drug
    DRUG_BODY = "drug_body"              # 2. Drug → Body (organ stress, toxicity)
    BODY_DRUG = "body_drug"              # 3. Body → Drug (renal/liver modifying drug)
    DRUG_FOOD_SUPPLEMENT = "drug_food"   # 4. Drug ↔ Food/Supplement
    DRUG_LAB = "drug_lab"                # 5. Drug ↔ Lab (interference, caused changes)
    DISEASE_DRUG = "disease_drug"        # 6. Disease ↔ Drug (contraindications)
    LIFESTYLE_DRUG = "lifestyle_drug"    # 7. Lifestyle ↔ Drug (sleep, alcohol, stress)
    COMPOUNDING = "compounding"          # 8. Multi-interaction compounding


class InteractionSeverity(str, Enum):
    """Severity levels for interactions."""
    INFO = "info"                # Informational only
    MINOR = "minor"              # Low significance
    MODERATE = "moderate"        # Worth monitoring
    MAJOR = "major"              # Significant clinical concern
    CRITICAL = "critical"        # Requires immediate attention
    CONTRAINDICATED = "contraindicated"  # Should not be combined


@dataclass
class AnalyzedInteraction:
    """
    A single analyzed interaction.
    Represents one finding from the 8-category analysis.
    """
    category: InteractionCategory
    severity: InteractionSeverity
    item1: str
    item2: str
    description: str
    mechanism: str
    clinical_significance: str
    recommendation: str
    
    # Effect modeling
    expected_effect: Optional[str] = None
    effect_onset: Optional[str] = None  # "immediate", "hours", "days", "weeks"
    effect_duration: Optional[str] = None
    
    # Evidence
    evidence_level: str = "clinical_guidelines"
    source_references: List[str] = field(default_factory=list)
    
    # Rule vs Simulation
    detection_method: str = "rule_based"  # "rule_based" or "simulation"
    confidence: float = 0.9
    
    interaction_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "interaction_id": self.interaction_id,
            "category": self.category.value,
            "severity": self.severity.value,
            "item1": self.item1,
            "item2": self.item2,
            "description": self.description,
            "mechanism": self.mechanism,
            "clinical_significance": self.clinical_significance,
            "recommendation": self.recommendation,
            "expected_effect": self.expected_effect,
            "effect_onset": self.effect_onset,
            "effect_duration": self.effect_duration,
            "evidence_level": self.evidence_level,
            "detection_method": self.detection_method,
            "confidence": self.confidence,
        }


# =============================================================================
# Effect Computation
# =============================================================================

@dataclass
class LabProjection:
    """Projected change in a lab value."""
    lab_name: str
    current_value: float
    projected_value: float
    unit: str
    change_percent: float
    direction: str  # "increase", "decrease", "stable"
    confidence_interval: tuple = (0.0, 0.0)  # (low, high)
    contributing_factors: List[str] = field(default_factory=list)
    time_to_effect_days: int = 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "lab_name": self.lab_name,
            "current_value": self.current_value,
            "projected_value": self.projected_value,
            "unit": self.unit,
            "change_percent": self.change_percent,
            "direction": self.direction,
            "confidence_interval": self.confidence_interval,
            "contributing_factors": self.contributing_factors,
            "time_to_effect_days": self.time_to_effect_days,
        }


@dataclass
class RiskEvolution:
    """How a risk score evolves over time."""
    risk_type: str
    current_probability: float
    projected_probability: float
    trajectory: List[float]  # Values at each time point
    time_points_days: List[int]
    trend: str  # "improving", "worsening", "stable"
    confidence: float = 0.8
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "risk_type": self.risk_type,
            "current_probability": self.current_probability,
            "projected_probability": self.projected_probability,
            "trajectory": self.trajectory,
            "time_points_days": self.time_points_days,
            "trend": self.trend,
            "confidence": self.confidence,
        }


@dataclass
class CompoundingResult:
    """
    Result of multi-interaction compounding analysis.
    When multiple interactions combine, effects may be synergistic or antagonistic.
    """
    interactions_analyzed: int
    synergistic_effects: List[Dict[str, Any]]
    antagonistic_effects: List[Dict[str, Any]]
    net_risk_modifier: float  # Multiplier: 1.0 = neutral, >1 = increased risk
    compounding_explanation: str
    requires_clinical_review: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "interactions_analyzed": self.interactions_analyzed,
            "synergistic_effects": self.synergistic_effects,
            "antagonistic_effects": self.antagonistic_effects,
            "net_risk_modifier": self.net_risk_modifier,
            "compounding_explanation": self.compounding_explanation,
            "requires_clinical_review": self.requires_clinical_review,
        }


@dataclass
class ComputedEffects:
    """
    All computed effects from interaction analysis.
    Contains projections, risk evolution, and timing information.
    """
    patient_id: str
    computed_at: datetime
    horizon_days: int
    
    # Projections
    lab_projections: List[LabProjection] = field(default_factory=list)
    risk_evolutions: List[RiskEvolution] = field(default_factory=list)
    
    # Vitals impact
    expected_vitals_changes: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    
    # Compounding
    compounding_result: Optional[CompoundingResult] = None
    
    # Safety
    immediate_concerns: List[str] = field(default_factory=list)
    monitoring_recommendations: List[str] = field(default_factory=list)
    
    # Simulation metadata
    simulation_method: str = "hybrid"  # "rule_based", "simulation", "hybrid"
    computation_time_ms: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "patient_id": self.patient_id,
            "computed_at": self.computed_at.isoformat(),
            "horizon_days": self.horizon_days,
            "lab_projections": [lp.to_dict() for lp in self.lab_projections],
            "risk_evolutions": [re.to_dict() for re in self.risk_evolutions],
            "expected_vitals_changes": self.expected_vitals_changes,
            "compounding_result": self.compounding_result.to_dict() if self.compounding_result else None,
            "immediate_concerns": self.immediate_concerns,
            "monitoring_recommendations": self.monitoring_recommendations,
            "simulation_method": self.simulation_method,
            "computation_time_ms": self.computation_time_ms,
        }


# =============================================================================
# Clinical Alerts
# =============================================================================

class AlertPriority(str, Enum):
    """Priority levels for clinical alerts."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"
    URGENT = "urgent"  # Requires immediate action


@dataclass
class ClinicalAlert:
    """
    Clinical alert generated from interaction analysis.
    These are actionable notifications for the UI layer.
    """
    alert_id: str
    patient_id: str
    priority: AlertPriority
    category: InteractionCategory
    title: str
    message: str
    
    # Context
    triggering_event: Optional[str] = None
    related_interactions: List[str] = field(default_factory=list)
    
    # Actions
    recommended_actions: List[str] = field(default_factory=list)
    requires_acknowledgment: bool = False
    requires_doctor_review: bool = False
    
    # Timing
    created_at: datetime = field(default_factory=datetime.utcnow)
    expires_at: Optional[datetime] = None
    
    # Deduplication
    alert_hash: str = ""  # For preventing duplicate alerts
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "alert_id": self.alert_id,
            "patient_id": self.patient_id,
            "priority": self.priority.value,
            "category": self.category.value,
            "title": self.title,
            "message": self.message,
            "triggering_event": self.triggering_event,
            "related_interactions": self.related_interactions,
            "recommended_actions": self.recommended_actions,
            "requires_acknowledgment": self.requires_acknowledgment,
            "requires_doctor_review": self.requires_doctor_review,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
        }


# =============================================================================
# Interaction Result
# =============================================================================

@dataclass
class InteractionResult:
    """
    Complete result from processing a state change event.
    This is the primary output of the Unified Interaction Engine.
    """
    event: StateChangeEvent
    processed_at: datetime
    
    # All analyzed interactions across 8 categories
    interactions: List[AnalyzedInteraction] = field(default_factory=list)
    
    # Computed effects
    effects: Optional[ComputedEffects] = None
    
    # Generated alerts
    alerts: List[ClinicalAlert] = field(default_factory=list)
    
    # State update
    new_state_id: Optional[str] = None
    state_change_summary: str = ""
    
    # Blocking
    is_blocked: bool = False  # If true, the action should not proceed
    blocking_reason: Optional[str] = None
    
    # Summary
    summary: str = ""
    requires_user_attention: bool = False
    requires_doctor_approval: bool = False
    
    # Counts
    @property
    def critical_count(self) -> int:
        return len([i for i in self.interactions if i.severity in 
                   [InteractionSeverity.CRITICAL, InteractionSeverity.CONTRAINDICATED]])
    
    @property
    def major_count(self) -> int:
        return len([i for i in self.interactions if i.severity == InteractionSeverity.MAJOR])
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "event": self.event.to_dict(),
            "processed_at": self.processed_at.isoformat(),
            "interactions": [i.to_dict() for i in self.interactions],
            "effects": self.effects.to_dict() if self.effects else None,
            "alerts": [a.to_dict() for a in self.alerts],
            "new_state_id": self.new_state_id,
            "state_change_summary": self.state_change_summary,
            "is_blocked": self.is_blocked,
            "blocking_reason": self.blocking_reason,
            "summary": self.summary,
            "requires_user_attention": self.requires_user_attention,
            "requires_doctor_approval": self.requires_doctor_approval,
            "critical_count": self.critical_count,
            "major_count": self.major_count,
        }
