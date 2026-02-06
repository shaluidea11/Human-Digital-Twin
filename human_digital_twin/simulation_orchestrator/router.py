"""
Simulation Orchestrator API Router.

Exposes the simulation, scenario, and explanation capabilities via REST API.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime

from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from human_digital_twin.shared.database import get_db
from human_digital_twin.shared.models import Patient

from .twin_state import TwinState
from .simulation_engine import SimulationEngine
from .explanation_engine import ExplanationEngine
from .scenario_runner import ScenarioRunner, Scenario, Intervention


router = APIRouter()

# Initialize services
simulation_engine = SimulationEngine()
explanation_engine = ExplanationEngine()
scenario_runner = ScenarioRunner()


# --- Request/Response Models ---

class VitalsInput(BaseModel):
    heart_rate: Optional[int] = None
    systolic_bp: Optional[int] = None
    diastolic_bp: Optional[int] = None
    temperature: Optional[float] = None
    spo2: Optional[int] = None
    respiratory_rate: Optional[int] = None
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None


class PatientDataInput(BaseModel):
    first_name: str = ""
    last_name: str = ""
    age: int = 0
    gender: str = "unknown"
    weight_kg: Optional[float] = None
    height_cm: Optional[float] = None
    bmi: Optional[float] = None
    systolic_bp: Optional[int] = None
    diastolic_bp: Optional[int] = None
    medications: List[str] = []
    supplements: List[str] = []
    allergies: List[str] = []
    conditions: List[str] = []
    activity_level: str = "moderate"
    smoking_status: str = "never"
    alcohol_consumption: str = "none"


class ComputeStateRequest(BaseModel):
    patient_id: str
    patient_data: PatientDataInput
    vitals: Optional[VitalsInput] = None
    foods: List[str] = []


class InterventionInput(BaseModel):
    type: str
    target: str = ""
    params: Dict[str, Any] = {}


class ScenarioInput(BaseModel):
    name: str
    description: str = ""
    interventions: List[InterventionInput]
    duration_days: int = 180


class RunScenarioRequest(BaseModel):
    patient_id: str
    patient_data: PatientDataInput
    vitals: Optional[VitalsInput] = None
    scenario: ScenarioInput


class RunTemplateRequest(BaseModel):
    patient_id: str
    patient_data: PatientDataInput
    vitals: Optional[VitalsInput] = None
    template_name: str


# --- Endpoints ---

@router.get("/templates")
async def get_scenario_templates():
    """
    Get all available pre-built scenario templates.
    
    Returns a list of templates that can be used with /run-template endpoint.
    """
    return {
        "templates": scenario_runner.get_available_templates()
    }


@router.post("/state")
async def compute_current_state(request: ComputeStateRequest):
    """
    Compute the current unified state of a patient's digital twin.
    
    This aggregates all data sources (demographics, vitals, medications, etc.)
    and runs all models (risk prediction, interaction checking, etc.) to
    produce a complete state snapshot.
    """
    try:
        patient_dict = request.patient_data.dict()
        vitals_dict = request.vitals.dict() if request.vitals else {}
        
        state = await simulation_engine.compute_current_state(
            patient_id=request.patient_id,
            patient_data=patient_dict,
            vitals_data=vitals_dict,
            medications=patient_dict.get("medications", []),
            supplements=patient_dict.get("supplements", []),
            foods=request.foods
        )
        
        return state.to_dict()
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/explain")
async def explain_state(request: ComputeStateRequest):
    """
    Compute state and return with human-readable explanations.
    
    This is ideal for UI display and clinical decision support.
    """
    try:
        patient_dict = request.patient_data.dict()
        vitals_dict = request.vitals.dict() if request.vitals else {}
        
        state = await simulation_engine.compute_current_state(
            patient_id=request.patient_id,
            patient_data=patient_dict,
            vitals_data=vitals_dict,
            medications=patient_dict.get("medications", []),
            supplements=patient_dict.get("supplements", []),
            foods=request.foods
        )
        
        summary = explanation_engine.generate_state_summary(state)
        
        return {
            "state": state.to_dict(),
            "summary": summary
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/scenario")
async def run_scenario(request: RunScenarioRequest):
    """
    Run a custom what-if scenario simulation.
    
    This allows asking questions like:
    - "What if I add metformin?"
    - "What happens in 6 months if the patient quits smoking?"
    - "What are the interaction risks if we add aspirin?"
    
    Returns the baseline state, projected state, comparison, and explanation.
    """
    try:
        patient_dict = request.patient_data.dict()
        vitals_dict = request.vitals.dict() if request.vitals else {}
        
        # Compute current state
        baseline_state = await simulation_engine.compute_current_state(
            patient_id=request.patient_id,
            patient_data=patient_dict,
            vitals_data=vitals_dict,
            medications=patient_dict.get("medications", []),
            supplements=patient_dict.get("supplements", [])
        )
        
        # Build scenario
        scenario = Scenario(
            name=request.scenario.name,
            description=request.scenario.description,
            interventions=[
                Intervention(
                    type=i.type,
                    target=i.target,
                    params=i.params
                )
                for i in request.scenario.interventions
            ],
            duration_days=request.scenario.duration_days
        )
        
        # Run scenario
        result = await scenario_runner.run_scenario(baseline_state, scenario)
        
        return result.to_dict()
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/run-template")
async def run_scenario_template(request: RunTemplateRequest):
    """
    Run a pre-built scenario template.
    
    Available templates:
    - add_statin: Start statin therapy
    - add_metformin: Start metformin for diabetes prevention
    - quit_smoking: Smoking cessation projection
    - increase_exercise: Increased physical activity
    - add_aspirin_warning: Add aspirin with interaction checking
    - comprehensive_prevention: Combined statin + exercise + quit smoking
    """
    try:
        patient_dict = request.patient_data.dict()
        vitals_dict = request.vitals.dict() if request.vitals else {}
        
        # Compute current state
        baseline_state = await simulation_engine.compute_current_state(
            patient_id=request.patient_id,
            patient_data=patient_dict,
            vitals_data=vitals_dict,
            medications=patient_dict.get("medications", []),
            supplements=patient_dict.get("supplements", [])
        )
        
        # Run template
        result = await scenario_runner.run_template(baseline_state, request.template_name)
        
        return result.to_dict()
        
    except KeyError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/simulate")
async def simulate_forward(
    patient_id: str,
    patient_data: PatientDataInput,
    delta_days: int = 180,
    interventions: List[InterventionInput] = []
):
    """
    Simulate patient state forward in time.
    
    This is a lower-level API that allows direct time-step simulation
    without the full scenario wrapper.
    
    Args:
        patient_id: Patient identifier
        patient_data: Current patient data
        delta_days: Days to simulate forward
        interventions: Optional list of interventions to apply
    """
    try:
        patient_dict = patient_data.dict()
        
        # Compute current state
        current_state = await simulation_engine.compute_current_state(
            patient_id=patient_id,
            patient_data=patient_dict,
            medications=patient_dict.get("medications", []),
            supplements=patient_dict.get("supplements", [])
        )
        
        # Simulate forward
        intervention_dicts = [i.dict() for i in interventions]
        projected_state = await simulation_engine.step_forward(
            state=current_state,
            delta_days=delta_days,
            interventions=intervention_dicts
        )
        
        # Generate comparison
        comparison = await simulation_engine.compare_states(
            state_before=current_state,
            state_after=projected_state
        )
        
        return {
            "current_state": current_state.to_dict(),
            "projected_state": projected_state.to_dict(),
            "comparison": comparison,
            "simulation_days": delta_days
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Health check for the simulation orchestrator module."""
    return {
        "status": "healthy",
        "module": "simulation_orchestrator",
        "components": [
            "SimulationEngine",
            "ExplanationEngine", 
            "ScenarioRunner"
        ],
        "templates_available": len(scenario_runner.TEMPLATES)
    }
