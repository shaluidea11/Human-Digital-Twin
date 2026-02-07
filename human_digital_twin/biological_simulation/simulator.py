"""
Biological Simulator.

Main simulation engine that:
1. Runs iterative time-stepping simulations
2. Updates organ states based on drug effects
3. Calculates compounding effects on vitals
4. Implements feedback loops (Drug → Vitals → Risk → Secondary Effects)
5. Maintains full determinism (same input = same output)

This replaces static threshold-based rules with continuous biological dynamics.
"""
import math
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from enum import Enum
import copy

from .physiological_curves import PhysiologicalCurves
from .organ_state import OrganState, OrganStateManager, OrganName
from .compound_effects import (
    CompoundEffectCalculator, DrugEffect, PhysiologicalVariable,
    CombinedEffect, get_effects_for_drug_class
)

logger = logging.getLogger(__name__)


@dataclass
class DrugDose:
    """Represents a drug dose in the simulation."""
    drug_name: str
    drug_class: str
    dose_mg: float
    frequency_hours: float
    start_hour: float = 0.0
    half_life_hours: float = 12.0
    bioavailability: float = 0.8
    volume_of_distribution: float = 70.0  # L (average adult)


@dataclass
class SimulationState:
    """
    Complete state at a single time point.
    
    Captures everything needed to reproduce or continue simulation.
    """
    time_hours: float
    vitals: Dict[str, float]
    organ_states: Dict[str, Dict[str, float]]
    drug_concentrations: Dict[str, float]
    active_effects: Dict[str, CombinedEffect]
    risk_scores: Dict[str, float]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to serializable dictionary."""
        return {
            "time_hours": self.time_hours,
            "vitals": self.vitals,
            "organ_states": self.organ_states,
            "drug_concentrations": self.drug_concentrations,
            "active_effects": {
                k: {
                    "variable": v.variable.value,
                    "baseline": v.baseline,
                    "final_value": v.final_value,
                    "risk_level": v.risk_level,
                    "risk_score": v.risk_score
                } for k, v in self.active_effects.items()
            },
            "risk_scores": self.risk_scores
        }


@dataclass
class SimulationResult:
    """
    Complete simulation result.
    """
    patient_id: Optional[str]
    simulation_id: str
    start_time: datetime
    duration_hours: float
    time_step_hours: float
    
    # State trajectory (time series)
    trajectory: List[SimulationState]
    
    # Final state
    final_state: SimulationState
    
    # Summary metrics
    max_risk_score: float
    critical_events: List[Dict[str, Any]]
    steady_state_reached: bool
    convergence_hour: Optional[float]
    
    # Determinism verification
    input_hash: str  # Hash of inputs for reproducibility verification
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to serializable dictionary."""
        return {
            "patient_id": self.patient_id,
            "simulation_id": self.simulation_id,
            "start_time": self.start_time.isoformat(),
            "duration_hours": self.duration_hours,
            "time_step_hours": self.time_step_hours,
            "trajectory_length": len(self.trajectory),
            "final_state": self.final_state.to_dict(),
            "max_risk_score": self.max_risk_score,
            "critical_events": self.critical_events,
            "steady_state_reached": self.steady_state_reached,
            "convergence_hour": self.convergence_hour,
            "input_hash": self.input_hash
        }


