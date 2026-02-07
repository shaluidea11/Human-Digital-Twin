"""
Integrated Physiological Simulator.

Combines continuous curves, organ memory, and compounding effects.

Features:
- Time-stepping simulation
- Deterministic calculations
- Full explainability trace
- Organ state persistence
"""
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Tuple
from datetime import datetime, timedelta

from .continuous_physiology import (
    BloodPressureModel, HeartRateModel, RenalFunctionModel, GlucoseModel,
    sigmoid
)
from .organ_memory import OrganStateManager, OrganSystem
from .compounding_effects import (
    CompoundingCalculator, PhysiologicalVariable, DRUG_PHYSIOLOGICAL_EFFECTS
)


@dataclass
class SimulationState:
    """Complete simulation state at a point in time."""
    timestamp: datetime
    hour: float  # Simulation hour
    
    # Physiological values
    systolic_bp: float
    diastolic_bp: float
    heart_rate: float
    glucose: float
    potassium: float
    egfr: float
    
    # Risk scores (0-1)
    hypotension_risk: float
    hyperkalemia_risk: float
    bradycardia_risk: float
    overall_risk: float
    
    # Organ function
    organ_states: Dict[str, float]
    
    # Explanation
    explanation: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "hour": self.hour,
            "vitals": {
                "bp": f"{self.systolic_bp:.0f}/{self.diastolic_bp:.0f}",
                "hr": round(self.heart_rate),
                "glucose": round(self.glucose),
                "potassium": round(self.potassium, 1),
                "egfr": round(self.egfr)
            },
            "risks": {
                "hypotension": round(self.hypotension_risk, 3),
                "hyperkalemia": round(self.hyperkalemia_risk, 3),
                "bradycardia": round(self.bradycardia_risk, 3),
                "overall": round(self.overall_risk, 3)
            },
            "organ_function": self.organ_states,
            "explanation": self.explanation
        }


