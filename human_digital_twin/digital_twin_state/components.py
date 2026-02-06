"""
Digital Twin State Components - Immutable subcomponents.

All components use frozen dataclasses for immutability.
Each includes confidence levels and source tracking.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import uuid


# =============================================================================
# Enums
# =============================================================================

class DataSource(str, Enum):
    """Source of data."""
    WEARABLE = "wearable"
    MANUAL = "manual"
    EHR = "ehr"
    LAB = "lab"
    SIMULATION = "simulation"
    DERIVED = "derived"


class TrendDirection(str, Enum):
    """Direction of a trend."""
    IMPROVING = "improving"
    STABLE = "stable"
    WORSENING = "worsening"
    UNKNOWN = "unknown"


class OrganStatus(str, Enum):
    """Organ health status."""
    HEALTHY = "healthy"
    MILD_STRESS = "mild_stress"
    MODERATE_STRESS = "moderate_stress"
    SIGNIFICANT_STRESS = "significant_stress"
    SEVERE_STRESS = "severe_stress"


class EvidenceStrength(str, Enum):
    """Strength of evidence."""
    WEAK = "weak"
    MODERATE = "moderate"
    STRONG = "strong"
    DEFINITIVE = "definitive"


# =============================================================================
# VitalsState
# =============================================================================

@dataclass(frozen=True)
class VitalsState:
    """
    Immutable snapshot of patient vital signs with confidence tracking.
    """
    # Core vitals
    heart_rate: Optional[int] = None  # bpm
    systolic_bp: Optional[int] = None  # mmHg
    diastolic_bp: Optional[int] = None  # mmHg
    spo2: Optional[int] = None  # % oxygen saturation
    respiratory_rate: Optional[int] = None  # breaths/min
    temperature: Optional[float] = None  # Celsius
    
    # Extended vitals
    hrv: Optional[float] = None  # Heart Rate Variability (ms)
    resting_heart_rate: Optional[int] = None  # bpm
    
    # Body metrics
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None
    bmi: Optional[float] = None
    
    # Metadata
    measured_at: datetime = field(default_factory=datetime.utcnow)
    source: DataSource = DataSource.MANUAL
    confidence: float = 0.9  # 0.0-1.0
    
    @property
    def blood_pressure(self) -> Optional[Tuple[int, int]]:
        """Return blood pressure as tuple (systolic, diastolic)."""
        if self.systolic_bp and self.diastolic_bp:
            return (self.systolic_bp, self.diastolic_bp)
        return None
    
    @property
    def mean_arterial_pressure(self) -> Optional[float]:
        """Calculate Mean Arterial Pressure (MAP)."""
        if self.systolic_bp and self.diastolic_bp:
            return self.diastolic_bp + (self.systolic_bp - self.diastolic_bp) / 3
        return None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "heart_rate": self.heart_rate,
            "systolic_bp": self.systolic_bp,
            "diastolic_bp": self.diastolic_bp,
            "spo2": self.spo2,
            "respiratory_rate": self.respiratory_rate,
            "temperature": self.temperature,
            "hrv": self.hrv,
            "resting_heart_rate": self.resting_heart_rate,
            "weight_kg": self.weight_kg,
            "height_cm": self.height_cm,
            "bmi": self.bmi,
            "measured_at": self.measured_at.isoformat(),
            "source": self.source.value,
            "confidence": self.confidence,
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VitalsState":
        return cls(
            heart_rate=data.get("heart_rate"),
            systolic_bp=data.get("systolic_bp"),
            diastolic_bp=data.get("diastolic_bp"),
            spo2=data.get("spo2"),
            respiratory_rate=data.get("respiratory_rate"),
            temperature=data.get("temperature"),
            hrv=data.get("hrv"),
            resting_heart_rate=data.get("resting_heart_rate"),
            weight_kg=data.get("weight_kg"),
            height_cm=data.get("height_cm"),
            bmi=data.get("bmi"),
            source=DataSource(data.get("source", "manual")),
            confidence=data.get("confidence", 0.9),
        )


# =============================================================================
# Organ Stress
# =============================================================================

@dataclass(frozen=True)
class OrganScore:
    """
    Individual organ stress assessment.
    """
    organ: str
    score: float  # 0.0 (healthy) to 1.0 (severe stress)
    status: OrganStatus
    contributing_factors: tuple = field(default_factory=tuple)
    protective_factors: tuple = field(default_factory=tuple)
    biomarkers_used: tuple = field(default_factory=tuple)
    confidence: float = 0.8
    last_assessed: datetime = field(default_factory=datetime.utcnow)
    
    @classmethod
    def healthy(cls, organ: str) -> "OrganScore":
        """Create a healthy organ score."""
        return cls(organ=organ, score=0.0, status=OrganStatus.HEALTHY)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "organ": self.organ,
            "score": self.score,
            "status": self.status.value,
            "contributing_factors": list(self.contributing_factors),
            "protective_factors": list(self.protective_factors),
            "biomarkers_used": list(self.biomarkers_used),
            "confidence": self.confidence,
            "last_assessed": self.last_assessed.isoformat(),
        }


@dataclass(frozen=True)
class OrganStressProfile:
    """
    Complete organ stress profile for patient.
    """
    liver: OrganScore
    kidney: OrganScore
    heart: OrganScore
    pancreas: OrganScore
    lungs: OrganScore = field(default_factory=lambda: OrganScore.healthy("lungs"))
    brain: OrganScore = field(default_factory=lambda: OrganScore.healthy("brain"))
    
    # Computed from which data sources
    computed_from: tuple = field(default_factory=lambda: ("labs", "medications", "conditions"))
    overall_stress: float = 0.0  # Weighted average
    assessed_at: datetime = field(default_factory=datetime.utcnow)
    
    @classmethod
    def default(cls) -> "OrganStressProfile":
        """Create a default healthy profile."""
        return cls(
            liver=OrganScore.healthy("liver"),
            kidney=OrganScore.healthy("kidney"),
            heart=OrganScore.healthy("heart"),
            pancreas=OrganScore.healthy("pancreas"),
        )
    
    def get_highest_stress_organ(self) -> OrganScore:
        """Return the organ with highest stress."""
        organs = [self.liver, self.kidney, self.heart, self.pancreas, self.lungs, self.brain]
        return max(organs, key=lambda o: o.score)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "liver": self.liver.to_dict(),
            "kidney": self.kidney.to_dict(),
            "heart": self.heart.to_dict(),
            "pancreas": self.pancreas.to_dict(),
            "lungs": self.lungs.to_dict(),
            "brain": self.brain.to_dict(),
            "overall_stress": self.overall_stress,
            "computed_from": list(self.computed_from),
            "assessed_at": self.assessed_at.isoformat(),
        }


# =============================================================================
# Medication Exposure
# =============================================================================

@dataclass(frozen=True)
class MedicationExposure:
    """
    Medication exposure history with pharmacokinetic data.
    """
    drug_name: str
    drug_class: str = ""
    
    # Timing
    start_date: datetime = field(default_factory=datetime.utcnow)
    end_date: Optional[datetime] = None
    
    # Dosing
    current_dose: str = ""
    frequency: str = ""
    route: str = "oral"  # oral, iv, topical, etc.
    
    # Cumulative exposure
    cumulative_dose_mg: float = 0.0
    exposure_days: int = 0
    
    # Pharmacokinetics (if known)
    half_life_hours: Optional[float] = None
    peak_plasma_concentration: Optional[float] = None  # ng/mL
    current_plasma_concentration: Optional[float] = None  # ng/mL
    steady_state_reached: bool = False
    
    # Tracking
    adherence_rate: float = 1.0  # 0.0-1.0
    missed_doses: int = 0
    source: DataSource = DataSource.EHR
    
    @property
    def is_active(self) -> bool:
        """Check if medication is currently active."""
        return self.end_date is None
    
    @property
    def exposure_weeks(self) -> int:
        """Calculate exposure in weeks."""
        return self.exposure_days // 7
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "drug_name": self.drug_name,
            "drug_class": self.drug_class,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "current_dose": self.current_dose,
            "frequency": self.frequency,
            "route": self.route,
            "cumulative_dose_mg": self.cumulative_dose_mg,
            "exposure_days": self.exposure_days,
            "exposure_weeks": self.exposure_weeks,
            "half_life_hours": self.half_life_hours,
            "peak_plasma_concentration": self.peak_plasma_concentration,
            "current_plasma_concentration": self.current_plasma_concentration,
            "steady_state_reached": self.steady_state_reached,
            "adherence_rate": self.adherence_rate,
            "is_active": self.is_active,
        }


# =============================================================================
# Lab Trends
# =============================================================================

@dataclass(frozen=True)
class LabTrend:
    """
    Lab value trend with interpretation.
    """
    lab_name: str
    lab_code: str = ""  # LOINC code
    unit: str = ""
    
    # Historical values (most recent last)
    values: tuple = field(default_factory=tuple)
    timestamps: tuple = field(default_factory=tuple)
    
    # Current value
    current_value: Optional[float] = None
    
    # Reference range
    reference_low: Optional[float] = None
    reference_high: Optional[float] = None
    
    # Trend analysis
    trend_direction: TrendDirection = TrendDirection.UNKNOWN
    velocity: float = 0.0  # Rate of change per day
    acceleration: float = 0.0  # Change in velocity
    
    # Interpretation
    interpretation: str = ""
    clinical_significance: str = ""  # "normal", "abnormal_low", "abnormal_high", "critical"
    
    confidence: float = 0.9
    
    @property
    def is_in_range(self) -> Optional[bool]:
        """Check if current value is in reference range."""
        if self.current_value is None:
            return None
        if self.reference_low is not None and self.current_value < self.reference_low:
            return False
        if self.reference_high is not None and self.current_value > self.reference_high:
            return False
        return True
    
    @property
    def percent_of_range(self) -> Optional[float]:
        """Calculate where current value falls in reference range (0-100)."""
        if None in (self.current_value, self.reference_low, self.reference_high):
            return None
        if self.reference_high == self.reference_low:
            return 50.0
        return ((self.current_value - self.reference_low) / 
                (self.reference_high - self.reference_low)) * 100
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "lab_name": self.lab_name,
            "lab_code": self.lab_code,
            "unit": self.unit,
            "current_value": self.current_value,
            "values": list(self.values),
            "timestamps": [t.isoformat() if isinstance(t, datetime) else t for t in self.timestamps],
            "reference_range": {"low": self.reference_low, "high": self.reference_high},
            "trend_direction": self.trend_direction.value,
            "velocity": self.velocity,
            "interpretation": self.interpretation,
            "clinical_significance": self.clinical_significance,
            "is_in_range": self.is_in_range,
            "confidence": self.confidence,
        }


# =============================================================================
# Risk with Confidence
# =============================================================================

@dataclass(frozen=True)
class ConfidentRisk:
    """
    Risk assessment with confidence and uncertainty quantification.
    """
    risk_type: str
    display_name: str
    
    # Probability
    probability: float  # 0.0 to 1.0
    risk_level: str  # "low", "moderate", "high", "critical"
    
    # Uncertainty
    confidence: float  # Model confidence in prediction
    uncertainty_low: float = 0.0  # Lower bound of probability
    uncertainty_high: float = 0.0  # Upper bound of probability
    
    # Evidence
    evidence_strength: EvidenceStrength = EvidenceStrength.MODERATE
    contributors: tuple = field(default_factory=tuple)
    protective_factors: tuple = field(default_factory=tuple)
    
    # Recommendations
    recommendations: tuple = field(default_factory=tuple)
    
    # Model info
    model_name: str = ""
    model_version: str = ""
    computed_at: datetime = field(default_factory=datetime.utcnow)
    
    @property
    def uncertainty_range(self) -> Tuple[float, float]:
        """Return uncertainty as (low, high) tuple."""
        return (self.uncertainty_low, self.uncertainty_high)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "risk_type": self.risk_type,
            "display_name": self.display_name,
            "probability": self.probability,
            "risk_level": self.risk_level,
            "confidence": self.confidence,
            "uncertainty_range": self.uncertainty_range,
            "evidence_strength": self.evidence_strength.value,
            "contributors": list(self.contributors),
            "protective_factors": list(self.protective_factors),
            "recommendations": list(self.recommendations),
            "model_name": self.model_name,
            "computed_at": self.computed_at.isoformat(),
        }


@dataclass(frozen=True)
class RiskProfileWithConfidence:
    """
    Complete risk profile with confidence levels.
    """
    overall_score: int  # 0-100 health score
    overall_confidence: float  # Confidence in overall score
    score_interpretation: str
    
    risks: tuple = field(default_factory=tuple)  # Tuple of ConfidentRisk
    
    top_recommendations: tuple = field(default_factory=tuple)
    suggested_tests: tuple = field(default_factory=tuple)
    
    assessed_at: datetime = field(default_factory=datetime.utcnow)
    
    @property
    def highest_risk(self) -> Optional[ConfidentRisk]:
        """Return the highest probability risk."""
        if not self.risks:
            return None
        return max(self.risks, key=lambda r: r.probability)
    
    @property
    def critical_risks(self) -> List[ConfidentRisk]:
        """Return all critical-level risks."""
        return [r for r in self.risks if r.risk_level == "critical"]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_score": self.overall_score,
            "overall_confidence": self.overall_confidence,
            "score_interpretation": self.score_interpretation,
            "risks": [r.to_dict() for r in self.risks],
            "top_recommendations": list(self.top_recommendations),
            "suggested_tests": list(self.suggested_tests),
            "assessed_at": self.assessed_at.isoformat(),
        }
