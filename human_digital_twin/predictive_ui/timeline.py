"""
Timeline Service.

Powers the Timeline Scrubber UI.

Features:
- Navigate to any point in simulated future
- See current vs future vs peak risk
- Keyframe navigation for important moments
"""
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from uuid import uuid4

from .models import (
    TimelineState, TimelinePoint, RiskLevel, TrendDirection,
    ConfidenceInfo, Explanation, create_confidence
)


class TimelineService:
    """
    Service for timeline-based UI.
    
    Transforms simulation results into UI-friendly timeline data.
    """
    
    # In-memory session storage (use Redis in production)
    _sessions: Dict[str, Dict[str, Any]] = {}
    
    def create_timeline(
        self,
        simulation_result: Dict[str, Any],
        patient_id: Optional[str] = None
    ) -> str:
        """
        Create a timeline session from simulation results.
        
        Args:
            simulation_result: Result from BiologicalSimulator
            patient_id: Optional patient ID
            
        Returns:
            session_id for subsequent queries
        """
        session_id = str(uuid4())
        
        # Extract trajectory
        trajectory = simulation_result.get("trajectory", [])
        
        # Build timeline points
        points = []
        for state in trajectory:
            point = self._state_to_point(state)
            points.append(point)
        
        # Find keyframes (important moments)
        keyframes = self._extract_keyframes(points)
        
        # Store session
        self._sessions[session_id] = {
            "points": points,
            "keyframes": keyframes,
            "patient_id": patient_id,
            "created_at": datetime.utcnow().isoformat(),
            "total_hours": simulation_result.get("duration_hours", 72),
            "current_position": 0
        }
        
        return session_id
    
    def get_timeline_state(
        self,
        session_id: str,
        current_hour: Optional[float] = None
    ) -> TimelineState:
        """
        Get timeline state at a specific hour.
        
        Args:
            session_id: Timeline session ID
            current_hour: Hour to query (None = current position)
            
        Returns:
            TimelineState with current, future, and peak
        """
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        points = session["points"]
        if not points:
            raise ValueError("No timeline data available")
        
        # Determine current position
        if current_hour is not None:
            position = self._find_position(points, current_hour)
            session["current_position"] = position
        else:
            position = session["current_position"]
        
        # Get points
        current = points[position]
        future = points[-1]  # End state
        peak_risk = max(points, key=lambda p: p.risk_score)
        
        return TimelineState(
            total_hours=session["total_hours"],
            current_hour=current.hour,
            current=current,
            future=future,
            peak_risk=peak_risk,
            trajectory=points,
            keyframes=session["keyframes"]
        )
    
    def scrub_to(
        self,
        session_id: str,
        target_hour: float
    ) -> Dict[str, Any]:
        """
        Scrub timeline to specific hour.
        
        Returns UI-ready response with all required fields.
        """
        state = self.get_timeline_state(session_id, target_hour)
        
        # Build response with required fields
        current_state = {
            "hour": state.current.hour,
            "risk_score": state.current.risk_score,
            "risk_level": state.current.risk_level.value,
            "vitals": state.current.vitals
        }
        
        future_state = {
            "hour": state.future.hour,
            "risk_score": state.future.risk_score,
            "risk_level": state.future.risk_level.value,
            "vitals": state.future.vitals
        }
        
        # Calculate delta
        risk_change = state.future.risk_score - state.current.risk_score
        
        return {
            "session_id": session_id,
            "timestamp": datetime.utcnow().isoformat(),
            
            # Required fields
            "current_state": current_state,
            "future_state": future_state,
            "delta": {
                "risk_score": {
                    "value": risk_change,
                    "direction": "worsening" if risk_change > 0 else "improving"
                },
                "hours_remaining": state.total_hours - state.current.hour
            },
            "confidence": create_confidence(82).to_dict(),
            "explanation": {
                "headline": self._generate_headline(state),
                "detail": self._generate_detail(state),
                "factors": state.current.events[:3]
            },
            
            # Timeline-specific
            "timeline": state.to_dict()
        }
    
    def step_forward(self, session_id: str, hours: float = 1.0) -> Dict[str, Any]:
        """Step forward in timeline."""
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        current_hour = session["points"][session["current_position"]].hour
        new_hour = min(current_hour + hours, session["total_hours"])
        
        return self.scrub_to(session_id, new_hour)
    
    def step_backward(self, session_id: str, hours: float = 1.0) -> Dict[str, Any]:
        """Step backward in timeline."""
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        current_hour = session["points"][session["current_position"]].hour
        new_hour = max(current_hour - hours, 0)
        
        return self.scrub_to(session_id, new_hour)
    
    def jump_to_keyframe(self, session_id: str, keyframe_index: int) -> Dict[str, Any]:
        """Jump to a keyframe."""
        session = self._sessions.get(session_id)
        if not session:
            raise ValueError(f"Session {session_id} not found")
        
        keyframes = session["keyframes"]
        if keyframe_index >= len(keyframes):
            raise ValueError(f"Invalid keyframe index {keyframe_index}")
        
        target_hour = keyframes[keyframe_index]["hour"]
        return self.scrub_to(session_id, target_hour)
    
    def _state_to_point(self, state: Dict[str, Any]) -> TimelinePoint:
        """Convert simulation state to timeline point."""
        hour = state.get("hour", 0)
        risk_score = state.get("risk_score", 0)
        
        # Determine risk level
        if risk_score >= 0.7:
            risk_level = RiskLevel.CRITICAL
        elif risk_score >= 0.5:
            risk_level = RiskLevel.HIGH
        elif risk_score >= 0.3:
            risk_level = RiskLevel.MODERATE
        elif risk_score >= 0.1:
            risk_level = RiskLevel.LOW
        else:
            risk_level = RiskLevel.MINIMAL
        
        # Extract events
        events = state.get("events", [])
        if isinstance(events, list):
            event_strs = [str(e) for e in events]
        else:
            event_strs = []
        
        return TimelinePoint(
            hour=hour,
            timestamp=(datetime.utcnow() + timedelta(hours=hour)).isoformat(),
            vitals=state.get("vitals", {}),
            risk_score=risk_score,
            risk_level=risk_level,
            organ_states=state.get("organ_stress", {}),
            drug_concentrations=state.get("drug_concentrations", {}),
            events=event_strs
        )
    
    def _find_position(self, points: List[TimelinePoint], target_hour: float) -> int:
        """Find closest position to target hour."""
        for i, point in enumerate(points):
            if point.hour >= target_hour:
                return i
        return len(points) - 1
    
    def _extract_keyframes(self, points: List[TimelinePoint]) -> List[Dict[str, Any]]:
        """Extract important keyframes from timeline."""
        keyframes = []
        
        # Always include start
        if points:
            keyframes.append({
                "index": 0,
                "hour": points[0].hour,
                "label": "Start",
                "type": "start"
            })
        
        # Find peak risk
        if points:
            peak_idx = max(range(len(points)), key=lambda i: points[i].risk_score)
            if 0 < peak_idx < len(points) - 1:
                keyframes.append({
                    "index": peak_idx,
                    "hour": points[peak_idx].hour,
                    "label": f"Peak Risk ({points[peak_idx].risk_score:.0%})",
                    "type": "peak_risk"
                })
        
        # Find any events
        for i, point in enumerate(points):
            if point.events and i not in [k["index"] for k in keyframes]:
                keyframes.append({
                    "index": i,
                    "hour": point.hour,
                    "label": point.events[0][:30] + "..." if len(point.events[0]) > 30 else point.events[0],
                    "type": "event"
                })
        
        # Always include end
        if points:
            keyframes.append({
                "index": len(points) - 1,
                "hour": points[-1].hour,
                "label": "End",
                "type": "end"
            })
        
        # Sort by hour and limit
        keyframes.sort(key=lambda k: k["hour"])
        return keyframes[:8]  # Max 8 keyframes
    
    def _generate_headline(self, state: TimelineState) -> str:
        """Generate headline for current position."""
        current = state.current
        future = state.future
        
        delta = future.risk_score - current.risk_score
        
        if current.risk_level == RiskLevel.CRITICAL:
            return f"⚠️ Critical risk at hour {current.hour:.0f}"
        elif delta > 0.2:
            return f"Risk increasing: {current.risk_score:.0%} → {future.risk_score:.0%}"
        elif delta < -0.2:
            return f"Risk decreasing: improving trajectory"
        else:
            return f"Risk stable at {current.risk_score:.0%}"
    
    def _generate_detail(self, state: TimelineState) -> str:
        """Generate detailed explanation."""
        hours_to_peak = state.peak_risk.hour - state.current.hour
        if hours_to_peak > 0:
            return f"Peak risk of {state.peak_risk.risk_score:.0%} predicted in {hours_to_peak:.0f} hours"
        else:
            return f"Peak risk was at hour {state.peak_risk.hour:.0f}, now {state.current.risk_level.value}"
