"""
Unified Digital Twin State - The main state object.

Represents a complete patient digital twin snapshot including:
- Current physiological state
- Historical state (via timeline reference)
- Predicted future states
- Full causality metadata
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any
import uuid

from .components import (
    VitalsState, OrganStressProfile, MedicationExposure,
    LabTrend, RiskProfileWithConfidence, DataSource,
)
from .prediction_horizon import PredictionHorizon, PredictionSet
from .causality import CausalityRecord, TriggerType, EvidenceReference


@dataclass(frozen=True)
class UnifiedDigitalTwinState:
    """
    Immutable snapshot of a patient's complete digital twin.
    
    This is the primary state object that represents a patient at a
    specific point in time. All changes create new states via derive().
    
    Attributes:
        state_id: Unique identifier for this state snapshot
        patient_id: Patient this state belongs to
        timestamp: When this state was computed
        version: Monotonically increasing version number
        
        # Current Snapshot
        vitals: Current vital signs
        organ_stress: Organ stress profile
        active_medications: Currently active medications
        active_supplements: Currently active supplements
        conditions: Active medical conditions
        allergies: Known allergies
        
        # Computed Current
        risk_profile: Complete risk assessment with confidence
        active_interactions: Detected interactions
        active_alerts: Current alerts
        
        # Historical (exposure and trends)
        medication_exposure: Full medication exposure history
        lab_trends: Lab value trends with interpretation
        vitals_history: Recent vitals snapshots
        
        # Predicted
        predictions: Predictions at various horizons
        
        # Explainability
        causality: Full causality record
    """
    # Identity
    state_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    patient_id: str = ""
    timestamp: datetime = field(default_factory=datetime.utcnow)
    version: int = 1
    
    # Demographics (cached for quick access)
    first_name: str = ""
    last_name: str = ""
    age: int = 0
    gender: str = "unknown"
    date_of_birth: Optional[datetime] = None
    
    # Current Snapshot
    vitals: VitalsState = field(default_factory=VitalsState)
    organ_stress: OrganStressProfile = field(default_factory=OrganStressProfile.default)
    
    # Active substances
    active_medications: tuple = field(default_factory=tuple)  # Tuple[str]
    active_supplements: tuple = field(default_factory=tuple)  # Tuple[str]
    conditions: tuple = field(default_factory=tuple)  # Tuple[str]
    allergies: tuple = field(default_factory=tuple)  # Tuple[str]
    
    # Lifestyle
    activity_level: str = "moderate"
    smoking_status: str = "never"
    alcohol_consumption: str = "none"
    
    # Computed Current
    risk_profile: Optional[RiskProfileWithConfidence] = None
    active_interactions: tuple = field(default_factory=tuple)
    active_alerts: tuple = field(default_factory=tuple)
    
    # Historical (exposure tracking)
    medication_exposure: tuple = field(default_factory=tuple)  # Tuple[MedicationExposure]
    lab_trends: tuple = field(default_factory=tuple)  # Tuple[LabTrend]
    vitals_history: tuple = field(default_factory=tuple)  # Last N VitalsState
    
    # Predicted
    predictions: Optional[PredictionSet] = None
    
    # Explainability
    causality: Optional[CausalityRecord] = None
    
    # Overall confidence
    overall_confidence: float = 0.9
    confidence_breakdown: Dict[str, float] = field(default_factory=dict)
    
    @classmethod
    def create_initial(
        cls,
        patient_id: str,
        first_name: str = "",
        last_name: str = "",
        **kwargs
    ) -> "UnifiedDigitalTwinState":
        """Create an initial state for a new patient."""
        causality = CausalityRecord.from_trigger(
            trigger_type=TriggerType.MANUAL_UPDATE,
            trigger_event=f"Initial state created for patient {patient_id}",
        )
        
        return cls(
            patient_id=patient_id,
            first_name=first_name,
            last_name=last_name,
            version=1,
            causality=causality,
            **kwargs
        )
    
    def derive(
        self,
        reason: str,
        trigger_type: TriggerType = TriggerType.MANUAL_UPDATE,
        evidence: List[EvidenceReference] = None,
        **changes
    ) -> "UnifiedDigitalTwinState":
        """
        Create a new state derived from this one.
        
        This is the primary way to update state. The new state maintains
        lineage to this state for auditability.
        
        Args:
            reason: Human-readable reason for the change
            trigger_type: Type of event that triggered this change
            evidence: Evidence supporting this change
            **changes: Fields to update
            
        Returns:
            New UnifiedDigitalTwinState with changes applied
        """
        # Build causality record
        causality = CausalityRecord.from_trigger(
            trigger_type=trigger_type,
            trigger_event=reason,
            parent_state_id=self.state_id,
            evidence=evidence or [],
        )
        
        # Collect current values
        current = {
            "patient_id": self.patient_id,
            "first_name": self.first_name,
            "last_name": self.last_name,
            "age": self.age,
            "gender": self.gender,
            "date_of_birth": self.date_of_birth,
            "vitals": self.vitals,
            "organ_stress": self.organ_stress,
            "active_medications": self.active_medications,
            "active_supplements": self.active_supplements,
            "conditions": self.conditions,
            "allergies": self.allergies,
            "activity_level": self.activity_level,
            "smoking_status": self.smoking_status,
            "alcohol_consumption": self.alcohol_consumption,
            "risk_profile": self.risk_profile,
            "active_interactions": self.active_interactions,
            "active_alerts": self.active_alerts,
            "medication_exposure": self.medication_exposure,
            "lab_trends": self.lab_trends,
            "vitals_history": self.vitals_history,
            "predictions": self.predictions,
            "overall_confidence": self.overall_confidence,
            "confidence_breakdown": self.confidence_breakdown,
        }
        
        # Apply changes
        current.update(changes)
        
        # Update vitals history if vitals changed
        if "vitals" in changes and self.vitals:
            history = list(self.vitals_history[-9:])  # Keep last 9
            history.append(self.vitals)  # Add current (which becomes historical)
            current["vitals_history"] = tuple(history)
        
        # Create new state
        return UnifiedDigitalTwinState(
            state_id=str(uuid.uuid4()),
            timestamp=datetime.utcnow(),
            version=self.version + 1,
            causality=causality,
            **current
        )
    
    def with_predictions(self, predictions: PredictionSet) -> "UnifiedDigitalTwinState":
        """Create new state with predictions updated."""
        return self.derive(
            reason="Predictions updated",
            trigger_type=TriggerType.SIMULATION,
            predictions=predictions
        )
    
    def with_risk_profile(self, risk_profile: RiskProfileWithConfidence) -> "UnifiedDigitalTwinState":
        """Create new state with risk profile updated."""
        return self.derive(
            reason="Risk assessment completed",
            trigger_type=TriggerType.RISK_RECALCULATION,
            risk_profile=risk_profile
        )
    
    def add_medication(self, medication: str, exposure: MedicationExposure = None) -> "UnifiedDigitalTwinState":
        """Create new state with medication added."""
        new_meds = tuple(list(self.active_medications) + [medication])
        new_exposure = self.medication_exposure
        if exposure:
            new_exposure = tuple(list(self.medication_exposure) + [exposure])
        
        return self.derive(
            reason=f"Added medication: {medication}",
            trigger_type=TriggerType.NEW_DRUG,
            active_medications=new_meds,
            medication_exposure=new_exposure
        )
    
    def remove_medication(self, medication: str) -> "UnifiedDigitalTwinState":
        """Create new state with medication removed."""
        new_meds = tuple(m for m in self.active_medications if m != medication)
        return self.derive(
            reason=f"Stopped medication: {medication}",
            trigger_type=TriggerType.DRUG_STOPPED,
            active_medications=new_meds
        )
    
    def update_vitals(self, vitals: VitalsState) -> "UnifiedDigitalTwinState":
        """Create new state with vitals updated."""
        return self.derive(
            reason="Vitals updated",
            trigger_type=TriggerType.WEARABLE_DATA,
            vitals=vitals
        )
    
    def add_lab_result(self, lab_trend: LabTrend) -> "UnifiedDigitalTwinState":
        """Create new state with new lab trend."""
        # Update or add lab trend
        existing = {lt.lab_name: lt for lt in self.lab_trends}
        existing[lab_trend.lab_name] = lab_trend
        new_trends = tuple(existing.values())
        
        return self.derive(
            reason=f"New lab result: {lab_trend.lab_name}",
            trigger_type=TriggerType.NEW_LAB,
            lab_trends=new_trends
        )
    
    def get_state_at(self, timestamp: datetime) -> Optional["UnifiedDigitalTwinState"]:
        """
        Time-travel: Get the state as it was at a given time.
        
        Note: Requires timeline to be attached. Returns None if not available.
        """
        # This would be implemented by StateStore with access to timeline
        return None
    
    def explain(self) -> str:
        """Generate human-readable explanation of this state."""
        lines = [
            f"=== Digital Twin State ===",
            f"Patient: {self.first_name} {self.last_name} ({self.patient_id})",
            f"State ID: {self.state_id[:8]}... (v{self.version})",
            f"Timestamp: {self.timestamp.strftime('%Y-%m-%d %H:%M:%S')}",
            f"Overall Confidence: {self.overall_confidence:.0%}",
            "",
        ]
        
        # Vitals
        if self.vitals:
            lines.append("--- Vitals ---")
            if self.vitals.heart_rate:
                lines.append(f"  Heart Rate: {self.vitals.heart_rate} bpm")
            if self.vitals.blood_pressure:
                lines.append(f"  Blood Pressure: {self.vitals.systolic_bp}/{self.vitals.diastolic_bp} mmHg")
            lines.append("")
        
        # Organ Stress
        if self.organ_stress:
            high_stress = self.organ_stress.get_highest_stress_organ()
            if high_stress.score > 0.3:
                lines.append(f"--- Organ Stress ---")
                lines.append(f"  Highest: {high_stress.organ} ({high_stress.status.value})")
                lines.append("")
        
        # Medications
        if self.active_medications:
            lines.append(f"--- Medications ({len(self.active_medications)}) ---")
            for med in self.active_medications[:5]:
                lines.append(f"  • {med}")
            lines.append("")
        
        # Risk Profile
        if self.risk_profile:
            lines.append(f"--- Risk Profile ---")
            lines.append(f"  Health Score: {self.risk_profile.overall_score}/100")
            if self.risk_profile.highest_risk:
                hr = self.risk_profile.highest_risk
                lines.append(f"  Highest Risk: {hr.display_name} ({hr.probability:.0%})")
            lines.append("")
        
        # Causality
        if self.causality:
            lines.append(f"--- Causality ---")
            lines.append(f"  Trigger: {self.causality.trigger_event}")
            if self.causality.derived_from_state_id:
                lines.append(f"  Derived from: {self.causality.derived_from_state_id[:8]}...")
            lines.append("")
        
        return "\n".join(lines)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to JSON-serializable dictionary."""
        return {
            "state_id": self.state_id,
            "patient_id": self.patient_id,
            "timestamp": self.timestamp.isoformat(),
            "version": self.version,
            "demographics": {
                "first_name": self.first_name,
                "last_name": self.last_name,
                "age": self.age,
                "gender": self.gender,
                "date_of_birth": self.date_of_birth.isoformat() if self.date_of_birth else None,
            },
            "vitals": self.vitals.to_dict() if self.vitals else None,
            "organ_stress": self.organ_stress.to_dict() if self.organ_stress else None,
            "active_medications": list(self.active_medications),
            "active_supplements": list(self.active_supplements),
            "conditions": list(self.conditions),
            "allergies": list(self.allergies),
            "lifestyle": {
                "activity_level": self.activity_level,
                "smoking_status": self.smoking_status,
                "alcohol_consumption": self.alcohol_consumption,
            },
            "risk_profile": self.risk_profile.to_dict() if self.risk_profile else None,
            "active_interactions": len(self.active_interactions),
            "active_alerts": len(self.active_alerts),
            "medication_exposure": [me.to_dict() for me in self.medication_exposure],
            "lab_trends": [lt.to_dict() for lt in self.lab_trends],
            "predictions": self.predictions.to_dict() if self.predictions else None,
            "causality": self.causality.to_dict() if self.causality else None,
            "overall_confidence": self.overall_confidence,
            "confidence_breakdown": self.confidence_breakdown,
        }
    
    def to_summary_dict(self) -> Dict[str, Any]:
        """Generate a compact summary for UI."""
        return {
            "state_id": self.state_id,
            "patient_id": self.patient_id,
            "timestamp": self.timestamp.isoformat(),
            "version": self.version,
            "patient_name": f"{self.first_name} {self.last_name}",
            "health_score": self.risk_profile.overall_score if self.risk_profile else None,
            "medication_count": len(self.active_medications),
            "alert_count": len(self.active_alerts),
            "highest_organ_stress": self.organ_stress.get_highest_stress_organ().organ if self.organ_stress else None,
            "confidence": self.overall_confidence,
        }
