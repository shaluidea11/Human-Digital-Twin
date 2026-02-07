"""
Continuous Physiological Functions.

Smooth, continuous curves for biologically plausible simulation.
No hard thresholds - all transitions are gradual.

Key principles:
- Sigmoid functions for risk transitions
- Continuous dose-response curves
- Age-adjusted physiological parameters
- All functions are deterministic and mathematically defined
"""
import math
from dataclasses import dataclass
from typing import Dict, Any, List, Optional, Tuple


# =============================================================================
# CORE MATHEMATICAL FUNCTIONS
# =============================================================================

def sigmoid(x: float, midpoint: float = 0, steepness: float = 1) -> float:
    """
    Standard sigmoid function.
    
    Returns value between 0 and 1.
    At x = midpoint, returns 0.5.
    Higher steepness = sharper transition.
    """
    return 1 / (1 + math.exp(-steepness * (x - midpoint)))


def inverse_sigmoid(y: float, midpoint: float = 0, steepness: float = 1) -> float:
    """Inverse of sigmoid - find x given y."""
    if y <= 0 or y >= 1:
        raise ValueError("y must be between 0 and 1")
    return midpoint + math.log(y / (1 - y)) / steepness


def smooth_threshold(
    value: float, 
    threshold: float, 
    transition_width: float = 10
) -> float:
    """
    Smooth threshold function.
    
    Returns ~0 below threshold, ~1 above, smooth transition.
    transition_width controls how gradual the change is.
    """
    return sigmoid(value, midpoint=threshold, steepness=4/transition_width)


def hill_equation(
    concentration: float,
    ec50: float,
    hill_coefficient: float = 1.0,
    emax: float = 1.0
) -> float:
    """
    Hill equation for dose-response.
    
    Classic pharmacological model.
    E = Emax * C^n / (EC50^n + C^n)
    """
    if concentration <= 0:
        return 0.0
    c_n = concentration ** hill_coefficient
    ec50_n = ec50 ** hill_coefficient
    return emax * c_n / (ec50_n + c_n)


def emax_model(
    concentration: float,
    ec50: float,
    emax: float = 1.0,
    baseline: float = 0.0
) -> float:
    """
    Emax model (simplified Hill with n=1).
    
    E = E0 + Emax * C / (EC50 + C)
    """
    if concentration <= 0:
        return baseline
    return baseline + emax * concentration / (ec50 + concentration)


# =============================================================================
# BLOOD PRESSURE MODELS
# =============================================================================

@dataclass
class BloodPressureState:
    """Current blood pressure state."""
    systolic: float  # mmHg
    diastolic: float  # mmHg
    
    @property
    def map(self) -> float:
        """Mean arterial pressure."""
        return self.diastolic + (self.systolic - self.diastolic) / 3
    
    @property
    def pulse_pressure(self) -> float:
        """Pulse pressure."""
        return self.systolic - self.diastolic


