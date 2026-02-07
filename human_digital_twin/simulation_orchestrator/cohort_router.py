"""
Cohort Simulation API Router.

Endpoints for running simulations on multiple twins.
"""
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
from datetime import datetime
from uuid import uuid4

from human_digital_twin.simulation_orchestrator.cohort_service import (
    CohortSimulationService,
    CohortSimulationConfig,
    TwinSimulationInput
)
from human_digital_twin.biological_simulation.simulator import DrugDose
from human_digital_twin.shared.scalable_config import scalable_settings

router = APIRouter(prefix="/cohort_simulation", tags=["Cohort Simulation"])

# In-memory storage for demo (use database in production)
_running_simulations: Dict[str, dict] = {}
_completed_simulations: Dict[str, dict] = {}


# ============================================================================
# Request/Response Models
# ============================================================================

class DrugDoseInput(BaseModel):
    drug_name: str
    drug_class: str
    dose_mg: float
    frequency_hours: float = 24.0
    half_life_hours: float = 12.0


class TwinInput(BaseModel):
    twin_id: str
    drugs: List[DrugDoseInput]
    baseline_vitals: Dict[str, float]
    patient_age: float
    patient_conditions: List[str] = []
    egfr: Optional[float] = None


class CohortSimulationRequest(BaseModel):
    """Request to run a cohort simulation."""
    name: str
    description: Optional[str] = None
    twins: List[TwinInput]
    duration_hours: float = 72.0
    time_step_hours: float = 1.0
    
    # Tenant context
    organization_id: Optional[str] = None
    project_id: Optional[str] = None


class VirtualTrialRequest(BaseModel):
    """Request to generate and run a virtual trial."""
    name: str
    description: Optional[str] = None
    
    # Base twin configuration
    base_drugs: List[DrugDoseInput]
    base_vitals: Dict[str, float]
    base_age: float
    base_conditions: List[str] = []
    
    # Variations
    age_range: List[float] = [40, 50, 60, 70, 80]
    egfr_range: List[float] = [30, 45, 60, 90, 120]
    bp_range: List[float] = [110, 120, 130, 140, 150]
    
    # Cohort settings
    cohort_size: int = Field(default=100, le=1000)
    duration_hours: float = 72.0


class CohortStatusResponse(BaseModel):
    """Status of a cohort simulation."""
    cohort_id: str
    status: str  # pending, running, completed, failed
    progress: Optional[Dict[str, int]] = None
    result_summary: Optional[Dict[str, Any]] = None


# ============================================================================
# Endpoints
# ============================================================================

