"""
State Store - Persistence layer for Digital Twin States.

Provides in-memory storage with optional database persistence.
"""
from datetime import datetime
from typing import Dict, List, Optional, Any
import logging

from .unified_state import UnifiedDigitalTwinState
from .timeline import StateTimeline

logger = logging.getLogger(__name__)


class StateStore:
    """
    Storage and retrieval for Digital Twin States.
    
    Manages state persistence, timeline tracking, and queries.
    """
    
    def __init__(self):
        # In-memory storage
        self._current_states: Dict[str, UnifiedDigitalTwinState] = {}  # patient_id -> state
        self._timelines: Dict[str, StateTimeline] = {}  # patient_id -> timeline
        self._all_states: Dict[str, UnifiedDigitalTwinState] = {}  # state_id -> state
    
    def get_current_state(self, patient_id: str) -> Optional[UnifiedDigitalTwinState]:
        """Get the current (most recent) state for a patient."""
        return self._current_states.get(patient_id)
    
    def get_state(self, state_id: str) -> Optional[UnifiedDigitalTwinState]:
        """Get a specific state by ID."""
        return self._all_states.get(state_id)
    
    def save_state(self, state: UnifiedDigitalTwinState) -> None:
        """
        Save a state to the store.
        
        Updates current state and appends to timeline.
        """
        patient_id = state.patient_id
        
        # Store the state
        self._all_states[state.state_id] = state
        self._current_states[patient_id] = state
        
        # Add to timeline
        if patient_id not in self._timelines:
            self._timelines[patient_id] = StateTimeline(patient_id=patient_id)
        
        self._timelines[patient_id].append(state)
        logger.debug(f"Saved state {state.state_id[:8]} for patient {patient_id}")
    
    def get_timeline(self, patient_id: str) -> Optional[StateTimeline]:
        """Get the full timeline for a patient."""
        return self._timelines.get(patient_id)
    
    def get_state_at(self, patient_id: str, timestamp: datetime) -> Optional[UnifiedDigitalTwinState]:
        """Get the state for a patient at a specific time."""
        timeline = self._timelines.get(patient_id)
        if timeline:
            return timeline.get_at_timestamp(timestamp)
        return None
    
    def get_history(self, patient_id: str, limit: int = 10) -> List[UnifiedDigitalTwinState]:
        """Get recent state history for a patient."""
        timeline = self._timelines.get(patient_id)
        if timeline:
            return timeline.get_last_n(limit)
        return []
    
    def get_lineage(self, state_id: str) -> List[UnifiedDigitalTwinState]:
        """Get the lineage (ancestors) of a state."""
        state = self._all_states.get(state_id)
        if not state:
            return []
        
        timeline = self._timelines.get(state.patient_id)
        if timeline:
            return timeline.get_lineage(state_id)
        return [state]
    
    def get_all_patients(self) -> List[str]:
        """Get all patient IDs with stored states."""
        return list(self._current_states.keys())
    
    def get_patient_count(self) -> int:
        """Get count of patients with states."""
        return len(self._current_states)
    
    def get_total_state_count(self) -> int:
        """Get total count of all states."""
        return len(self._all_states)
    
    def delete_patient(self, patient_id: str) -> bool:
        """Delete all states for a patient."""
        if patient_id not in self._current_states:
            return False
        
        # Get timeline to find all state IDs
        timeline = self._timelines.get(patient_id)
        if timeline:
            for state_id in timeline._state_ids:
                if state_id in self._all_states:
                    del self._all_states[state_id]
            del self._timelines[patient_id]
        
        del self._current_states[patient_id]
        logger.info(f"Deleted all states for patient {patient_id}")
        return True
    
    def to_summary(self) -> Dict[str, Any]:
        """Get a summary of the store."""
        return {
            "patient_count": self.get_patient_count(),
            "total_states": self.get_total_state_count(),
            "patients": [
                {
                    "patient_id": pid,
                    "current_state_id": state.state_id[:8],
                    "version": state.version,
                    "timestamp": state.timestamp.isoformat(),
                }
                for pid, state in self._current_states.items()
            ][:10],  # Limit to 10
        }


# Global singleton instance
_global_store: Optional[StateStore] = None


def get_state_store() -> StateStore:
    """Get the global state store instance."""
    global _global_store
    if _global_store is None:
        _global_store = StateStore()
    return _global_store


def reset_state_store() -> None:
    """Reset the global state store (for testing)."""
    global _global_store
    _global_store = StateStore()
