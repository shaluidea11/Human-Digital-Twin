"""
Compound Effect Calculator.

Calculates combined effects when multiple drugs affect
the same physiological variable (BP, HR, GFR, etc.).

Handles:
- Additive effects (most common)
- Synergistic effects (1 + 1 = 3)
- Antagonistic effects (drugs counteract each other)
- Ceiling effects (can't go below zero)
"""
import math
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum


class PhysiologicalVariable(str, Enum):
    """Physiological variables that drugs can affect."""
    BP_SYSTOLIC = "bp_systolic"
    BP_DIASTOLIC = "bp_diastolic"
    HEART_RATE = "heart_rate"
    POTASSIUM = "potassium"
    SODIUM = "sodium"
    GLUCOSE = "glucose"
    EGFR = "egfr"
    INR = "inr"
    PLATELET_FUNCTION = "platelet_function"
    SEROTONIN = "serotonin"
    QT_INTERVAL = "qt_interval"


class EffectCombinationType(str, Enum):
    """How multiple effects combine."""
    ADDITIVE = "additive"  # Effect = E1 + E2
    SYNERGISTIC = "synergistic"  # Effect = E1 + E2 + (E1 * E2 * factor)
    ANTAGONISTIC = "antagonistic"  # Effect = E1 - E2
    MAX_EFFECT = "max_effect"  # Effect = max(E1, E2)


@dataclass
class DrugEffect:
    """
    A single drug's effect on a physiological variable.
    """
    drug_name: str
    variable: PhysiologicalVariable
    direction: str  # "increase" or "decrease"
    magnitude: float  # Absolute value of effect
    unit: str  # Unit of measurement
    onset_hours: float = 1.0  # Time to start of effect
    peak_hours: float = 4.0  # Time to peak effect
    duration_hours: float = 24.0  # Duration of effect
    
    @property
    def signed_magnitude(self) -> float:
        """Get magnitude with sign based on direction."""
        return -self.magnitude if self.direction == "decrease" else self.magnitude


@dataclass
class CombinedEffect:
    """
    Result of combining multiple drug effects.
    """
    variable: PhysiologicalVariable
    baseline: float
    final_value: float
    total_change: float
    contributing_drugs: List[str]
    combination_type: EffectCombinationType
    risk_level: str  # low, moderate, high, critical
    risk_score: float  # 0-1
    explanation: str


