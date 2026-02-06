"""
ContinuousMonitor - Real-time twin state tracking.

The heartbeat of IRIL. Maintains a live, continuously updated twin state
that reacts to incoming data streams and triggers recalculations.
"""
import asyncio
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable, Set
from dataclasses import dataclass, field

from human_digital_twin.simulation_orchestrator import TwinState, SimulationEngine
from human_digital_twin.iril.schemas import (
    IRILState,
    PrescriptionSource,
    LabPrediction,
    RiskTrajectory,
    ClinicalAlert,
    AlertSeverity
)


@dataclass
class VitalsSnapshot:
    """Snapshot of patient vitals at a point in time."""
    timestamp: datetime
    heart_rate: Optional[int] = None
    systolic_bp: Optional[int] = None
    diastolic_bp: Optional[int] = None
    temperature: Optional[float] = None
    spo2: Optional[int] = None
    respiratory_rate: Optional[int] = None
    weight_kg: Optional[float] = None
    blood_glucose: Optional[float] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "heart_rate": self.heart_rate,
            "systolic_bp": self.systolic_bp,
            "diastolic_bp": self.diastolic_bp,
            "temperature": self.temperature,
            "spo2": self.spo2,
            "respiratory_rate": self.respiratory_rate,
            "weight_kg": self.weight_kg,
            "blood_glucose": self.blood_glucose
        }


@dataclass
class LabResult:
    """A single lab result."""
    test_name: str
    value: float
    unit: str
    timestamp: datetime
    reference_low: Optional[float] = None
    reference_high: Optional[float] = None
    is_abnormal: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "test_name": self.test_name,
            "value": self.value,
            "unit": self.unit,
            "timestamp": self.timestamp.isoformat(),
            "reference_low": self.reference_low,
            "reference_high": self.reference_high,
            "is_abnormal": self.is_abnormal
        }


@dataclass
class Prescription:
    """A medication or supplement prescription."""
    item_name: str
    item_type: str  # "medication", "supplement", "herbal"
    dose: str
    frequency: str
    start_date: datetime
    end_date: Optional[datetime] = None
    prescriber: Optional[str] = None
    source: PrescriptionSource = PrescriptionSource.UNKNOWN
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "item_name": self.item_name,
            "item_type": self.item_type,
            "dose": self.dose,
            "frequency": self.frequency,
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat() if self.end_date else None,
            "prescriber": self.prescriber,
            "source": self.source.value
        }