@router.post("/run")
async def run_cohort_simulation(
    request: CohortSimulationRequest,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """
    Run a cohort simulation on provided twins.
    
    This is an async operation that returns immediately.
    Use /status/{cohort_id} to check progress.
    """
    cohort_id = str(uuid4())
    
    # Validate cohort size
    max_size = scalable_settings.cohort_max_twins
    if len(request.twins) > max_size:
        raise HTTPException(400, f"Cohort size exceeds maximum ({max_size})")
    
    # Convert to internal format
    twins = [
        TwinSimulationInput(
            twin_id=t.twin_id,
            drugs=[
                DrugDose(
                    drug_name=d.drug_name,
                    drug_class=d.drug_class,
                    dose_mg=d.dose_mg,
                    frequency_hours=d.frequency_hours,
                    half_life_hours=d.half_life_hours
                )
                for d in t.drugs
            ],
            baseline_vitals=t.baseline_vitals,
            patient_age=t.patient_age,
            patient_conditions=t.patient_conditions,
            egfr=t.egfr
        )
        for t in request.twins
    ]
    
    config = CohortSimulationConfig(
        cohort_id=cohort_id,
        name=request.name,
        description=request.description,
        duration_hours=request.duration_hours,
        time_step_hours=request.time_step_hours,
        organization_id=request.organization_id,
        project_id=request.project_id
    )
    
    # Store initial status
    _running_simulations[cohort_id] = {
        "status": "pending",
        "total_twins": len(twins),
        "completed": 0,
        "started_at": datetime.utcnow().isoformat()
    }
    
    # Run in background
    background_tasks.add_task(_run_simulation_async, cohort_id, config, twins)
    
    return {
        "cohort_id": cohort_id,
        "status": "pending",
        "total_twins": len(twins),
        "message": f"Cohort simulation started. Use /status/{cohort_id} to check progress."
    }


@router.post("/virtual_trial")
async def run_virtual_trial(
    request: VirtualTrialRequest,
    background_tasks: BackgroundTasks
) -> Dict[str, Any]:
    """
    Generate and run a virtual clinical trial.
    
    This creates a cohort by varying parameters of a base twin,
    then runs simulation on all generated twins.
    """
    cohort_id = str(uuid4())
    
    # Create base twin
    base_drugs = [
        DrugDose(
            drug_name=d.drug_name,
            drug_class=d.drug_class,
            dose_mg=d.dose_mg,
            frequency_hours=d.frequency_hours,
            half_life_hours=d.half_life_hours
        )
        for d in request.base_drugs
    ]
    
    base_twin = TwinSimulationInput(
        twin_id="base",
        drugs=base_drugs,
        baseline_vitals=request.base_vitals,
        patient_age=request.base_age,
        patient_conditions=request.base_conditions
    )
    
    # Generate cohort with variations
    service = CohortSimulationService()
    twins = service.create_virtual_trial_cohort(
        base_twin=base_twin,
        parameter_variations={
            "patient_age": request.age_range,
            "egfr": request.egfr_range,
            "bp_systolic": request.bp_range
        },
        cohort_size=request.cohort_size
    )
    
    config = CohortSimulationConfig(
        cohort_id=cohort_id,
        name=request.name,
        description=request.description or f"Virtual trial with {request.cohort_size} twins",
        duration_hours=request.duration_hours
    )
    
    # Store initial status
    _running_simulations[cohort_id] = {
        "status": "pending",
        "total_twins": len(twins),
        "completed": 0,
        "started_at": datetime.utcnow().isoformat(),
        "type": "virtual_trial"
    }
    
    # Run in background
    background_tasks.add_task(_run_simulation_async, cohort_id, config, twins)
    
    return {
        "cohort_id": cohort_id,
        "status": "pending",
        "total_twins": len(twins),
        "type": "virtual_trial",
        "message": f"Virtual trial started. Use /status/{cohort_id} to check progress."
    }


@router.get("/status/{cohort_id}")
async def get_cohort_status(cohort_id: str) -> CohortStatusResponse:
    """Get status of a cohort simulation."""
    
    # Check if completed
    if cohort_id in _completed_simulations:
        result = _completed_simulations[cohort_id]
        return CohortStatusResponse(
            cohort_id=cohort_id,
            status="completed",
            result_summary=result
        )
    
    # Check if running
    if cohort_id in _running_simulations:
        status = _running_simulations[cohort_id]
        return CohortStatusResponse(
            cohort_id=cohort_id,
            status=status["status"],
            progress={
                "total": status["total_twins"],
                "completed": status["completed"]
            }
        )
    
    raise HTTPException(404, f"Cohort simulation {cohort_id} not found")


@router.get("/results/{cohort_id}")
async def get_cohort_results(cohort_id: str) -> Dict[str, Any]:
    """Get full results of a completed cohort simulation."""
    
    if cohort_id not in _completed_simulations:
        raise HTTPException(404, f"Results for cohort {cohort_id} not found")
    
    return _completed_simulations[cohort_id]


async def _run_simulation_async(
    cohort_id: str,
    config: CohortSimulationConfig,
    twins: List[TwinSimulationInput]
) -> None:
    """Background task to run cohort simulation."""
    
    try:
        _running_simulations[cohort_id]["status"] = "running"
        
        def progress_callback(completed: int, total: int):
            _running_simulations[cohort_id]["completed"] = completed
        
        service = CohortSimulationService()
        result = await service.run_cohort_simulation(
            config=config,
            twins=twins,
            progress_callback=progress_callback
        )
        
        # Store results
        _completed_simulations[cohort_id] = result.to_dict()
        
        # Clean up running status
        del _running_simulations[cohort_id]
        
    except Exception as e:
        _running_simulations[cohort_id]["status"] = "failed"
        _running_simulations[cohort_id]["error"] = str(e)
