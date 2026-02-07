"""
Visual State Adapter - Maps UnifiedDigitalTwinState to VisualState.

This adapter layer translates internal organ stress data into
visual properties for 3D rendering. NO simulation logic here.
"""
from typing import Optional
import uuid

from human_digital_twin.digital_twin_state.unified_state import UnifiedDigitalTwinState
from human_digital_twin.digital_twin_state.components import OrganScore, OrganStatus
from .schemas import OrganVisualState, VisualStateResponse


# Mapping from OrganStatus to visual properties
STATUS_MAPPING = {
    OrganStatus.HEALTHY: {
        "status": "stable",
        "color_hint": "green",
        "intensity_range": (0.0, 0.2),
    },
    OrganStatus.MILD_STRESS: {
        "status": "stable",
        "color_hint": "yellow",
        "intensity_range": (0.2, 0.4),
    },
    OrganStatus.MODERATE_STRESS: {
        "status": "stressed",
        "color_hint": "orange",
        "intensity_range": (0.4, 0.6),
    },
    OrganStatus.SIGNIFICANT_STRESS: {
        "status": "stressed",
        "color_hint": "orange",
        "intensity_range": (0.6, 0.8),
    },
    OrganStatus.SEVERE_STRESS: {
        "status": "critical",
        "color_hint": "red",
        "intensity_range": (0.8, 1.0),
    },
}

# Human-readable organ names
ORGAN_DISPLAY_NAMES = {
    "liver": "Liver",
    "kidney": "Kidneys",
    "heart": "Heart",
    "pancreas": "Pancreas",
    "lungs": "Lungs",
    "brain": "Brain",
}


class VisualStateAdapter:
    """
    Adapter that transforms UnifiedDigitalTwinState into VisualStateResponse.
    
    This is a pure mapping layer - no business logic, no data fetching.
    """
    
    @staticmethod
    def _map_organ_score(organ_score: OrganScore, heart_rate_bpm: Optional[int] = None) -> OrganVisualState:
        """Map a single OrganScore to OrganVisualState."""
        mapping = STATUS_MAPPING.get(organ_score.status, STATUS_MAPPING[OrganStatus.HEALTHY])
        
        # Calculate intensity within the range based on score
        min_intensity, max_intensity = mapping["intensity_range"]
        # Use the raw score (0-1) but clamp to the status range
        intensity = min(max(organ_score.score, min_intensity), max_intensity)
        
        # Generate explanation reference ID
        explanation_id = f"exp-{organ_score.organ}-{uuid.uuid4().hex[:8]}"
        
        # Calculate pulse rate for heart based on actual heart rate
        pulse_rate = None
        if organ_score.organ == "heart" and heart_rate_bpm:
            pulse_rate = heart_rate_bpm / 60.0  # Convert to beats per second
        
        return OrganVisualState(
            organ_id=organ_score.organ,
            status=mapping["status"],
            intensity=round(intensity, 3),
            color_hint=mapping["color_hint"],
            pulse_rate=pulse_rate,
            explanation_reference_id=explanation_id,
            display_name=ORGAN_DISPLAY_NAMES.get(organ_score.organ, organ_score.organ.title()),
            contributing_factors=list(organ_score.contributing_factors),
            confidence=organ_score.confidence,
        )
    
    @classmethod
    def from_twin_state(cls, state: UnifiedDigitalTwinState) -> VisualStateResponse:
        """
        Transform a UnifiedDigitalTwinState into a VisualStateResponse.
        
        Args:
            state: The current digital twin state
            
        Returns:
            VisualStateResponse with all organ visual states
        """
        organ_stress = state.organ_stress
        heart_rate_bpm = state.vitals.heart_rate if state.vitals else None
        
        # Map all organs
        organs = [
            cls._map_organ_score(organ_stress.liver, heart_rate_bpm),
            cls._map_organ_score(organ_stress.kidney, heart_rate_bpm),
            cls._map_organ_score(organ_stress.heart, heart_rate_bpm),
            cls._map_organ_score(organ_stress.pancreas, heart_rate_bpm),
            cls._map_organ_score(organ_stress.lungs, heart_rate_bpm),
            cls._map_organ_score(organ_stress.brain, heart_rate_bpm),
        ]
        
        return VisualStateResponse(
            patient_id=state.patient_id,
            state_id=state.state_id,
            timestamp=state.timestamp,
            organs=organs,
            overall_confidence=state.overall_confidence,
            heart_rate_bpm=heart_rate_bpm,
        )
