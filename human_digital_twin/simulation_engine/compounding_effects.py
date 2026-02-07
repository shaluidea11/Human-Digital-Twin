"""
Compounding Effects Calculator.

Calculates combined drug effects on shared physiological variables.
Risk is derived from final values, not alert counts.

Principles:
- All drug effects are additive on physiological variables
- Final risk calculated from physiological state
- Full explainability trace for every calculation
- Deterministic and reproducible
"""
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum


class PhysiologicalVariable(str, Enum):
    """Shared physiological variables that drugs affect."""
    SYSTOLIC_BP = "systolic_bp"
    DIASTOLIC_BP = "diastolic_bp"
    HEART_RATE = "heart_rate"
    POTASSIUM = "potassium"
    SODIUM = "sodium"
    GLUCOSE = "glucose"
    PLATELETS = "platelets"
    INR = "inr"
    QTC = "qtc"
    EGFR = "egfr"


@dataclass
class DrugEffect:
    """Single drug's effect on a physiological variable."""
    drug: str
    variable: PhysiologicalVariable
    delta: float  # Change in variable units
    mechanism: str
    confidence: float = 0.8
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "drug": self.drug,
            "variable": self.variable.value,
            "delta": self.delta,
            "mechanism": self.mechanism,
            "confidence": self.confidence
        }


@dataclass
class CompoundedEffect:
    """Result of compounding multiple drug effects."""
    variable: PhysiologicalVariable
    baseline: float
    total_delta: float
    final_value: float
    contributing_drugs: List[DrugEffect]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "variable": self.variable.value,
            "baseline": round(self.baseline, 2),
            "total_delta": round(self.total_delta, 2),
            "final_value": round(self.final_value, 2),
            "num_contributors": len(self.contributing_drugs),
            "contributions": [d.to_dict() for d in self.contributing_drugs]
        }


