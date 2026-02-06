"""
Twin State - Immutable Patient Digital Twin Representation.

This module defines the core data structures for representing a patient's
digital twin state at any point in time. All states are immutable (frozen)
to ensure audit trail integrity and enable time-travel debugging.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
from enum import Enum
import uuid


class ActivityLevel(str, Enum):
    """Patient activity level classification."""
    SEDENTARY = "sedentary"
    LIGHT = "light"
    MODERATE = "moderate"
    ACTIVE = "active"
    VERY_ACTIVE = "very_active"


@dataclass(frozen=True)
class VitalsSnapshot:
    """Immutable snapshot of patient vital signs."""
    heart_rate: Optional[int] = None  # bpm
    systolic_bp: Optional[int] = None  # mmHg
    diastolic_bp: Optional[int] = None  # mmHg
    temperature: Optional[float] = None  # Fahrenheit
    spo2: Optional[int] = None  # % oxygen saturation
    respiratory_rate: Optional[int] = None  # breaths/min
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None
    bmi: Optional[float] = None
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "VitalsSnapshot":
        """Create VitalsSnapshot from dictionary."""
        return cls(
            heart_rate=data.get("heart_rate"),
            systolic_bp=data.get("systolic_bp") or data.get("systolicBP"),
            diastolic_bp=data.get("diastolic_bp") or data.get("diastolicBP"),
            temperature=data.get("temperature"),
            spo2=data.get("spo2") or data.get("spO2"),
            respiratory_rate=data.get("respiratory_rate") or data.get("respiratoryRate"),
            weight_kg=data.get("weight_kg") or data.get("weight"),
            height_cm=data.get("height_cm") or data.get("height"),
            bmi=data.get("bmi")
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "heart_rate": self.heart_rate,
            "systolic_bp": self.systolic_bp,
            "diastolic_bp": self.diastolic_bp,
            "temperature": self.temperature,
            "spo2": self.spo2,
            "respiratory_rate": self.respiratory_rate,
            "weight_kg": self.weight_kg,
            "height_cm": self.height_cm,
            "bmi": self.bmi
        }


@dataclass(frozen=True)
class RiskScore:
    """Individual risk assessment result."""
    risk_type: str
    display_name: str
    risk_level: str  # "low", "moderate", "high", "critical"
    probability: float  # 0.0 to 1.0
    factors: tuple  # Contributing factors (immutable)
    recommendations: tuple  # Recommended actions (immutable)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RiskScore":
        """Create RiskScore from dictionary."""
        return cls(
            risk_type=data.get("type", "unknown"),
            display_name=data.get("display_name", "Unknown Risk"),
            risk_level=data.get("risk_level", "unknown"),
            probability=data.get("probability", 0.0),
            factors=tuple(data.get("factors", [])),
            recommendations=tuple(data.get("recommendations", []))
        )


@dataclass(frozen=True)
class RiskProfile:
    """Complete risk profile for a patient."""
    overall_score: int  # 0-100 health score
    score_interpretation: str
    risks: tuple  # Tuple of RiskScore objects
    top_recommendations: tuple
    suggested_tests: tuple
    assessed_at: datetime
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RiskProfile":
        """Create RiskProfile from risk assessment response."""
        return cls(
            overall_score=data.get("overall_score", 75),
            score_interpretation=data.get("score_interpretation", ""),
            risks=tuple(
                RiskScore.from_dict(r) for r in data.get("risks", [])
            ),
            top_recommendations=tuple(data.get("recommendations", [])),
            suggested_tests=tuple(data.get("suggested_tests", [])),
            assessed_at=datetime.fromisoformat(
                data.get("assessed_at", datetime.utcnow().isoformat())
            )
        )


@dataclass(frozen=True)
class Interaction:
    """Detected interaction between medications/supplements/foods."""
    interaction_type: str  # drug_drug, drug_food, drug_supplement
    severity: str  # minor, moderate, major, contraindicated
    item1: str
    item2: str
    description: str
    mechanism: str
    recommendation: str
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Interaction":
        """Create Interaction from dictionary."""
        return cls(
            interaction_type=data.get("type", "unknown"),
            severity=data.get("severity", "unknown"),
            item1=data.get("item1", ""),
            item2=data.get("item2", ""),
            description=data.get("description", ""),
            mechanism=data.get("mechanism", ""),
            recommendation=data.get("recommendation", "")
        )


@dataclass(frozen=True)
class SupplementSchedule:
    """Optimized supplement timing schedule."""
    morning_empty: tuple
    morning_with_breakfast: tuple
    afternoon: tuple
    evening_with_dinner: tuple
    bedtime: tuple
    warnings: tuple
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SupplementSchedule":
        """Create SupplementSchedule from timing optimizer output."""
        return cls(
            morning_empty=tuple(data.get("morning_empty", [])),
            morning_with_breakfast=tuple(data.get("morning_with_breakfast", [])),
            afternoon=tuple(data.get("afternoon", [])),
            evening_with_dinner=tuple(data.get("evening_with_dinner", [])),
            bedtime=tuple(data.get("bedtime", [])),
            warnings=tuple(data.get("warnings", []))
        )


@dataclass(frozen=True)
class TwinState:
    """
    Immutable snapshot of a patient's digital twin at a specific point in time.
    
    This is the core data structure for the simulation orchestrator. All changes
    to patient state create new TwinState objects, preserving the complete
    history for audit trails and explainability.
    
    Attributes:
        state_id: Unique identifier for this state snapshot
        patient_id: Reference to the patient
        timestamp: When this state was computed
        
        # Demographics
        first_name, last_name: Patient name
        age: Current age in years
        gender: "male" or "female"
        date_of_birth: Patient DOB
        
        # Current Vitals
        vitals: VitalsSnapshot with current readings
        
        # Medications & Supplements
        medications: Current active medications
        supplements: Current active supplements
        allergies: Known allergies
        
        # Lifestyle
        activity_level: Patient activity classification
        smoking_status: Current/former/never
        alcohol_consumption: Frequency descriptor
        
        # Computed Results (cached)
        risk_profile: Complete risk assessment
        active_interactions: Detected interactions
        supplement_schedule: Optimized timing
        
        # Lineage for Explainability
        derived_from: Parent state ID (if this state was derived)
        derivation_reason: Why this state was created
    """
    # Identity
    state_id: str
    patient_id: str
    timestamp: datetime
    
    # Demographics
    first_name: str = ""
    last_name: str = ""
    age: int = 0
    gender: str = "unknown"
    date_of_birth: Optional[datetime] = None
    
    # Current Vitals
    vitals: VitalsSnapshot = field(default_factory=lambda: VitalsSnapshot())
    
    # Medications & Supplements
    medications: tuple = field(default_factory=tuple)
    supplements: tuple = field(default_factory=tuple)
    allergies: tuple = field(default_factory=tuple)
    conditions: tuple = field(default_factory=tuple)
    
    # Lifestyle
    activity_level: ActivityLevel = ActivityLevel.MODERATE
    smoking_status: str = "never"
    alcohol_consumption: str = "none"
    
    # Computed Results
    risk_profile: Optional[RiskProfile] = None
    active_interactions: tuple = field(default_factory=tuple)
    supplement_schedule: Optional[SupplementSchedule] = None
    
    # Nutrition
    daily_calories: Optional[int] = None
    nutrient_deficiencies: tuple = field(default_factory=tuple)
    
    # Lineage
    derived_from: Optional[str] = None
    derivation_reason: Optional[str] = None
    
    @classmethod
    def create_new(
        cls,
        patient_id: str,
        **kwargs
    ) -> "TwinState":
        """Factory method to create a new TwinState with auto-generated ID."""
        return cls(
            state_id=str(uuid.uuid4()),
            patient_id=patient_id,
            timestamp=datetime.utcnow(),
            **kwargs
        )
    
    def derive(
        self,
        reason: str,
        **changes
    ) -> "TwinState":
        """
        Create a new state derived from this one with specified changes.
        
        This method creates a new immutable state while preserving lineage
        for audit trail and explainability.
        
        Args:
            reason: Human-readable reason for the derivation
            **changes: Fields to change in the new state
            
        Returns:
            New TwinState with changes applied and lineage recorded
        """
        # Get current state as dict
        current_data = {
            "patient_id": self.patient_id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "age": self.age,
            "gender": self.gender,
            "date_of_birth": self.date_of_birth,
            "vitals": self.vitals,
            "medications": self.medications,
            "supplements": self.supplements,
            "allergies": self.allergies,
            "conditions": self.conditions,
            "activity_level": self.activity_level,
            "smoking_status": self.smoking_status,
            "alcohol_consumption": self.alcohol_consumption,
            "risk_profile": self.risk_profile,
            "active_interactions": self.active_interactions,
            "supplement_schedule": self.supplement_schedule,
            "daily_calories": self.daily_calories,
            "nutrient_deficiencies": self.nutrient_deficiencies,
        }
        
        # Apply changes
        current_data.update(changes)
        
        # Create new state with lineage
        return TwinState(
            state_id=str(uuid.uuid4()),
            timestamp=datetime.utcnow(),
            derived_from=self.state_id,
            derivation_reason=reason,
            **current_data
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return {
            "state_id": self.state_id,
            "patient_id": self.patient_id,
            "timestamp": self.timestamp.isoformat(),
            "demographics": {
                "first_name": self.first_name,
                "last_name": self.last_name,
                "age": self.age,
                "gender": self.gender,
                "date_of_birth": self.date_of_birth.isoformat() if self.date_of_birth else None
            },
            "vitals": self.vitals.to_dict() if self.vitals else None,
            "medications": list(self.medications),
            "supplements": list(self.supplements),
            "allergies": list(self.allergies),
            "conditions": list(self.conditions),
            "lifestyle": {
                "activity_level": self.activity_level.value if isinstance(self.activity_level, ActivityLevel) else self.activity_level,
                "smoking_status": self.smoking_status,
                "alcohol_consumption": self.alcohol_consumption
            },
            "risk_profile": {
                "overall_score": self.risk_profile.overall_score,
                "interpretation": self.risk_profile.score_interpretation,
                "risks": [
                    {
                        "type": r.risk_type,
                        "display_name": r.display_name,
                        "level": r.risk_level,
                        "probability": r.probability
                    }
                    for r in self.risk_profile.risks
                ],
                "recommendations": list(self.risk_profile.top_recommendations),
                "suggested_tests": list(self.risk_profile.suggested_tests)
            } if self.risk_profile else None,
            "active_interactions": [
                {
                    "type": i.interaction_type,
                    "severity": i.severity,
                    "item1": i.item1,
                    "item2": i.item2,
                    "description": i.description
                }
                for i in self.active_interactions
            ] if self.active_interactions else [],
            "supplement_schedule": {
                "morning_empty": list(self.supplement_schedule.morning_empty),
                "morning_with_breakfast": list(self.supplement_schedule.morning_with_breakfast),
                "afternoon": list(self.supplement_schedule.afternoon),
                "evening_with_dinner": list(self.supplement_schedule.evening_with_dinner),
                "bedtime": list(self.supplement_schedule.bedtime)
            } if self.supplement_schedule else None,
            "lineage": {
                "derived_from": self.derived_from,
                "reason": self.derivation_reason
            } if self.derived_from else None
        }
    
    def get_summary(self) -> str:
        """Generate a human-readable summary of this state."""
        lines = [
            f"Digital Twin State: {self.first_name} {self.last_name}",
            f"Captured: {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}",
            f"Age: {self.age} | Gender: {self.gender}",
        ]
        
        if self.vitals and self.vitals.heart_rate:
            lines.append(f"Heart Rate: {self.vitals.heart_rate} bpm")
        
        if self.risk_profile:
            lines.append(f"Health Score: {self.risk_profile.overall_score}/100")
            lines.append(f"Interpretation: {self.risk_profile.score_interpretation}")
        
        if self.medications:
            lines.append(f"Medications: {', '.join(self.medications)}")
        
        if self.active_interactions:
            major = [i for i in self.active_interactions if i.severity in ("major", "contraindicated")]
            if major:
                lines.append(f"⚠️ {len(major)} Major Interaction(s) Detected!")
        
        return "\n".join(lines)
