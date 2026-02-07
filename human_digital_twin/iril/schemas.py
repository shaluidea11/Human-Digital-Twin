"""
IRIL Schemas - Data models for the Interaction & Response Intelligence Layer.

These schemas define the structure of data flowing through IRIL,
including predictions, validations, and state representations.
"""
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, Any, List, Optional, Tuple


class PrescriptionSource(Enum):
    """Source of a prescription or intervention."""
    DOCTOR_PRESCRIBED = "doctor"
    SELF_PRESCRIBED = "self"
    OTC_PURCHASE = "otc"
    SUPPLEMENT_SELF = "supplement_self"
    TRANSFERRED = "transferred"
    UNKNOWN = "unknown"


class AlertSeverity(Enum):
    """Severity levels for clinical alerts."""
    INFO = "info"
    CAUTION = "caution"
    WARNING = "warning"
    CRITICAL = "critical"
    CONTRAINDICATED = "contraindicated"


class TimeHorizon(Enum):
    """Standard prediction time horizons."""
    IMMEDIATE = 7        # 1 week
    SHORT_TERM = 30      # 1 month
    MEDIUM_TERM = 90     # 3 months
    LONG_TERM = 365      # 1 year
    EXTENDED = 1825      # 5 years


@dataclass
class DrugKinetics:
    """
    Pharmacokinetic parameters for a drug.
    Based on clinical pharmacology data.
    """
    drug_name: str
    half_life_hours: float
    peak_time_hours: float
    bioavailability: float  # 0-1
    volume_of_distribution_l_kg: float = 0.5
    protein_binding: float = 0.0  # 0-1
    renal_clearance_fraction: float = 0.5
    hepatic_clearance_fraction: float = 0.5
    therapeutic_range_min: Optional[float] = None
    therapeutic_range_max: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "drug_name": self.drug_name,
            "half_life_hours": self.half_life_hours,
            "peak_time_hours": self.peak_time_hours,
            "bioavailability": self.bioavailability,
            "volume_of_distribution_l_kg": self.volume_of_distribution_l_kg,
            "protein_binding": self.protein_binding,
            "renal_clearance_fraction": self.renal_clearance_fraction,
            "hepatic_clearance_fraction": self.hepatic_clearance_fraction,
            "therapeutic_range_min": self.therapeutic_range_min,
            "therapeutic_range_max": self.therapeutic_range_max
        }


@dataclass
class DrugEffect:
    """
    Predicted effect of a drug on a target biomarker.
    """
    drug_name: str
    target_biomarker: str  # e.g., "blood_glucose", "LDL", "blood_pressure"
    current_value: float
    predicted_value: float
    change_percent: float
    onset_days: int
    peak_effect_days: int
    confidence: float  # 0-1
    mechanism: str  # Brief explanation of how the drug affects the target
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "drug_name": self.drug_name,
            "target_biomarker": self.target_biomarker,
            "current_value": self.current_value,
            "predicted_value": self.predicted_value,
            "change_percent": self.change_percent,
            "onset_days": self.onset_days,
            "peak_effect_days": self.peak_effect_days,
            "confidence": self.confidence,
            "mechanism": self.mechanism
        }


@dataclass
class PlasmaConcentration:
    """
    Estimated plasma concentration of a drug at a point in time.
    """
    drug_name: str
    concentration_ng_ml: float
    hours_since_dose: float
    is_therapeutic: bool
    is_toxic: bool
    therapeutic_ratio: float  # distance from therapeutic range
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "drug_name": self.drug_name,
            "concentration_ng_ml": self.concentration_ng_ml,
            "hours_since_dose": self.hours_since_dose,
            "is_therapeutic": self.is_therapeutic,
            "is_toxic": self.is_toxic,
            "therapeutic_ratio": self.therapeutic_ratio
        }


@dataclass
class LabPrediction:
    """
    Prediction of how a lab value will change.
    """
    lab_name: str
    current_value: float
    predicted_value: float
    unit: str
    change_direction: str  # "increase", "decrease", "stable"
    change_magnitude: float  # absolute change
    change_percent: float
    onset_days: int
    confidence: float
    contributing_factors: List[str]
    explanation: str
    normal_range: Optional[Tuple[float, float]] = None
    will_become_abnormal: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "lab_name": self.lab_name,
            "current_value": self.current_value,
            "predicted_value": self.predicted_value,
            "unit": self.unit,
            "change_direction": self.change_direction,
            "change_magnitude": self.change_magnitude,
            "change_percent": self.change_percent,
            "onset_days": self.onset_days,
            "confidence": self.confidence,
            "contributing_factors": self.contributing_factors,
            "explanation": self.explanation,
            "normal_range": self.normal_range,
            "will_become_abnormal": self.will_become_abnormal
        }


@dataclass
class LifestyleProjection:
    """
    Projection of health changes from lifestyle modification.
    """
    intervention_type: str  # "exercise", "diet", "sleep", "stress"
    intervention_details: Dict[str, Any]
    projection_weeks: int
    
    # Projected changes
    weight_change_kg: Optional[float] = None
    bmi_change: Optional[float] = None
    resting_hr_change: Optional[int] = None
    bp_systolic_change: Optional[int] = None
    bp_diastolic_change: Optional[int] = None
    
    # Risk score changes
    diabetes_risk_delta: Optional[float] = None
    cvd_risk_delta: Optional[float] = None
    overall_health_delta: Optional[float] = None
    
    confidence: float = 0.7
    explanation: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "intervention_type": self.intervention_type,
            "intervention_details": self.intervention_details,
            "projection_weeks": self.projection_weeks,
            "weight_change_kg": self.weight_change_kg,
            "bmi_change": self.bmi_change,
            "resting_hr_change": self.resting_hr_change,
            "bp_systolic_change": self.bp_systolic_change,
            "bp_diastolic_change": self.bp_diastolic_change,
            "diabetes_risk_delta": self.diabetes_risk_delta,
            "cvd_risk_delta": self.cvd_risk_delta,
            "overall_health_delta": self.overall_health_delta,
            "confidence": self.confidence,
            "explanation": self.explanation
        }