class CompoundEffectCalculator:
    """
    Calculates combined effects of multiple drugs on shared physiological variables.
    
    Key principle: Multiple BP-lowering drugs can cause dangerous hypotension,
    even if each drug alone is safe.
    """
    
    # Normal ranges for physiological variables
    NORMAL_RANGES: Dict[PhysiologicalVariable, Tuple[float, float]] = {
        PhysiologicalVariable.BP_SYSTOLIC: (90.0, 140.0),
        PhysiologicalVariable.BP_DIASTOLIC: (60.0, 90.0),
        PhysiologicalVariable.HEART_RATE: (60.0, 100.0),
        PhysiologicalVariable.POTASSIUM: (3.5, 5.0),
        PhysiologicalVariable.SODIUM: (136.0, 145.0),
        PhysiologicalVariable.GLUCOSE: (70.0, 100.0),
        PhysiologicalVariable.EGFR: (60.0, 120.0),
        PhysiologicalVariable.INR: (0.8, 1.2),  # Normal; therapeutic 2-3
        PhysiologicalVariable.QT_INTERVAL: (350.0, 450.0),  # ms
    }
    
    # Dangerous thresholds (below/above which = critical)
    DANGER_THRESHOLDS: Dict[PhysiologicalVariable, Tuple[Optional[float], Optional[float]]] = {
        PhysiologicalVariable.BP_SYSTOLIC: (80.0, 180.0),  # Hypotension / Hypertensive crisis
        PhysiologicalVariable.BP_DIASTOLIC: (50.0, 120.0),
        PhysiologicalVariable.HEART_RATE: (40.0, 150.0),  # Severe bradycardia / tachycardia
        PhysiologicalVariable.POTASSIUM: (3.0, 6.0),  # Hypokalemia / Hyperkalemia
        PhysiologicalVariable.SODIUM: (125.0, 155.0),
        PhysiologicalVariable.GLUCOSE: (50.0, 400.0),
        PhysiologicalVariable.QT_INTERVAL: (None, 500.0),  # Prolonged QT only
    }
    
    # Known synergistic combinations
    SYNERGISTIC_PAIRS: Dict[Tuple[str, str], float] = {
        ("ace_inhibitor", "arb"): 1.5,  # ONTARGET trial - bad combo
        ("loop_diuretic", "thiazide"): 1.3,  # Sequential nephron blockade
        ("maoi", "ssri"): 2.0,  # Serotonin syndrome
    }
    
    def __init__(self, baseline_vitals: Optional[Dict[str, float]] = None):
        """
        Initialize with patient's baseline vitals.
        
        Args:
            baseline_vitals: Dict of variable -> baseline value
        """
        self.baseline_vitals = baseline_vitals or {
            PhysiologicalVariable.BP_SYSTOLIC.value: 120.0,
            PhysiologicalVariable.BP_DIASTOLIC.value: 80.0,
            PhysiologicalVariable.HEART_RATE.value: 72.0,
            PhysiologicalVariable.POTASSIUM.value: 4.2,
            PhysiologicalVariable.GLUCOSE.value: 95.0,
        }
    
    def calculate_combined_effect(
        self,
        effects: List[DrugEffect],
        time_point: float = 4.0  # Hours after dosing
    ) -> CombinedEffect:
        """
        Calculate combined effect of multiple drugs on a single variable.
        
        Args:
            effects: List of DrugEffect objects (same variable)
            time_point: Time point to evaluate (hours)
            
        Returns:
            CombinedEffect with risk assessment
        """
        if not effects:
            raise ValueError("No effects provided")
        
        # All effects must be on same variable
        variable = effects[0].variable
        if not all(e.variable == variable for e in effects):
            raise ValueError("All effects must be on the same variable")
        
        # Get baseline
        baseline = self.baseline_vitals.get(variable.value, 100.0)
        
        # Calculate effect magnitude at time point
        timed_effects = []
        for effect in effects:
            # Time-adjusted effect (simple trapezoidal)
            if time_point < effect.onset_hours:
                magnitude = 0.0
            elif time_point < effect.peak_hours:
                # Ramp up
                progress = (time_point - effect.onset_hours) / (effect.peak_hours - effect.onset_hours)
                magnitude = effect.signed_magnitude * progress
            elif time_point < effect.onset_hours + effect.duration_hours:
                # At or declining from peak
                if time_point <= effect.peak_hours + (effect.duration_hours - effect.peak_hours) * 0.5:
                    magnitude = effect.signed_magnitude
                else:
                    # Decline phase
                    decline_start = effect.peak_hours + (effect.duration_hours - effect.peak_hours) * 0.5
                    decline_duration = effect.onset_hours + effect.duration_hours - decline_start
                    progress = (time_point - decline_start) / decline_duration
                    magnitude = effect.signed_magnitude * (1 - progress)
            else:
                magnitude = 0.0
            
            timed_effects.append((effect.drug_name, magnitude))
        
        # Determine combination type based on drug classes
        combination_type = self._determine_combination_type([e.drug_name for e in effects])
        
        # Calculate total effect
        total_change = self._combine_effects(
            [t[1] for t in timed_effects],
            combination_type
        )
        
        final_value = baseline + total_change
        
        # Calculate risk
        risk_level, risk_score = self._assess_risk(variable, final_value)
        
        # Generate explanation
        explanation = self._generate_explanation(
            variable, baseline, final_value, timed_effects, combination_type, risk_level
        )
        
        return CombinedEffect(
            variable=variable,
            baseline=baseline,
            final_value=round(final_value, 2),
            total_change=round(total_change, 2),
            contributing_drugs=[e.drug_name for e in effects],
            combination_type=combination_type,
            risk_level=risk_level,
            risk_score=round(risk_score, 4),
            explanation=explanation
        )
    
    def calculate_all_effects(
        self,
        drug_effects: Dict[str, List[DrugEffect]],
        time_point: float = 4.0
    ) -> Dict[str, CombinedEffect]:
        """
        Calculate combined effects for all physiological variables.
        
        Args:
            drug_effects: Dict of drug_name -> list of effects
            time_point: Time point to evaluate
            
        Returns:
            Dict of variable_name -> CombinedEffect
        """
        # Group effects by variable
        effects_by_variable: Dict[PhysiologicalVariable, List[DrugEffect]] = {}
        
        for drug_name, effects in drug_effects.items():
            for effect in effects:
                if effect.variable not in effects_by_variable:
                    effects_by_variable[effect.variable] = []
                effects_by_variable[effect.variable].append(effect)
        
        # Calculate combined effect for each variable
        results = {}
        for variable, effects in effects_by_variable.items():
            combined = self.calculate_combined_effect(effects, time_point)
            results[variable.value] = combined
        
        return results
    
    def _determine_combination_type(self, drug_names: List[str]) -> EffectCombinationType:
        """Determine how effects should combine based on drug names/classes."""
        # Check for known synergistic pairs
        drug_set = set(d.lower() for d in drug_names)
        
        for (class1, class2), factor in self.SYNERGISTIC_PAIRS.items():
            if class1 in drug_set and class2 in drug_set:
                return EffectCombinationType.SYNERGISTIC
        
        # Default to additive
        return EffectCombinationType.ADDITIVE
    
    def _combine_effects(
        self,
        magnitudes: List[float],
        combination_type: EffectCombinationType
    ) -> float:
        """
        Combine effect magnitudes based on combination type.
        """
        if not magnitudes:
            return 0.0
        
        if combination_type == EffectCombinationType.ADDITIVE:
            return sum(magnitudes)
        
        elif combination_type == EffectCombinationType.SYNERGISTIC:
            # Additive plus interaction term
            base_sum = sum(magnitudes)
            if len(magnitudes) >= 2:
                # Add 30% synergy for each pair
                interaction = abs(magnitudes[0] * magnitudes[1]) * 0.3 * math.copysign(1, base_sum)
                return base_sum + interaction
            return base_sum
        
        elif combination_type == EffectCombinationType.MAX_EFFECT:
            # Use the largest effect
            return max(magnitudes, key=abs)
        
        elif combination_type == EffectCombinationType.ANTAGONISTIC:
            # Effects cancel out
            pos = sum(m for m in magnitudes if m > 0)
            neg = sum(m for m in magnitudes if m < 0)
            return pos + neg
        
        return sum(magnitudes)
    
    def _assess_risk(
        self,
        variable: PhysiologicalVariable,
        value: float
    ) -> Tuple[str, float]:
        """
        Assess risk level based on final value.
        
        Returns:
            (risk_level, risk_score)
        """
        normal_range = self.NORMAL_RANGES.get(variable)
        danger_range = self.DANGER_THRESHOLDS.get(variable)
        
        if not normal_range:
            return "unknown", 0.5
        
        normal_low, normal_high = normal_range
        
        if danger_range:
            danger_low, danger_high = danger_range
            
            # Check critical thresholds
            if danger_low and value < danger_low:
                deviation = (danger_low - value) / danger_low
                return "critical", min(1.0, 0.8 + deviation * 0.2)
            if danger_high and value > danger_high:
                deviation = (value - danger_high) / danger_high
                return "critical", min(1.0, 0.8 + deviation * 0.2)
        
        # Check normal range
        if normal_low <= value <= normal_high:
            return "low", 0.1
        
        # Moderate risk - outside normal but not critical
        if value < normal_low:
            deviation = (normal_low - value) / normal_low
            if deviation > 0.2:
                return "high", 0.6 + deviation * 0.3
            return "moderate", 0.3 + deviation * 0.5
        else:
            deviation = (value - normal_high) / normal_high
            if deviation > 0.2:
                return "high", 0.6 + deviation * 0.3
            return "moderate", 0.3 + deviation * 0.5
    
    def _generate_explanation(
        self,
        variable: PhysiologicalVariable,
        baseline: float,
        final: float,
        effects: List[Tuple[str, float]],
        combination_type: EffectCombinationType,
        risk_level: str
    ) -> str:
        """Generate human-readable explanation."""
        change = final - baseline
        direction = "increased" if change > 0 else "decreased"
        
        drug_contributions = ", ".join([
            f"{name} ({mag:+.1f})" for name, mag in effects if abs(mag) > 0.01
        ])
        
        explanation = (
            f"{variable.value.replace('_', ' ').title()} {direction} from {baseline:.1f} to {final:.1f} "
            f"(change: {change:+.1f}). "
            f"Contributing drugs: {drug_contributions or 'none at this time point'}. "
            f"Effect combination: {combination_type.value}. "
            f"Risk level: {risk_level.upper()}."
        )
        
        if risk_level == "critical":
            explanation += " ⚠️ INTERVENTION MAY BE REQUIRED."
        elif risk_level == "high":
            explanation += " ⚠️ Close monitoring recommended."
        
        return explanation


