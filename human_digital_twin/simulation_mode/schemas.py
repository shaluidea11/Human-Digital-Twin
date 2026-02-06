"""
Simulation Mode Schemas - Data models for simulation actions and results.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import uuid


# =============================================================================
# Action Types
# =============================================================================

class ActionType(str, Enum):
    """Types of simulation actions."""
    ADD_DRUG = "add_drug"
    REMOVE_DRUG = "remove_drug"
    CHANGE_DOSE = "change_dose"
    CHANGE_LIFESTYLE = "change_lifestyle"
    DELAY_TREATMENT = "delay_treatment"
    ACCELERATE_TREATMENT = "accelerate_treatment"
    CHANGE_ADHERENCE = "change_adherence"
    ADD_CONDITION = "add_condition"
    REMOVE_CONDITION = "remove_condition"


class LifestyleParam(str, Enum):
    """Lifestyle parameters that can be modified."""
    SLEEP_HOURS = "sleep_hours"
    EXERCISE_LEVEL = "exercise_level"
    DIET_QUALITY = "diet_quality"
    ALCOHOL_CONSUMPTION = "alcohol_consumption"
    SMOKING_STATUS = "smoking_status"
    STRESS_LEVEL = "stress_level"
    WATER_INTAKE = "water_intake"


class WarningSeverity(str, Enum):
    """Severity of safety warnings."""
    INFO = "info"
    CAUTION = "caution"
    WARNING = "warning"
    CRITICAL = "critical"
    BLOCKING = "blocking"


# =============================================================================
# Simulation Action
# =============================================================================

@dataclass
class SimulationAction:
    """
    A single hypothetical action to simulate.
    """
    action_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    action_type: ActionType = ActionType.ADD_DRUG
    
    # Target (drug name, lifestyle param, etc.)
    target: str = ""
    
    # Action-specific parameters
    parameters: Dict[str, Any] = field(default_factory=dict)
    
    # When this action takes effect (for scheduling)
    effective_at: Optional[datetime] = None
    
    # Description
    description: str = ""
    
    @classmethod
    def add_drug(cls, drug_name: str, dose: str = "", frequency: str = "") -> "SimulationAction":
        """Factory for add drug action."""
        return cls(
            action_type=ActionType.ADD_DRUG,
            target=drug_name,
            parameters={"dose": dose, "frequency": frequency},
            description=f"Add {drug_name} {dose} {frequency}".strip()
        )
    
    @classmethod
    def remove_drug(cls, drug_name: str) -> "SimulationAction":
        """Factory for remove drug action."""
        return cls(
            action_type=ActionType.REMOVE_DRUG,
            target=drug_name,
            description=f"Stop {drug_name}"
        )
    
    @classmethod
    def change_dose(cls, drug_name: str, new_dose: str, old_dose: str = "") -> "SimulationAction":
        """Factory for dose change action."""
        return cls(
            action_type=ActionType.CHANGE_DOSE,
            target=drug_name,
            parameters={"old_dose": old_dose, "new_dose": new_dose},
            description=f"Change {drug_name} from {old_dose} to {new_dose}"
        )
    
    @classmethod
    def change_lifestyle(cls, param: LifestyleParam, value: Any) -> "SimulationAction":
        """Factory for lifestyle change action."""
        return cls(
            action_type=ActionType.CHANGE_LIFESTYLE,
            target=param.value,
            parameters={"value": value},
            description=f"Change {param.value} to {value}"
        )
    
    @classmethod
    def change_adherence(cls, drug_name: str, adherence_percent: float) -> "SimulationAction":
        """Factory for adherence change action."""
        return cls(
            action_type=ActionType.CHANGE_ADHERENCE,
            target=drug_name,
            parameters={"adherence": adherence_percent},
            description=f"Change {drug_name} adherence to {adherence_percent}%"
        )
    
    @classmethod
    def delay_treatment(cls, drug_name: str, delay_days: int) -> "SimulationAction":
        """Factory for delayed treatment."""
        return cls(
            action_type=ActionType.DELAY_TREATMENT,
            target=drug_name,
            parameters={"delay_days": delay_days},
            description=f"Delay {drug_name} by {delay_days} days"
        )
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "action_id": self.action_id,
            "action_type": self.action_type.value,
            "target": self.target,
            "parameters": self.parameters,
            "effective_at": self.effective_at.isoformat() if self.effective_at else None,
            "description": self.description,
        }


# =============================================================================
# Delta Types
# =============================================================================

@dataclass(frozen=True)
class RiskDelta:
    """Change in risk between baseline and simulated."""
    risk_type: str
    baseline_probability: float
    simulated_probability: float
    
    @property
    def absolute_change(self) -> float:
        return self.simulated_probability - self.baseline_probability
    
    @property
    def percent_change(self) -> float:
        if self.baseline_probability == 0:
            return 0.0 if self.simulated_probability == 0 else 100.0
        return (self.absolute_change / self.baseline_probability) * 100
    
    @property
    def direction(self) -> str:
        if self.absolute_change > 0.01:
            return "increased"
        elif self.absolute_change < -0.01:
            return "decreased"
        return "unchanged"
    
    @property
    def is_improvement(self) -> bool:
        return self.absolute_change < 0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "risk_type": self.risk_type,
            "baseline": self.baseline_probability,
            "simulated": self.simulated_probability,
            "absolute_change": self.absolute_change,
            "percent_change": self.percent_change,
            "direction": self.direction,
            "is_improvement": self.is_improvement,
        }


@dataclass(frozen=True)
class VitalsDelta:
    """Change in vitals between baseline and simulated."""
    heart_rate: Tuple[Optional[int], Optional[int]] = (None, None)  # (baseline, simulated)
    systolic_bp: Tuple[Optional[int], Optional[int]] = (None, None)
    diastolic_bp: Tuple[Optional[int], Optional[int]] = (None, None)
    weight_kg: Tuple[Optional[float], Optional[float]] = (None, None)
    
    def get_change(self, vital: str) -> Optional[float]:
        val = getattr(self, vital, (None, None))
        if val[0] is not None and val[1] is not None:
            return val[1] - val[0]
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "heart_rate": {"baseline": self.heart_rate[0], "simulated": self.heart_rate[1], "change": self.get_change("heart_rate")},
            "systolic_bp": {"baseline": self.systolic_bp[0], "simulated": self.systolic_bp[1], "change": self.get_change("systolic_bp")},
            "diastolic_bp": {"baseline": self.diastolic_bp[0], "simulated": self.diastolic_bp[1], "change": self.get_change("diastolic_bp")},
            "weight_kg": {"baseline": self.weight_kg[0], "simulated": self.weight_kg[1], "change": self.get_change("weight_kg")},
        }


@dataclass(frozen=True)
class LabDelta:
    """Change in a single lab value between baseline and simulated."""
    lab_name: str
    unit: str = ""
    baseline_value: Optional[float] = None
    simulated_value: Optional[float] = None
    reference_low: Optional[float] = None
    reference_high: Optional[float] = None
    
    @property
    def absolute_change(self) -> Optional[float]:
        if self.baseline_value is not None and self.simulated_value is not None:
            return self.simulated_value - self.baseline_value
        return None
    
    @property
    def percent_change(self) -> Optional[float]:
        if self.baseline_value and self.absolute_change is not None:
            return (self.absolute_change / self.baseline_value) * 100
        return None
    
    @property
    def baseline_in_range(self) -> Optional[bool]:
        if self.baseline_value is None:
            return None
        if self.reference_low is not None and self.baseline_value < self.reference_low:
            return False
        if self.reference_high is not None and self.baseline_value > self.reference_high:
            return False
        return True
    
    @property
    def simulated_in_range(self) -> Optional[bool]:
        if self.simulated_value is None:
            return None
        if self.reference_low is not None and self.simulated_value < self.reference_low:
            return False
        if self.reference_high is not None and self.simulated_value > self.reference_high:
            return False
        return True
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "lab_name": self.lab_name,
            "unit": self.unit,
            "baseline": self.baseline_value,
            "simulated": self.simulated_value,
            "absolute_change": self.absolute_change,
            "percent_change": self.percent_change,
            "reference_range": {"low": self.reference_low, "high": self.reference_high},
            "baseline_in_range": self.baseline_in_range,
            "simulated_in_range": self.simulated_in_range,
        }


# =============================================================================
# Safety Warning
# =============================================================================

@dataclass(frozen=True)
class SafetyWarning:
    """Safety warning generated during simulation."""
    warning_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    severity: WarningSeverity = WarningSeverity.WARNING
    category: str = ""  # "interaction", "contraindication", "adherence", "organ_stress"
    title: str = ""
    description: str = ""
    recommendation: str = ""
    caused_by_action: Optional[str] = None  # action_id
    
    @property
    def is_blocking(self) -> bool:
        return self.severity == WarningSeverity.BLOCKING
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "warning_id": self.warning_id,
            "severity": self.severity.value,
            "category": self.category,
            "title": self.title,
            "description": self.description,
            "recommendation": self.recommendation,
            "caused_by_action": self.caused_by_action,
            "is_blocking": self.is_blocking,
        }


# =============================================================================
# Time Point Prediction
# =============================================================================

@dataclass(frozen=True)
class TimePointPrediction:
    """Predicted state at a specific time point."""
    days_from_now: int
    timestamp: datetime
    
    # Predicted values
    predicted_risks: Dict[str, float] = field(default_factory=dict)
    predicted_labs: Dict[str, float] = field(default_factory=dict)
    predicted_organ_stress: Dict[str, float] = field(default_factory=dict)
    
    # Uncertainty
    confidence: float = 0.7
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "days_from_now": self.days_from_now,
            "timestamp": self.timestamp.isoformat(),
            "predicted_risks": self.predicted_risks,
            "predicted_labs": self.predicted_labs,
            "predicted_organ_stress": self.predicted_organ_stress,
            "confidence": self.confidence,
        }


# =============================================================================
# Simulation Result
# =============================================================================

@dataclass
class SimulationResult:
    """
    Complete result of a simulation run.
    """
    simulation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    patient_id: str = ""
    
    # State references
    baseline_state_id: str = ""
    simulated_state_id: str = ""
    
    # Actions applied
    actions_applied: List[SimulationAction] = field(default_factory=list)
    
    # Deltas
    delta_organ_risk: Dict[str, RiskDelta] = field(default_factory=dict)
    delta_vitals: Optional[VitalsDelta] = None
    delta_labs: Dict[str, LabDelta] = field(default_factory=dict)
    
    # Trajectory (time-series predictions)
    baseline_trajectory: List[TimePointPrediction] = field(default_factory=list)
    simulated_trajectory: List[TimePointPrediction] = field(default_factory=list)
    
    # Safety
    safety_warnings: List[SafetyWarning] = field(default_factory=list)
    
    # Meta
    confidence_score: float = 0.7
    horizon_days: int = 90
    computed_at: datetime = field(default_factory=datetime.utcnow)
    computation_time_ms: float = 0.0
    
    @property
    def has_blocking_warnings(self) -> bool:
        return any(w.is_blocking for w in self.safety_warnings)
    
    @property
    def critical_warnings(self) -> List[SafetyWarning]:
        return [w for w in self.safety_warnings if w.severity in (WarningSeverity.CRITICAL, WarningSeverity.BLOCKING)]
    
    @property
    def overall_improvement(self) -> bool:
        """Check if simulation shows overall improvement."""
        improvements = sum(1 for d in self.delta_organ_risk.values() if d.is_improvement)
        worsenings = sum(1 for d in self.delta_organ_risk.values() if not d.is_improvement)
        return improvements > worsenings
    
    def get_summary(self) -> str:
        """Generate human-readable summary."""
        lines = [
            f"=== Simulation Result ===",
            f"Actions: {len(self.actions_applied)}",
            f"Horizon: {self.horizon_days} days",
            f"Confidence: {self.confidence_score:.0%}",
            "",
        ]
        
        # Actions
        for action in self.actions_applied:
            lines.append(f"  • {action.description}")
        lines.append("")
        
        # Risk deltas
        if self.delta_organ_risk:
            lines.append("Risk Changes:")
            for name, delta in self.delta_organ_risk.items():
                arrow = "↓" if delta.is_improvement else "↑" if delta.absolute_change > 0 else "→"
                lines.append(f"  {arrow} {name}: {delta.baseline_probability:.0%} → {delta.simulated_probability:.0%}")
        
        # Warnings
        if self.safety_warnings:
            lines.append(f"\n⚠️ {len(self.safety_warnings)} Safety Warnings:")
            for w in self.safety_warnings[:3]:
                lines.append(f"  [{w.severity.value.upper()}] {w.title}")
        
        return "\n".join(lines)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "simulation_id": self.simulation_id,
            "patient_id": self.patient_id,
            "baseline_state_id": self.baseline_state_id,
            "simulated_state_id": self.simulated_state_id,
            "actions_applied": [a.to_dict() for a in self.actions_applied],
            "delta_organ_risk": {k: v.to_dict() for k, v in self.delta_organ_risk.items()},
            "delta_vitals": self.delta_vitals.to_dict() if self.delta_vitals else None,
            "delta_labs": {k: v.to_dict() for k, v in self.delta_labs.items()},
            "baseline_trajectory": [t.to_dict() for t in self.baseline_trajectory],
            "simulated_trajectory": [t.to_dict() for t in self.simulated_trajectory],
            "safety_warnings": [w.to_dict() for w in self.safety_warnings],
            "confidence_score": self.confidence_score,
            "horizon_days": self.horizon_days,
            "computed_at": self.computed_at.isoformat(),
            "computation_time_ms": self.computation_time_ms,
            "has_blocking_warnings": self.has_blocking_warnings,
            "overall_improvement": self.overall_improvement,
            "summary": self.get_summary(),
        }


# =============================================================================
# Simulation Scenario
# =============================================================================

@dataclass
class SimulationScenario:
    """
    A named scenario with multiple actions.
    """
    scenario_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    description: str = ""
    actions: List[SimulationAction] = field(default_factory=list)
    horizon_days: int = 90
    
    @classmethod
    def create(cls, name: str, actions: List[SimulationAction], horizon_days: int = 90) -> "SimulationScenario":
        return cls(name=name, actions=actions, horizon_days=horizon_days)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "scenario_id": self.scenario_id,
            "name": self.name,
            "description": self.description,
            "actions": [a.to_dict() for a in self.actions],
            "horizon_days": self.horizon_days,
        }