class IntegratedSimulator:
    """
    Integrated physiological simulator.
    
    Combines:
    - Continuous physiological models
    - Organ state with memory
    - Compounding drug effects
    
    All calculations are deterministic and explainable.
    """
    
    def __init__(
        self,
        age: float = 50,
        sex: str = "M",
        baseline_egfr: Optional[float] = None,
        baseline_glucose: float = 100
    ):
        # Patient parameters
        self.age = age
        self.sex = sex
        
        # Physiological models
        self.bp_model = BloodPressureModel(age, sex)
        self.hr_model = HeartRateModel(age)
        self.renal_model = RenalFunctionModel(age, baseline_egfr)
        self.glucose_model = GlucoseModel(baseline_glucose)
        
        # Organ state manager
        self.organ_manager = OrganStateManager()
        
        # Compounding calculator
        self.compounder = CompoundingCalculator()
        
        # Simulation state
        self.current_drugs: List[str] = []
        self.simulation_hour: float = 0
        self.states: List[SimulationState] = []
    
    def set_drugs(self, drugs: List[str]):
        """Set current drug regimen."""
        self.current_drugs = drugs
    
    def add_drug(self, drug: str):
        """Add a drug to current regimen."""
        if drug not in self.current_drugs:
            self.current_drugs.append(drug)
    
    def remove_drug(self, drug: str):
        """Remove a drug from current regimen."""
        if drug in self.current_drugs:
            self.current_drugs.remove(drug)
    
    def run_simulation(
        self,
        hours: float = 72,
        step_hours: float = 1.0
    ) -> Dict[str, Any]:
        """
        Run simulation for specified duration.
        
        Returns complete timeline with all states.
        """
        self.states = []
        self.simulation_hour = 0
        
        # Initial state
        initial = self._calculate_state()
        self.states.append(initial)
        
        # Time-stepping
        while self.simulation_hour < hours:
            self.simulation_hour += step_hours
            
            # Apply drug effects to organs
            self._apply_drug_organ_stress(step_hours)
            
            # Calculate new state
            state = self._calculate_state()
            self.states.append(state)
        
        # Generate summary
        return self._generate_summary()
    
    def _calculate_state(self) -> SimulationState:
        """Calculate current physiological state."""
        explanation = {}
        
        # Get compounded drug effects
        effects = self.compounder.calculate_compound_effects(self.current_drugs)
        
        # BP calculation
        bp_effects = []
        for drug in self.current_drugs:
            drug_effects = self.compounder.get_drug_effects(drug)
            for e in drug_effects:
                if e.variable == PhysiologicalVariable.SYSTOLIC_BP:
                    bp_effects.append({"sbp_delta": e.delta, "dbp_delta": 0, "drug": drug})
                if e.variable == PhysiologicalVariable.DIASTOLIC_BP:
                    bp_effects.append({"sbp_delta": 0, "dbp_delta": e.delta, "drug": drug})
        
        final_bp, bp_explanation = self.bp_model.calculate_bp_with_drugs(bp_effects)
        explanation["bp"] = bp_explanation
        
        # HR calculation
        hr_effects = []
        for drug in self.current_drugs:
            drug_effects = self.compounder.get_drug_effects(drug)
            for e in drug_effects:
                if e.variable == PhysiologicalVariable.HEART_RATE:
                    hr_effects.append({"hr_delta": e.delta, "drug": drug})
        
        final_hr, hr_explanation = self.hr_model.calculate_hr_with_drugs(hr_effects)
        explanation["hr"] = hr_explanation
        
        # Potassium
        k_baseline = 4.0
        k_effect = effects.get(PhysiologicalVariable.POTASSIUM)
        k_delta = k_effect.total_delta if k_effect else 0
        final_k = k_baseline + k_delta
        explanation["potassium"] = {"baseline": k_baseline, "delta": k_delta, "final": final_k}
        
        # Glucose
        glucose_effects = []
        for drug in self.current_drugs:
            drug_effects = self.compounder.get_drug_effects(drug)
            for e in drug_effects:
                if e.variable == PhysiologicalVariable.GLUCOSE:
                    glucose_effects.append({"glucose_delta": e.delta, "drug": drug})
        
        final_glucose, glucose_explanation = self.glucose_model.calculate_glucose_with_drugs(glucose_effects)
        explanation["glucose"] = glucose_explanation
        
        # eGFR (affected by organ damage)
        kidney_function = self.organ_manager.organs[OrganSystem.KIDNEY].function_level
        nephrotoxic_load = 1 - kidney_function
        final_egfr, egfr_explanation = self.renal_model.calculate_egfr_with_effects(nephrotoxic_load)
        explanation["egfr"] = egfr_explanation
        
        # Calculate risks from final values
        hypotension_risk = self.bp_model.calculate_hypotension_risk(final_bp)
        hyperkalemia_risk = sigmoid(final_k, midpoint=5.5, steepness=2)
        bradycardia_risk = self.hr_model.calculate_bradycardia_risk(final_hr)
        
        # Overall risk (weighted max)
        overall_risk = max(hypotension_risk, hyperkalemia_risk, bradycardia_risk)
        
        # Organ states
        organ_states = {
            organ.value: state.function_level
            for organ, state in self.organ_manager.organs.items()
        }
        
        return SimulationState(
            timestamp=datetime.utcnow(),
            hour=self.simulation_hour,
            systolic_bp=final_bp.systolic,
            diastolic_bp=final_bp.diastolic,
            heart_rate=final_hr,
            glucose=final_glucose,
            potassium=final_k,
            egfr=final_egfr,
            hypotension_risk=hypotension_risk,
            hyperkalemia_risk=hyperkalemia_risk,
            bradycardia_risk=bradycardia_risk,
            overall_risk=overall_risk,
            organ_states=organ_states,
            explanation=explanation
        )
    
    def _apply_drug_organ_stress(self, hours: float):
        """
        Apply drug stress to organs.
        
        Maps drugs to organ stress effects.
        """
        # Drug -> organ stress mappings
        DRUG_ORGAN_STRESS = {
            "metformin": {OrganSystem.KIDNEY: 0.05},
            "furosemide": {OrganSystem.KIDNEY: 0.08},
            "nsaid": {OrganSystem.KIDNEY: 0.1, OrganSystem.GI: 0.1},
            "ibuprofen": {OrganSystem.KIDNEY: 0.1, OrganSystem.GI: 0.08},
            "amiodarone": {OrganSystem.LIVER: 0.1, OrganSystem.LUNGS: 0.1},
            "warfarin": {OrganSystem.LIVER: 0.03},
            "methotrexate": {OrganSystem.LIVER: 0.15, OrganSystem.KIDNEY: 0.1},
            "digoxin": {OrganSystem.HEART: 0.05, OrganSystem.KIDNEY: 0.05},
        }
        
        for drug in self.current_drugs:
            drug_lower = drug.lower()
            if drug_lower in DRUG_ORGAN_STRESS:
                self.organ_manager.apply_drug_stress(
                    drug_lower,
                    DRUG_ORGAN_STRESS[drug_lower],
                    hours
                )
        
        # Apply recovery for drugs not causing stress
        self.organ_manager.simulate_recovery(hours * 0.5)
    
    def _generate_summary(self) -> Dict[str, Any]:
        """Generate simulation summary."""
        if not self.states:
            return {"error": "No simulation data"}
        
        initial = self.states[0]
        final = self.states[-1]
        
        # Find max risk point
        max_risk_state = max(self.states, key=lambda s: s.overall_risk)
        
        # Calculate trends
        bp_trend = final.systolic_bp - initial.systolic_bp
        hr_trend = final.heart_rate - initial.heart_rate
        
        return {
            "simulation": {
                "duration_hours": self.simulation_hour,
                "steps": len(self.states),
                "drugs": self.current_drugs
            },
            "initial_state": initial.to_dict(),
            "final_state": final.to_dict(),
            "max_risk": {
                "hour": max_risk_state.hour,
                "risk": round(max_risk_state.overall_risk, 3),
                "state": max_risk_state.to_dict()
            },
            "trends": {
                "bp_change": round(bp_trend, 1),
                "hr_change": round(hr_trend, 1),
                "organ_health": self.organ_manager.calculate_global_health_score()
            },
            "timeline": [s.to_dict() for s in self.states],
            "methodology": {
                "description": "Deterministic simulation with continuous physiological curves",
                "risk_calculation": "Risk derived from final physiological values",
                "explainability": "Full trace available for each calculation"
            }
        }
    
    def get_state_at_hour(self, hour: float) -> Optional[SimulationState]:
        """Get state at specific hour."""
        for state in self.states:
            if abs(state.hour - hour) < 0.5:
                return state
        return None