# Pre-defined drug class effects for common medications
DRUG_CLASS_EFFECTS: Dict[str, List[DrugEffect]] = {
    "ace_inhibitor": [
        DrugEffect("ACE Inhibitor", PhysiologicalVariable.BP_SYSTOLIC, "decrease", 10.0, "mmHg"),
        DrugEffect("ACE Inhibitor", PhysiologicalVariable.BP_DIASTOLIC, "decrease", 5.0, "mmHg"),
        DrugEffect("ACE Inhibitor", PhysiologicalVariable.POTASSIUM, "increase", 0.3, "mEq/L"),
    ],
    "arb": [
        DrugEffect("ARB", PhysiologicalVariable.BP_SYSTOLIC, "decrease", 8.0, "mmHg"),
        DrugEffect("ARB", PhysiologicalVariable.BP_DIASTOLIC, "decrease", 4.0, "mmHg"),
        DrugEffect("ARB", PhysiologicalVariable.POTASSIUM, "increase", 0.2, "mEq/L"),
    ],
    "beta_blocker": [
        DrugEffect("Beta Blocker", PhysiologicalVariable.HEART_RATE, "decrease", 15.0, "bpm"),
        DrugEffect("Beta Blocker", PhysiologicalVariable.BP_SYSTOLIC, "decrease", 8.0, "mmHg"),
    ],
    "calcium_channel_blocker": [
        DrugEffect("CCB", PhysiologicalVariable.BP_SYSTOLIC, "decrease", 12.0, "mmHg"),
        DrugEffect("CCB", PhysiologicalVariable.BP_DIASTOLIC, "decrease", 6.0, "mmHg"),
        DrugEffect("CCB", PhysiologicalVariable.HEART_RATE, "increase", 5.0, "bpm"),  # Reflex tachycardia
    ],
    "thiazide_diuretic": [
        DrugEffect("Thiazide", PhysiologicalVariable.BP_SYSTOLIC, "decrease", 12.0, "mmHg"),
        DrugEffect("Thiazide", PhysiologicalVariable.POTASSIUM, "decrease", 0.5, "mEq/L"),
        DrugEffect("Thiazide", PhysiologicalVariable.SODIUM, "decrease", 2.0, "mEq/L"),
    ],
    "loop_diuretic": [
        DrugEffect("Loop Diuretic", PhysiologicalVariable.BP_SYSTOLIC, "decrease", 15.0, "mmHg"),
        DrugEffect("Loop Diuretic", PhysiologicalVariable.POTASSIUM, "decrease", 0.8, "mEq/L"),
    ],
    "ssri": [
        DrugEffect("SSRI", PhysiologicalVariable.SEROTONIN, "increase", 50.0, "percent"),
        DrugEffect("SSRI", PhysiologicalVariable.PLATELET_FUNCTION, "decrease", 10.0, "percent"),
    ],
    "statin": [
        # Statins don't directly affect vitals but affect biomarkers
    ],
    "metformin": [
        DrugEffect("Metformin", PhysiologicalVariable.GLUCOSE, "decrease", 25.0, "mg/dL"),
    ],
    "insulin": [
        DrugEffect("Insulin", PhysiologicalVariable.GLUCOSE, "decrease", 100.0, "mg/dL"),
        DrugEffect("Insulin", PhysiologicalVariable.POTASSIUM, "decrease", 0.3, "mEq/L"),
    ],
}


def get_effects_for_drug_class(drug_class: str) -> List[DrugEffect]:
    """Get predefined effects for a drug class."""
    return DRUG_CLASS_EFFECTS.get(drug_class.lower().replace(" ", "_"), [])
