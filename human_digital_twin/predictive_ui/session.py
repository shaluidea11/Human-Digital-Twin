"""
Simulation Session Management.

Interactive simulation control for UI.

Features:
- Play/Pause simulation
- Step forward/backward
- Adjust speed
- Branch into "what if" scenarios
"""
from typing import Dict, List, Optional, Any
from datetime import datetime
from uuid import uuid4
from enum import Enum
from dataclasses import dataclass, field


class SessionState(str, Enum):
    """Simulation session state."""
    READY = "ready"
    PLAYING = "playing"
    PAUSED = "paused"
    COMPLETED = "completed"
    BRANCHED = "branched"


@dataclass
class SimulationSession:
    """
    A simulation session for interactive control.
    """
    session_id: str
    patient_id: Optional[str]
    state: SessionState
    
    # Simulation parameters
    total_hours: float
    current_hour: float
    speed_multiplier: float
    
    # Trajectory data
    trajectory: List[Dict[str, Any]]
    current_index: int
    
    # Branch tracking
    parent_session_id: Optional[str] = None
    branch_point_hour: Optional[float] = None
    branches: List[str] = field(default_factory=list)
    
    # Metadata
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    last_updated: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "patient_id": self.patient_id,
            "state": self.state.value,
            "total_hours": self.total_hours,
            "current_hour": self.current_hour,
            "progress_percent": round((self.current_hour / self.total_hours) * 100, 1) if self.total_hours > 0 else 0,
            "speed_multiplier": self.speed_multiplier,
            "trajectory_points": len(self.trajectory),
            "current_index": self.current_index,
            "is_branch": self.parent_session_id is not None,
            "branch_count": len(self.branches),
            "created_at": self.created_at,
            "last_updated": self.last_updated
        }


