"""
Timeline - Historical state management.

Stores and queries historical states with time-travel capability.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Iterator
import bisect


@dataclass
class StateTimeline:
    """
    Manages historical states for a patient.
    
    Provides time-travel queries and lineage tracking.
    Note: This class is mutable to allow appending states,
    but individual states are immutable.
    """
    patient_id: str
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    # Ordered list of (timestamp, state_id) for efficient querying
    _timestamps: List[datetime] = field(default_factory=list)
    _state_ids: List[str] = field(default_factory=list)
    
    # Full state storage (state_id -> state dict)
    _states: Dict[str, Any] = field(default_factory=dict)
    
    # Index for quick lookup
    _parent_child: Dict[str, List[str]] = field(default_factory=dict)  # parent -> children
    _child_parent: Dict[str, str] = field(default_factory=dict)  # child -> parent
    
    # Metadata
    total_states: int = 0
    
    def append(self, state: Any) -> None:
        """
        Append a new state to the timeline.
        
        Args:
            state: UnifiedDigitalTwinState to append
        """
        state_id = state.state_id
        timestamp = state.timestamp
        
        # Store state
        self._states[state_id] = state
        
        # Maintain sorted order
        idx = bisect.bisect_right(self._timestamps, timestamp)
        self._timestamps.insert(idx, timestamp)
        self._state_ids.insert(idx, state_id)
        
        # Update lineage index
        if hasattr(state, 'causality') and state.causality:
            parent_id = state.causality.derived_from_state_id
            if parent_id:
                self._child_parent[state_id] = parent_id
                if parent_id not in self._parent_child:
                    self._parent_child[parent_id] = []
                self._parent_child[parent_id].append(state_id)
        
        self.total_states += 1
    
    def get_state(self, state_id: str) -> Optional[Any]:
        """Get state by ID."""
        return self._states.get(state_id)
    
    def get_current(self) -> Optional[Any]:
        """Get the most recent state."""
        if not self._state_ids:
            return None
        return self._states.get(self._state_ids[-1])
    
    def get_at_timestamp(self, timestamp: datetime) -> Optional[Any]:
        """
        Get the state that was current at a given timestamp.
        
        Uses binary search for efficiency.
        """
        if not self._timestamps:
            return None
        
        # Find the rightmost state <= timestamp
        idx = bisect.bisect_right(self._timestamps, timestamp)
        if idx == 0:
            return None  # Requested time is before first state
        
        state_id = self._state_ids[idx - 1]
        return self._states.get(state_id)
    
    def get_range(
        self,
        start: datetime,
        end: datetime
    ) -> List[Any]:
        """Get all states within a time range."""
        if not self._timestamps:
            return []
        
        start_idx = bisect.bisect_left(self._timestamps, start)
        end_idx = bisect.bisect_right(self._timestamps, end)
        
        return [
            self._states[self._state_ids[i]]
            for i in range(start_idx, end_idx)
        ]
    
    def get_last_n(self, n: int) -> List[Any]:
        """Get the last N states."""
        if not self._state_ids:
            return []
        return [
            self._states[sid]
            for sid in self._state_ids[-n:]
        ]
    
    def get_lineage(self, state_id: str) -> List[Any]:
        """
        Get the lineage of a state (all ancestors).
        
        Returns list from oldest to newest.
        """
        lineage = []
        current_id = state_id
        
        while current_id:
            state = self._states.get(current_id)
            if state:
                lineage.append(state)
            current_id = self._child_parent.get(current_id)
        
        return list(reversed(lineage))
    
    def get_descendants(self, state_id: str) -> List[Any]:
        """Get all states derived from a given state."""
        descendants = []
        to_visit = [state_id]
        visited = set()
        
        while to_visit:
            current = to_visit.pop(0)
            if current in visited:
                continue
            visited.add(current)
            
            children = self._parent_child.get(current, [])
            for child_id in children:
                child = self._states.get(child_id)
                if child:
                    descendants.append(child)
                to_visit.append(child_id)
        
        return descendants
    
    def find_states_by_trigger(self, trigger_type: str) -> List[Any]:
        """Find all states created by a specific trigger type."""
        results = []
        for state in self._states.values():
            if hasattr(state, 'causality') and state.causality:
                if state.causality.trigger_type.value == trigger_type:
                    results.append(state)
        return sorted(results, key=lambda s: s.timestamp)
    
    def iter_states(self, reverse: bool = False) -> Iterator[Any]:
        """Iterate through all states in chronological order."""
        state_ids = reversed(self._state_ids) if reverse else self._state_ids
        for state_id in state_ids:
            yield self._states[state_id]
    
    def get_state_count_by_day(self, days: int = 30) -> Dict[str, int]:
        """Get count of states created per day."""
        cutoff = datetime.utcnow() - timedelta(days=days)
        counts = {}
        
        for ts in self._timestamps:
            if ts >= cutoff:
                day_key = ts.strftime("%Y-%m-%d")
                counts[day_key] = counts.get(day_key, 0) + 1
        
        return counts
    
    def prune_before(self, cutoff: datetime) -> int:
        """
        Remove states before a cutoff date.
        
        Returns number of states removed.
        """
        if not self._timestamps:
            return 0
        
        idx = bisect.bisect_left(self._timestamps, cutoff)
        if idx == 0:
            return 0
        
        # Get states to remove
        removed_ids = self._state_ids[:idx]
        
        # Remove from indices
        self._timestamps = self._timestamps[idx:]
        self._state_ids = self._state_ids[idx:]
        
        # Remove from storage
        for state_id in removed_ids:
            if state_id in self._states:
                del self._states[state_id]
            if state_id in self._child_parent:
                del self._child_parent[state_id]
            if state_id in self._parent_child:
                del self._parent_child[state_id]
        
        removed_count = len(removed_ids)
        self.total_states -= removed_count
        return removed_count
    
    def to_summary_dict(self) -> Dict[str, Any]:
        """Get a summary of the timeline."""
        return {
            "patient_id": self.patient_id,
            "total_states": self.total_states,
            "created_at": self.created_at.isoformat(),
            "earliest_state": self._timestamps[0].isoformat() if self._timestamps else None,
            "latest_state": self._timestamps[-1].isoformat() if self._timestamps else None,
            "state_ids": self._state_ids[-10:],  # Last 10
        }