# Drug effect profiles (reference data)
# Each drug has effects on multiple physiological variables
DRUG_PHYSIOLOGICAL_EFFECTS: Dict[str, List[Dict[str, Any]]] = {
    # Beta blockers
    "metoprolol": [
        {"variable": PhysiologicalVariable.HEART_RATE, "delta": -15, "mechanism": "Beta-1 blockade"},
        {"variable": PhysiologicalVariable.SYSTOLIC_BP, "delta": -10, "mechanism": "Reduced cardiac output"},
        {"variable": PhysiologicalVariable.DIASTOLIC_BP, "delta": -5, "mechanism": "Reduced cardiac output"}
    ],
    "carvedilol": [
        {"variable": PhysiologicalVariable.HEART_RATE, "delta": -12, "mechanism": "Beta blockade"},
        {"variable": PhysiologicalVariable.SYSTOLIC_BP, "delta": -15, "mechanism": "Alpha + beta blockade"},
        {"variable": PhysiologicalVariable.DIASTOLIC_BP, "delta": -8, "mechanism": "Vasodilation"}
    ],
    "atenolol": [
        {"variable": PhysiologicalVariable.HEART_RATE, "delta": -18, "mechanism": "Beta-1 selective"},
        {"variable": PhysiologicalVariable.SYSTOLIC_BP, "delta": -8, "mechanism": "Reduced cardiac output"}
    ],
    
    # ACE inhibitors
    "lisinopril": [
        {"variable": PhysiologicalVariable.SYSTOLIC_BP, "delta": -12, "mechanism": "ACE inhibition"},
        {"variable": PhysiologicalVariable.DIASTOLIC_BP, "delta": -8, "mechanism": "Reduced angiotensin II"},
        {"variable": PhysiologicalVariable.POTASSIUM, "delta": 0.3, "mechanism": "Reduced aldosterone"}
    ],
    "enalapril": [
        {"variable": PhysiologicalVariable.SYSTOLIC_BP, "delta": -10, "mechanism": "ACE inhibition"},
        {"variable": PhysiologicalVariable.DIASTOLIC_BP, "delta": -6, "mechanism": "Vasodilation"},
        {"variable": PhysiologicalVariable.POTASSIUM, "delta": 0.25, "mechanism": "Reduced aldosterone"}
    ],
    
    # ARBs
    "losartan": [
        {"variable": PhysiologicalVariable.SYSTOLIC_BP, "delta": -11, "mechanism": "AT1 receptor blockade"},
        {"variable": PhysiologicalVariable.DIASTOLIC_BP, "delta": -7, "mechanism": "Vasodilation"},
        {"variable": PhysiologicalVariable.POTASSIUM, "delta": 0.2, "mechanism": "Reduced aldosterone"}
    ],
    
    # Diuretics
    "furosemide": [
        {"variable": PhysiologicalVariable.SYSTOLIC_BP, "delta": -15, "mechanism": "Volume depletion"},
        {"variable": PhysiologicalVariable.POTASSIUM, "delta": -0.5, "mechanism": "Renal K+ loss"},
        {"variable": PhysiologicalVariable.SODIUM, "delta": -3, "mechanism": "Natriuresis"}
    ],
    "hydrochlorothiazide": [
        {"variable": PhysiologicalVariable.SYSTOLIC_BP, "delta": -10, "mechanism": "Volume depletion"},
        {"variable": PhysiologicalVariable.POTASSIUM, "delta": -0.3, "mechanism": "Renal K+ loss"},
        {"variable": PhysiologicalVariable.GLUCOSE, "delta": 5, "mechanism": "Impaired glucose tolerance"}
    ],
    "spironolactone": [
        {"variable": PhysiologicalVariable.SYSTOLIC_BP, "delta": -8, "mechanism": "Aldosterone antagonism"},
        {"variable": PhysiologicalVariable.POTASSIUM, "delta": 0.5, "mechanism": "K+ sparing"},
        {"variable": PhysiologicalVariable.SODIUM, "delta": -2, "mechanism": "Reduced Na+ reabsorption"}
    ],
    
    # Calcium channel blockers
    "amlodipine": [
        {"variable": PhysiologicalVariable.SYSTOLIC_BP, "delta": -15, "mechanism": "Vasodilation"},
        {"variable": PhysiologicalVariable.DIASTOLIC_BP, "delta": -8, "mechanism": "Arteriolar dilation"},
        {"variable": PhysiologicalVariable.HEART_RATE, "delta": 3, "mechanism": "Reflex tachycardia"}
    ],
    "diltiazem": [
        {"variable": PhysiologicalVariable.SYSTOLIC_BP, "delta": -10, "mechanism": "Vasodilation"},
        {"variable": PhysiologicalVariable.HEART_RATE, "delta": -8, "mechanism": "SA/AV node effects"}
    ],
    
    # Antidiabetics
    "metformin": [
        {"variable": PhysiologicalVariable.GLUCOSE, "delta": -30, "mechanism": "Reduced hepatic glucose"},
    ],
    "glipizide": [
        {"variable": PhysiologicalVariable.GLUCOSE, "delta": -40, "mechanism": "Insulin secretagogue"},
    ],
    "insulin": [
        {"variable": PhysiologicalVariable.GLUCOSE, "delta": -50, "mechanism": "Glucose uptake"},
        {"variable": PhysiologicalVariable.POTASSIUM, "delta": -0.4, "mechanism": "K+ shift intracellular"}
    ],
    
    # Anticoagulants
    "warfarin": [
        {"variable": PhysiologicalVariable.INR, "delta": 1.5, "mechanism": "Vitamin K antagonism"}
    ],
    "aspirin": [
        {"variable": PhysiologicalVariable.PLATELETS, "delta": -30, "mechanism": "COX-1 inhibition"},
    ],
    "clopidogrel": [
        {"variable": PhysiologicalVariable.PLATELETS, "delta": -40, "mechanism": "P2Y12 inhibition"}
    ],
    
    # QT-prolonging drugs
    "amiodarone": [
        {"variable": PhysiologicalVariable.QTC, "delta": 30, "mechanism": "K+ channel blockade"},
        {"variable": PhysiologicalVariable.HEART_RATE, "delta": -10, "mechanism": "Multi-channel effects"}
    ],
    "sotalol": [
        {"variable": PhysiologicalVariable.QTC, "delta": 40, "mechanism": "Class III effect"},
        {"variable": PhysiologicalVariable.HEART_RATE, "delta": -15, "mechanism": "Beta blockade"}
    ],
}


