"""
Prediction Horizon - Future state predictions with uncertainty.

Represents predicted states at various time horizons.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum


class SimulationMethod(str, Enum):
    """Method used for prediction."""
    RULE_BASED = "rule_based"
    STATISTICAL = "statistical"
    MACHINE_LEARNING = "machine_learning"
    HYBRID = "hybrid"
    MONTE_CARLO = "monte_carlo"


@dataclass(frozen=True)
class PredictedVitals:
    """Predicted vital signs at a future time."""
    heart_rate: Optional[int] = None
    systolic_bp: Optional[int] = None
    diastolic_bp: Optional[int] = None
    weight_kg: Optional[float] = None
    
    # Uncertainty ranges
    hr_range: Tuple[int, int] = (60, 80)
    sbp_range: Tuple[int, int] = (110, 130)
    dbp_range: Tuple[int, int] = (70, 85)
    
    confidence: float = 0.7
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "heart_rate": {"value": self.heart_rate, "range": self.hr_range},
            "systolic_bp": {"value": self.systolic_bp, "range": self.sbp_range},
            "diastolic_bp": {"value": self.diastolic_bp, "range": self.dbp_range},
            "weight_kg": self.weight_kg,
            "confidence": self.confidence,
        }


@dataclass(frozen=True)
class PredictedRisk:
    """Predicted risk at a future time."""
    risk_type: str
    current_probability: float
    predicted_probability: float
    probability_low: float  # Lower bound
    probability_high: float  # Upper bound
    trend: str  # "improving", "stable", "worsening"
    confidence: float = 0.7
    
    @property
    def change(self) -> float:
        """Calculate change from current."""
        return self.predicted_probability - self.current_probability
    
    @property
    def change_percent(self) -> float:
        """Calculate percent change."""
        if self.current_probability == 0:
            return 0.0
        return (self.change / self.current_probability) * 100
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "risk_type": self.risk_type,
            "current_probability": self.current_probability,
            "predicted_probability": self.predicted_probability,
            "probability_range": (self.probability_low, self.probability_high),
            "change": self.change,
            "change_percent": self.change_percent,
            "trend": self.trend,
            "confidence": self.confidence,
        }


@dataclass(frozen=True)
class PredictedLab:
    """Predicted lab value at a future time."""
    lab_name: str
    current_value: Optional[float]
    predicted_value: float
    value_low: float
    value_high: float
    unit: str = ""
    trend: str = "stable"
    confidence: float = 0.7
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "lab_name": self.lab_name,
            "current_value": self.current_value,
            "predicted_value": self.predicted_value,
            "value_range": (self.value_low, self.value_high),
            "unit": self.unit,
            "trend": self.trend,
            "confidence": self.confidence,
        }


@dataclass(frozen=True)
class PredictionHorizon:
    """
    Predicted state at a specific time horizon.
    """
    horizon_days: int  # 7, 30, 90, 365
    prediction_date: datetime  # When this prediction is for
    computed_at: datetime = field(default_factory=datetime.utcnow)
    
    # Predicted components
    predicted_vitals: Optional[PredictedVitals] = None
    predicted_risks: tuple = field(default_factory=tuple)  # Tuple[PredictedRisk]
    predicted_labs: tuple = field(default_factory=tuple)  # Tuple[PredictedLab]
    
    # Organ stress predictions
    predicted_organ_stress: Dict[str, float] = field(default_factory=dict)
    
    # Overall uncertainty
    overall_uncertainty: float = 0.3  # 0.0 = certain, 1.0 = completely uncertain
    overall_confidence: float = 0.7
    
    # Assumptions (what we assume stays constant)
    assumptions: tuple = field(default_factory=tuple)
    
    # Simulation metadata
    simulation_method: SimulationMethod = SimulationMethod.HYBRID
    simulations_run: int = 0  # For Monte Carlo
    
    # Scenarios
    best_case_summary: str = ""
    worst_case_summary: str = ""
    most_likely_summary: str = ""
    
    @classmethod
    def create_horizon(
        cls,
        days: int,
        base_date: datetime = None
    ) -> "PredictionHorizon":
        """Factory to create a prediction horizon."""
        from datetime import timedelta
        if base_date is None:
            base_date = datetime.utcnow()
        return cls(
            horizon_days=days,
            prediction_date=base_date + timedelta(days=days),
        )
    
    def get_risk_prediction(self, risk_type: str) -> Optional[PredictedRisk]:
        """Get prediction for a specific risk type."""
        for r in self.predicted_risks:
            if r.risk_type == risk_type:
                return r
        return None
    
    def get_lab_prediction(self, lab_name: str) -> Optional[PredictedLab]:
        """Get prediction for a specific lab."""
        for l in self.predicted_labs:
            if l.lab_name.lower() == lab_name.lower():
                return l
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "horizon_days": self.horizon_days,
            "prediction_date": self.prediction_date.isoformat(),
            "computed_at": self.computed_at.isoformat(),
            "predicted_vitals": self.predicted_vitals.to_dict() if self.predicted_vitals else None,
            "predicted_risks": [r.to_dict() for r in self.predicted_risks],
            "predicted_labs": [l.to_dict() for l in self.predicted_labs],
            "predicted_organ_stress": self.predicted_organ_stress,
            "overall_uncertainty": self.overall_uncertainty,
            "overall_confidence": self.overall_confidence,
            "assumptions": list(self.assumptions),
            "simulation_method": self.simulation_method.value,
            "simulations_run": self.simulations_run,
            "scenarios": {
                "best_case": self.best_case_summary,
                "worst_case": self.worst_case_summary,
                "most_likely": self.most_likely_summary,
            },
        }


@dataclass(frozen=True)
class PredictionSet:
    """
    Complete set of predictions at multiple horizons.
    """
    patient_id: str
    computed_at: datetime = field(default_factory=datetime.utcnow)
    
    # Standard horizons
    horizon_7d: Optional[PredictionHorizon] = None
    horizon_30d: Optional[PredictionHorizon] = None
    horizon_90d: Optional[PredictionHorizon] = None
    horizon_365d: Optional[PredictionHorizon] = None
    
    # Custom horizons
    custom_horizons: tuple = field(default_factory=tuple)
    
    def get_horizon(self, days: int) -> Optional[PredictionHorizon]:
        """Get prediction for specific horizon."""
        mapping = {
            7: self.horizon_7d,
            30: self.horizon_30d,
            90: self.horizon_90d,
            365: self.horizon_365d,
        }
        if days in mapping:
            return mapping[days]
        for h in self.custom_horizons:
            if h.horizon_days == days:
                return h
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "patient_id": self.patient_id,
            "computed_at": self.computed_at.isoformat(),
            "horizons": {
                "7d": self.horizon_7d.to_dict() if self.horizon_7d else None,
                "30d": self.horizon_30d.to_dict() if self.horizon_30d else None,
                "90d": self.horizon_90d.to_dict() if self.horizon_90d else None,
                "365d": self.horizon_365d.to_dict() if self.horizon_365d else None,
            },
            "custom_horizons": [h.to_dict() for h in self.custom_horizons],
        }
