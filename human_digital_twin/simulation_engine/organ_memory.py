"""
Organ State Memory System.

Tracks organ damage and recovery over time.
Implements cross-organ effects.

Key features:
- Damage accumulates over time
- Recovery occurs when stressors removed
- Organs affect each other (kidney affects drug clearance, etc.)
"""
from dataclasses import dataclass, field
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from enum import Enum
import math


class OrganSystem(str, Enum):
    """Major organ systems."""
    HEART = "heart"
    KIDNEY = "kidney"
    LIVER = "liver"
    LUNGS = "lungs"
    BRAIN = "brain"
    GI = "gastrointestinal"


@dataclass
class OrganStateSnapshot:
    """Single point-in-time organ state."""
    timestamp: datetime
    function_level: float  # 0-1 (1 = normal)
    stress_level: float    # 0-1 (0 = no stress)
    damage_level: float    # 0-1 (0 = no damage)
    recovery_rate: float   # Per-hour recovery potential
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "function_level": round(self.function_level, 3),
            "stress_level": round(self.stress_level, 3),
            "damage_level": round(self.damage_level, 3),
            "recovery_rate": round(self.recovery_rate, 4)
        }


@dataclass
class OrganState:
    """
    Complete state for a single organ.
    
    Tracks current state plus history for trends.
    """
    organ: OrganSystem
    
    # Current levels (0-1)
    function_level: float = 1.0  # Current functional capacity
    stress_level: float = 0.0    # Current stress (reversible)
    damage_level: float = 0.0    # Accumulated damage (slower recovery)
    
    # Recovery parameters
    stress_recovery_rate: float = 0.1  # Per-hour when stress removed
    damage_recovery_rate: float = 0.01  # Per-hour (slower)
    
    # History
    history: List[OrganStateSnapshot] = field(default_factory=list)
    last_updated: Optional[datetime] = None
    
    def __post_init__(self):
        self.last_updated = datetime.utcnow()
    
    def apply_stress(self, stress_amount: float, hours: float = 1.0):
        """
        Apply stress to organ.
        
        Stress accumulates; high stress can cause damage.
        """
        # Add stress
        self.stress_level = min(1.0, self.stress_level + stress_amount)
        
        # Prolonged stress causes damage (continuous function)
        if self.stress_level > 0.5:
            damage_rate = 0.02 * (self.stress_level - 0.5)
            damage_increment = damage_rate * hours
            self.damage_level = min(1.0, self.damage_level + damage_increment)
        
        # Update function level based on stress and damage
        self._update_function()
        self._record_snapshot()
    
    def remove_stressor(self, stress_reduction: float):
        """Remove a specific stressor."""
        self.stress_level = max(0, self.stress_level - stress_reduction)
        self._update_function()
    
    def recover(self, hours: float):
        """
        Apply recovery over time.
        
        Stress recovers faster than damage.
        """
        # Stress recovery (faster when stress is lower)
        stress_recovery = self.stress_recovery_rate * hours * (1 - self.stress_level * 0.5)
        self.stress_level = max(0, self.stress_level - stress_recovery)
        
        # Damage recovery (slow, only when stress is low)
        if self.stress_level < 0.3:
            damage_recovery = self.damage_recovery_rate * hours * (1 - self.damage_level * 0.5)
            self.damage_level = max(0, self.damage_level - damage_recovery)
        
        self._update_function()
        self._record_snapshot()
    
    def _update_function(self):
        """
        Calculate current function level.
        
        Function = (1 - damage) * (1 - stress_penalty)
        """
        # Damage has permanent effect until recovered
        base_function = 1.0 - self.damage_level
        
        # Stress has acute effect
        stress_penalty = self.stress_level * 0.3  # Up to 30% function loss from stress
        
        self.function_level = max(0, base_function - stress_penalty)
    
    def _record_snapshot(self):
        """Record current state to history."""
        self.last_updated = datetime.utcnow()
        snapshot = OrganStateSnapshot(
            timestamp=self.last_updated,
            function_level=self.function_level,
            stress_level=self.stress_level,
            damage_level=self.damage_level,
            recovery_rate=self.stress_recovery_rate if self.stress_level > 0 else self.damage_recovery_rate
        )
        self.history.append(snapshot)
        
        # Keep last 100 snapshots
        if len(self.history) > 100:
            self.history = self.history[-100:]
    
    def get_trend(self, hours: int = 24) -> str:
        """Get organ trend over time period."""
        if len(self.history) < 2:
            return "stable"
        
        recent = [s for s in self.history 
                  if s.timestamp > datetime.utcnow() - timedelta(hours=hours)]
        
        if len(recent) < 2:
            return "insufficient_data"
        
        delta = recent[-1].function_level - recent[0].function_level
        
        if delta > 0.05:
            return "improving"
        elif delta < -0.05:
            return "declining"
        return "stable"
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "organ": self.organ.value,
            "function_level": round(self.function_level, 3),
            "stress_level": round(self.stress_level, 3),
            "damage_level": round(self.damage_level, 3),
            "trend": self.get_trend(),
            "last_updated": self.last_updated.isoformat() if self.last_updated else None
        }