class BloodPressureModel:
    """
    Continuous blood pressure model.
    
    Calculates BP from:
    - Baseline (age/sex adjusted)
    - Drug effects (additive)
    - Physiological modifiers
    
    Risk derived from final BP value, not alert count.
    """
    
    # Normal ranges (continuous, not thresholds)
    OPTIMAL_SBP = 120.0
    OPTIMAL_DBP = 80.0
    
    # Risk sigmoid parameters
    HYPOTENSION_MIDPOINT_SBP = 90.0
    HYPERTENSION_MIDPOINT_SBP = 160.0
    
    def __init__(self, age: float = 50, sex: str = "M"):
        self.age = age
        self.sex = sex
        self.baseline = self._calculate_baseline()
    
    def _calculate_baseline(self) -> BloodPressureState:
        """
        Age-adjusted baseline BP.
        
        SBP increases ~0.5 mmHg per year after 50.
        DBP increases until ~55, then decreases.
        """
        base_sbp = 115.0
        base_dbp = 75.0
        
        # Age adjustment (continuous)
        if self.age > 30:
            sbp_age_effect = 0.4 * (self.age - 30)
            base_sbp += sbp_age_effect
        
        if self.age <= 55:
            dbp_age_effect = 0.3 * max(0, self.age - 30)
        else:
            dbp_age_effect = 0.3 * 25 - 0.2 * (self.age - 55)
        base_dbp += dbp_age_effect
        
        # Sex adjustment
        if self.sex == "F" and self.age < 50:
            base_sbp -= 5
            base_dbp -= 3
        
        return BloodPressureState(base_sbp, base_dbp)
    
    def calculate_bp_with_drugs(
        self,
        drug_effects: List[Dict[str, float]]
    ) -> Tuple[BloodPressureState, Dict[str, Any]]:
        """
        Calculate final BP after all drug effects.
        
        drug_effects: List of {"sbp_delta": float, "dbp_delta": float, "drug": str}
        
        Returns (final BP, explanation trace)
        """
        total_sbp_delta = sum(d.get("sbp_delta", 0) for d in drug_effects)
        total_dbp_delta = sum(d.get("dbp_delta", 0) for d in drug_effects)
        
        final_sbp = self.baseline.systolic + total_sbp_delta
        final_dbp = self.baseline.diastolic + total_dbp_delta
        
        # Physiological limits (smooth clamping)
        final_sbp = max(50, min(250, final_sbp))
        final_dbp = max(30, min(150, final_dbp))
        
        explanation = {
            "baseline": {
                "sbp": self.baseline.systolic,
                "dbp": self.baseline.diastolic,
                "age_adjusted": True
            },
            "drug_effects": {
                "sbp_total_delta": total_sbp_delta,
                "dbp_total_delta": total_dbp_delta,
                "contributions": drug_effects
            },
            "final": {
                "sbp": final_sbp,
                "dbp": final_dbp
            }
        }
        
        return BloodPressureState(final_sbp, final_dbp), explanation
    
    def calculate_hypotension_risk(self, bp: BloodPressureState) -> float:
        """
        Calculate hypotension risk from BP value.
        
        Returns continuous risk 0-1.
        Uses sigmoid centered at 90 mmHg SBP.
        """
        # Risk increases as SBP decreases below 90
        # Inverted sigmoid: high risk at low BP
        risk = 1 - sigmoid(bp.systolic, midpoint=90, steepness=0.15)
        
        # MAP also contributes
        map_risk = 1 - sigmoid(bp.map, midpoint=65, steepness=0.2)
        
        # Combined risk
        return max(risk, map_risk)
    
    def calculate_hypertension_risk(self, bp: BloodPressureState) -> float:
        """
        Calculate hypertension risk from BP value.
        
        Returns continuous risk 0-1.
        """
        sbp_risk = sigmoid(bp.systolic, midpoint=160, steepness=0.08)
        dbp_risk = sigmoid(bp.diastolic, midpoint=100, steepness=0.1)
        
        return max(sbp_risk, dbp_risk)


# =============================================================================
# HEART RATE MODELS
# =============================================================================

class HeartRateModel:
    """
    Continuous heart rate model.
    
    Calculates HR from baseline + drug effects + physiological state.
    """
    
    def __init__(self, age: float = 50, resting_hr: float = 70):
        self.age = age
        self.baseline = self._calculate_baseline(resting_hr)
    
    def _calculate_baseline(self, resting: float) -> float:
        """Age-adjusted resting HR."""
        # Max HR decreases with age
        max_hr = 220 - self.age
        # Resting HR has slight increase with age
        return resting + 0.1 * max(0, self.age - 40)
    
    def calculate_hr_with_drugs(
        self,
        drug_effects: List[Dict[str, float]]
    ) -> Tuple[float, Dict[str, Any]]:
        """
        Calculate final HR after drug effects.
        
        Returns (final_hr, explanation)
        """
        total_delta = sum(d.get("hr_delta", 0) for d in drug_effects)
        final_hr = self.baseline + total_delta
        
        # Physiological limits
        final_hr = max(30, min(200, final_hr))
        
        return final_hr, {
            "baseline": self.baseline,
            "total_delta": total_delta,
            "final": final_hr
        }
    
    def calculate_bradycardia_risk(self, hr: float) -> float:
        """Risk from low heart rate."""
        return 1 - sigmoid(hr, midpoint=50, steepness=0.2)
    
    def calculate_tachycardia_risk(self, hr: float) -> float:
        """Risk from high heart rate."""
        return sigmoid(hr, midpoint=100, steepness=0.1)


