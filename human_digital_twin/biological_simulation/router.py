"""
Biological Simulation API Router.

Exposes the continuous biological simulation engine via REST API.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from datetime import datetime

from human_digital_twin.biological_simulation import (
    BiologicalSimulator,
    PhysiologicalCurves,
    OrganStateManager
)
from human_digital_twin.biological_simulation.simulator import DrugDose

router = APIRouter(prefix="/biological_simulation", tags=["Biological Simulation"])


# ============================================================================
# Request/Response Models
# ============================================================================

class DrugDoseRequest(BaseModel):
    """Drug dose specification."""
    drug_name: str
    drug_class: str = Field(..., description="e.g., 'ace_inhibitor', 'beta_blocker'")
    dose_mg: float
    frequency_hours: float = 24.0
    half_life_hours: float = 12.0


class SimulationRequest(BaseModel):
    """Request for biological simulation."""
    drugs: List[DrugDoseRequest]
    baseline_vitals: Dict[str, float] = Field(
        default={
            "bp_systolic": 120.0,
            "bp_diastolic": 80.0,
            "heart_rate": 72.0,
            "potassium": 4.2,
            "glucose": 95.0
        }
    )
    patient_age: float = 50.0
    patient_conditions: List[str] = []
    egfr: Optional[float] = None
    duration_hours: float = 72.0
    time_step_hours: float = 1.0


class SimulationSummaryResponse(BaseModel):
    """Summary of simulation results."""
    simulation_id: str
    duration_hours: float
    max_risk_score: float
    critical_events_count: int
    steady_state_reached: bool
    convergence_hour: Optional[float]
    final_vitals: Dict[str, float]
    final_organ_health: Dict[str, float]
    risk_scores: Dict[str, float]
    input_hash: str


class FullSimulationResponse(BaseModel):
    """Full simulation results with trajectory."""
    summary: SimulationSummaryResponse
    trajectory: List[Dict[str, Any]]
    critical_events: List[Dict[str, Any]]


class OrganStateRequest(BaseModel):
    """Request for organ state initialization."""
    patient_age: float
    conditions: List[str] = []
    egfr: Optional[float] = None


class OrganStateResponse(BaseModel):
    """Organ state response."""
    organs: Dict[str, Dict[str, float]]
    summary: Dict[str, Any]


class CurveCalculationRequest(BaseModel):
    """Request for physiological curve calculation."""
    curve_type: str
    parameters: Dict[str, float]


# ============================================================================
# Endpoints
# ============================================================================

@router.post("/simulate", response_model=SimulationSummaryResponse)
async def run_simulation(request: SimulationRequest):
    """
    Run a biological simulation.
    
    This endpoint runs an iterative, time-stepping simulation that models:
    - Drug pharmacokinetics (absorption, distribution, elimination)
    - Drug pharmacodynamics (effects on vitals)
    - Organ stress and recovery
    - Compounding effects of multiple drugs
    - Feedback loops (vitals → organ stress)
    
    **Key Features:**
    - Continuous curves (not thresholds)
    - Organ state memory (damage accumulates)
    - Deterministic (same input = same output)
    """
    # Convert request to DrugDose objects
    drugs = [
        DrugDose(
            drug_name=d.drug_name,
            drug_class=d.drug_class,
            dose_mg=d.dose_mg,
            frequency_hours=d.frequency_hours,
            half_life_hours=d.half_life_hours
        )
        for d in request.drugs
    ]
    
    # Run simulation
    simulator = BiologicalSimulator(time_step_hours=request.time_step_hours)
    
    result = simulator.run_simulation(
        drugs=drugs,
        baseline_vitals=request.baseline_vitals,
        patient_age=request.patient_age,
        patient_conditions=request.patient_conditions,
        egfr=request.egfr,
        duration_hours=request.duration_hours
    )
    
    # Extract final organ health
    final_organ_health = {}
    if result.final_state:
        for organ_name, organ_data in result.final_state.organ_states.items():
            final_organ_health[organ_name] = organ_data.get("health_score", 100.0)
    
    return SimulationSummaryResponse(
        simulation_id=result.simulation_id,
        duration_hours=result.duration_hours,
        max_risk_score=result.max_risk_score,
        critical_events_count=len(result.critical_events),
        steady_state_reached=result.steady_state_reached,
        convergence_hour=result.convergence_hour,
        final_vitals=result.final_state.vitals if result.final_state else {},
        final_organ_health=final_organ_health,
        risk_scores=result.final_state.risk_scores if result.final_state else {},
        input_hash=result.input_hash
    )


@router.post("/simulate/full", response_model=FullSimulationResponse)
async def run_full_simulation(request: SimulationRequest):
    """
    Run simulation and return full trajectory.
    
    This is more expensive but provides complete time-series data
    for visualization and analysis.
    """
    drugs = [
        DrugDose(
            drug_name=d.drug_name,
            drug_class=d.drug_class,
            dose_mg=d.dose_mg,
            frequency_hours=d.frequency_hours,
            half_life_hours=d.half_life_hours
        )
        for d in request.drugs
    ]
    
    simulator = BiologicalSimulator(time_step_hours=request.time_step_hours)
    
    result = simulator.run_simulation(
        drugs=drugs,
        baseline_vitals=request.baseline_vitals,
        patient_age=request.patient_age,
        patient_conditions=request.patient_conditions,
        egfr=request.egfr,
        duration_hours=request.duration_hours
    )
    
    final_organ_health = {}
    if result.final_state:
        for organ_name, organ_data in result.final_state.organ_states.items():
            final_organ_health[organ_name] = organ_data.get("health_score", 100.0)
    
    summary = SimulationSummaryResponse(
        simulation_id=result.simulation_id,
        duration_hours=result.duration_hours,
        max_risk_score=result.max_risk_score,
        critical_events_count=len(result.critical_events),
        steady_state_reached=result.steady_state_reached,
        convergence_hour=result.convergence_hour,
        final_vitals=result.final_state.vitals if result.final_state else {},
        final_organ_health=final_organ_health,
        risk_scores=result.final_state.risk_scores if result.final_state else {},
        input_hash=result.input_hash
    )
    
    # Convert trajectory to dicts
    trajectory_dicts = [state.to_dict() for state in result.trajectory]
    
    return FullSimulationResponse(
        summary=summary,
        trajectory=trajectory_dicts,
        critical_events=result.critical_events
    )


@router.post("/organ_state", response_model=OrganStateResponse)
async def get_organ_state(request: OrganStateRequest):
    """
    Initialize organ states based on patient data.
    
    Returns organ health considering:
    - Age-related decline
    - Pre-existing conditions
    - Kidney function (eGFR)
    """
    organ_manager = OrganStateManager.from_patient_data(
        age=request.patient_age,
        conditions=request.conditions,
        egfr=request.egfr
    )
    
    summary = organ_manager.get_summary()
    
    return OrganStateResponse(
        organs=summary["organs"],
        summary=summary["summary"]
    )


@router.post("/curve/egfr_clearance")
async def calculate_egfr_clearance(egfr: float):
    """
    Calculate drug clearance factor from eGFR.
    
    Demonstrates continuous curve (not threshold).
    """
    factor = PhysiologicalCurves.egfr_drug_clearance_factor(egfr)
    
    # Sample the curve
    curve_points = [
        {"egfr": e, "clearance_factor": PhysiologicalCurves.egfr_drug_clearance_factor(e)}
        for e in range(0, 121, 10)
    ]
    
    return {
        "input_egfr": egfr,
        "clearance_factor": round(factor, 4),
        "interpretation": _interpret_clearance(factor),
        "curve_sample": curve_points
    }


@router.post("/curve/age_reserve")
async def calculate_age_reserve(age: float, organ: str = "kidney"):
    """
    Calculate organ reserve based on age.
    
    Demonstrates continuous age-related decline.
    """
    reserve = PhysiologicalCurves.age_organ_reserve(age, organ)
    
    # Sample the curve
    curve_points = [
        {"age": a, "reserve": PhysiologicalCurves.age_organ_reserve(a, organ)}
        for a in range(20, 91, 10)
    ]
    
    return {
        "input_age": age,
        "organ": organ,
        "reserve_factor": round(reserve, 4),
        "interpretation": _interpret_reserve(reserve),
        "curve_sample": curve_points
    }


@router.get("/curves/available")
async def list_available_curves():
    """
    List all available physiological curves.
    """
    return {
        "curves": [
            {
                "name": "egfr_drug_clearance_factor",
                "description": "Drug clearance vs kidney function",
                "input": "eGFR (mL/min/1.73m²)",
                "output": "Clearance factor (0.2 - 1.0)"
            },
            {
                "name": "age_organ_reserve",
                "description": "Organ functional reserve vs age",
                "input": "Age (years), Organ name",
                "output": "Reserve factor (0.5 - 1.0)"
            },
            {
                "name": "drug_concentration",
                "description": "Plasma concentration over time",
                "input": "Time, Dose, PK parameters",
                "output": "Concentration (mg/L)"
            },
            {
                "name": "hypotension_risk",
                "description": "Risk of hypotension from BP",
                "input": "Systolic BP (mmHg)",
                "output": "Risk score (0 - 1)"
            },
            {
                "name": "bradycardia_risk",
                "description": "Risk of bradycardia from HR",
                "input": "Heart rate (bpm)",
                "output": "Risk score (0 - 1)"
            }
        ]
    }


def _interpret_clearance(factor: float) -> str:
    """Interpret clearance factor."""
    if factor >= 0.9:
        return "Normal clearance - no dose adjustment needed"
    elif factor >= 0.6:
        return "Mild reduction - consider dose reduction for renally-cleared drugs"
    elif factor >= 0.3:
        return "Moderate reduction - dose adjustment likely needed"
    else:
        return "Severe reduction - significant dose reduction required"


def _interpret_reserve(reserve: float) -> str:
    """Interpret organ reserve."""
    if reserve >= 0.9:
        return "Excellent reserve - full organ function"
    elif reserve >= 0.7:
        return "Good reserve - minor age-related decline"
    elif reserve >= 0.5:
        return "Reduced reserve - increased sensitivity to stress"
    else:
        return "Low reserve - vulnerable to organ injury"