class OrganStateManager:
    """
    Manages organ states with cross-organ effects.
    """
    
    # Cross-organ effect matrix
    # Row organ affects column organ by factor
    CROSS_EFFECTS: Dict[OrganSystem, Dict[OrganSystem, float]] = {
        OrganSystem.KIDNEY: {
            OrganSystem.HEART: 0.3,   # Kidney dysfunction stresses heart
            OrganSystem.BRAIN: 0.2,   # Uremic encephalopathy
        },
        OrganSystem.HEART: {
            OrganSystem.KIDNEY: 0.4,  # Cardiorenal syndrome
            OrganSystem.LUNGS: 0.3,   # Pulmonary congestion
        },
        OrganSystem.LIVER: {
            OrganSystem.BRAIN: 0.3,   # Hepatic encephalopathy
            OrganSystem.KIDNEY: 0.2,  # Hepatorenal syndrome
        },
        OrganSystem.LUNGS: {
            OrganSystem.HEART: 0.2,   # Hypoxia stresses heart
            OrganSystem.BRAIN: 0.2,   # Hypoxic injury
        }
    }
    
    def __init__(self):
        self.organs: Dict[OrganSystem, OrganState] = {
            organ: OrganState(organ=organ)
            for organ in OrganSystem
        }
    
    def apply_drug_stress(
        self,
        drug_name: str,
        organ_effects: Dict[OrganSystem, float],
        hours: float = 1.0
    ) -> Dict[str, Any]:
        """
        Apply drug stress to multiple organs.
        
        organ_effects: {organ: stress_amount}
        
        Returns explanation of all effects.
        """
        effects_log = []
        
        # Apply primary drug effects
        for organ, stress in organ_effects.items():
            if organ in self.organs:
                self.organs[organ].apply_stress(stress, hours)
                effects_log.append({
                    "type": "primary",
                    "drug": drug_name,
                    "organ": organ.value,
                    "stress_applied": stress
                })
        
        # Calculate cross-organ effects
        cross_effects = self._calculate_cross_effects()
        
        # Apply cross-organ stress
        for source_organ, targets in cross_effects.items():
            for target_organ, cross_stress in targets.items():
                if cross_stress > 0.01:
                    self.organs[target_organ].apply_stress(cross_stress * 0.5, hours)
                    effects_log.append({
                        "type": "cross_organ",
                        "source": source_organ.value,
                        "target": target_organ.value,
                        "stress_applied": cross_stress * 0.5
                    })
        
        return {
            "drug": drug_name,
            "hours": hours,
            "effects": effects_log,
            "current_states": self.get_all_states()
        }
    
    def _calculate_cross_effects(self) -> Dict[OrganSystem, Dict[OrganSystem, float]]:
        """Calculate cross-organ stress propagation."""
        cross_effects = {}
        
        for source, targets in self.CROSS_EFFECTS.items():
            source_dysfunction = 1 - self.organs[source].function_level
            
            if source_dysfunction > 0.1:  # Only propagate above threshold
                cross_effects[source] = {}
                for target, factor in targets.items():
                    # Cross-effect is proportional to dysfunction and factor
                    cross_effects[source][target] = source_dysfunction * factor
        
        return cross_effects
    
    def simulate_recovery(self, hours: float) -> Dict[str, Any]:
        """Simulate recovery over time period."""
        for organ in self.organs.values():
            organ.recover(hours)
        
        return {
            "hours": hours,
            "states_after_recovery": self.get_all_states()
        }
    
    def get_all_states(self) -> Dict[str, Dict[str, Any]]:
        """Get all organ states."""
        return {
            organ.value: state.to_dict()
            for organ, state in self.organs.items()
        }
    
    def get_weakest_organ(self) -> Tuple[OrganSystem, OrganState]:
        """Get organ with lowest function."""
        return min(
            self.organs.items(),
            key=lambda x: x[1].function_level
        )
    
    def calculate_global_health_score(self) -> float:
        """
        Calculate overall health score.
        
        Weighted average of organ functions.
        """
        weights = {
            OrganSystem.HEART: 0.25,
            OrganSystem.KIDNEY: 0.20,
            OrganSystem.LIVER: 0.20,
            OrganSystem.LUNGS: 0.20,
            OrganSystem.BRAIN: 0.10,
            OrganSystem.GI: 0.05
        }
        
        total = sum(
            self.organs[organ].function_level * weight
            for organ, weight in weights.items()
        )
        
        return round(total, 3)
