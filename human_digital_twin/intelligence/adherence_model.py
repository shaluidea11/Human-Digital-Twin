"""
Adherence Modeling.

Simulates medication adherence patterns:
- Missed doses
- Partial compliance
- Time-of-day patterns

All outputs are investor-readable.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum
import math


class AdherencePattern(str, Enum):
    """Common adherence patterns."""
    PERFECT = "perfect"           # 100% compliance
    HIGH = "high"                  # 90%+ compliance
    MODERATE = "moderate"          # 70-90% compliance
    LOW = "low"                    # 50-70% compliance
    VERY_LOW = "very_low"          # < 50% compliance
    ERRATIC = "erratic"            # Unpredictable


@dataclass
class AdherenceProfile:
    """Patient adherence profile."""
    pattern: AdherencePattern
    compliance_percent: float
    typical_missed_per_week: float
    time_consistency_percent: float  # Takes meds at consistent times
    refill_consistency: float        # Gets refills on time
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "pattern": self.pattern.value,
            "compliance_percent": round(self.compliance_percent, 1),
            "typical_missed_per_week": round(self.typical_missed_per_week, 1),
            "time_consistency_percent": round(self.time_consistency_percent, 1),
            "refill_consistency": round(self.refill_consistency, 2)
        }


@dataclass
class AdherenceImpact:
    """Impact of adherence on clinical outcomes."""
    drug: str
    adherence_percent: float
    
    # Therapeutic impact
    avg_drug_level_percent: float  # Compared to perfect adherence
    time_below_therapeutic: float  # Hours below therapeutic level
    time_above_therapeutic: float  # Hours above (after catch-up)
    
    # Risk implications
    efficacy_reduction_percent: float
    risk_increase_factor: float
    
    # Explanation
    clinical_implication: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "drug": self.drug,
            "adherence_percent": round(self.adherence_percent, 1),
            "therapeutic_impact": {
                "avg_level_vs_perfect": f"{self.avg_drug_level_percent:.0f}%",
                "time_below_therapeutic_hours": round(self.time_below_therapeutic, 1),
                "efficacy_reduction": f"{self.efficacy_reduction_percent:.0f}%"
            },
            "risk": {
                "increase_factor": round(self.risk_increase_factor, 2),
                "implication": self.clinical_implication
            }
        }


class AdherenceModel:
    """
    Models medication adherence and its impact.
    
    Features:
    - Predict adherence patterns from patient factors
    - Simulate missed dose effects
    - Calculate risk from non-adherence
    """
    
    # Risk factors that reduce adherence
    ADHERENCE_RISK_FACTORS = {
        "polypharmacy": -15,        # >5 medications
        "complex_regimen": -20,     # Multiple daily doses
        "asymptomatic": -25,        # No symptoms (e.g., hypertension)
        "side_effects": -20,        # Experienced side effects
        "cost_barriers": -30,       # Financial constraints
        "cognitive_impairment": -25,
        "depression": -20,
        "no_caregiver": -10,
        "new_medication": -15       # First few months
    }
    
    # Protective factors
    ADHERENCE_PROTECTIVE_FACTORS = {
        "once_daily": 15,
        "pill_organizer": 10,
        "caregiver_support": 15,
        "reminder_system": 20,
        "understanding_importance": 15,
        "stable_routine": 10
    }
    
    def __init__(self):
        pass
    
    def predict_adherence(
        self,
        patient_factors: Dict[str, bool],
        protective_factors: Dict[str, bool] = None
    ) -> AdherenceProfile:
        """
        Predict adherence pattern from patient factors.
        """
        # Start with baseline
        baseline = 85.0
        
        # Apply risk factors
        for factor, impact in self.ADHERENCE_RISK_FACTORS.items():
            if patient_factors.get(factor, False):
                baseline += impact
        
        # Apply protective factors
        if protective_factors:
            for factor, impact in self.ADHERENCE_PROTECTIVE_FACTORS.items():
                if protective_factors.get(factor, False):
                    baseline += impact
        
        # Clamp to reasonable range
        compliance = max(20, min(100, baseline))
        
        # Determine pattern
        if compliance >= 95:
            pattern = AdherencePattern.PERFECT
        elif compliance >= 85:
            pattern = AdherencePattern.HIGH
        elif compliance >= 70:
            pattern = AdherencePattern.MODERATE
        elif compliance >= 50:
            pattern = AdherencePattern.LOW
        else:
            pattern = AdherencePattern.VERY_LOW
        
        # Calculate derived metrics
        doses_per_week = 7  # Assuming once daily
        missed_per_week = doses_per_week * (1 - compliance / 100)
        
        return AdherenceProfile(
            pattern=pattern,
            compliance_percent=compliance,
            typical_missed_per_week=missed_per_week,
            time_consistency_percent=compliance * 0.9,  # Time consistency tracks compliance
            refill_consistency=min(1.0, compliance / 85)
        )
    
    def calculate_impact(
        self,
        drug: str,
        adherence_percent: float,
        drug_half_life_hours: float = 12
    ) -> AdherenceImpact:
        """
        Calculate impact of adherence level on drug effectiveness.
        """
        # Perfect adherence baseline
        perfect_level = 100.0
        
        # Average drug level with missed doses
        # Simple model: level proportional to adherence
        avg_level = perfect_level * (adherence_percent / 100)
        
        # Time below therapeutic (assuming 80% is therapeutic threshold)
        if adherence_percent < 80:
            gap = 80 - adherence_percent
            time_below = gap / 100 * 24 * 7  # Hours per week below
        else:
            time_below = 0
        
        # Time above therapeutic (after catch-up doses)
        if adherence_percent < 90:
            time_above = (100 - adherence_percent) / 100 * 4  # Some overshoot
        else:
            time_above = 0
        
        # Efficacy reduction
        efficacy_reduction = max(0, 100 - adherence_percent)
        
        # Risk increase (non-linear)
        if adherence_percent >= 80:
            risk_factor = 1.0 + (100 - adherence_percent) / 100
        elif adherence_percent >= 50:
            risk_factor = 1.5 + (80 - adherence_percent) / 30
        else:
            risk_factor = 2.5 + (50 - adherence_percent) / 25
        
        # Clinical implication
        implication = self._get_clinical_implication(drug, adherence_percent)
        
        return AdherenceImpact(
            drug=drug,
            adherence_percent=adherence_percent,
            avg_drug_level_percent=avg_level,
            time_below_therapeutic=time_below,
            time_above_therapeutic=time_above,
            efficacy_reduction_percent=efficacy_reduction,
            risk_increase_factor=risk_factor,
            clinical_implication=implication
        )
    
    def _get_clinical_implication(self, drug: str, adherence: float) -> str:
        """Get clinical implication text."""
        drug_lower = drug.lower()
        
        if adherence >= 90:
            return "Good adherence - therapeutic goals likely achievable"
        
        # Drug-specific implications
        if "statin" in drug_lower or drug_lower in ["atorvastatin", "simvastatin"]:
            if adherence < 80:
                return "Poor statin adherence increases cardiovascular event risk by 25%"
        
        if "antihypertensive" in drug_lower or drug_lower in ["lisinopril", "amlodipine", "metoprolol"]:
            if adherence < 80:
                return "Inconsistent BP control increases stroke and MI risk"
        
        if "anticoagulant" in drug_lower or drug_lower in ["warfarin", "apixaban"]:
            if adherence < 90:
                return "CRITICAL: Poor anticoagulant adherence greatly increases stroke risk"
        
        if "insulin" in drug_lower or drug_lower in ["metformin", "glipizide"]:
            if adherence < 80:
                return "Poor glucose control accelerates microvascular complications"
        
        return f"Suboptimal adherence ({adherence:.0f}%) may reduce treatment effectiveness"
    
    def simulate_week(
        self,
        drugs: List[str],
        adherence_profile: AdherenceProfile,
        doses_per_day: Dict[str, int] = None
    ) -> Dict[str, Any]:
        """
        Simulate a week of adherence.
        
        Returns day-by-day adherence simulation.
        """
        if doses_per_day is None:
            doses_per_day = {drug: 1 for drug in drugs}
        
        # Simulate each day
        weekly_result = {
            "profile": adherence_profile.to_dict(),
            "drugs": {}
        }
        
        for drug in drugs:
            daily_doses = doses_per_day.get(drug, 1)
            total_doses = daily_doses * 7
            
            # Calculate expected missed based on pattern
            expected_taken = total_doses * (adherence_profile.compliance_percent / 100)
            
            # Simulate pattern
            if adherence_profile.pattern == AdherencePattern.ERRATIC:
                # Erratic: cluster missed doses
                missed_pattern = "Tends to miss multiple days in a row"
            else:
                missed_pattern = "Occasional single missed doses"
            
            weekly_result["drugs"][drug] = {
                "total_doses": total_doses,
                "expected_taken": round(expected_taken, 1),
                "expected_missed": round(total_doses - expected_taken, 1),
                "pattern": missed_pattern
            }
        
        return weekly_result
    
    def get_investor_summary(
        self,
        adherence_profile: AdherenceProfile
    ) -> Dict[str, Any]:
        """Get investor-readable adherence summary."""
        return {
            "headline": f"Patient adherence: {adherence_profile.pattern.value} ({adherence_profile.compliance_percent:.0f}%)",
            "impact": {
                "treatment_effectiveness": f"{adherence_profile.compliance_percent:.0f}% of optimal",
                "risk_implication": self._get_risk_narrative(adherence_profile)
            },
            "recommendation": self._get_intervention_recommendation(adherence_profile)
        }
    
    def _get_risk_narrative(self, profile: AdherenceProfile) -> str:
        if profile.compliance_percent >= 90:
            return "Low risk - adherence supports treatment goals"
        elif profile.compliance_percent >= 70:
            return "Moderate risk - some benefit reduction expected"
        else:
            return "High risk - significant outcome degradation likely"
    
    def _get_intervention_recommendation(self, profile: AdherenceProfile) -> str:
        if profile.compliance_percent >= 90:
            return "Continue current support"
        elif profile.compliance_percent >= 70:
            return "Consider reminder system or pill organizer"
        else:
            return "Recommend adherence intervention program"


# Global instance
adherence_model = AdherenceModel()
