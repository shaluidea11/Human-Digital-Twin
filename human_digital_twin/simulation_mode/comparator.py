"""
Baseline Comparator - Compare simulated state against baseline.
"""
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import logging

from .schemas import (
    RiskDelta, VitalsDelta, LabDelta,
    TimePointPrediction,
)

logger = logging.getLogger(__name__)


class BaselineComparator:
    """
    Compares simulated state against baseline to produce deltas.
    """
    
    def compare_states(
        self,
        baseline: Any,  # UnifiedDigitalTwinState
        simulated: Any  # UnifiedDigitalTwinState
    ) -> Dict[str, Any]:
        """
        Compare two states and produce all deltas.
        
        Returns dict with:
            - delta_organ_risk
            - delta_vitals
            - delta_labs
        """
        return {
            "delta_organ_risk": self._compare_risks(baseline, simulated),
            "delta_vitals": self._compare_vitals(baseline, simulated),
            "delta_labs": self._compare_labs(baseline, simulated),
        }
    
    def _compare_risks(
        self,
        baseline: Any,
        simulated: Any
    ) -> Dict[str, RiskDelta]:
        """Compare risk profiles between states."""
        deltas = {}
        
        # Get baseline risks
        baseline_risks = {}
        if baseline.risk_profile and hasattr(baseline.risk_profile, 'risks'):
            for risk in baseline.risk_profile.risks:
                baseline_risks[risk.risk_type] = risk.probability
        
        # Get simulated risks
        simulated_risks = {}
        if simulated.risk_profile and hasattr(simulated.risk_profile, 'risks'):
            for risk in simulated.risk_profile.risks:
                simulated_risks[risk.risk_type] = risk.probability
        
        # Compute deltas for all risks
        all_risk_types = set(baseline_risks.keys()) | set(simulated_risks.keys())
        for risk_type in all_risk_types:
            base_prob = baseline_risks.get(risk_type, 0.0)
            sim_prob = simulated_risks.get(risk_type, 0.0)
            
            deltas[risk_type] = RiskDelta(
                risk_type=risk_type,
                baseline_probability=base_prob,
                simulated_probability=sim_prob
            )
        
        # Also compare organ stress if available
        if hasattr(baseline, 'organ_stress') and hasattr(simulated, 'organ_stress'):
            organ_deltas = self._compare_organ_stress(baseline.organ_stress, simulated.organ_stress)
            deltas.update(organ_deltas)
        
        return deltas
    
    def _compare_organ_stress(
        self,
        baseline_stress: Any,
        simulated_stress: Any
    ) -> Dict[str, RiskDelta]:
        """Compare organ stress profiles."""
        deltas = {}
        
        if not baseline_stress or not simulated_stress:
            return deltas
        
        organs = ['liver', 'kidney', 'heart', 'pancreas', 'lungs', 'brain']
        
        for organ in organs:
            base_score = getattr(baseline_stress, organ, None)
            sim_score = getattr(simulated_stress, organ, None)
            
            if base_score and sim_score:
                deltas[f"{organ}_stress"] = RiskDelta(
                    risk_type=f"{organ}_stress",
                    baseline_probability=base_score.score if hasattr(base_score, 'score') else 0.0,
                    simulated_probability=sim_score.score if hasattr(sim_score, 'score') else 0.0
                )
        
        return deltas
    
    def _compare_vitals(
        self,
        baseline: Any,
        simulated: Any
    ) -> VitalsDelta:
        """Compare vitals between states."""
        baseline_vitals = baseline.vitals if hasattr(baseline, 'vitals') else None
        simulated_vitals = simulated.vitals if hasattr(simulated, 'vitals') else None
        
        def get_vital(vitals, attr):
            if vitals and hasattr(vitals, attr):
                return getattr(vitals, attr)
            return None
        
        return VitalsDelta(
            heart_rate=(
                get_vital(baseline_vitals, 'heart_rate'),
                get_vital(simulated_vitals, 'heart_rate')
            ),
            systolic_bp=(
                get_vital(baseline_vitals, 'systolic_bp'),
                get_vital(simulated_vitals, 'systolic_bp')
            ),
            diastolic_bp=(
                get_vital(baseline_vitals, 'diastolic_bp'),
                get_vital(simulated_vitals, 'diastolic_bp')
            ),
            weight_kg=(
                get_vital(baseline_vitals, 'weight_kg'),
                get_vital(simulated_vitals, 'weight_kg')
            ),
        )
    
    def _compare_labs(
        self,
        baseline: Any,
        simulated: Any
    ) -> Dict[str, LabDelta]:
        """Compare lab trends between states."""
        deltas = {}
        
        # Get lab trends from states
        baseline_labs = {}
        if hasattr(baseline, 'lab_trends'):
            for lt in baseline.lab_trends:
                baseline_labs[lt.lab_name] = lt
        
        simulated_labs = {}
        if hasattr(simulated, 'lab_trends'):
            for lt in simulated.lab_trends:
                simulated_labs[lt.lab_name] = lt
        
        # Compare all labs
        all_lab_names = set(baseline_labs.keys()) | set(simulated_labs.keys())
        
        for lab_name in all_lab_names:
            base_lab = baseline_labs.get(lab_name)
            sim_lab = simulated_labs.get(lab_name)
            
            deltas[lab_name] = LabDelta(
                lab_name=lab_name,
                unit=base_lab.unit if base_lab else (sim_lab.unit if sim_lab else ""),
                baseline_value=base_lab.current_value if base_lab else None,
                simulated_value=sim_lab.current_value if sim_lab else None,
                reference_low=base_lab.reference_low if base_lab else None,
                reference_high=base_lab.reference_high if base_lab else None,
            )
        
        return deltas
    
    def compare_trajectories(
        self,
        baseline_trajectory: List[TimePointPrediction],
        simulated_trajectory: List[TimePointPrediction]
    ) -> Dict[str, Any]:
        """
        Compare two trajectories to find divergence points.
        """
        comparison = {
            "divergence_points": [],
            "max_risk_divergence": 0.0,
            "convergence_day": None,
        }
        
        # Find matching time points
        baseline_by_day = {t.days_from_now: t for t in baseline_trajectory}
        simulated_by_day = {t.days_from_now: t for t in simulated_trajectory}
        
        for day in sorted(set(baseline_by_day.keys()) & set(simulated_by_day.keys())):
            base = baseline_by_day[day]
            sim = simulated_by_day[day]
            
            # Compare risks at this time point
            for risk_type in set(base.predicted_risks.keys()) | set(sim.predicted_risks.keys()):
                base_prob = base.predicted_risks.get(risk_type, 0.0)
                sim_prob = sim.predicted_risks.get(risk_type, 0.0)
                divergence = abs(sim_prob - base_prob)
                
                if divergence > comparison["max_risk_divergence"]:
                    comparison["max_risk_divergence"] = divergence
                
                if divergence > 0.05:  # 5% threshold
                    comparison["divergence_points"].append({
                        "day": day,
                        "risk_type": risk_type,
                        "baseline": base_prob,
                        "simulated": sim_prob,
                        "divergence": divergence,
                    })
        
        return comparison