# =============================================================================
# RENAL FUNCTION MODELS
# =============================================================================

class RenalFunctionModel:
    """
    Continuous eGFR and renal function model.
    
    eGFR declines with age, affected by drugs.
    Drug clearance affected by eGFR.
    """
    
    def __init__(self, age: float = 50, baseline_egfr: Optional[float] = None):
        self.age = age
        self.baseline_egfr = baseline_egfr or self._calculate_normal_egfr()
    
    def _calculate_normal_egfr(self) -> float:
        """
        Normal eGFR for age.
        
        Declines ~1 mL/min/year after 40.
        """
        if self.age <= 40:
            return 100.0
        return max(30, 100 - 0.8 * (self.age - 40))
    
    def calculate_egfr_with_effects(
        self,
        nephrotoxic_load: float = 0
    ) -> Tuple[float, Dict[str, Any]]:
        """
        Calculate eGFR with drug effects.
        
        nephrotoxic_load: 0-1 scaled nephrotoxic burden
        """
        # Each unit of nephrotoxic load reduces eGFR
        egfr_reduction = nephrotoxic_load * 20  # Up to 20 mL/min reduction
        final_egfr = max(5, self.baseline_egfr - egfr_reduction)
        
        return final_egfr, {
            "baseline": self.baseline_egfr,
            "nephrotoxic_reduction": egfr_reduction,
            "final": final_egfr
        }
    
    def calculate_ckd_stage(self, egfr: float) -> Tuple[int, str]:
        """
        CKD stage from eGFR (continuous boundaries).
        
        Returns (stage, description)
        """
        if egfr >= 90:
            return 1, "Normal or high"
        elif egfr >= 60:
            return 2, "Mildly decreased"
        elif egfr >= 45:
            return 3, "Mildly to moderately decreased"
        elif egfr >= 30:
            return 3, "Moderately to severely decreased"
        elif egfr >= 15:
            return 4, "Severely decreased"
        else:
            return 5, "Kidney failure"
    
    def calculate_drug_clearance_factor(self, egfr: float) -> float:
        """
        Factor for renally-cleared drug adjustment.
        
        Returns 0-1 where 1 = normal clearance.
        Uses continuous sigmoid.
        """
        # Below 60, clearance starts to decline
        # Below 30, significant impairment
        return sigmoid(egfr, midpoint=45, steepness=0.08)


# =============================================================================
# GLUCOSE METABOLISM MODEL
# =============================================================================

class GlucoseModel:
    """
    Continuous glucose regulation model.
    
    Tracks blood glucose with drug effects.
    """
    
    NORMAL_FASTING = 100.0  # mg/dL
    
    def __init__(self, baseline_glucose: float = 100):
        self.baseline = baseline_glucose
    
    def calculate_glucose_with_drugs(
        self,
        drug_effects: List[Dict[str, float]],
        fasting: bool = True
    ) -> Tuple[float, Dict[str, Any]]:
        """
        Calculate blood glucose with drug effects.
        
        Returns (glucose, explanation)
        """
        total_delta = sum(d.get("glucose_delta", 0) for d in drug_effects)
        
        base = self.baseline if fasting else self.baseline * 1.4
        final = max(40, min(500, base + total_delta))
        
        return final, {
            "baseline": base,
            "fasting": fasting,
            "drug_delta": total_delta,
            "final": final
        }
    
    def calculate_hypoglycemia_risk(self, glucose: float) -> float:
        """Risk of hypoglycemia."""
        return 1 - sigmoid(glucose, midpoint=70, steepness=0.15)
    
    def calculate_hyperglycemia_risk(self, glucose: float) -> float:
        """Risk of hyperglycemia complications."""
        return sigmoid(glucose, midpoint=180, steepness=0.03)