class ContinuousMonitor:
    """
    Maintains real-time patient twin state.
    
    The ContinuousMonitor is the central hub for IRIL, receiving data from
    multiple sources (wearables, EHR, labs, prescriptions) and maintaining
    a continuously updated view of the patient's digital twin.
    
    Key responsibilities:
    - Ingest and process incoming data streams
    - Maintain current and historical state
    - Trigger recalculations when relevant data changes
    - Notify subscribers of state changes
    - Generate alerts for concerning changes
    """
    
    # Thresholds for alert generation
    VITAL_THRESHOLDS = {
        "heart_rate": {"low": 50, "high": 100, "critical_low": 40, "critical_high": 120},
        "systolic_bp": {"low": 90, "high": 140, "critical_low": 80, "critical_high": 180},
        "diastolic_bp": {"low": 60, "high": 90, "critical_low": 50, "critical_high": 120},
        "spo2": {"low": 94, "critical_low": 90},
        "temperature": {"low": 36.0, "high": 37.5, "critical_low": 35.0, "critical_high": 39.0},
        "blood_glucose": {"low": 70, "high": 180, "critical_low": 50, "critical_high": 300}
    }
    
    def __init__(self, patient_id: str):
        """
        Initialize the ContinuousMonitor for a patient.
        
        Args:
            patient_id: Unique identifier for the patient
        """
        self.patient_id = patient_id
        self.simulation_engine = SimulationEngine()
        
        # Current state
        self._current_state: Optional[IRILState] = None
        self._base_twin_state: Optional[TwinState] = None
        
        # Historical data
        self._state_history: List[IRILState] = []
        self._vitals_history: List[VitalsSnapshot] = []
        self._lab_history: List[LabResult] = []
        self._prescription_history: List[Prescription] = []
        
        # Active prescriptions (with source tracking)
        self._active_prescriptions: Dict[str, Prescription] = {}
        
        # Subscribers for real-time updates
        self._subscribers: Set[Callable[[IRILState], None]] = set()
        
        # Alert queue
        self._pending_alerts: List[ClinicalAlert] = []
        
        # Recalculation lock
        self._recalc_lock = asyncio.Lock()
        
        # Last update timestamps
        self._last_vitals_update: Optional[datetime] = None
        self._last_lab_update: Optional[datetime] = None
        self._last_prescription_update: Optional[datetime] = None
    
    async def initialize(self, patient_data: Dict[str, Any]) -> IRILState:
        """
        Initialize the monitor with patient data.
        
        Args:
            patient_data: Initial patient demographics and clinical data
            
        Returns:
            Initial IRILState
        """
        # Compute initial base state
        self._base_twin_state = await self.simulation_engine.compute_current_state(
            patient_id=self.patient_id,
            patient_data=patient_data,
            medications=patient_data.get("medications", []),
            supplements=patient_data.get("supplements", [])
        )
        
        # Create initial IRIL state
        self._current_state = IRILState(
            patient_id=self.patient_id,
            timestamp=datetime.utcnow(),
            base_state_id=self._base_twin_state.state_id
        )
        
        # Track prescription sources
        for med in patient_data.get("medications", []):
            self._current_state.prescription_sources[med] = PrescriptionSource.DOCTOR_PRESCRIBED
        
        return self._current_state
    
    async def ingest_vitals(self, vitals: VitalsSnapshot) -> IRILState:
        """
        Process incoming wearable/vitals data.
        
        Args:
            vitals: New vitals snapshot
            
        Returns:
            Updated IRILState
        """
        async with self._recalc_lock:
            self._vitals_history.append(vitals)
            self._last_vitals_update = vitals.timestamp
            
            # Check for concerning vitals and generate alerts
            alerts = self._check_vital_thresholds(vitals)
            self._pending_alerts.extend(alerts)
            
            # Trigger state recalculation if needed
            await self._recalculate_state()
            
            # Notify subscribers
            await self._notify_subscribers()
            
            return self._current_state
    
    async def ingest_lab_result(self, lab: LabResult) -> IRILState:
        """
        Process new lab result and trigger predictions.
        
        Args:
            lab: New lab result
            
        Returns:
            Updated IRILState
        """
        async with self._recalc_lock:
            self._lab_history.append(lab)
            self._last_lab_update = lab.timestamp
            
            # Check if lab is abnormal and generate alert
            if lab.is_abnormal:
                alert = self._create_lab_alert(lab)
                self._pending_alerts.append(alert)
            
            # Trigger state recalculation
            await self._recalculate_state()
            
            # Notify subscribers
            await self._notify_subscribers()
            
            return self._current_state
    
    async def ingest_prescription(
        self,
        rx: Prescription,
        source: PrescriptionSource
    ) -> IRILState:
        """
        Process new prescription.
        
        Args:
            rx: Prescription to add
            source: Source of the prescription (doctor, self, etc.)
            
        Returns:
            Updated IRILState
        """
        async with self._recalc_lock:
            rx.source = source
            self._prescription_history.append(rx)
            self._active_prescriptions[rx.item_name.lower()] = rx
            self._last_prescription_update = rx.start_date
            
            # Track source
            self._current_state.prescription_sources[rx.item_name] = source
            
            # If self-prescribed, validate safety
            if source in (PrescriptionSource.SELF_PRESCRIBED, 
                         PrescriptionSource.OTC_PURCHASE,
                         PrescriptionSource.SUPPLEMENT_SELF):
                # Safety validation will be triggered by recalculate_state
                pass
            
            # Trigger state recalculation
            await self._recalculate_state()
            
            # Notify subscribers
            await self._notify_subscribers()
            
            return self._current_state
    
    async def get_live_state(self) -> IRILState:
        """
        Get current twin state with all computed values.
        
        Returns:
            Current IRILState
        """
        if self._current_state is None:
            raise ValueError("Monitor not initialized. Call initialize() first.")
        
        # Update timestamp to reflect "live" nature
        self._current_state.timestamp = datetime.utcnow()
        self._current_state.last_vitals_update = self._last_vitals_update
        self._current_state.last_lab_update = self._last_lab_update
        self._current_state.last_prescription_update = self._last_prescription_update
        
        return self._current_state
    
    async def get_pending_alerts(self) -> List[ClinicalAlert]:
        """Get and clear pending alerts."""
        alerts = self._pending_alerts.copy()
        self._pending_alerts.clear()
        return alerts
    
    def subscribe(self, callback: Callable[[IRILState], None]):
        """
        Subscribe to state changes for real-time updates.
        
        Args:
            callback: Function to call when state changes
        """
        self._subscribers.add(callback)
    
    def unsubscribe(self, callback: Callable[[IRILState], None]):
        """Remove a subscriber."""
        self._subscribers.discard(callback)
    
    async def _recalculate_state(self):
        """Recalculate the IRIL state based on current data."""
        if self._base_twin_state is None:
            return
        
        # Get latest vitals
        latest_vitals = self._vitals_history[-1] if self._vitals_history else None
        
        # Build patient data from current state
        patient_data = {
            "patient_id": self.patient_id,
            "medications": list(self._active_prescriptions.keys()),
            "supplements": [
                p.item_name for p in self._active_prescriptions.values()
                if p.item_type in ("supplement", "herbal")
            ]
        }
        
        vitals_data = latest_vitals.to_dict() if latest_vitals else {}
        
        # Recompute base twin state
        self._base_twin_state = await self.simulation_engine.compute_current_state(
            patient_id=self.patient_id,
            patient_data=patient_data,
            vitals_data=vitals_data,
            medications=patient_data.get("medications", []),
            supplements=patient_data.get("supplements", [])
        )
        
        # Update IRIL state
        self._current_state.base_state_id = self._base_twin_state.state_id
        self._current_state.timestamp = datetime.utcnow()
        
        # Store in history
        self._state_history.append(self._current_state)
        
        # Keep history size manageable (last 1000 states)
        if len(self._state_history) > 1000:
            self._state_history = self._state_history[-1000:]
    
    async def _notify_subscribers(self):
        """Notify all subscribers of state change."""
        for callback in self._subscribers:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(self._current_state)
                else:
                    callback(self._current_state)
            except Exception as e:
                # Log but don't fail on subscriber errors
                print(f"Subscriber error: {e}")
    
    def _check_vital_thresholds(self, vitals: VitalsSnapshot) -> List[ClinicalAlert]:
        """Check vitals against thresholds and generate alerts."""
        alerts = []
        
        vitals_dict = {
            "heart_rate": vitals.heart_rate,
            "systolic_bp": vitals.systolic_bp,
            "diastolic_bp": vitals.diastolic_bp,
            "spo2": vitals.spo2,
            "temperature": vitals.temperature,
            "blood_glucose": vitals.blood_glucose
        }
        
        for vital_name, value in vitals_dict.items():
            if value is None:
                continue
            
            thresholds = self.VITAL_THRESHOLDS.get(vital_name, {})
            
            # Check critical thresholds first
            if "critical_low" in thresholds and value < thresholds["critical_low"]:
                alerts.append(self._create_vital_alert(
                    vital_name, value, AlertSeverity.CRITICAL, "critically low"
                ))
            elif "critical_high" in thresholds and value > thresholds["critical_high"]:
                alerts.append(self._create_vital_alert(
                    vital_name, value, AlertSeverity.CRITICAL, "critically high"
                ))
            elif "low" in thresholds and value < thresholds["low"]:
                alerts.append(self._create_vital_alert(
                    vital_name, value, AlertSeverity.WARNING, "below normal"
                ))
            elif "high" in thresholds and value > thresholds["high"]:
                alerts.append(self._create_vital_alert(
                    vital_name, value, AlertSeverity.WARNING, "above normal"
                ))
        
        return alerts
    
    def _create_vital_alert(
        self,
        vital_name: str,
        value: float,
        severity: AlertSeverity,
        description: str
    ) -> ClinicalAlert:
        """Create an alert for an abnormal vital sign."""
        return ClinicalAlert(
            alert_id=str(uuid.uuid4()),
            patient_id=self.patient_id,
            timestamp=datetime.utcnow(),
            severity=severity,
            category="vital_sign",
            title=f"{vital_name.replace('_', ' ').title()} {description}",
            message=f"Patient's {vital_name.replace('_', ' ')} is {value}, which is {description}.",
            recommended_actions=self._get_vital_recommendations(vital_name, severity),
            related_items=[vital_name]
        )
    
    def _create_lab_alert(self, lab: LabResult) -> ClinicalAlert:
        """Create an alert for an abnormal lab result."""
        direction = "high" if lab.reference_high and lab.value > lab.reference_high else "low"
        
        return ClinicalAlert(
            alert_id=str(uuid.uuid4()),
            patient_id=self.patient_id,
            timestamp=datetime.utcnow(),
            severity=AlertSeverity.WARNING,
            category="lab_result",
            title=f"Abnormal {lab.test_name}",
            message=f"{lab.test_name} is {lab.value} {lab.unit}, which is {direction}.",
            recommended_actions=[
                f"Review patient's current medications",
                f"Consider follow-up testing",
                f"Discuss with patient"
            ],
            related_items=[lab.test_name]
        )
    
    def _get_vital_recommendations(
        self,
        vital_name: str,
        severity: AlertSeverity
    ) -> List[str]:
        """Get recommended actions for a vital sign alert."""
        if severity == AlertSeverity.CRITICAL:
            return [
                "Immediate clinical assessment required",
                "Consider emergency intervention",
                "Contact on-call physician"
            ]
        else:
            return [
                "Monitor closely",
                "Review recent changes in medications or lifestyle",
                "Consider follow-up measurement"
            ]