@dataclass
class SafetyValidation:
    """
    Result of safety validation for an intervention.
    """
    is_safe: bool
    severity: AlertSeverity
    reasons: List[str]
    recommendations: List[str]
    requires_doctor_approval: bool
    contraindications_found: List[str] = field(default_factory=list)
    interactions_found: List[Dict[str, Any]] = field(default_factory=list)
    lab_concerns: List[str] = field(default_factory=list)
    # Causal explanation tree for this validation
    explanation: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "is_safe": self.is_safe,
            "severity": self.severity.value,
            "reasons": self.reasons,
            "recommendations": self.recommendations,
            "requires_doctor_approval": self.requires_doctor_approval,
            "contraindications_found": self.contraindications_found,
            "interactions_found": self.interactions_found,
            "lab_concerns": self.lab_concerns,
            "explanation": self.explanation,
        }


@dataclass
class RiskPoint:
    """A single point on a risk trajectory."""
    days_from_now: int
    risk_score: float
    confidence_low: float
    confidence_high: float


@dataclass
class RiskTrajectory:
    """
    Multi-horizon risk forecast for a specific risk type.
    """
    risk_type: str  # "diabetes", "cardiovascular", "renal", etc.
    current_risk: float
    trajectory: List[RiskPoint]
    trend: str  # "improving", "stable", "worsening"
    key_drivers: List[str]
    explanation: str
    interventions_modeled: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "risk_type": self.risk_type,
            "current_risk": self.current_risk,
            "trajectory": [
                {
                    "days_from_now": p.days_from_now,
                    "risk_score": p.risk_score,
                    "confidence_low": p.confidence_low,
                    "confidence_high": p.confidence_high
                }
                for p in self.trajectory
            ],
            "trend": self.trend,
            "key_drivers": self.key_drivers,
            "explanation": self.explanation,
            "interventions_modeled": self.interventions_modeled
        }


@dataclass
class AccumulationWarning:
    """Warning for dangerous drug accumulation."""
    drug_name: str
    severity: AlertSeverity
    estimated_accumulation_factor: float
    reason: str
    recommendation: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "drug_name": self.drug_name,
            "severity": self.severity.value,
            "estimated_accumulation_factor": self.estimated_accumulation_factor,
            "reason": self.reason,
            "recommendation": self.recommendation
        }


@dataclass
class IRILState:
    """
    Extended twin state with IRIL intelligence layer.
    Wraps the base TwinState with continuous monitoring data.
    """
    patient_id: str
    timestamp: datetime
    
    # Core state (reference to simulation_orchestrator.TwinState)
    base_state_id: str
    
    # Active drug concentrations
    plasma_concentrations: List[PlasmaConcentration] = field(default_factory=list)
    
    # Active predictions
    lab_predictions: List[LabPrediction] = field(default_factory=list)
    risk_trajectories: List[RiskTrajectory] = field(default_factory=list)
    
    # Safety status
    active_warnings: List[SafetyValidation] = field(default_factory=list)
    accumulation_risks: List[AccumulationWarning] = field(default_factory=list)
    
    # Prescription tracking
    prescription_sources: Dict[str, PrescriptionSource] = field(default_factory=dict)
    
    # Last update timestamps
    last_vitals_update: Optional[datetime] = None
    last_lab_update: Optional[datetime] = None
    last_prescription_update: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "patient_id": self.patient_id,
            "timestamp": self.timestamp.isoformat(),
            "base_state_id": self.base_state_id,
            "plasma_concentrations": [p.to_dict() for p in self.plasma_concentrations],
            "lab_predictions": [l.to_dict() for l in self.lab_predictions],
            "risk_trajectories": [r.to_dict() for r in self.risk_trajectories],
            "active_warnings": [w.to_dict() for w in self.active_warnings],
            "accumulation_risks": [a.to_dict() for a in self.accumulation_risks],
            "prescription_sources": {k: v.value for k, v in self.prescription_sources.items()},
            "last_vitals_update": self.last_vitals_update.isoformat() if self.last_vitals_update else None,
            "last_lab_update": self.last_lab_update.isoformat() if self.last_lab_update else None,
            "last_prescription_update": self.last_prescription_update.isoformat() if self.last_prescription_update else None
        }


@dataclass
class ClinicalAlert:
    """
    A clinical alert generated by IRIL.
    """
    alert_id: str
    patient_id: str
    timestamp: datetime
    severity: AlertSeverity
    category: str  # "interaction", "accumulation", "lab_concern", "adherence", etc.
    title: str
    message: str
    recommended_actions: List[str]
    related_items: List[str]  # Medications, labs, etc. involved
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "alert_id": self.alert_id,
            "patient_id": self.patient_id,
            "timestamp": self.timestamp.isoformat(),
            "severity": self.severity.value,
            "category": self.category,
            "title": self.title,
            "message": self.message,
            "recommended_actions": self.recommended_actions,
            "related_items": self.related_items,
            "acknowledged": self.acknowledged,
            "acknowledged_by": self.acknowledged_by,
            "acknowledged_at": self.acknowledged_at.isoformat() if self.acknowledged_at else None
        }
