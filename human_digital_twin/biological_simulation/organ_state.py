"""
Organ State Management.

Tracks organ stress, accumulated damage, and recovery over time.
Implements "memory" - damage today affects tomorrow.

All state transitions are deterministic.
"""
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum
from datetime import datetime, timedelta


class OrganName(str, Enum):
    """Major organ systems."""
    HEART = "heart"
    LIVER = "liver"
    KIDNEY = "kidney"
    LUNG = "lung"
    BRAIN = "brain"
    PANCREAS = "pancreas"
    STOMACH = "stomach"
    INTESTINE = "intestine"
    BONE_MARROW = "bone_marrow"
    THYROID = "thyroid"


@dataclass
class OrganState:
    """
    Current state of an organ.
    
    Attributes:
        name: Organ identifier
        current_stress: Acute stress level (0-1), temporary
        accumulated_damage: Long-term damage (0-1), harder to reverse
        recovery_rate: How fast stress recovers (per hour)
        base_function: Baseline functional capacity (0-1)
        max_stress_capacity: Maximum stress before damage accumulates
    """
    name: OrganName
    current_stress: float = 0.0
    accumulated_damage: float = 0.0
    recovery_rate: float = 0.05  # 5% stress recovery per hour
    base_function: float = 1.0
    max_stress_capacity: float = 0.7  # Stress above this causes damage
    
    # History for tracking trends
    stress_history: List[float] = field(default_factory=list)
    damage_history: List[float] = field(default_factory=list)
    
    def __post_init__(self):
        # Clamp values
        self.current_stress = max(0.0, min(1.0, self.current_stress))
        self.accumulated_damage = max(0.0, min(1.0, self.accumulated_damage))
    
    @property
    def functional_capacity(self) -> float:
        """
        Current functional capacity considering stress and damage.
        
        Formula: base * (1 - damage) * (1 - 0.3 * stress)
        Stress has temporary 30% reduction at max
        Damage has permanent reduction
        """
        damage_reduction = 1.0 - self.accumulated_damage
        stress_reduction = 1.0 - (0.3 * self.current_stress)  # Max 30% temporary reduction
        return self.base_function * damage_reduction * stress_reduction
    
    @property
    def health_score(self) -> float:
        """
        Overall organ health score (0-100).
        Weighted combination of function and stress.
        """
        return 100 * self.functional_capacity * (1.0 - 0.2 * self.current_stress)
    
    def apply_stress(self, stress_delta: float) -> None:
        """
        Apply additional stress to the organ.
        
        Args:
            stress_delta: Amount of stress to add (can be negative for relief)
        """
        old_stress = self.current_stress
        self.current_stress = max(0.0, min(1.0, self.current_stress + stress_delta))
        
        # If stress exceeds capacity, some converts to damage
        if self.current_stress > self.max_stress_capacity:
            excess = self.current_stress - self.max_stress_capacity
            damage_rate = 0.01  # 1% of excess stress becomes damage per hour
            self.accumulated_damage += excess * damage_rate
            self.accumulated_damage = min(1.0, self.accumulated_damage)
    
    def recover(self, hours: float) -> None:
        """
        Apply natural recovery over time.
        
        Stress recovers exponentially toward zero.
        Damage recovers very slowly (0.1% per day baseline).
        
        Args:
            hours: Time elapsed in hours
        """
        # Stress recovery (exponential decay toward 0)
        recovery_factor = math.exp(-self.recovery_rate * hours)
        self.current_stress *= recovery_factor
        
        # Damage recovery (very slow - body repair)
        damage_recovery_rate = 0.001 / 24  # 0.1% per day
        self.accumulated_damage = max(0.0, self.accumulated_damage - damage_recovery_rate * hours)
        
        # Record history
        self.stress_history.append(self.current_stress)
        self.damage_history.append(self.accumulated_damage)
        
        # Keep history manageable
        if len(self.stress_history) > 168:  # 1 week of hourly data
            self.stress_history = self.stress_history[-168:]
            self.damage_history = self.damage_history[-168:]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "name": self.name.value,
            "current_stress": round(self.current_stress, 4),
            "accumulated_damage": round(self.accumulated_damage, 4),
            "functional_capacity": round(self.functional_capacity, 4),
            "health_score": round(self.health_score, 2),
            "recovery_rate": self.recovery_rate,
            "max_stress_capacity": self.max_stress_capacity
        }


