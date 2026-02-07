"""
Twin State Manager - Unified state management for Digital Twin.

Provides:
- Current state retrieval
- Temporal state queries (state at any point in time)
- Immutable snapshots for auditing
- State mutations with delta tracking
- Cohort mode: batch state operations

Design Principles:
- Modular: Each operation is independent
- Readable: Clear method signatures and documentation
- Extensible: Easy to add new state components
"""
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable, TypeVar
from enum import Enum
import uuid
import copy
import hashlib
import json


# =============================================================================
# Configuration
# =============================================================================

@dataclass
class StateManagerConfig:
    """
    Configuration for Twin State Manager.
    
    Extensible for different operational modes.
    """
    # Snapshot settings
    auto_snapshot_interval_hours: int = 24
    max_snapshots_retained: int = 100
    
    # ICU mode settings
    icu_mode: bool = False
    icu_update_frequency_seconds: int = 60  # More frequent updates
    
    # Cohort mode settings
    cohort_mode: bool = False
    max_cohort_size: int = 1000
    
    # Caching
    enable_cache: bool = True
    cache_ttl_seconds: int = 60


# =============================================================================
# State Snapshot
# =============================================================================

@dataclass
class StateSnapshot:
    """
    Immutable snapshot of twin state at a point in time.
    
    Used for:
    - Audit trails
    - Temporal queries
    - Simulation baselines
    """
    snapshot_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    patient_id: str = ""
    
    # Timestamp
    created_at: datetime = field(default_factory=datetime.utcnow)
    valid_from: datetime = field(default_factory=datetime.utcnow)
    valid_until: Optional[datetime] = None
    
    # State data (immutable copy)
    state_data: Dict[str, Any] = field(default_factory=dict)
    
    # Metadata
    version: int = 1
    source: str = "system"  # "system", "user", "import", "simulation"
    reason: str = ""  # Why snapshot was created
    
    # Integrity
    checksum: str = field(default="")
    
    def __post_init__(self):
        if not self.checksum:
            self.checksum = self._calculate_checksum()
    
    def _calculate_checksum(self) -> str:
        """Calculate integrity checksum."""
        content = json.dumps({
            "patient_id": self.patient_id,
            "created_at": self.created_at.isoformat(),
            "state_data": self.state_data,
        }, sort_keys=True, default=str)
        return hashlib.sha256(content.encode()).hexdigest()[:16]
    
    def verify_integrity(self) -> bool:
        """Verify snapshot has not been tampered with."""
        return self.checksum == self._calculate_checksum()
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "snapshot_id": self.snapshot_id,
            "patient_id": self.patient_id,
            "created_at": self.created_at.isoformat(),
            "valid_from": self.valid_from.isoformat(),
            "valid_until": self.valid_until.isoformat() if self.valid_until else None,
            "state_data": self.state_data,
            "version": self.version,
            "source": self.source,
            "reason": self.reason,
            "checksum": self.checksum,
        }


# =============================================================================
# State Delta
# =============================================================================

@dataclass
class StateDelta:
    """
    Represents a change to twin state.
    
    Tracks what changed for audit purposes.
    """
    delta_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # What changed
    path: str = ""  # Dot-notation path to changed field
    old_value: Any = None
    new_value: Any = None
    
    # When
    applied_at: datetime = field(default_factory=datetime.utcnow)
    
    # Who/why
    source: str = "system"
    reason: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "delta_id": self.delta_id,
            "path": self.path,
            "old_value": self.old_value,
            "new_value": self.new_value,
            "applied_at": self.applied_at.isoformat(),
            "source": self.source,
            "reason": self.reason,
        }


# =============================================================================
# Twin State Manager
# =============================================================================

