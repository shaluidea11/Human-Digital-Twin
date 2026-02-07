"""
Visual State Schemas - Pydantic models for organ visual state.

These schemas define the contract between backend and frontend
for 3D visualization of organ health states.
"""
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class OrganVisualState(BaseModel):
    """
    Visual state for a single organ.
    
    This is the data contract for rendering organs in the 3D visualization.
    All visual properties are semantic - the frontend maps them to actual colors/effects.
    """
    organ_id: str = Field(..., description="Organ identifier (e.g., 'liver', 'heart')")
    status: str = Field(..., description="Visual status: 'stable', 'stressed', 'critical'")
    intensity: float = Field(..., ge=0.0, le=1.0, description="Stress intensity 0.0-1.0")
    color_hint: str = Field(..., description="Semantic color: 'green', 'yellow', 'orange', 'red'")
    pulse_rate: Optional[float] = Field(None, description="Pulse animation rate (beats/sec) if applicable")
    explanation_reference_id: str = Field(..., description="ID to fetch detailed explanation")
    
    # Additional metadata for UI
    display_name: str = Field("", description="Human-readable organ name")
    contributing_factors: List[str] = Field(default_factory=list, description="Factors affecting this organ")
    confidence: float = Field(0.8, ge=0.0, le=1.0, description="Confidence in this assessment")


class VisualStateResponse(BaseModel):
    """
    Complete visual state response for a patient's digital twin.
    """
    patient_id: str
    state_id: str = Field(..., description="Source state ID for traceability")
    timestamp: datetime
    organs: List[OrganVisualState]
    overall_confidence: float = Field(..., ge=0.0, le=1.0)
    
    # Optional vitals-driven pulse for heart
    heart_rate_bpm: Optional[int] = Field(None, description="Current heart rate for heart pulse animation")
    
    class Config:
        json_schema_extra = {
            "example": {
                "patient_id": "p-123",
                "state_id": "state-abc",
                "timestamp": "2026-02-07T15:00:00Z",
                "organs": [
                    {
                        "organ_id": "liver",
                        "status": "stressed",
                        "intensity": 0.65,
                        "color_hint": "orange",
                        "pulse_rate": None,
                        "explanation_reference_id": "exp-liver-abc123",
                        "display_name": "Liver",
                        "contributing_factors": ["Medication load", "Elevated ALT"],
                        "confidence": 0.85
                    }
                ],
                "overall_confidence": 0.85,
                "heart_rate_bpm": 72
            }
        }