@dataclass
class OrganStateManager:
    """
    Manages states for all organs.
    
    Provides:
    - Unified state access
    - Cross-organ stress propagation
    - Time-based state evolution
    """
    
    organs: Dict[OrganName, OrganState] = field(default_factory=dict)
    simulation_time: float = 0.0  # Hours since start
    
    def __post_init__(self):
        # Initialize all organs if not provided
        for organ in OrganName:
            if organ not in self.organs:
                self.organs[organ] = OrganState(name=organ)
    
    def get_organ(self, name: str) -> Optional[OrganState]:
        """Get organ state by name (case-insensitive)."""
        try:
            organ_enum = OrganName(name.lower())
            return self.organs.get(organ_enum)
        except ValueError:
            return None
    
    def apply_drug_stress(
        self, 
        drug_name: str,
        organ_impacts: Dict[str, float]
    ) -> Dict[str, Any]:
        """
        Apply drug-induced stress to organs.
        
        Args:
            drug_name: Name of the drug (for logging)
            organ_impacts: Dict of organ_name -> stress_delta
            
        Returns:
            Dict with before/after states
        """
        results = {}
        
        for organ_name, stress_delta in organ_impacts.items():
            organ = self.get_organ(organ_name)
            if organ:
                before = organ.to_dict()
                organ.apply_stress(stress_delta)
                after = organ.to_dict()
                
                results[organ_name] = {
                    "drug": drug_name,
                    "stress_applied": stress_delta,
                    "before": before,
                    "after": after
                }
        
        return results
    
    def advance_time(self, hours: float) -> None:
        """
        Advance simulation time and apply recovery.
        
        Args:
            hours: Hours to advance
        """
        self.simulation_time += hours
        
        for organ in self.organs.values():
            organ.recover(hours)
        
        # Apply cross-organ effects
        self._apply_cross_organ_effects()
    
    def _apply_cross_organ_effects(self) -> None:
        """
        Apply stress propagation between organs.
        
        Examples:
        - Liver damage affects drug metabolism (kidney stress)
        - Heart failure reduces kidney perfusion
        - Kidney failure causes fluid overload (heart stress)
        """
        kidney = self.organs[OrganName.KIDNEY]
        heart = self.organs[OrganName.HEART]
        liver = self.organs[OrganName.LIVER]
        
        # Kidney-Heart axis (cardiorenal syndrome)
        if kidney.current_stress > 0.5:
            # Kidney stress adds to heart stress (fluid overload)
            heart.apply_stress(0.01 * (kidney.current_stress - 0.5))
        
        if heart.current_stress > 0.5:
            # Heart stress reduces kidney perfusion
            kidney.apply_stress(0.01 * (heart.current_stress - 0.5))
        
        # Liver-Kidney axis (hepatorenal syndrome)
        if liver.accumulated_damage > 0.3:
            # Severe liver damage affects kidney
            kidney.apply_stress(0.005 * liver.accumulated_damage)
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary of all organ states."""
        organ_states = {name.value: organ.to_dict() for name, organ in self.organs.items()}
        
        # Calculate overall metrics
        avg_stress = sum(o.current_stress for o in self.organs.values()) / len(self.organs)
        avg_damage = sum(o.accumulated_damage for o in self.organs.values()) / len(self.organs)
        avg_function = sum(o.functional_capacity for o in self.organs.values()) / len(self.organs)
        
        # Identify critical organs
        critical_organs = [
            name.value for name, organ in self.organs.items()
            if organ.current_stress > 0.7 or organ.accumulated_damage > 0.3
        ]
        
        return {
            "simulation_time_hours": self.simulation_time,
            "organs": organ_states,
            "summary": {
                "average_stress": round(avg_stress, 4),
                "average_damage": round(avg_damage, 4),
                "average_function": round(avg_function, 4),
                "critical_organs": critical_organs,
                "overall_health_score": round(100 * avg_function * (1 - avg_stress), 1)
            }
        }
    
    @classmethod
    def from_patient_data(
        cls, 
        age: float,
        conditions: List[str],
        egfr: Optional[float] = None
    ) -> "OrganStateManager":
        """
        Initialize organ states from patient data.
        
        Args:
            age: Patient age
            conditions: List of conditions (diabetes, hypertension, etc.)
            egfr: eGFR if available
            
        Returns:
            Initialized OrganStateManager
        """
        from .physiological_curves import PhysiologicalCurves
        
        manager = cls()
        
        # Adjust base function for age
        for organ_name in OrganName:
            organ = manager.organs[organ_name]
            organ.base_function = PhysiologicalCurves.age_organ_reserve(
                age=age, 
                organ=organ_name.value
            )
        
        # Adjust for conditions
        condition_impacts = {
            "diabetes": {OrganName.KIDNEY: 0.1, OrganName.HEART: 0.05, OrganName.PANCREAS: 0.2},
            "hypertension": {OrganName.HEART: 0.1, OrganName.KIDNEY: 0.08, OrganName.BRAIN: 0.05},
            "heart_failure": {OrganName.HEART: 0.25, OrganName.KIDNEY: 0.1, OrganName.LUNG: 0.1},
            "ckd": {OrganName.KIDNEY: 0.2, OrganName.HEART: 0.05},
            "copd": {OrganName.LUNG: 0.2, OrganName.HEART: 0.05},
            "liver_disease": {OrganName.LIVER: 0.2, OrganName.KIDNEY: 0.05}
        }
        
        for condition in conditions:
            impacts = condition_impacts.get(condition.lower(), {})
            for organ_name, damage in impacts.items():
                manager.organs[organ_name].accumulated_damage += damage
                manager.organs[organ_name].accumulated_damage = min(0.8, manager.organs[organ_name].accumulated_damage)
        
        # Adjust kidney if eGFR provided
        if egfr is not None:
            # Normal eGFR ~90-120, low = kidney damage
            if egfr < 90:
                kidney_damage = (90 - egfr) / 90 * 0.5  # Up to 50% damage at eGFR 0
                manager.organs[OrganName.KIDNEY].accumulated_damage = max(
                    manager.organs[OrganName.KIDNEY].accumulated_damage,
                    kidney_damage
                )
        
        return manager
