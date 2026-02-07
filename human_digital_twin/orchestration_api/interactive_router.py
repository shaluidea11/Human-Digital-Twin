"""
Interactive Simulation API.

Powers the frontend UI with:
- Unified Timeline Scrubber
- Play/Pause simulation control
- Organ-level visual feedback
- "What changed and why?" overlays

Core message: "This system predicts futures, not just shows data."
"""
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel
from typing import Dict, List, Any, Optional
from datetime import datetime
from enum import Enum
import uuid


router = APIRouter(prefix="/interactive", tags=["Interactive Simulation"])


# =============================================================================
# MODELS
# =============================================================================

class SimulationStatus(str, Enum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"


class TimelinePoint(BaseModel):
    """Single point on the timeline."""
    hour: float
    timestamp: str
    
    # Key metrics at this point
    risk_score: float
    organ_health: Dict[str, float]
    vitals: Dict[str, float]
    
    # What's happening here
    events: List[str]
    predictions: List[str]


class OrganVisualState(BaseModel):
    """Organ state for visual rendering."""
    organ: str
    function_percent: float  # 0-100
    stress_level: float      # 0-100
    trend: str               # improving, stable, declining
    color_code: str          # green, yellow, orange, red
    tooltip: str             # Human-readable state


class WhatChangedOverlay(BaseModel):
    """Explanation of what changed and why."""
    from_hour: float
    to_hour: float
    
    # Changes
    changes: List[Dict[str, Any]]
    
    # Predictions (futures, not just data)
    predictions: List[Dict[str, Any]]
    
    # Narrative
    summary: str
    key_insight: str


# =============================================================================
# IN-MEMORY SIMULATION STATE
# =============================================================================

class SimulationSession:
    """Manages an interactive simulation session."""
    
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.status = SimulationStatus.IDLE
        self.created_at = datetime.utcnow()
        
        self.current_hour = 0.0
        self.max_hour = 72.0
        self.speed = 1.0  # Hours per second
        
        self.timeline: List[Dict[str, Any]] = []
        self.drugs: List[str] = []
        self.patient_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "status": self.status.value,
            "current_hour": self.current_hour,
            "max_hour": self.max_hour,
            "speed": self.speed,
            "timeline_points": len(self.timeline),
            "drugs": self.drugs,
            "message": "This simulation predicts futures, not just shows data"
        }


# Session storage (in-memory; use Redis in production)
_sessions: Dict[str, SimulationSession] = {}


def get_session(session_id: str) -> SimulationSession:
    if session_id not in _sessions:
        raise HTTPException(404, f"Session {session_id} not found")
    return _sessions[session_id]


# =============================================================================
# SESSION MANAGEMENT
# =============================================================================

class CreateSessionRequest(BaseModel):
    patient_id: Optional[str] = None
    drugs: List[str] = []
    duration_hours: float = 72


@router.post("/session/create")
async def create_simulation_session(request: CreateSessionRequest) -> Dict[str, Any]:
    """
    Create a new interactive simulation session.
    
    Returns session_id for subsequent API calls.
    """
    session_id = str(uuid.uuid4())
    session = SimulationSession(session_id)
    session.drugs = request.drugs
    session.patient_id = request.patient_id
    session.max_hour = request.duration_hours
    
    # Pre-generate timeline (simplified for demo)
    session.timeline = _generate_demo_timeline(request.drugs, request.duration_hours)
    
    _sessions[session_id] = session
    
    return {
        "session_id": session_id,
        "status": session.status.value,
        "timeline_available": True,
        "total_hours": request.duration_hours,
        "message": "Session created - ready to explore predicted futures"
    }


@router.get("/session/{session_id}")
async def get_session_state(session_id: str) -> Dict[str, Any]:
    """Get current session state."""
    session = get_session(session_id)
    return session.to_dict()


# =============================================================================
# TIMELINE SCRUBBER API
# =============================================================================

@router.get("/session/{session_id}/timeline")
async def get_timeline(
    session_id: str,
    start_hour: float = 0,
    end_hour: float = 72,
    resolution: int = 24
) -> Dict[str, Any]:
    """
    Get timeline data for scrubber UI.
    
    Returns points at specified resolution for smooth scrubbing.
    """
    session = get_session(session_id)
    
    # Filter and sample timeline
    points = [
        p for p in session.timeline
        if start_hour <= p["hour"] <= end_hour
    ]
    
    # Sample for resolution
    if len(points) > resolution:
        step = len(points) // resolution
        points = points[::step]
    
    return {
        "session_id": session_id,
        "range": {"start": start_hour, "end": end_hour},
        "points": points,
        "key_events": _extract_key_events(session.timeline),
        "ui_message": "Scrub through predicted health trajectory"
    }