class BiologicalSimulator:
    """
    Main simulation engine.
    
    Implements iterative, continuous biological simulation with:
    - Time-stepping (default 1 hour)
    - Drug PK/PD modeling
    - Organ stress dynamics
    - Compounding effects
    - Feedback loops
    
    CRITICAL: This simulator is fully deterministic.
    Same inputs ALWAYS produce same outputs.
    """
    
    # Drug-class to organ stress mapping
    DRUG_ORGAN_STRESS: Dict[str, Dict[str, float]] = {
        "nsaid": {"kidney": 0.05, "stomach": 0.08},
        "ace_inhibitor": {"kidney": 0.02},  # Slight stress but protective long-term
        "statin": {"liver": 0.02, "muscle": 0.03},
        "metformin": {"kidney": 0.01},  # Minimal with normal function
        "loop_diuretic": {"kidney": 0.03},
        "aminoglycoside": {"kidney": 0.15, "inner_ear": 0.1},  # Nephrotoxic
        "chemotherapy": {"bone_marrow": 0.3, "liver": 0.1, "kidney": 0.1},
    }
    
    def __init__(
        self,
        time_step_hours: float = 1.0,
        max_iterations: int = 168,  # 1 week default
        convergence_threshold: float = 0.001
    ):
        """
        Initialize simulator.
        
        Args:
            time_step_hours: Time between simulation steps
            max_iterations: Maximum iterations (safety limit)
            convergence_threshold: Change threshold for steady-state detection
        """
        self.time_step = time_step_hours
        self.max_iterations = max_iterations
        self.convergence_threshold = convergence_threshold
    
    def run_simulation(
        self,
        drugs: List[DrugDose],
        baseline_vitals: Dict[str, float],
        patient_age: float = 50.0,
        patient_conditions: List[str] = None,
        egfr: Optional[float] = None,
        duration_hours: float = 72.0,
        patient_id: Optional[str] = None
    ) -> SimulationResult:
        """
        Run a complete simulation.
        
        Args:
            drugs: List of drugs being taken
            baseline_vitals: Starting vital signs
            patient_age: Age in years
            patient_conditions: List of conditions
            egfr: eGFR if available
            duration_hours: How long to simulate
            patient_id: Optional patient identifier
            
        Returns:
            SimulationResult with full trajectory and analysis
        """
        import hashlib
        import json
        import uuid
        
        # Create deterministic input hash
        input_data = {
            "drugs": [(d.drug_name, d.dose_mg, d.frequency_hours) for d in drugs],
            "vitals": baseline_vitals,
            "age": patient_age,
            "conditions": patient_conditions or [],
            "egfr": egfr,
            "duration": duration_hours
        }
        input_hash = hashlib.md5(json.dumps(input_data, sort_keys=True).encode()).hexdigest()
        
        # Initialize organ states
        organ_manager = OrganStateManager.from_patient_data(
            age=patient_age,
            conditions=patient_conditions or [],
            egfr=egfr
        )
        
        # Initialize effect calculator
        effect_calculator = CompoundEffectCalculator(baseline_vitals)
        
        # Adjust PK parameters for kidney function
        adjusted_drugs = self._adjust_pk_for_renal_function(drugs, egfr)
        
        # Current vitals (will evolve)
        current_vitals = copy.deepcopy(baseline_vitals)
        
        # Simulation trajectory
        trajectory: List[SimulationState] = []
        critical_events: List[Dict[str, Any]] = []
        max_risk = 0.0
        
        # Convergence detection
        previous_vitals = None
        steady_state_reached = False
        convergence_hour = None
        
        # Time loop
        current_time = 0.0
        iteration = 0
        
        while current_time <= duration_hours and iteration < self.max_iterations:
            # Step 1: Calculate drug concentrations at this time
            drug_concentrations = self._calculate_concentrations(
                adjusted_drugs, current_time
            )
            
            # Step 2: Calculate drug effects on vitals
            drug_effects = self._get_drug_effects(adjusted_drugs, drug_concentrations)
            
            # Step 3: Calculate combined effects
            active_effects = effect_calculator.calculate_all_effects(
                drug_effects, time_point=current_time % 24  # Hour of day
            )
            
            # Step 4: Update vitals based on effects
            for var_name, effect in active_effects.items():
                if var_name in current_vitals:
                    # Apply effect as delta from baseline
                    baseline = baseline_vitals.get(var_name, current_vitals[var_name])
                    current_vitals[var_name] = effect.final_value
                
                # Track max risk
                if effect.risk_score > max_risk:
                    max_risk = effect.risk_score
                
                # Detect critical events
                if effect.risk_level == "critical":
                    critical_events.append({
                        "time_hours": current_time,
                        "variable": var_name,
                        "value": effect.final_value,
                        "risk_score": effect.risk_score,
                        "explanation": effect.explanation
                    })
            
            # Step 5: Apply drug stress to organs
            organ_stress_results = self._apply_organ_stress(
                organ_manager, adjusted_drugs, drug_concentrations, current_vitals
            )
            
            # Step 6: Advance organ state (recovery)
            organ_manager.advance_time(self.time_step)
            
            # Step 7: Apply feedback loops
            self._apply_feedback_loops(current_vitals, organ_manager)
            
            # Step 8: Calculate risk scores
            risk_scores = self._calculate_risk_scores(current_vitals, organ_manager)
            
            # Step 9: Record state
            state = SimulationState(
                time_hours=current_time,
                vitals=copy.deepcopy(current_vitals),
                organ_states=organ_manager.get_summary()["organs"],
                drug_concentrations=drug_concentrations,
                active_effects=active_effects,
                risk_scores=risk_scores
            )
            trajectory.append(state)
            
            # Step 10: Check convergence
            if previous_vitals is not None and not steady_state_reached:
                max_change = max(
                    abs(current_vitals.get(k, 0) - previous_vitals.get(k, 0))
                    for k in current_vitals
                )
                if max_change < self.convergence_threshold:
                    steady_state_reached = True
                    convergence_hour = current_time
            
            previous_vitals = copy.deepcopy(current_vitals)
            current_time += self.time_step
            iteration += 1
        
        return SimulationResult(
            patient_id=patient_id,
            simulation_id=str(uuid.uuid4()),
            start_time=datetime.utcnow(),
            duration_hours=duration_hours,
            time_step_hours=self.time_step,
            trajectory=trajectory,
            final_state=trajectory[-1] if trajectory else None,
            max_risk_score=max_risk,
            critical_events=critical_events,
            steady_state_reached=steady_state_reached,
            convergence_hour=convergence_hour,
            input_hash=input_hash
        )
    
    def _adjust_pk_for_renal_function(
        self, 
        drugs: List[DrugDose], 
        egfr: Optional[float]
    ) -> List[DrugDose]:
        """Adjust pharmacokinetics based on renal function."""
        if egfr is None:
            return drugs
        
        clearance_factor = PhysiologicalCurves.egfr_drug_clearance_factor(egfr)
        
        adjusted = []
        for drug in drugs:
            new_drug = copy.deepcopy(drug)
            
            # Renally-cleared drugs have prolonged half-life with low eGFR
            # Assume 50% renal clearance for most drugs
            renal_fraction = 0.5  # Could be drug-specific
            
            # Adjusted half-life = base / (1 - renal_fraction * (1 - clearance_factor))
            adjustment = 1 - renal_fraction * (1 - clearance_factor)
            if adjustment > 0.1:
                new_drug.half_life_hours = drug.half_life_hours / adjustment
            
            adjusted.append(new_drug)
        
        return adjusted
    
    def _calculate_concentrations(
        self, 
        drugs: List[DrugDose], 
        time_hours: float
    ) -> Dict[str, float]:
        """Calculate plasma concentrations at given time."""
        concentrations = {}
        
        for drug in drugs:
            # Account for multiple doses
            doses_taken = int((time_hours - drug.start_hour) / drug.frequency_hours) + 1
            doses_taken = max(0, doses_taken)
            
            total_concentration = 0.0
            for dose_num in range(doses_taken):
                dose_time = drug.start_hour + dose_num * drug.frequency_hours
                time_since_dose = time_hours - dose_time
                
                if time_since_dose >= 0:
                    conc = PhysiologicalCurves.drug_concentration(
                        time_hours=time_since_dose,
                        dose_mg=drug.dose_mg,
                        bioavailability=drug.bioavailability,
                        volume_of_distribution=drug.volume_of_distribution,
                        half_life_hours=drug.half_life_hours
                    )
                    total_concentration += conc
            
            concentrations[drug.drug_name] = total_concentration
        
        return concentrations
    
    def _get_drug_effects(
        self, 
        drugs: List[DrugDose],
        concentrations: Dict[str, float]
    ) -> Dict[str, List[DrugEffect]]:
        """Get effects for all drugs based on concentrations."""
        effects = {}
        
        for drug in drugs:
            # Get base effects for drug class
            class_effects = get_effects_for_drug_class(drug.drug_class)
            
            # Scale by concentration (simplified - assumes linear)
            # In reality, would use Emax model
            conc = concentrations.get(drug.drug_name, 0)
            
            # Assume therapeutic concentration produces full effect
            therapeutic_conc = drug.dose_mg * drug.bioavailability / drug.volume_of_distribution
            effect_fraction = min(1.0, conc / therapeutic_conc) if therapeutic_conc > 0 else 0
            
            scaled_effects = []
            for effect in class_effects:
                scaled = DrugEffect(
                    drug_name=drug.drug_name,
                    variable=effect.variable,
                    direction=effect.direction,
                    magnitude=effect.magnitude * effect_fraction,
                    unit=effect.unit,
                    onset_hours=effect.onset_hours,
                    peak_hours=effect.peak_hours,
                    duration_hours=effect.duration_hours
                )
                scaled_effects.append(scaled)
            
            effects[drug.drug_name] = scaled_effects
        
        return effects
    
    def _apply_organ_stress(
        self,
        organ_manager: OrganStateManager,
        drugs: List[DrugDose],
        concentrations: Dict[str, float],
        vitals: Dict[str, float]
    ) -> Dict[str, Any]:
        """Apply drug-induced stress to organs."""
        results = {}
        
        for drug in drugs:
            stress_map = self.DRUG_ORGAN_STRESS.get(drug.drug_class.lower(), {})
            
            if stress_map:
                conc = concentrations.get(drug.drug_name, 0)
                therapeutic_conc = drug.dose_mg * drug.bioavailability / drug.volume_of_distribution
                stress_fraction = min(1.0, conc / therapeutic_conc) if therapeutic_conc > 0 else 0
                
                # Scale stress by concentration and apply
                scaled_stress = {k: v * stress_fraction for k, v in stress_map.items()}
                result = organ_manager.apply_drug_stress(drug.drug_name, scaled_stress)
                results[drug.drug_name] = result
        
        return results
    
    def _apply_feedback_loops(
        self,
        vitals: Dict[str, float],
        organ_manager: OrganStateManager
    ) -> None:
        """
        Apply feedback loops where vitals affect organ stress.
        
        Examples:
        - Low BP → Kidney stress (hypoperfusion)
        - High HR → Heart stress
        - Low oxygen → Brain stress
        """
        # Hypotension → Kidney stress
        bp = vitals.get("bp_systolic", 120)
        if bp < 90:
            kidney_stress = (90 - bp) / 90 * 0.05  # Up to 5% per time step
            organ_manager.organs[OrganName.KIDNEY].apply_stress(kidney_stress)
        
        # Tachycardia → Heart stress
        hr = vitals.get("heart_rate", 70)
        if hr > 120:
            heart_stress = (hr - 120) / 100 * 0.03
            organ_manager.organs[OrganName.HEART].apply_stress(heart_stress)
        
        # Hyperkalemia → Heart stress (arrhythmia risk)
        k = vitals.get("potassium", 4.0)
        if k > 5.5:
            heart_stress = (k - 5.5) * 0.1
            organ_manager.organs[OrganName.HEART].apply_stress(heart_stress)
    
    def _calculate_risk_scores(
        self,
        vitals: Dict[str, float],
        organ_manager: OrganStateManager
    ) -> Dict[str, float]:
        """Calculate overall risk scores."""
        risks = {}
        
        # Vital-based risks
        risks["hypotension"] = PhysiologicalCurves.hypotension_risk(
            vitals.get("bp_systolic", 120)
        )
        risks["bradycardia"] = PhysiologicalCurves.bradycardia_risk(
            vitals.get("heart_rate", 70)
        )
        risks["hyperkalemia"] = PhysiologicalCurves.hyperkalemia_risk(
            vitals.get("potassium", 4.0)
        )
        
        # Organ-based risks
        for organ_name, organ in organ_manager.organs.items():
            risks[f"organ_{organ_name.value}"] = (
                organ.current_stress * 0.3 + organ.accumulated_damage * 0.7
            )
        
        # Overall risk (max of all)
        risks["overall"] = max(risks.values()) if risks else 0.0
        
        return risks