class TwinStateManager:
    """
    Central manager for Digital Twin state.
    
    Provides:
    - Current state access
    - Temporal queries
    - Snapshot management
    - Delta tracking
    - Cohort operations
    
    Usage:
        manager = TwinStateManager(patient_id="123")
        state = manager.get_current_state()
        past_state = manager.get_state_at(datetime(2024, 1, 1))
        snapshot = manager.create_snapshot(reason="Pre-simulation baseline")
    """
    
    def __init__(
        self,
        patient_id: str,
        config: Optional[StateManagerConfig] = None,
        initial_state: Optional[Dict[str, Any]] = None,
    ):
        self.patient_id = patient_id
        self.config = config or StateManagerConfig()
        
        # Current state
        self._state: Dict[str, Any] = initial_state or self._create_default_state()
        self._state_updated_at: datetime = datetime.utcnow()
        
        # History
        self._snapshots: List[StateSnapshot] = []
        self._deltas: List[StateDelta] = []
        
        # Cache
        self._cache: Dict[str, Any] = {}
    
    # -------------------------------------------------------------------------
    # State Access
    # -------------------------------------------------------------------------
    
    def get_current_state(self) -> Dict[str, Any]:
        """
        Get current twin state.
        
        Returns:
            Deep copy of current state
        """
        return copy.deepcopy(self._state)
    
    def get_state_component(self, path: str) -> Any:
        """
        Get a specific component of state by dot-notation path.
        
        Args:
            path: Dot-notation path (e.g., "vitals.heart_rate")
        
        Returns:
            Value at path, or None if not found
        """
        parts = path.split(".")
        current = self._state
        
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None
        
        return copy.deepcopy(current)
    
    def get_state_at(self, timestamp: datetime) -> Optional[Dict[str, Any]]:
        """
        Get state at a specific point in time.
        
        Args:
            timestamp: Point in time to query
        
        Returns:
            State at that time, or None if no snapshot available
        """
        # Find snapshot valid at that time
        for snapshot in reversed(self._snapshots):
            if snapshot.valid_from <= timestamp:
                if snapshot.valid_until is None or snapshot.valid_until > timestamp:
                    return copy.deepcopy(snapshot.state_data)
        
        # No matching snapshot
        return None
    
    def get_state_history(
        self,
        start: datetime,
        end: datetime,
    ) -> List[StateSnapshot]:
        """
        Get all snapshots within a time range.
        
        Args:
            start: Start of time range
            end: End of time range
        
        Returns:
            List of snapshots in range
        """
        return [
            s for s in self._snapshots
            if start <= s.created_at <= end
        ]
    
    # -------------------------------------------------------------------------
    # State Mutation
    # -------------------------------------------------------------------------
    
    def update_state(
        self,
        updates: Dict[str, Any],
        source: str = "system",
        reason: str = "",
        create_snapshot: bool = False,
    ) -> List[StateDelta]:
        """
        Update state with tracking.
        
        Args:
            updates: Dict of path->value updates
            source: Source of update
            reason: Reason for update
            create_snapshot: Whether to snapshot before update
        
        Returns:
            List of deltas applied
        """
        if create_snapshot:
            self.create_snapshot(reason=f"Before update: {reason}")
        
        deltas = []
        for path, new_value in updates.items():
            old_value = self.get_state_component(path)
            
            # Apply update
            self._set_by_path(path, new_value)
            
            # Record delta
            delta = StateDelta(
                path=path,
                old_value=old_value,
                new_value=new_value,
                source=source,
                reason=reason,
            )
            deltas.append(delta)
            self._deltas.append(delta)
        
        self._state_updated_at = datetime.utcnow()
        return deltas
    
    def apply_delta(self, delta: StateDelta) -> bool:
        """
        Apply a single delta to state.
        
        Args:
            delta: Delta to apply
        
        Returns:
            True if applied successfully
        """
        self._set_by_path(delta.path, delta.new_value)
        delta.applied_at = datetime.utcnow()
        self._deltas.append(delta)
        self._state_updated_at = datetime.utcnow()
        return True
    
    def _set_by_path(self, path: str, value: Any):
        """Set value at dot-notation path."""
        parts = path.split(".")
        current = self._state
        
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
        
        current[parts[-1]] = value
    
    # -------------------------------------------------------------------------
    # Snapshots
    # -------------------------------------------------------------------------
    
    def create_snapshot(
        self,
        reason: str = "",
        source: str = "system",
    ) -> StateSnapshot:
        """
        Create immutable snapshot of current state.
        
        Args:
            reason: Why snapshot is being created
            source: Source of snapshot request
        
        Returns:
            Created snapshot
        """
        # Close previous snapshot
        if self._snapshots:
            self._snapshots[-1].valid_until = datetime.utcnow()
        
        # Create new snapshot
        snapshot = StateSnapshot(
            patient_id=self.patient_id,
            state_data=copy.deepcopy(self._state),
            version=len(self._snapshots) + 1,
            source=source,
            reason=reason,
        )
        
        self._snapshots.append(snapshot)
        
        # Enforce retention limit
        while len(self._snapshots) > self.config.max_snapshots_retained:
            self._snapshots.pop(0)
        
        return snapshot
    
    def get_snapshot(self, snapshot_id: str) -> Optional[StateSnapshot]:
        """Get snapshot by ID."""
        for snapshot in self._snapshots:
            if snapshot.snapshot_id == snapshot_id:
                return snapshot
        return None
    
    def list_snapshots(self) -> List[Dict[str, Any]]:
        """List all snapshots (summary only)."""
        return [
            {
                "snapshot_id": s.snapshot_id,
                "created_at": s.created_at.isoformat(),
                "version": s.version,
                "source": s.source,
                "reason": s.reason,
            }
            for s in self._snapshots
        ]
    
    # -------------------------------------------------------------------------
    # Cloning (for Simulation)
    # -------------------------------------------------------------------------
    
    def clone_state(self) -> Dict[str, Any]:
        """
        Create a deep clone of current state for simulation.
        
        Returns:
            Deep copy suitable for modification
        """
        return copy.deepcopy(self._state)
    
    def restore_from_snapshot(self, snapshot_id: str) -> bool:
        """
        Restore state from a snapshot.
        
        Args:
            snapshot_id: ID of snapshot to restore
        
        Returns:
            True if restored successfully
        """
        snapshot = self.get_snapshot(snapshot_id)
        if not snapshot:
            return False
        
        self._state = copy.deepcopy(snapshot.state_data)
        self._state_updated_at = datetime.utcnow()
        return True
    
    # -------------------------------------------------------------------------
    # ICU Mode
    # -------------------------------------------------------------------------
    
    def enable_icu_mode(self):
        """Enable ICU mode with high-frequency updates."""
        self.config.icu_mode = True
    
    def disable_icu_mode(self):
        """Disable ICU mode."""
        self.config.icu_mode = False
    
    # -------------------------------------------------------------------------
    # Delta History
    # -------------------------------------------------------------------------
    
    def get_deltas(
        self,
        since: Optional[datetime] = None,
        path_filter: Optional[str] = None,
    ) -> List[StateDelta]:
        """
        Get state deltas, optionally filtered.
        
        Args:
            since: Only deltas after this time
            path_filter: Only deltas matching this path prefix
        
        Returns:
            List of matching deltas
        """
        result = self._deltas
        
        if since:
            result = [d for d in result if d.applied_at >= since]
        
        if path_filter:
            result = [d for d in result if d.path.startswith(path_filter)]
        
        return result
    
    # -------------------------------------------------------------------------
    # Default State
    # -------------------------------------------------------------------------
    
    def _create_default_state(self) -> Dict[str, Any]:
        """Create default empty state structure."""
        return {
            "patient_id": self.patient_id,
            "vitals": {
                "heart_rate": None,
                "systolic_bp": None,
                "diastolic_bp": None,
                "spo2": None,
                "temperature": None,
                "respiratory_rate": None,
            },
            "medications": [],
            "conditions": [],
            "allergies": [],
            "labs": {},
            "risk_profile": {
                "overall_risk": 0.0,
                "risks": [],
            },
            "lifestyle": {
                "exercise_level": "moderate",
                "diet_quality": "average",
                "sleep_hours": 7,
                "stress_level": "moderate",
            },
            "metadata": {
                "created_at": datetime.utcnow().isoformat(),
                "last_updated": datetime.utcnow().isoformat(),
                "data_sources": [],
            },
        }