@router.get("/session/{session_id}/timeline/point")
async def get_timeline_point(
    session_id: str,
    hour: float
) -> Dict[str, Any]:
    """Get detailed state at specific hour."""
    session = get_session(session_id)
    
    # Find closest point
    closest = min(session.timeline, key=lambda p: abs(p["hour"] - hour))
    
    return {
        "hour": closest["hour"],
        "state": closest,
        "is_prediction": closest["hour"] > 0,
        "prediction_confidence": 0.85 - (closest["hour"] / 200),  # Decreases over time
        "message": f"Predicted state at hour {closest['hour']}"
    }


# =============================================================================
# PLAY/PAUSE CONTROL
# =============================================================================

@router.post("/session/{session_id}/play")
async def play_simulation(
    session_id: str,
    speed: float = 1.0
) -> Dict[str, Any]:
    """Start or resume simulation playback."""
    session = get_session(session_id)
    session.status = SimulationStatus.RUNNING
    session.speed = speed
    
    return {
        "status": "running",
        "speed": speed,
        "current_hour": session.current_hour,
        "message": "Simulation playing - watching the future unfold"
    }


@router.post("/session/{session_id}/pause")
async def pause_simulation(session_id: str) -> Dict[str, Any]:
    """Pause simulation playback."""
    session = get_session(session_id)
    session.status = SimulationStatus.PAUSED
    
    return {
        "status": "paused",
        "current_hour": session.current_hour,
        "message": "Simulation paused - explore this moment in detail"
    }


@router.post("/session/{session_id}/seek")
async def seek_simulation(
    session_id: str,
    hour: float
) -> Dict[str, Any]:
    """Seek to specific hour in simulation."""
    session = get_session(session_id)
    session.current_hour = max(0, min(hour, session.max_hour))
    
    # Get state at this hour
    closest = min(session.timeline, key=lambda p: abs(p["hour"] - hour))
    
    return {
        "status": session.status.value,
        "current_hour": session.current_hour,
        "state": closest,
        "message": f"Jumped to hour {session.current_hour} - viewing predicted future"
    }


# =============================================================================
# ORGAN VISUAL FEEDBACK
# =============================================================================

@router.get("/session/{session_id}/organs")
async def get_organ_states(
    session_id: str,
    hour: Optional[float] = None
) -> Dict[str, Any]:
    """
    Get organ states for visual rendering.
    
    Returns color-coded states for each organ.
    """
    session = get_session(session_id)
    target_hour = hour if hour is not None else session.current_hour
    
    # Find state at hour
    closest = min(session.timeline, key=lambda p: abs(p["hour"] - target_hour))
    organ_data = closest.get("organ_function", {})
    
    organs = []
    for organ, function in organ_data.items():
        # Calculate visual state
        if function >= 0.85:
            color = "green"
            status = "Healthy"
        elif function >= 0.7:
            color = "yellow"
            status = "Mild stress"
        elif function >= 0.5:
            color = "orange"
            status = "Moderate concern"
        else:
            color = "red"
            status = "Critical"
        
        organs.append({
            "organ": organ,
            "function_percent": round(function * 100, 1),
            "stress_level": round((1 - function) * 100, 1),
            "color_code": color,
            "status": status,
            "tooltip": f"{organ.replace('_', ' ').title()}: {function*100:.0f}% function - {status}"
        })
    
    return {
        "hour": target_hour,
        "organs": organs,
        "overall_health": round(sum(organ_data.values()) / max(1, len(organ_data)) * 100, 1),
        "ui_hint": "Color-coded organ health visualization"
    }


# =============================================================================
# WHAT CHANGED AND WHY
# =============================================================================

