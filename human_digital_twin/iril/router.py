"""
IRIL API Router - Interaction & Response Intelligence Layer API.

Exposes IRIL capabilities via REST and WebSocket endpoints.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
import asyncio
import json
from enum import Enum

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect, Query
from pydantic import BaseModel, Field

from human_digital_twin.iril.core.continuous_monitor import ContinuousMonitor, VitalsSnapshot, LabResult, Prescription
from human_digital_twin.iril.core.physiological_model import PhysiologicalModel
from human_digital_twin.iril.core.temporal_predictor import TemporalRiskPredictor
from human_digital_twin.iril.interaction.drug_body_model import DrugBodyModel
from human_digital_twin.iril.interaction.lab_predictor import LabInteractionPredictor
from human_digital_twin.iril.interaction.lifestyle_impact import LifestyleImpactModel, DietChange
from human_digital_twin.iril.safety.prescription_validator import SafetyValidator
from human_digital_twin.iril.safety.contraindication_engine import ContraindicationEngine
from human_digital_twin.iril.safety.alert_generator import AlertGenerator
from human_digital_twin.iril.schemas import (
    IRILState,
    PrescriptionSource,
    SafetyValidation,
    AlertSeverity
)
from human_digital_twin.simulation_orchestrator import SimulationEngine, TwinState


# ===== Pydantic Models =====

class InterventionRequest(BaseModel):
    """Request to predict impact of an intervention."""
    patient_id: str
    intervention_type: str = Field(..., description="Type: add_medication, add_supplement, lifestyle_change, etc.")
    intervention_target: str = Field(..., description="Specific item: metformin, exercise, etc.")
    intervention_params: Optional[Dict[str, Any]] = Field(default=None, description="Additional parameters")
    horizon_days: int = Field(default=90, ge=7, le=1825, description="Days to project")


class SelfPrescribedValidationRequest(BaseModel):
    """Request to validate a self-prescribed intervention."""
    patient_id: str
    item_name: str
    item_type: str = Field(default="medication", description="medication, supplement, herbal")
    dose: Optional[str] = None
    frequency: Optional[str] = None


class LifestyleProjectionRequest(BaseModel):
    """Request for lifestyle impact projection."""
    patient_id: str
    intervention_type: str = Field(..., description="exercise, diet, sleep")
    # Exercise params
    exercise_type: Optional[str] = None
    frequency_per_week: Optional[int] = None
    duration_minutes: Optional[int] = None
    # Diet params
    calorie_delta: Optional[int] = None
    sodium_reduction: Optional[bool] = None
    sugar_reduction: Optional[bool] = None
    # Sleep params
    sleep_hours: Optional[float] = None
    sleep_quality: Optional[float] = None
    # Common
    projection_weeks: int = Field(default=12, ge=1, le=52)


class PlasmaConcentrationRequest(BaseModel):
    """Request for plasma concentration calculation."""
    drug_name: str
    dose_mg: float
    hours_since_dose: float
    patient_weight_kg: float
    renal_function: float = Field(default=1.0, ge=0, le=1)
    hepatic_function: float = Field(default=1.0, ge=0, le=1)


class LabPredictionRequest(BaseModel):
    """Request for lab value predictions."""
    intervention_type: str
    intervention_target: str
    current_labs: Dict[str, float]
    duration_days: int = Field(default=90, ge=7, le=365)


class VitalsIngestRequest(BaseModel):
    """Request to ingest vitals data."""
    patient_id: str
    heart_rate: Optional[int] = None
    systolic_bp: Optional[int] = None
    diastolic_bp: Optional[int] = None
    temperature: Optional[float] = None
    spo2: Optional[int] = None
    respiratory_rate: Optional[int] = None
    weight_kg: Optional[float] = None
    blood_glucose: Optional[float] = None
    timestamp: Optional[datetime] = None


# ===== Router Setup =====

router = APIRouter()

# Service instances
_monitors: Dict[str, ContinuousMonitor] = {}
simulation_engine = SimulationEngine()
physiological_model = PhysiologicalModel()
temporal_predictor = TemporalRiskPredictor()
drug_body_model = DrugBodyModel()
lab_predictor = LabInteractionPredictor()
lifestyle_model = LifestyleImpactModel()
safety_validator = SafetyValidator()
contraindication_engine = ContraindicationEngine()
alert_generator = AlertGenerator()


def get_or_create_monitor(patient_id: str) -> ContinuousMonitor:
    """Get or create a ContinuousMonitor for a patient."""
    if patient_id not in _monitors:
        _monitors[patient_id] = ContinuousMonitor(patient_id)
    return _monitors[patient_id]


# ===== Health Check =====

@router.get("/health")
async def iril_health():
    """IRIL module health check."""
    return {
        "status": "healthy",
        "module": "IRIL",
        "components": {
            "continuous_monitor": "ready",
            "physiological_model": f"{len(physiological_model.DRUG_KINETICS)} drugs",
            "temporal_predictor": "ready",
            "drug_body_model": "ready",
            "lab_predictor": f"{len(lab_predictor.DRUG_LAB_EFFECTS)} drug-lab mappings",
            "lifestyle_model": "ready",
            "safety_validator": "ready"
        },
        "active_monitors": len(_monitors)
    }


# ===== Live State Endpoints =====

@router.get("/state/{patient_id}/live")
async def get_live_state(patient_id: str):
    """
    Get the current live twin state with IRIL intelligence.
    
    The live state includes:
    - Base twin state reference
    - Active plasma concentrations
    - Lab predictions
    - Risk trajectories
    - Active warnings
    """
    monitor = get_or_create_monitor(patient_id)
    
    try:
        state = await monitor.get_live_state()
        return {
            "status": "success",
            "patient_id": patient_id,
            "state": state.to_dict(),
            "generated_at": datetime.utcnow().isoformat()
        }
    except ValueError as e:
        # Monitor not initialized
        return {
            "status": "uninitialized",
            "patient_id": patient_id,
            "message": "Monitor not yet initialized. Send patient data or vitals to initialize.",
            "suggestion": "POST /ingest/vitals with patient data"
        }


@router.post("/state/initialize")
async def initialize_patient_state(
    patient_id: str,
    patient_data: Dict[str, Any]
):
    """
    Initialize IRIL state for a patient.
    
    Required to start continuous monitoring.
    """
    monitor = get_or_create_monitor(patient_id)
    state = await monitor.initialize(patient_data)
    
    return {
        "status": "initialized",
        "patient_id": patient_id,
        "state": state.to_dict()
    }


# ===== Ingestion Endpoints =====

@router.post("/ingest/vitals")
async def ingest_vitals(request: VitalsIngestRequest):
    """
    Ingest vitals data from wearables or EHR.
    
    Triggers state recalculation and alert generation.
    """
    monitor = get_or_create_monitor(request.patient_id)
    
    snapshot = VitalsSnapshot(
        timestamp=request.timestamp or datetime.utcnow(),
        heart_rate=request.heart_rate,
        systolic_bp=request.systolic_bp,
        diastolic_bp=request.diastolic_bp,
        temperature=request.temperature,
        spo2=request.spo2,
        respiratory_rate=request.respiratory_rate,
        weight_kg=request.weight_kg,
        blood_glucose=request.blood_glucose
    )
    
    try:
        state = await monitor.ingest_vitals(snapshot)
        alerts = await monitor.get_pending_alerts()
        
        return {
            "status": "ingested",
            "patient_id": request.patient_id,
            "vitals_recorded": snapshot.to_dict(),
            "alerts_generated": len(alerts),
            "alerts": [a.to_dict() for a in alerts]
        }
    except ValueError:
        # Auto-initialize if needed
        await monitor.initialize({
            "patient_id": request.patient_id,
            "age": 50,
            "medications": [],
            "supplements": []
        })
        state = await monitor.ingest_vitals(snapshot)
        return {
            "status": "initialized_and_ingested",
            "patient_id": request.patient_id,
            "vitals_recorded": snapshot.to_dict()
        }


# ===== Prediction Endpoints =====

@router.post("/predict/intervention")
async def predict_intervention_impact(request: InterventionRequest):
    """
    Predict the impact of an intervention over time.
    
    Supports:
    - add_medication: Drug effects on biomarkers and labs
    - add_supplement: Supplement interactions and effects
    - lifestyle_change: Exercise, diet, sleep impacts
    """
    # Get or compute patient state
    patient_data = {"patient_id": request.patient_id, "age": 50}
    current_state = await simulation_engine.compute_current_state(
        patient_id=request.patient_id,
        patient_data=patient_data,
        medications=[],
        supplements=[]
    )
    
    results = {
        "patient_id": request.patient_id,
        "intervention": {
            "type": request.intervention_type,
            "target": request.intervention_target,
            "params": request.intervention_params
        },
        "horizon_days": request.horizon_days
    }
    
    # Drug effects
    if request.intervention_type in ("add_medication", "add_supplement"):
        target = request.intervention_target
        
        # Get drug kinetics
        kinetics = physiological_model.get_drug_kinetics(target)
        if kinetics:
            results["drug_kinetics"] = kinetics.to_dict()
        
        # Get body response
        body_response = await drug_body_model.predict_body_response(
            drug=target,
            current_state=current_state
        )
        results["body_response"] = body_response.to_dict()
        
        # Get lab predictions (if we have sample labs)
        sample_labs = {
            "HbA1c": 7.5,
            "LDL": 130,
            "HDL": 45,
            "fasting_glucose": 140,
            "creatinine": 1.0,
            "potassium": 4.2
        }
        lab_predictions = lab_predictor.predict_lab_changes(
            intervention_type=request.intervention_type,
            intervention_target=target,
            current_labs=sample_labs,
            duration_days=request.horizon_days
        )
        results["lab_predictions"] = [p.to_dict() for p in lab_predictions]
        
        # Get risk trajectory
        risk_trajectory = await temporal_predictor.predict_risk_trajectory(
            current_state=current_state,
            risk_type="diabetes" if target.lower() == "metformin" else "cardiovascular",
            interventions=[{"type": request.intervention_type}],
            horizon_days=request.horizon_days
        )
        results["risk_trajectory"] = risk_trajectory.to_dict()
    
    return results


@router.post("/predict/plasma-concentration")
async def predict_plasma_concentration(request: PlasmaConcentrationRequest):
    """
    Calculate estimated plasma concentration at time t.
    
    Uses first-order pharmacokinetics.
    """
    concentration = physiological_model.calculate_plasma_concentration(
        drug=request.drug_name,
        dose_mg=request.dose_mg,
        hours_since_dose=request.hours_since_dose,
        patient_weight_kg=request.patient_weight_kg,
        renal_function=request.renal_function,
        hepatic_function=request.hepatic_function
    )
    
    if concentration is None:
        raise HTTPException(
            status_code=404,
            detail=f"Drug '{request.drug_name}' not found in kinetics database"
        )
    
    return {
        "drug": request.drug_name,
        "concentration": concentration.to_dict(),
        "kinetics": physiological_model.get_drug_kinetics(request.drug_name).to_dict()
    }


@router.post("/predict/labs")
async def predict_lab_changes(request: LabPredictionRequest):
    """
    Predict how labs will change from an intervention.
    """
    predictions = lab_predictor.predict_lab_changes(
        intervention_type=request.intervention_type,
        intervention_target=request.intervention_target,
        current_labs=request.current_labs,
        duration_days=request.duration_days
    )
    
    return {
        "intervention": {
            "type": request.intervention_type,
            "target": request.intervention_target
        },
        "duration_days": request.duration_days,
        "predictions": [p.to_dict() for p in predictions]
    }


@router.post("/predict/lifestyle")
async def predict_lifestyle_impact(request: LifestyleProjectionRequest):
    """
    Project health changes from lifestyle modification.
    """
    patient_data = {"patient_id": request.patient_id, "age": 50}
    current_state = await simulation_engine.compute_current_state(
        patient_id=request.patient_id,
        patient_data=patient_data,
        medications=[],
        supplements=[]
    )
    
    if request.intervention_type == "exercise":
        projection = await lifestyle_model.predict_exercise_impact(
            current_state=current_state,
            exercise_type=request.exercise_type or "walking_brisk",
            frequency_per_week=request.frequency_per_week or 3,
            duration_minutes=request.duration_minutes or 30,
            projection_weeks=request.projection_weeks
        )
    elif request.intervention_type == "diet":
        diet_change = DietChange(
            calorie_delta=request.calorie_delta or -500,
            sodium_reduction=request.sodium_reduction or False,
            sugar_reduction=request.sugar_reduction or False
        )
        projection = await lifestyle_model.predict_diet_impact(
            current_state=current_state,
            diet_change=diet_change,
            projection_weeks=request.projection_weeks
        )
    elif request.intervention_type == "sleep":
        projection = await lifestyle_model.predict_sleep_impact(
            current_state=current_state,
            sleep_hours=request.sleep_hours or 7.0,
            sleep_quality=request.sleep_quality or 0.7,
            projection_weeks=request.projection_weeks
        )
    else:
        raise HTTPException(
            status_code=400,
            detail=f"Unknown intervention type: {request.intervention_type}"
        )
    
    return {
        "patient_id": request.patient_id,
        "projection": projection.to_dict()
    }


# ===== Safety Validation Endpoints =====

@router.post("/validate/self-prescribed")
async def validate_self_prescribed(request: SelfPrescribedValidationRequest):
    """
    Validate safety of a self-prescribed intervention.
    
    Critical safety check for patient-initiated additions.
    
    Returns:
    - is_safe: Whether generally safe to proceed
    - severity: Warning level (info, caution, warning, critical)
    - reasons: Why there are concerns
    - recommendations: What to do
    - requires_doctor_approval: Whether doctor input needed
    """
    patient_data = {"patient_id": request.patient_id, "age": 50}
    current_state = await simulation_engine.compute_current_state(
        patient_id=request.patient_id,
        patient_data=patient_data,
        medications=[],
        supplements=[]
    )
    
    validation = await safety_validator.validate_self_prescribed(
        item=request.item_name,
        item_type=request.item_type,
        current_state=current_state
    )
    
    # Generate patient guidance
    guidance = safety_validator.generate_patient_guidance(
        validation=validation,
        is_self_prescribed=True
    )
    
    return {
        "patient_id": request.patient_id,
        "item": request.item_name,
        "item_type": request.item_type,
        "validation": validation.to_dict(),
        "patient_guidance": guidance
    }


@router.post("/validate/contraindications")
async def check_contraindications(
    patient_id: str,
    drug: str,
    labs: Optional[Dict[str, float]] = None
):
    """
    Check for clinical contraindications.
    """
    patient_data = {"patient_id": patient_id, "age": 50}
    current_state = await simulation_engine.compute_current_state(
        patient_id=patient_id,
        patient_data=patient_data,
        medications=[],
        supplements=[]
    )
    
    contraindications = await contraindication_engine.check_contraindications(
        drug=drug,
        current_state=current_state,
        labs=labs
    )
    
    return {
        "patient_id": patient_id,
        "drug": drug,
        "contraindications": [c.to_dict() for c in contraindications],
        "has_contraindications": len(contraindications) > 0
    }


# ===== Risk Forecasting Endpoints =====

@router.get("/forecast/{patient_id}/comprehensive")
async def get_comprehensive_forecast(
    patient_id: str,
    horizon_days: int = Query(default=365, ge=30, le=1825)
):
    """
    Get comprehensive risk forecast across all risk types.
    """
    patient_data = {"patient_id": patient_id, "age": 50}
    current_state = await simulation_engine.compute_current_state(
        patient_id=patient_id,
        patient_data=patient_data,
        medications=[],
        supplements=[]
    )
    
    forecast = await temporal_predictor.predict_all_risks(
        current_state=current_state,
        horizon_days=horizon_days
    )
    
    return {
        "patient_id": patient_id,
        "forecast": forecast.to_dict()
    }


# ===== WebSocket for Real-Time Updates =====

@router.websocket("/ws/{patient_id}/live")
async def websocket_live_state(websocket: WebSocket, patient_id: str):
    """
    WebSocket for real-time twin state updates.
    
    Clients receive updates when:
    - Vitals are ingested
    - Labs are ingested
    - Prescriptions change
    - Alerts are generated
    """
    await websocket.accept()
    
    monitor = get_or_create_monitor(patient_id)
    
    # Subscribe to state changes
    async def send_update(state: IRILState):
        try:
            await websocket.send_json({
                "type": "state_update",
                "state": state.to_dict(),
                "timestamp": datetime.utcnow().isoformat()
            })
        except Exception:
            pass
    
    monitor.subscribe(send_update)
    
    try:
        # Send initial state if available
        try:
            state = await monitor.get_live_state()
            await websocket.send_json({
                "type": "initial_state",
                "state": state.to_dict()
            })
        except ValueError:
            await websocket.send_json({
                "type": "status",
                "message": "Monitor awaiting initialization"
            })
        
        # Keep connection alive and handle incoming messages
        while True:
            try:
                data = await asyncio.wait_for(
                    websocket.receive_json(),
                    timeout=30.0
                )
                
                # Handle ping
                if data.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
                
                # Handle vitals ingestion via WebSocket
                elif data.get("type") == "vitals":
                    snapshot = VitalsSnapshot(
                        timestamp=datetime.utcnow(),
                        heart_rate=data.get("heart_rate"),
                        systolic_bp=data.get("systolic_bp"),
                        diastolic_bp=data.get("diastolic_bp"),
                        spo2=data.get("spo2"),
                        blood_glucose=data.get("blood_glucose")
                    )
                    state = await monitor.ingest_vitals(snapshot)
                    # State update will be sent via subscription
                    
            except asyncio.TimeoutError:
                # Send heartbeat
                await websocket.send_json({"type": "heartbeat"})
                
    except WebSocketDisconnect:
        monitor.unsubscribe(send_update)