class CompoundingCalculator:
    """
    Calculates compound effects of multiple drugs.
    
    All effects are additive on physiological variables.
    Risk derived from final physiological state.
    """
    
    # Normal baselines
    BASELINES: Dict[PhysiologicalVariable, float] = {
        PhysiologicalVariable.SYSTOLIC_BP: 120,
        PhysiologicalVariable.DIASTOLIC_BP: 80,
        PhysiologicalVariable.HEART_RATE: 72,
        PhysiologicalVariable.POTASSIUM: 4.0,
        PhysiologicalVariable.SODIUM: 140,
        PhysiologicalVariable.GLUCOSE: 100,
        PhysiologicalVariable.PLATELETS: 250,
        PhysiologicalVariable.INR: 1.0,
        PhysiologicalVariable.QTC: 420,
        PhysiologicalVariable.EGFR: 90,
    }
    
    # Critical thresholds (for risk calculation, not hard cutoffs)
    RISK_THRESHOLDS: Dict[PhysiologicalVariable, Dict[str, float]] = {
        PhysiologicalVariable.SYSTOLIC_BP: {"low": 90, "high": 180},
        PhysiologicalVariable.DIASTOLIC_BP: {"low": 60, "high": 110},
        PhysiologicalVariable.HEART_RATE: {"low": 50, "high": 100},
        PhysiologicalVariable.POTASSIUM: {"low": 3.5, "high": 5.5},
        PhysiologicalVariable.SODIUM: {"low": 135, "high": 145},
        PhysiologicalVariable.GLUCOSE: {"low": 70, "high": 180},
        PhysiologicalVariable.PLATELETS: {"low": 100, "high": 400},
        PhysiologicalVariable.INR: {"low": 0.8, "high": 3.0},
        PhysiologicalVariable.QTC: {"low": 350, "high": 480},
        PhysiologicalVariable.EGFR: {"low": 30, "high": 200},
    }
    
    def __init__(self, custom_baselines: Optional[Dict[PhysiologicalVariable, float]] = None):
        self.baselines = {**self.BASELINES}
        if custom_baselines:
            self.baselines.update(custom_baselines)
    
    def set_baseline(self, variable: PhysiologicalVariable, value: float):
        """Set a custom baseline for a variable."""
        self.baselines[variable] = value
    
    def get_drug_effects(self, drug_name: str) -> List[DrugEffect]:
        """Get all physiological effects for a drug."""
        drug_lower = drug_name.lower()
        
        if drug_lower not in DRUG_PHYSIOLOGICAL_EFFECTS:
            return []
        
        return [
            DrugEffect(
                drug=drug_name,
                variable=effect["variable"],
                delta=effect["delta"],
                mechanism=effect["mechanism"]
            )
            for effect in DRUG_PHYSIOLOGICAL_EFFECTS[drug_lower]
        ]
    
    def calculate_compound_effects(
        self,
        drugs: List[str]
    ) -> Dict[PhysiologicalVariable, CompoundedEffect]:
        """
        Calculate compounded effects of all drugs.
        
        Returns effect on each physiological variable.
        """
        # Collect all effects grouped by variable
        effects_by_variable: Dict[PhysiologicalVariable, List[DrugEffect]] = {}
        
        for drug in drugs:
            drug_effects = self.get_drug_effects(drug)
            for effect in drug_effects:
                if effect.variable not in effects_by_variable:
                    effects_by_variable[effect.variable] = []
                effects_by_variable[effect.variable].append(effect)
        
        # Calculate compounded effect for each variable
        results = {}
        for variable, effects in effects_by_variable.items():
            baseline = self.baselines.get(variable, 0)
            total_delta = sum(e.delta for e in effects)
            final_value = baseline + total_delta
            
            results[variable] = CompoundedEffect(
                variable=variable,
                baseline=baseline,
                total_delta=total_delta,
                final_value=final_value,
                contributing_drugs=effects
            )
        
        return results
    
    def calculate_risk_from_value(
        self,
        variable: PhysiologicalVariable,
        value: float
    ) -> Tuple[float, str, str]:
        """
        Calculate risk from final physiological value.
        
        Returns (risk_score, risk_direction, explanation)
        """
        from .continuous_physiology import sigmoid
        
        thresholds = self.RISK_THRESHOLDS.get(variable)
        if not thresholds:
            return 0.0, "unknown", "No threshold data"
        
        low = thresholds["low"]
        high = thresholds["high"]
        
        # Calculate distance from normal range
        if value < low:
            # Risk increases as value goes below low threshold
            distance = low - value
            risk = sigmoid(distance, midpoint=10, steepness=0.2)
            return risk, "low", f"{variable.value} below normal ({value:.1f} vs {low})"
        
        elif value > high:
            # Risk increases as value goes above high threshold
            distance = value - high
            risk = sigmoid(distance, midpoint=15, steepness=0.15)
            return risk, "high", f"{variable.value} above normal ({value:.1f} vs {high})"
        
        return 0.0, "normal", f"{variable.value} within normal range"
    
    def calculate_all_risks(
        self,
        drugs: List[str]
    ) -> Dict[str, Any]:
        """
        Calculate all risks from drug combination.
        
        Risks are derived from final physiological values.
        """
        # Get compounded effects
        effects = self.calculate_compound_effects(drugs)
        
        # Calculate risk for each affected variable
        risks = {}
        explanations = []
        
        for variable, effect in effects.items():
            risk_score, direction, explanation = self.calculate_risk_from_value(
                variable, effect.final_value
            )
            
            risks[variable.value] = {
                "final_value": effect.final_value,
                "risk_score": round(risk_score, 3),
                "direction": direction,
                "contributing_drugs": [e.drug for e in effect.contributing_drugs]
            }
            
            if risk_score > 0.1:
                explanations.append(explanation)
        
        # Calculate overall risk (max of individual risks)
        max_risk = max((r["risk_score"] for r in risks.values()), default=0)
        
        return {
            "drugs": drugs,
            "effects": {v.value: e.to_dict() for v, e in effects.items()},
            "risks": risks,
            "max_risk": round(max_risk, 3),
            "risk_explanations": explanations,
            "methodology": "Risk derived from final physiological values, not alert count"
        }
    
    def explain_bp_risk(self, drugs: List[str]) -> Dict[str, Any]:
        """
        Specific explanation of BP risk.
        
        Example from user: BP change = sum of all drug BP effects.
        Hypotension risk derived from final BP.
        """
        effects = self.calculate_compound_effects(drugs)
        
        sbp_effect = effects.get(PhysiologicalVariable.SYSTOLIC_BP)
        dbp_effect = effects.get(PhysiologicalVariable.DIASTOLIC_BP)
        
        baseline_sbp = self.baselines[PhysiologicalVariable.SYSTOLIC_BP]
        baseline_dbp = self.baselines[PhysiologicalVariable.DIASTOLIC_BP]
        
        # Sum all SBP effects
        total_sbp_delta = sbp_effect.total_delta if sbp_effect else 0
        total_dbp_delta = dbp_effect.total_delta if dbp_effect else 0
        
        final_sbp = baseline_sbp + total_sbp_delta
        final_dbp = baseline_dbp + total_dbp_delta
        
        # Risk from final BP (not alert count)
        hypotension_risk, _, _ = self.calculate_risk_from_value(
            PhysiologicalVariable.SYSTOLIC_BP, final_sbp
        )
        
        return {
            "baseline_bp": f"{baseline_sbp}/{baseline_dbp}",
            "total_sbp_change": total_sbp_delta,
            "total_dbp_change": total_dbp_delta,
            "final_bp": f"{final_sbp:.0f}/{final_dbp:.0f}",
            "hypotension_risk": round(hypotension_risk, 3),
            "contributors": [
                {"drug": e.drug, "sbp_delta": e.delta}
                for e in (sbp_effect.contributing_drugs if sbp_effect else [])
            ],
            "methodology": "BP change = sum of all drug BP effects; risk derived from final BP"
        }
