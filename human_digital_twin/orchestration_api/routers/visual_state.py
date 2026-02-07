"""
Visual State Router - API endpoint for organ visual state.

Provides the /visual-state endpoint for 3D visualization.
FIXED: Now uses StateStore for real data instead of hardcoded demo data.
"""
import logging
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from human_digital_twin.shared.database import get_db
from human_digital_twin.visual_state_adapter import VisualStateAdapter, VisualStateResponse
from human_digital_twin.digital_twin_state.unified_state import UnifiedDigitalTwinState
from human_digital_twin.digital_twin_state.state_store import get_state_store
from human_digital_twin.digital_twin_state.components import (
    OrganStressProfile, OrganScore, OrganStatus, VitalsState
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/visual-state", tags=["Visual State"])


def _create_demo_state(patient_id: str) -> UnifiedDigitalTwinState:
    """
    Create a demo state for patients without existing state.
    This is a fallback - in production, all patients should have state in StateStore.
    """
    organ_stress = OrganStressProfile(
        liver=OrganScore(
            organ="liver",
            score=0.45,
            status=OrganStatus.MODERATE_STRESS,
            contributing_factors=("Medication load", "Elevated ALT"),
            confidence=0.85,
        ),
        kidney=OrganScore(
            organ="kidney",
            score=0.2,
            status=OrganStatus.MILD_STRESS,
            contributing_factors=("Mild dehydration",),
            confidence=0.8,
        ),
        heart=OrganScore(
            organ="heart",
            score=0.1,
            status=OrganStatus.HEALTHY,
            contributing_factors=(),
            protective_factors=("Regular exercise", "Healthy BP"),
            confidence=0.9,
        ),
        pancreas=OrganScore(
            organ="pancreas",
            score=0.65,
            status=OrganStatus.SIGNIFICANT_STRESS,
            contributing_factors=("Elevated HbA1c", "Pre-diabetic markers"),
            confidence=0.75,
        ),
        lungs=OrganScore.healthy("lungs"),
        brain=OrganScore.healthy("brain"),
    )
    
    vitals = VitalsState(
        heart_rate=72,
        systolic_bp=120,
        diastolic_bp=80,
        spo2=98,
    )
    
    return UnifiedDigitalTwinState.create_initial(
        patient_id=patient_id,
        first_name="Demo",
        last_name="Patient",
        organ_stress=organ_stress,
        vitals=vitals,
    )


async def get_twin_state_for_patient(patient_id: str, db: AsyncSession) -> UnifiedDigitalTwinState:
    """
    Get the current digital twin state for a patient from StateStore.
    Falls back to demo state if patient not found.
    """
    store = get_state_store()
    state = store.get_current_state(patient_id)
    
    if state:
        logger.info(f"[VISUAL_STATE] Retrieved state for patient {patient_id}: "
                   f"state_id={state.state_id[:8]}, version={state.version}, "
                   f"highest_stress={state.organ_stress.get_highest_stress_organ().organ}")
        return state
    else:
        logger.warning(f"[VISUAL_STATE] No state found for patient {patient_id}, using demo state")
        # Create and save demo state so it can be modified
        demo_state = _create_demo_state(patient_id)
        store.save_state(demo_state)
        logger.info(f"[VISUAL_STATE] Created demo state for patient {patient_id}: "
                   f"state_id={demo_state.state_id[:8]}")
        return demo_state


@router.get("/{patient_id}", response_model=VisualStateResponse)
async def get_visual_state(
    patient_id: str,
    db: AsyncSession = Depends(get_db)
) -> VisualStateResponse:
    """
    Get the current visual state for a patient's digital twin.
    
    Returns organ-level visual properties optimized for 3D rendering:
    - status: stable/stressed/critical
    - intensity: 0.0-1.0
    - color_hint: semantic color for visualization
    - pulse_rate: animation rate (for heart)
    - explanation_reference_id: ID to fetch detailed explanation
    """
    try:
        # Get current twin state from StateStore
        twin_state = await get_twin_state_for_patient(patient_id, db)
        
        # Transform to visual state
        visual_state = VisualStateAdapter.from_twin_state(twin_state)
        
        logger.debug(f"[VISUAL_STATE] Returning visual state for {patient_id}: "
                    f"{len(visual_state.organs)} organs")
        
        return visual_state
        
    except Exception as e:
        logger.error(f"[VISUAL_STATE] Error generating visual state: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate visual state: {str(e)}"
        )


@router.get("/{patient_id}/organ/{organ_id}")
async def get_organ_visual_state(
    patient_id: str,
    organ_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Get visual state for a specific organ.
    """
    visual_state = await get_visual_state(patient_id, db)
    
    for organ in visual_state.organs:
        if organ.organ_id == organ_id:
            return organ
    
    raise HTTPException(
        status_code=404,
        detail=f"Organ '{organ_id}' not found"
    )


@router.post("/{patient_id}/update-organ")
async def update_organ_state(
    patient_id: str,
    organ_id: str,
    status: str,
    score: float,
    db: AsyncSession = Depends(get_db)
):
    """
    DEBUG ENDPOINT: Update a specific organ's state.
    
    This is for testing that visual state updates propagate to frontend.
    """
    store = get_state_store()
    current_state = store.get_current_state(patient_id)
    
    if not current_state:
        raise HTTPException(status_code=404, detail=f"Patient {patient_id} not found")
    
    # Map status string to enum
    status_enum_map = {
        "healthy": OrganStatus.HEALTHY,
        "mild_stress": OrganStatus.MILD_STRESS,
        "moderate_stress": OrganStatus.MODERATE_STRESS,
        "significant_stress": OrganStatus.SIGNIFICANT_STRESS,
        "severe_stress": OrganStatus.SEVERE_STRESS,
    }
    organ_status = status_enum_map.get(status, OrganStatus.HEALTHY)
    
    # Create new organ score
    new_organ_score = OrganScore(
        organ=organ_id,
        score=min(max(score, 0.0), 1.0),
        status=organ_status,
        contributing_factors=(f"Updated via debug endpoint",),
        confidence=0.9,
    )
    
    # Create new organ stress profile with updated organ
    old_stress = current_state.organ_stress
    organ_dict = {
        "liver": old_stress.liver,
        "kidney": old_stress.kidney,
        "heart": old_stress.heart,
        "pancreas": old_stress.pancreas,
        "lungs": old_stress.lungs,
        "brain": old_stress.brain,
    }
    organ_dict[organ_id] = new_organ_score
    
    new_organ_stress = OrganStressProfile(**organ_dict)
    
    # Derive new state
    new_state = current_state.derive(
        reason=f"Organ {organ_id} updated via debug endpoint",
        organ_stress=new_organ_stress
    )
    
    # Save to store
    store.save_state(new_state)
    
    logger.info(f"[VISUAL_STATE] Updated organ {organ_id} for patient {patient_id}: "
               f"status={status}, score={score}, new_state_id={new_state.state_id[:8]}")
    
    return {
        "success": True,
        "patient_id": patient_id,
        "organ_id": organ_id,
        "new_status": status,
        "new_score": score,
        "new_state_id": new_state.state_id,
        "version": new_state.version,
    }


@router.get("/{patient_id}/debug")
async def get_debug_info(
    patient_id: str,
    db: AsyncSession = Depends(get_db)
):
    """
    DEBUG ENDPOINT: Get raw state info for debugging.
    """
    store = get_state_store()
    state = store.get_current_state(patient_id)
    
    if not state:
        return {"error": f"No state found for patient {patient_id}"}
    
    return {
        "patient_id": patient_id,
        "state_id": state.state_id,
        "version": state.version,
        "timestamp": state.timestamp.isoformat(),
        "organ_stress_summary": {
            organ: {
                "score": getattr(state.organ_stress, organ).score,
                "status": getattr(state.organ_stress, organ).status.value,
            }
            for organ in ["liver", "kidney", "heart", "pancreas", "lungs", "brain"]
        },
        "vitals": {
            "heart_rate": state.vitals.heart_rate if state.vitals else None,
        }
    }
