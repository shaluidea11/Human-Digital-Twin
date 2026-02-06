"""
Simulation Mode API Router.
"""
from datetime import datetime
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
import logging

from .schemas import SimulationAction, ActionType, LifestyleParam
from .engine import get_simulation_engine

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/simulation-mode", tags=["Simulation Mode"])


# =============================================================================
# Request Models
# =============================================================================

class ActionRequest(BaseModel):
    action_type: str
    target: str
    parameters: Dict[str, Any] = Field(default_factory=dict)


class SimulationRequest(BaseModel):
    patient_id: str
    actions: List[ActionRequest]
    horizon_days: int = 90


class AddDrugRequest(BaseModel):
    patient_id: str
    drug_name: str
    dose: str = ""
    frequency: str = ""
    horizon_days: int = 90


class RemoveDrugRequest(BaseModel):
    patient_id: str
    drug_name: str
    horizon_days: int = 90


class ChangeDoseRequest(BaseModel):
    patient_id: str
    drug_name: str
    new_dose: str
    old_dose: str = ""
    horizon_days: int = 90


class LifestyleChangeRequest(BaseModel):
    patient_id: str
    parameter: str  # sleep_hours, exercise_level, etc.
    value: Any
    horizon_days: int = 90


class AdherenceChangeRequest(BaseModel):
    patient_id: str
    drug_name: str
    adherence_percent: float  # 0-100
    horizon_days: int = 90


class ScenarioCompareRequest(BaseModel):
    patient_id: str
    scenario_a: Dict[str, Any]
    scenario_b: Dict[str, Any]


# =============================================================================
# Endpoints
# =============================================================================

@router.post("/run", response_model=Dict[str, Any])
async def run_simulation(request: SimulationRequest):
    """
    Run a simulation with multiple actions.
    
    Returns predicted outcomes and comparison against baseline.
    """
    try:
        engine = get_simulation_engine()
        
        # Convert request actions to SimulationAction objects
        actions = []
        for ar in request.actions:
            try:
                action_type = ActionType(ar.action_type)
            except ValueError:
                raise HTTPException(400, f"Invalid action type: {ar.action_type}")
            
            actions.append(SimulationAction(
                action_type=action_type,
                target=ar.target,
                parameters=ar.parameters,
            ))
        
        result = await engine.simulate(
            patient_id=request.patient_id,
            actions=actions,
            horizon_days=request.horizon_days
        )
        
        return result.to_dict()
    except Exception as e:
        logger.error(f"Simulation error: {e}")
        raise HTTPException(500, str(e))


@router.post("/add-drug", response_model=Dict[str, Any])
async def simulate_add_drug(request: AddDrugRequest):
    """
    Simulate adding a new medication.
    
    Returns:
    - Drug interactions with current medications
    - Predicted risk changes
    - Lab value predictions
    - Safety warnings
    """
    try:
        engine = get_simulation_engine()
        result = await engine.simulate_add_drug(
            patient_id=request.patient_id,
            drug_name=request.drug_name,
            dose=request.dose,
            frequency=request.frequency,
            horizon_days=request.horizon_days
        )
        return result.to_dict()
    except Exception as e:
        logger.error(f"Add drug simulation error: {e}")
        raise HTTPException(500, str(e))


@router.post("/remove-drug", response_model=Dict[str, Any])
async def simulate_remove_drug(request: RemoveDrugRequest):
    """
    Simulate stopping a medication.
    
    Returns predicted outcomes after discontinuation.
    """
    try:
        engine = get_simulation_engine()
        result = await engine.simulate_remove_drug(
            patient_id=request.patient_id,
            drug_name=request.drug_name,
            horizon_days=request.horizon_days
        )
        return result.to_dict()
    except Exception as e:
        logger.error(f"Remove drug simulation error: {e}")
        raise HTTPException(500, str(e))


@router.post("/change-dose", response_model=Dict[str, Any])
async def simulate_dose_change(request: ChangeDoseRequest):
    """
    Simulate changing a medication dose.
    
    Returns predicted impact of dose adjustment.
    """
    try:
        engine = get_simulation_engine()
        result = await engine.simulate_dose_change(
            patient_id=request.patient_id,
            drug_name=request.drug_name,
            new_dose=request.new_dose,
            horizon_days=request.horizon_days
        )
        return result.to_dict()
    except Exception as e:
        logger.error(f"Dose change simulation error: {e}")
        raise HTTPException(500, str(e))


@router.post("/lifestyle-change", response_model=Dict[str, Any])
async def simulate_lifestyle_change(request: LifestyleChangeRequest):
    """
    Simulate a lifestyle change (diet, exercise, smoking, etc.).
    
    Parameters:
    - sleep_hours: Average sleep per night
    - exercise_level: sedentary/light/moderate/active/very_active
    - diet_quality: poor/fair/good/excellent
    - alcohol_consumption: none/light/moderate/heavy
    - smoking_status: never/former/current
    """
    try:
        engine = get_simulation_engine()
        result = await engine.simulate_lifestyle_change(
            patient_id=request.patient_id,
            param=request.parameter,
            value=request.value,
            horizon_days=request.horizon_days
        )
        return result.to_dict()
    except Exception as e:
        logger.error(f"Lifestyle change simulation error: {e}")
        raise HTTPException(500, str(e))


@router.post("/change-adherence", response_model=Dict[str, Any])
async def simulate_adherence_change(request: AdherenceChangeRequest):
    """
    Simulate changing medication adherence level.
    
    Shows impact of improved or worsened adherence.
    """
    try:
        engine = get_simulation_engine()
        action = SimulationAction.change_adherence(
            request.drug_name,
            request.adherence_percent
        )
        result = await engine.simulate(
            patient_id=request.patient_id,
            actions=[action],
            horizon_days=request.horizon_days
        )
        return result.to_dict()
    except Exception as e:
        logger.error(f"Adherence change simulation error: {e}")
        raise HTTPException(500, str(e))


@router.post("/compare-scenarios", response_model=Dict[str, Any])
async def compare_scenarios(request: ScenarioCompareRequest):
    """
    Compare two simulation scenarios.
    
    Useful for evaluating treatment options.
    """
    try:
        from .schemas import SimulationScenario
        
        engine = get_simulation_engine()
        
        # Build scenario A
        actions_a = []
        for ar in request.scenario_a.get("actions", []):
            actions_a.append(SimulationAction(
                action_type=ActionType(ar["action_type"]),
                target=ar["target"],
                parameters=ar.get("parameters", {}),
            ))
        scenario_a = SimulationScenario(
            name=request.scenario_a.get("name", "Scenario A"),
            actions=actions_a,
            horizon_days=request.scenario_a.get("horizon_days", 90)
        )
        
        # Build scenario B
        actions_b = []
        for ar in request.scenario_b.get("actions", []):
            actions_b.append(SimulationAction(
                action_type=ActionType(ar["action_type"]),
                target=ar["target"],
                parameters=ar.get("parameters", {}),
            ))
        scenario_b = SimulationScenario(
            name=request.scenario_b.get("name", "Scenario B"),
            actions=actions_b,
            horizon_days=request.scenario_b.get("horizon_days", 90)
        )
        
        result = await engine.compare_scenarios(
            patient_id=request.patient_id,
            scenario_a=scenario_a,
            scenario_b=scenario_b
        )
        return result
    except Exception as e:
        logger.error(f"Scenario comparison error: {e}")
        raise HTTPException(500, str(e))


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Simulation Mode",
        "timestamp": datetime.utcnow().isoformat(),
        "supported_actions": [a.value for a in ActionType],
        "lifestyle_params": [p.value for p in LifestyleParam],
    }