# =============================================================================
# Cohort Manager
# =============================================================================

class CohortStateManager:
    """
    Manages state for multiple patients (cohort mode).
    
    Used for:
    - Population health analytics
    - Clinical trials
    - Batch simulations
    """
    
    def __init__(self, config: Optional[StateManagerConfig] = None):
        self.config = config or StateManagerConfig(cohort_mode=True)
        self._managers: Dict[str, TwinStateManager] = {}
    
    def get_or_create(self, patient_id: str) -> TwinStateManager:
        """Get or create state manager for patient."""
        if patient_id not in self._managers:
            if len(self._managers) >= self.config.max_cohort_size:
                raise ValueError(f"Cohort size limit ({self.config.max_cohort_size}) reached")
            self._managers[patient_id] = TwinStateManager(patient_id, self.config)
        return self._managers[patient_id]
    
    def get_all_states(self) -> Dict[str, Dict[str, Any]]:
        """Get current state for all patients in cohort."""
        return {
            pid: manager.get_current_state()
            for pid, manager in self._managers.items()
        }
    
    def create_all_snapshots(self, reason: str = "") -> List[StateSnapshot]:
        """Create snapshots for all patients."""
        return [
            manager.create_snapshot(reason=reason)
            for manager in self._managers.values()
        ]
    
    def batch_update(
        self,
        updates: Dict[str, Dict[str, Any]],
        reason: str = "",
    ) -> Dict[str, List[StateDelta]]:
        """
        Apply updates to multiple patients.
        
        Args:
            updates: Dict of patient_id -> updates
            reason: Reason for update
        
        Returns:
            Dict of patient_id -> deltas
        """
        results = {}
        for patient_id, patient_updates in updates.items():
            manager = self.get_or_create(patient_id)
            results[patient_id] = manager.update_state(patient_updates, reason=reason)
        return results


# =============================================================================
# Factory Function
# =============================================================================

def create_state_manager(
    patient_id: str,
    icu_mode: bool = False,
    initial_state: Optional[Dict[str, Any]] = None,
) -> TwinStateManager:
    """
    Factory function to create configured TwinStateManager.
    
    Args:
        patient_id: Patient identifier
        icu_mode: Enable ICU mode
        initial_state: Initial state data
    
    Returns:
        Configured TwinStateManager
    """
    config = StateManagerConfig(icu_mode=icu_mode)
    return TwinStateManager(patient_id, config, initial_state)