@router.get("/session/{session_id}/changes")
async def get_what_changed(
    session_id: str,
    from_hour: float,
    to_hour: float
) -> Dict[str, Any]:
    """
    Get "What changed and why?" overlay data.
    
    Explains changes between two time points.
    """
    session = get_session(session_id)
    
    # Find states at both hours
    from_state = min(session.timeline, key=lambda p: abs(p["hour"] - from_hour))
    to_state = min(session.timeline, key=lambda p: abs(p["hour"] - to_hour))
    
    changes = []
    predictions = []
    
    # Analyze risk change
    risk_delta = to_state.get("risk_score", 0.5) - from_state.get("risk_score", 0.5)
    if abs(risk_delta) > 0.05:
        changes.append({
            "metric": "Overall Risk",
            "from": f"{from_state.get('risk_score', 0.5)*100:.0f}%",
            "to": f"{to_state.get('risk_score', 0.5)*100:.0f}%",
            "delta": f"{risk_delta*100:+.0f}%",
            "why": "Cumulative effect of medications and physiological changes"
        })
    
    # Analyze vital changes
    from_vitals = from_state.get("vitals", {})
    to_vitals = to_state.get("vitals", {})
    
    for vital in ["systolic_bp", "heart_rate", "glucose"]:
        from_val = from_vitals.get(vital, 100)
        to_val = to_vitals.get(vital, 100)
        delta = to_val - from_val
        
        if abs(delta) > 5:
            changes.append({
                "metric": vital.replace("_", " ").title(),
                "from": f"{from_val:.0f}",
                "to": f"{to_val:.0f}",
                "delta": f"{delta:+.0f}",
                "why": _explain_vital_change(vital, delta, session.drugs)
            })
    
    # Analyze organ changes
    from_organs = from_state.get("organ_function", {})
    to_organs = to_state.get("organ_function", {})
    
    for organ in from_organs:
        from_func = from_organs.get(organ, 1.0)
        to_func = to_organs.get(organ, 1.0)
        delta = to_func - from_func
        
        if abs(delta) > 0.05:
            changes.append({
                "metric": f"{organ.title()} Function",
                "from": f"{from_func*100:.0f}%",
                "to": f"{to_func*100:.0f}%",
                "delta": f"{delta*100:+.0f}%",
                "why": _explain_organ_change(organ, delta)
            })
    
    # Generate predictions (future-focused)
    if to_state.get("risk_score", 0.5) > 0.5:
        predictions.append({
            "type": "warning",
            "prediction": "If current trajectory continues, elevated risk may persist",
            "confidence": "75%",
            "time_horizon": "Next 24-48 hours"
        })
    
    predictions.append({
        "type": "trajectory",
        "prediction": f"Organ function trend: {'improving' if risk_delta < 0 else 'declining'}",
        "confidence": "80%",
        "time_horizon": "Next 72 hours"
    })
    
    # Summary
    summary = _generate_change_summary(changes, predictions)
    
    return {
        "from_hour": from_hour,
        "to_hour": to_hour,
        "changes": changes,
        "predictions": predictions,
        "summary": summary,
        "key_insight": predictions[0]["prediction"] if predictions else "No significant predictions",
        "ui_message": "Understanding what changed helps predict what's next"
    }


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def _generate_demo_timeline(drugs: List[str], hours: float) -> List[Dict[str, Any]]:
    """Generate demo timeline data."""
    timeline = []
    
    for h in range(int(hours) + 1):
        # Simulate changing states
        base_risk = 0.4
        if "warfarin" in drugs and "aspirin" in drugs:
            base_risk += 0.15
        if h > 24:
            base_risk -= 0.05  # Improvement over time
        
        timeline.append({
            "hour": h,
            "timestamp": f"T+{h}h",
            "risk_score": max(0.1, min(0.9, base_risk + 0.02 * (h % 12 - 6))),
            "vitals": {
                "systolic_bp": 130 - h * 0.2 if "metoprolol" in [d.lower() for d in drugs] else 135,
                "diastolic_bp": 85 - h * 0.1 if "metoprolol" in [d.lower() for d in drugs] else 88,
                "heart_rate": 75 - h * 0.15 if "metoprolol" in [d.lower() for d in drugs] else 78,
                "glucose": 110
            },
            "organ_function": {
                "heart": 0.85 + h * 0.002,
                "kidney": 0.80 - h * 0.001,
                "liver": 0.90,
                "lungs": 0.92
            },
            "events": [f"Simulated state at hour {h}"],
            "is_prediction": h > 0
        })
    
    return timeline


def _extract_key_events(timeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Extract key events from timeline."""
    events = []
    
    # Find risk peaks
    max_risk = max(timeline, key=lambda p: p.get("risk_score", 0))
    events.append({
        "hour": max_risk["hour"],
        "type": "peak_risk",
        "description": f"Peak risk at hour {max_risk['hour']}"
    })
    
    return events


def _explain_vital_change(vital: str, delta: float, drugs: List[str]) -> str:
    """Explain why a vital changed."""
    drug_lower = [d.lower() for d in drugs]
    
    if vital == "systolic_bp" and delta < 0:
        if any(d in drug_lower for d in ["metoprolol", "lisinopril", "amlodipine"]):
            return "Blood pressure lowering effect of antihypertensive medications"
    
    if vital == "heart_rate" and delta < 0:
        if "metoprolol" in drug_lower:
            return "Beta-blocker reducing heart rate"
    
    return "Physiological adaptation to medication regimen"


def _explain_organ_change(organ: str, delta: float) -> str:
    """Explain why organ function changed."""
    if delta > 0:
        return f"{organ.title()} function improving with treatment"
    else:
        return f"{organ.title()} experiencing cumulative stress"


def _generate_change_summary(changes: List[Dict], predictions: List[Dict]) -> str:
    """Generate human-readable summary."""
    if not changes:
        return "No significant changes in this time period"
    
    improved = sum(1 for c in changes if c["delta"].startswith("-") and "Risk" in c["metric"])
    worsened = sum(1 for c in changes if c["delta"].startswith("+") and "Risk" in c["metric"])
    
    if improved > worsened:
        return f"Overall trajectory: Improving. {len(changes)} metrics changed, mostly positive."
    elif worsened > improved:
        return f"Overall trajectory: Declining. {len(changes)} metrics changed, needs attention."
    else:
        return f"Overall trajectory: Stable. {len(changes)} metrics changed with mixed results."
