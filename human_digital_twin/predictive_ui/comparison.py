"""
Comparison Service.

Powers Before vs After UI.

Features:
- Compare baseline vs intervention
- Show risk deltas clearly
- Highlight improvements/warnings
"""
from typing import Dict, List, Optional, Any
from datetime import datetime

from .models import (
    ComparisonResult, Delta, RiskLevel, TrendDirection,
    ConfidenceInfo, Explanation, create_confidence, create_delta
)


class ComparisonService:
    """
    Service for before/after comparisons.
    
    Shows clear impact of interventions.
    """
    
    def compare_scenarios(
        self,
        baseline_result: Dict[str, Any],
        intervention_result: Dict[str, Any],
        scenario_name: str = "Intervention Comparison"
    ) -> Dict[str, Any]:
        """
        Compare two simulation results.
        
        Args:
            baseline_result: Original/before simulation
            intervention_result: Modified/after simulation
            scenario_name: Description of the comparison
            
        Returns:
            Comparison with all required fields
        """
        # Extract key metrics
        before_risk = baseline_result.get("max_risk_score", 0)
        after_risk = intervention_result.get("max_risk_score", 0)
        
        before_final = baseline_result.get("final_state", {})
        after_final = intervention_result.get("final_state", {})
        
        # Calculate risk delta
        risk_delta = create_delta(before_risk, after_risk)
        
        # Calculate vital deltas
        vital_deltas = self._calculate_vital_deltas(
            before_final.get("vitals", {}),
            after_final.get("vitals", {})
        )
        
        # Calculate organ deltas
        organ_deltas = self._calculate_organ_deltas(
            before_final.get("organ_stress", {}),
            after_final.get("organ_stress", {})
        )
        
        # Overall assessment
        is_improvement = after_risk < before_risk
        improvement_score = (before_risk - after_risk) / max(before_risk, 0.01)
        improvement_score = max(-1, min(1, improvement_score))
        
        # Generate explanation
        explanation = self._generate_comparison_explanation(
            before_risk, after_risk, is_improvement, vital_deltas
        )
        
        # Determine risk levels
        before_level = self._risk_to_level(before_risk)
        after_level = self._risk_to_level(after_risk)
        
        # Build response with required fields
        return {
            "prediction_type": "before_after_comparison",
            "timestamp": datetime.utcnow().isoformat(),
            "scenario_name": scenario_name,
            
            # Required fields
            "current_state": {
                "label": "Before",
                "risk_score": round(before_risk, 3),
                "risk_level": before_level.value,
                "vitals": before_final.get("vitals", {}),
                "critical_events": len(baseline_result.get("critical_events", []))
            },
            "future_state": {
                "label": "After",
                "risk_score": round(after_risk, 3),
                "risk_level": after_level.value,
                "vitals": after_final.get("vitals", {}),
                "critical_events": len(intervention_result.get("critical_events", []))
            },
            "delta": {
                "risk": risk_delta.to_dict(),
                "vitals": {k: v.to_dict() for k, v in vital_deltas.items()},
                "organs": {k: v.to_dict() for k, v in organ_deltas.items()}
            },
            "confidence": create_confidence(78).to_dict(),
            "explanation": explanation.to_dict(),
            
            # Assessment
            "assessment": {
                "is_improvement": is_improvement,
                "improvement_score": round(improvement_score, 2),
                "verdict": self._get_verdict(is_improvement, improvement_score),
                "recommendation": self._get_recommendation(is_improvement, improvement_score)
            }
        }
    
    def compare_drug_addition(
        self,
        baseline_result: Dict[str, Any],
        with_drug_result: Dict[str, Any],
        drug_name: str
    ) -> Dict[str, Any]:
        """Compare adding a drug."""
        result = self.compare_scenarios(
            baseline_result,
            with_drug_result,
            scenario_name=f"Adding {drug_name}"
        )
        result["intervention_type"] = "add_drug"
        result["intervention_detail"] = drug_name
        return result
    
    def compare_drug_removal(
        self,
        baseline_result: Dict[str, Any],
        without_drug_result: Dict[str, Any],
        drug_name: str
    ) -> Dict[str, Any]:
        """Compare removing a drug."""
        result = self.compare_scenarios(
            baseline_result,
            without_drug_result,
            scenario_name=f"Removing {drug_name}"
        )
        result["intervention_type"] = "remove_drug"
        result["intervention_detail"] = drug_name
        return result
    
    def compare_dose_change(
        self,
        baseline_result: Dict[str, Any],
        modified_result: Dict[str, Any],
        drug_name: str,
        old_dose: float,
        new_dose: float
    ) -> Dict[str, Any]:
        """Compare changing a dose."""
        result = self.compare_scenarios(
            baseline_result,
            modified_result,
            scenario_name=f"{drug_name}: {old_dose}mg → {new_dose}mg"
        )
        result["intervention_type"] = "dose_change"
        result["intervention_detail"] = {
            "drug": drug_name,
            "old_dose": old_dose,
            "new_dose": new_dose
        }
        return result
    
    def _calculate_vital_deltas(
        self,
        before: Dict[str, float],
        after: Dict[str, float]
    ) -> Dict[str, Delta]:
        """Calculate deltas for all vitals."""
        deltas = {}
        all_keys = set(before.keys()) | set(after.keys())
        
        for key in all_keys:
            before_val = before.get(key, 0)
            after_val = after.get(key, 0)
            deltas[key] = create_delta(before_val, after_val)
        
        return deltas
    
    def _calculate_organ_deltas(
        self,
        before: Dict[str, float],
        after: Dict[str, float]
    ) -> Dict[str, Delta]:
        """Calculate deltas for all organs."""
        return self._calculate_vital_deltas(before, after)  # Same logic
    
    def _risk_to_level(self, risk: float) -> RiskLevel:
        """Convert risk score to level."""
        if risk >= 0.7:
            return RiskLevel.CRITICAL
        elif risk >= 0.5:
            return RiskLevel.HIGH
        elif risk >= 0.3:
            return RiskLevel.MODERATE
        elif risk >= 0.1:
            return RiskLevel.LOW
        else:
            return RiskLevel.MINIMAL
    
    def _generate_comparison_explanation(
        self,
        before: float,
        after: float,
        is_improvement: bool,
        vital_deltas: Dict[str, Delta]
    ) -> Explanation:
        """Generate comparison explanation."""
        delta_pct = ((after - before) / max(before, 0.01)) * 100
        
        if is_improvement:
            headline = f"✅ Risk reduced by {abs(delta_pct):.0f}%"
            action = "This intervention shows positive impact"
        elif delta_pct > 20:
            headline = f"⚠️ Risk increased by {delta_pct:.0f}%"
            action = "Consider alternative approach"
        else:
            headline = "➖ Minimal impact on risk"
            action = "May not be clinically significant"
        
        # Find significant vital changes
        significant = [
            k for k, v in vital_deltas.items()
            if v.is_significant
        ]
        
        detail = (
            f"Risk changed from {before:.0%} to {after:.0%}. "
            f"{len(significant)} vital(s) showed significant change."
        )
        
        return Explanation(
            headline=headline,
            detail=detail,
            factors=significant[:3],
            action=action
        )
    
    def _get_verdict(self, is_improvement: bool, score: float) -> str:
        """Get verdict text."""
        if score > 0.3:
            return "SIGNIFICANT IMPROVEMENT"
        elif score > 0.1:
            return "MODERATE IMPROVEMENT"
        elif score > 0:
            return "SLIGHT IMPROVEMENT"
        elif score > -0.1:
            return "MINIMAL CHANGE"
        elif score > -0.3:
            return "SLIGHT WORSENING"
        else:
            return "SIGNIFICANT WORSENING"
    
    def _get_recommendation(self, is_improvement: bool, score: float) -> str:
        """Get recommendation."""
        if score > 0.2:
            return "Recommended: Strong positive impact"
        elif score > 0:
            return "Consider: Positive but marginal impact"
        elif score > -0.1:
            return "Neutral: No significant benefit or harm"
        else:
            return "Caution: May increase risk"