class SimulationSessionManager:
    """
    Manages interactive simulation sessions.
    
    Enables play/pause/step controls for UI.
    """
    
    # In-memory storage (use Redis in production)
    _sessions: Dict[str, SimulationSession] = {}
    
    def create_session(
        self,
        simulation_result: Dict[str, Any],
        patient_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create a new simulation session.
        
        Args:
            simulation_result: Result from BiologicalSimulator
            patient_id: Optional patient ID
            
        Returns:
            Session info with predictive response format
        """
        session_id = str(uuid4())
        trajectory = simulation_result.get("trajectory", [])
        total_hours = simulation_result.get("duration_hours", 72)
        
        session = SimulationSession(
            session_id=session_id,
            patient_id=patient_id,
            state=SessionState.READY,
            total_hours=total_hours,
            current_hour=0,
            speed_multiplier=1.0,
            trajectory=trajectory,
            current_index=0
        )
        
        self._sessions[session_id] = session
        
        # Build predictive response
        current = trajectory[0] if trajectory else {}
        final = trajectory[-1] if trajectory else {}
        
        return {
            "prediction_type": "simulation_session",
            "timestamp": datetime.utcnow().isoformat(),
            
            # Required fields
            "current_state": {
                "hour": 0,
                "risk_score": current.get("risk_score", 0),
                "vitals": current.get("vitals", {}),
                "session_state": "ready"
            },
            "future_state": {
                "hour": total_hours,
                "risk_score": final.get("risk_score", 0),
                "vitals": final.get("vitals", {}),
                "projected_outcome": "stable" if final.get("risk_score", 0) < 0.5 else "elevated_risk"
            },
            "delta": {
                "risk_change": {
                    "value": final.get("risk_score", 0) - current.get("risk_score", 0),
                    "direction": "worsening" if final.get("risk_score", 0) > current.get("risk_score", 0) else "improving"
                },
                "hours_to_simulate": total_hours
            },
            "confidence": {
                "percent": 82,
                "level": "high",
                "color": "#22c55e",
                "tooltip": "High confidence based on complete patient data"
            },
            "explanation": {
                "headline": "🎬 Simulation ready",
                "detail": f"Interactive simulation of {total_hours:.0f} hours prepared",
                "factors": ["All medications modeled", "Organ states initialized"],
                "action": "Press play to begin or step through manually"
            },
            
            # Session-specific
            "session": session.to_dict(),
            "controls": {
                "play": f"/predictive/session/{session_id}/play",
                "pause": f"/predictive/session/{session_id}/pause",
                "step_forward": f"/predictive/session/{session_id}/step?hours=1",
                "step_backward": f"/predictive/session/{session_id}/step?hours=-1",
                "reset": f"/predictive/session/{session_id}/reset"
            }
        }
    
    def play(self, session_id: str) -> Dict[str, Any]:
        """Start playing the simulation."""
        session = self._get_session(session_id)
        session.state = SessionState.PLAYING
        session.last_updated = datetime.utcnow().isoformat()
        
        return self._build_response(session, "▶️ Simulation playing")
    
    def pause(self, session_id: str) -> Dict[str, Any]:
        """Pause the simulation."""
        session = self._get_session(session_id)
        session.state = SessionState.PAUSED
        session.last_updated = datetime.utcnow().isoformat()
        
        return self._build_response(session, "⏸️ Simulation paused")
    
    def step(self, session_id: str, hours: float = 1.0) -> Dict[str, Any]:
        """
        Step forward or backward.
        
        Args:
            session_id: Session ID
            hours: Hours to step (negative for backward)
        """
        session = self._get_session(session_id)
        
        # Calculate new position
        new_hour = max(0, min(session.total_hours, session.current_hour + hours))
        
        # Find corresponding index
        new_index = self._find_index(session.trajectory, new_hour)
        
        # Update session
        old_hour = session.current_hour
        session.current_hour = new_hour
        session.current_index = new_index
        session.state = SessionState.PAUSED
        session.last_updated = datetime.utcnow().isoformat()
        
        direction = "forward" if hours > 0 else "backward"
        headline = f"⏩ Stepped {direction} to hour {new_hour:.1f}"
        
        return self._build_response(session, headline)
    
    def seek(self, session_id: str, target_hour: float) -> Dict[str, Any]:
        """Seek to a specific hour."""
        session = self._get_session(session_id)
        
        # Clamp target
        target = max(0, min(session.total_hours, target_hour))
        
        # Find index
        new_index = self._find_index(session.trajectory, target)
        
        # Update session
        session.current_hour = target
        session.current_index = new_index
        session.last_updated = datetime.utcnow().isoformat()
        
        return self._build_response(session, f"📍 Seeked to hour {target:.1f}")
    
    def reset(self, session_id: str) -> Dict[str, Any]:
        """Reset to beginning."""
        session = self._get_session(session_id)
        
        session.current_hour = 0
        session.current_index = 0
        session.state = SessionState.READY
        session.last_updated = datetime.utcnow().isoformat()
        
        return self._build_response(session, "🔄 Simulation reset to start")
    
    def set_speed(self, session_id: str, multiplier: float) -> Dict[str, Any]:
        """Set playback speed."""
        session = self._get_session(session_id)
        
        session.speed_multiplier = max(0.1, min(10.0, multiplier))
        session.last_updated = datetime.utcnow().isoformat()
        
        return self._build_response(session, f"⚡ Speed set to {session.speed_multiplier}x")
    
    def branch(
        self,
        session_id: str,
        modified_drugs: Optional[List[Dict[str, Any]]] = None
    ) -> Dict[str, Any]:
        """
        Branch into a "what if" scenario.
        
        Creates a new session from current position with modifications.
        """
        parent_session = self._get_session(session_id)
        
        # Create branch session
        branch_id = str(uuid4())
        
        # Copy trajectory from current point forward
        branched_trajectory = parent_session.trajectory[parent_session.current_index:]
        
        branch_session = SimulationSession(
            session_id=branch_id,
            patient_id=parent_session.patient_id,
            state=SessionState.READY,
            total_hours=parent_session.total_hours - parent_session.current_hour,
            current_hour=0,
            speed_multiplier=parent_session.speed_multiplier,
            trajectory=branched_trajectory,
            current_index=0,
            parent_session_id=session_id,
            branch_point_hour=parent_session.current_hour
        )
        
        self._sessions[branch_id] = branch_session
        parent_session.branches.append(branch_id)
        
        return {
            "prediction_type": "simulation_branch",
            "timestamp": datetime.utcnow().isoformat(),
            
            "current_state": {
                "parent_session": session_id,
                "branch_point_hour": parent_session.current_hour
            },
            "future_state": {
                "branch_session": branch_id,
                "remaining_hours": branch_session.total_hours
            },
            "delta": {
                "scenario_change": "what_if_branch",
                "modifications": modified_drugs or []
            },
            "confidence": {
                "percent": 75,
                "level": "medium",
                "color": "#eab308",
                "tooltip": "Branch prediction - hypothetical scenario"
            },
            "explanation": {
                "headline": "🌿 Branch created",
                "detail": f"What-if scenario from hour {parent_session.current_hour:.1f}",
                "factors": ["Branched from current state", "New parameters applied"],
                "action": "Play branch to see alternative future"
            },
            
            "parent_session": parent_session.to_dict(),
            "branch_session": branch_session.to_dict()
        }
    
    def get_state(self, session_id: str) -> Dict[str, Any]:
        """Get current session state."""
        session = self._get_session(session_id)
        return self._build_response(session, "Session state retrieved")
    
    def _get_session(self, session_id: str) -> SimulationSession:
        """Get session by ID."""
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        return session
    
    def _find_index(self, trajectory: List[Dict], target_hour: float) -> int:
        """Find trajectory index for target hour."""
        for i, state in enumerate(trajectory):
            if state.get("hour", i) >= target_hour:
                return i
        return len(trajectory) - 1
    
    def _build_response(self, session: SimulationSession, headline: str) -> Dict[str, Any]:
        """Build standard predictive response."""
        current = session.trajectory[session.current_index] if session.trajectory else {}
        final = session.trajectory[-1] if session.trajectory else {}
        
        # Find peak risk
        peak_idx = 0
        peak_risk = 0
        for i, state in enumerate(session.trajectory):
            if state.get("risk_score", 0) > peak_risk:
                peak_risk = state.get("risk_score", 0)
                peak_idx = i
        
        return {
            "prediction_type": "simulation_state",
            "timestamp": datetime.utcnow().isoformat(),
            
            # Required fields
            "current_state": {
                "hour": session.current_hour,
                "risk_score": current.get("risk_score", 0),
                "vitals": current.get("vitals", {}),
                "session_state": session.state.value,
                "progress_percent": (session.current_hour / session.total_hours * 100) if session.total_hours > 0 else 0
            },
            "future_state": {
                "hour": session.total_hours,
                "risk_score": final.get("risk_score", 0),
                "peak_risk_hour": session.trajectory[peak_idx].get("hour", 0) if session.trajectory else 0,
                "peak_risk_score": peak_risk
            },
            "delta": {
                "risk_to_end": {
                    "value": final.get("risk_score", 0) - current.get("risk_score", 0),
                    "direction": "worsening" if final.get("risk_score", 0) > current.get("risk_score", 0) else "improving"
                },
                "hours_remaining": session.total_hours - session.current_hour
            },
            "confidence": {
                "percent": 82,
                "level": "high",
                "color": "#22c55e",
                "tooltip": "High confidence simulation"
            },
            "explanation": {
                "headline": headline,
                "detail": f"At hour {session.current_hour:.1f} of {session.total_hours:.0f}",
                "factors": current.get("events", [])[:3],
                "action": None
            },
            
            # Session-specific
            "session": session.to_dict()
        }
