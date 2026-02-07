"""
Predictive UI Data Models.

Every model follows the predictive pattern:
- current_state: What is now
- future_state: What will be
- delta: The change
- confidence: How sure we are
- explanation: Human-readable why
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Literal
from datetime import datetime
from enum import Enum


class TrendDirection(str, Enum):
    """Direction of change."""
    IMPROVING = "improving"
    STABLE = "stable"
    WORSENING = "worsening"
    CRITICAL = "critical"


class RiskLevel(str, Enum):
    """Risk severity level."""
    MINIMAL = "minimal"
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class OrganStatus(str, Enum):
    """Visual status for organs."""
    HEALTHY = "healthy"
    STRESSED = "stressed"
    AT_RISK = "at_risk"
    CRITICAL = "critical"


@dataclass
class Delta:
    """Represents a change between two states."""
    value: float
    percent_change: float
    direction: TrendDirection
    is_significant: bool  # Does this change matter?
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "value": round(self.value, 2),
            "percent_change": round(self.percent_change, 1),
            "direction": self.direction.value,
            "is_significant": self.is_significant
        }


@dataclass
class ConfidenceInfo:
    """Confidence information for UI display."""
    percent: float
    level: str  # high, medium, low
    color: str  # For UI rendering
    tooltip: str  # Hover explanation
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "percent": round(self.percent, 1),
            "level": self.level,
            "color": self.color,
            "tooltip": self.tooltip
        }


@dataclass
class Explanation:
    """Human-readable explanation for UI."""
    headline: str  # One-line summary
    detail: str    # Expanded explanation
    factors: List[str]  # Key contributing factors
    action: Optional[str] = None  # Suggested action
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "headline": self.headline,
            "detail": self.detail,
            "factors": self.factors,
            "action": self.action
        }


@dataclass
class VitalState:
    """State of a single vital sign."""
    name: str
    value: float
    unit: str
    normal_range: tuple
    status: str  # normal, elevated, low, critical
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "value": round(self.value, 1),
            "unit": self.unit,
            "normal_range": self.normal_range,
            "status": self.status
        }


@dataclass
class TimelinePoint:
    """A single point on the timeline."""
    hour: float
    timestamp: str  # ISO format for display
    vitals: Dict[str, float]
    risk_score: float
    risk_level: RiskLevel
    organ_states: Dict[str, float]  # organ -> stress level
    drug_concentrations: Dict[str, float]
    events: List[str]  # Events at this point
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "hour": self.hour,
            "timestamp": self.timestamp,
            "vitals": {k: round(v, 1) for k, v in self.vitals.items()},
            "risk_score": round(self.risk_score, 3),
            "risk_level": self.risk_level.value,
            "organ_states": {k: round(v, 3) for k, v in self.organ_states.items()},
            "drug_concentrations": {k: round(v, 2) for k, v in self.drug_concentrations.items()},
            "events": self.events
        }


@dataclass
class TimelineState:
    """
    Complete timeline state for scrubber UI.
    
    Contains current position and future trajectory.
    """
    total_hours: float
    current_hour: float
    current: TimelinePoint
    future: TimelinePoint  # End state
    peak_risk: TimelinePoint  # Point of highest risk
    
    # Full trajectory for rendering
    trajectory: List[TimelinePoint]
    
    # Navigation info
    keyframes: List[Dict[str, Any]]  # Important moments to jump to
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_hours": self.total_hours,
            "current_hour": self.current_hour,
            "current": self.current.to_dict(),
            "future": self.future.to_dict(),
            "peak_risk": self.peak_risk.to_dict(),
            "trajectory_summary": {
                "points": len(self.trajectory),
                "start_risk": self.trajectory[0].risk_score if self.trajectory else 0,
                "end_risk": self.trajectory[-1].risk_score if self.trajectory else 0
            },
            "keyframes": self.keyframes
        }


@dataclass
class ComparisonResult:
    """
    Before vs After comparison result.
    
    Used for "What if" scenarios.
    """
    scenario_name: str
    
    # Before state
    before: Dict[str, Any]
    before_risk: float
    before_risk_level: RiskLevel
    
    # After state
    after: Dict[str, Any]
    after_risk: float
    after_risk_level: RiskLevel
    
    # Deltas
    risk_delta: Delta
    vital_deltas: Dict[str, Delta]
    organ_deltas: Dict[str, Delta]
    
    # Overall assessment
    is_improvement: bool
    improvement_score: float  # -1 to 1
    
    # Standard fields
    confidence: ConfidenceInfo
    explanation: Explanation
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "scenario_name": self.scenario_name,
            "before": {
                "risk_score": round(self.before_risk, 3),
                "risk_level": self.before_risk_level.value,
                "state": self.before
            },
            "after": {
                "risk_score": round(self.after_risk, 3),
                "risk_level": self.after_risk_level.value,
                "state": self.after
            },
            "deltas": {
                "risk": self.risk_delta.to_dict(),
                "vitals": {k: v.to_dict() for k, v in self.vital_deltas.items()},
                "organs": {k: v.to_dict() for k, v in self.organ_deltas.items()}
            },
            "assessment": {
                "is_improvement": self.is_improvement,
                "improvement_score": round(self.improvement_score, 2)
            },
            "confidence": self.confidence.to_dict(),
            "explanation": self.explanation.to_dict()
        }


@dataclass
class OrganVisualState:
    """
    Visual state for organ rendering.
    
    Provides all info needed for UI animations.
    """
    organ_name: str
    status: OrganStatus
    stress_level: float  # 0-1
    damage_level: float  # 0-1
    functional_capacity: float  # 0-1
    
    # Visual rendering hints
    color: str  # Hex color for rendering
    intensity: float  # 0-1 for glow/pulse
    pulse_rate: float  # Animation speed (0 = no pulse)
    
    # Change from baseline
    delta_from_baseline: Delta
    
    # Contributing factors
    stressors: List[str]
    
    # Standard fields
    confidence: ConfidenceInfo
    explanation: Explanation
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "organ_name": self.organ_name,
            "status": self.status.value,
            "metrics": {
                "stress_level": round(self.stress_level, 3),
                "damage_level": round(self.damage_level, 3),
                "functional_capacity": round(self.functional_capacity, 3)
            },
            "visual": {
                "color": self.color,
                "intensity": round(self.intensity, 2),
                "pulse_rate": round(self.pulse_rate, 2)
            },
            "delta_from_baseline": self.delta_from_baseline.to_dict(),
            "stressors": self.stressors,
            "confidence": self.confidence.to_dict(),
            "explanation": self.explanation.to_dict()
        }


@dataclass
class PredictiveResponse:
    """
    Standard predictive response wrapper.
    
    ALL API responses use this format.
    """
    # What this prediction is about
    prediction_type: str
    timestamp: str
    
    # Core data (specific to response type)
    data: Dict[str, Any]
    
    # The four required fields
    current_state: Dict[str, Any]
    future_state: Dict[str, Any]
    delta: Dict[str, Delta]
    confidence: ConfidenceInfo
    explanation: Explanation
    
    # Metadata
    simulation_id: Optional[str] = None
    patient_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "prediction_type": self.prediction_type,
            "timestamp": self.timestamp,
            "simulation_id": self.simulation_id,
            "patient_id": self.patient_id,
            
            # The four required fields
            "current_state": self.current_state,
            "future_state": self.future_state,
            "delta": {k: v.to_dict() for k, v in self.delta.items()},
            "confidence": self.confidence.to_dict(),
            "explanation": self.explanation.to_dict(),
            
            # Specific data
            "data": self.data
        }


def create_confidence(percent: float) -> ConfidenceInfo:
    """Helper to create confidence info with appropriate colors."""
    if percent >= 80:
        return ConfidenceInfo(
            percent=percent,
            level="high",
            color="#22c55e",  # Green
            tooltip="High confidence based on complete data"
        )
    elif percent >= 60:
        return ConfidenceInfo(
            percent=percent,
            level="medium",
            color="#eab308",  # Yellow
            tooltip="Medium confidence - some data gaps"
        )
    else:
        return ConfidenceInfo(
            percent=percent,
            level="low",
            color="#ef4444",  # Red
            tooltip="Low confidence - significant uncertainty"
        )


def create_delta(before: float, after: float, threshold: float = 0.05) -> Delta:
    """Helper to create delta with direction."""
    value = after - before
    percent = ((after - before) / before * 100) if before != 0 else 0
    
    if abs(percent) < threshold * 100:
        direction = TrendDirection.STABLE
    elif value < 0:
        direction = TrendDirection.IMPROVING  # Lower risk = improving
    else:
        direction = TrendDirection.WORSENING
    
    return Delta(
        value=value,
        percent_change=percent,
        direction=direction,
        is_significant=abs(percent) >= threshold * 100
    )
