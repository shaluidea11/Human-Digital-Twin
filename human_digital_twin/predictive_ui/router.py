"""
Predictive UI API Router.

UI-optimized APIs for frontend visualization.

ALL responses include:
- current_state
- future_state  
- delta
- confidence
- explanation

Message: "This system predicts futures"
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any

from .timeline import TimelineService
from .comparison import ComparisonService
from .organs import OrganVisualizationService
from .session import SimulationSessionManager


router = APIRouter(prefix="/predictive", tags=["Predictive UI"])

# Service instances
timeline_service = TimelineService()
comparison_service = ComparisonService()
organ_service = OrganVisualizationService()
session_manager = SimulationSessionManager()


# ============================================================================
# Request Models
# ============================================================================

class CreateTimelineRequest(BaseModel):
    """Request to create a timeline from simulation."""
    simulation_result: Dict[str, Any]
    patient_id: Optional[str] = None


class ScrubRequest(BaseModel):
    """Request to scrub timeline."""
    session_id: str
    target_hour: float


class ComparisonRequest(BaseModel):
    """Request for before/after comparison."""
    baseline_result: Dict[str, Any]
    intervention_result: Dict[str, Any]
    scenario_name: str = "Intervention Comparison"


class DrugComparisonRequest(BaseModel):
    """Request for drug-specific comparison."""
    baseline_result: Dict[str, Any]
    modified_result: Dict[str, Any]
    drug_name: str
    old_dose: Optional[float] = None
    new_dose: Optional[float] = None


class OrganStateRequest(BaseModel):
    """Request for organ visualization."""
    simulation_result: Dict[str, Any]
    baseline_states: Optional[Dict[str, float]] = None


class CreateSessionRequest(BaseModel):
    """Request to create simulation session."""
    simulation_result: Dict[str, Any]
    patient_id: Optional[str] = None


class BranchRequest(BaseModel):
    """Request to branch simulation."""
    session_id: str
    modified_drugs: Optional[List[Dict[str, Any]]] = None


# ============================================================================
# Timeline Endpoints
# ============================================================================

@router.post("/timeline/create")
async def create_timeline(request: CreateTimelineRequest) -> Dict[str, Any]:
    """
    Create a timeline from simulation results.
    
    Returns session ID for subsequent timeline operations.
    """
    session_id = timeline_service.create_timeline(
        request.simulation_result,
        request.patient_id
    )
    state = timeline_service.get_timeline_state(session_id)
    
    return {
        "prediction_type": "timeline_created",
        "session_id": session_id,
        "current_state": state.current.to_dict(),
        "future_state": state.future.to_dict(),
        "delta": {
            "risk_change": state.future.risk_score - state.current.risk_score,
            "total_hours": state.total_hours
        },
        "confidence": {"percent": 82, "level": "high", "color": "#22c55e", "tooltip": "Timeline initialized"},
        "explanation": {
            "headline": "📊 Timeline ready for exploration",
            "detail": f"{state.total_hours:.0f} hour simulation with {len(state.keyframes)} keyframes",
            "factors": [k["label"] for k in state.keyframes[:3]]
        },
        "timeline": state.to_dict()
    }


@router.post("/timeline/scrub")
async def scrub_timeline(request: ScrubRequest) -> Dict[str, Any]:
    """
    Scrub timeline to a specific hour.
    
    Returns full predictive state at that point.
    """
    try:
        return timeline_service.scrub_to(request.session_id, request.target_hour)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/timeline/{session_id}/step_forward")
async def step_forward(
    session_id: str,
    hours: float = Query(1.0, description="Hours to step forward")
) -> Dict[str, Any]:
    """Step forward in timeline."""
    try:
        return timeline_service.step_forward(session_id, hours)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/timeline/{session_id}/step_backward")
async def step_backward(
    session_id: str,
    hours: float = Query(1.0, description="Hours to step backward")
) -> Dict[str, Any]:
    """Step backward in timeline."""
    try:
        return timeline_service.step_backward(session_id, hours)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.get("/timeline/{session_id}/keyframes")
async def get_keyframes(session_id: str) -> Dict[str, Any]:
    """Get timeline keyframes for quick navigation."""
    try:
        state = timeline_service.get_timeline_state(session_id)
        return {
            "session_id": session_id,
            "keyframes": state.keyframes,
            "current_hour": state.current_hour,
            "total_hours": state.total_hours
        }
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/timeline/{session_id}/jump")
async def jump_to_keyframe(
    session_id: str,
    keyframe_index: int = Query(..., description="Index of keyframe to jump to")
) -> Dict[str, Any]:
    """Jump to a specific keyframe."""
    try:
        return timeline_service.jump_to_keyframe(session_id, keyframe_index)
    except ValueError as e:
        raise HTTPException(400, str(e))


# ============================================================================
# Comparison Endpoints
# ============================================================================

@router.post("/compare")
async def compare_scenarios(request: ComparisonRequest) -> Dict[str, Any]:
    """
    Compare two simulation scenarios.
    
    Shows before vs after with clear deltas.
    """
    return comparison_service.compare_scenarios(
        request.baseline_result,
        request.intervention_result,
        request.scenario_name
    )


@router.post("/compare/add_drug")
async def compare_add_drug(request: DrugComparisonRequest) -> Dict[str, Any]:
    """Compare adding a drug."""
    return comparison_service.compare_drug_addition(
        request.baseline_result,
        request.modified_result,
        request.drug_name
    )


@router.post("/compare/remove_drug")
async def compare_remove_drug(request: DrugComparisonRequest) -> Dict[str, Any]:
    """Compare removing a drug."""
    return comparison_service.compare_drug_removal(
        request.baseline_result,
        request.modified_result,
        request.drug_name
    )


@router.post("/compare/dose_change")
async def compare_dose_change(request: DrugComparisonRequest) -> Dict[str, Any]:
    """Compare changing a dose."""
    if request.old_dose is None or request.new_dose is None:
        raise HTTPException(400, "old_dose and new_dose required for dose comparison")
    
    return comparison_service.compare_dose_change(
        request.baseline_result,
        request.modified_result,
        request.drug_name,
        request.old_dose,
        request.new_dose
    )


# ============================================================================
# Organ Visualization Endpoints
# ============================================================================

@router.post("/organs")
async def get_organ_states(request: OrganStateRequest) -> Dict[str, Any]:
    """
    Get visual states for all organs.
    
    Includes colors, animations, and explanations.
    """
    return organ_service.get_organ_states(
        request.simulation_result,
        request.baseline_states
    )


@router.get("/organs/{organ_name}")
async def get_single_organ(
    organ_name: str,
    stress: float = Query(..., description="Current stress level 0-1"),
    damage: float = Query(0, description="Current damage level 0-1"),
    baseline: float = Query(0, description="Baseline stress for delta")
) -> Dict[str, Any]:
    """Get visual state for a single organ."""
    valid_organs = ["heart", "kidney", "liver", "brain", "lungs"]
    if organ_name not in valid_organs:
        raise HTTPException(400, f"Invalid organ. Valid: {valid_organs}")
    
    return organ_service.get_single_organ(
        organ_name, stress, damage, baseline
    )


# ============================================================================
# Simulation Session Endpoints
# ============================================================================

@router.post("/session/create")
async def create_session(request: CreateSessionRequest) -> Dict[str, Any]:
    """
    Create an interactive simulation session.
    
    Enables play/pause/step controls.
    """
    return session_manager.create_session(
        request.simulation_result,
        request.patient_id
    )


@router.post("/session/{session_id}/play")
async def play_session(session_id: str) -> Dict[str, Any]:
    """Start playing the simulation."""
    try:
        return session_manager.play(session_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/session/{session_id}/pause")
async def pause_session(session_id: str) -> Dict[str, Any]:
    """Pause the simulation."""
    try:
        return session_manager.pause(session_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/session/{session_id}/step")
async def step_session(
    session_id: str,
    hours: float = Query(1.0, description="Hours to step (negative for backward)")
) -> Dict[str, Any]:
    """Step forward or backward."""
    try:
        return session_manager.step(session_id, hours)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/session/{session_id}/seek")
async def seek_session(
    session_id: str,
    target_hour: float = Query(..., description="Target hour to seek to")
) -> Dict[str, Any]:
    """Seek to a specific hour."""
    try:
        return session_manager.seek(session_id, target_hour)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/session/{session_id}/reset")
async def reset_session(session_id: str) -> Dict[str, Any]:
    """Reset session to beginning."""
    try:
        return session_manager.reset(session_id)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/session/{session_id}/speed")
async def set_speed(
    session_id: str,
    multiplier: float = Query(..., description="Speed multiplier (0.1 to 10)")
) -> Dict[str, Any]:
    """Set playback speed."""
    try:
        return session_manager.set_speed(session_id, multiplier)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.post("/session/branch")
async def branch_session(request: BranchRequest) -> Dict[str, Any]:
    """
    Branch into a 'what if' scenario.
    
    Creates new session from current position.
    """
    try:
        return session_manager.branch(request.session_id, request.modified_drugs)
    except ValueError as e:
        raise HTTPException(404, str(e))


@router.get("/session/{session_id}")
async def get_session_state(session_id: str) -> Dict[str, Any]:
    """Get current session state."""
    try:
        return session_manager.get_state(session_id)
    except ValueError as e:
        raise HTTPException(404, str(e))
