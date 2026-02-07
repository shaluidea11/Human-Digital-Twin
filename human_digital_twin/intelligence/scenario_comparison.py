"""
Scenario Comparison Engine.

Compares before/after simulation deltas.
Designed for demos and investor pitches.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum
from datetime import datetime


class ComparisonVerdict(str, Enum):
    """Overall comparison verdict."""
    IMPROVED = "improved"
    SIGNIFICANTLY_IMPROVED = "significantly_improved"
    NEUTRAL = "neutral"
    WORSENED = "worsened"
    SIGNIFICANTLY_WORSENED = "significantly_worsened"


@dataclass
class MetricDelta:
    """Change in a single metric."""
    metric_name: str
    before_value: float
    after_value: float
    delta: float
    delta_percent: float
    direction: str  # improved, worsened, unchanged
    significance: str  # high, medium, low
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "metric": self.metric_name,
            "before": round(self.before_value, 2),
            "after": round(self.after_value, 2),
            "delta": round(self.delta, 2),
            "delta_percent": f"{self.delta_percent:+.1f}%",
            "direction": self.direction,
            "significance": self.significance
        }


@dataclass
class ScenarioComparison:
    """Complete scenario comparison result."""
    scenario_before: str
    scenario_after: str
    comparison_timestamp: str
    
    # Deltas
    risk_delta: MetricDelta
    organ_deltas: Dict[str, MetricDelta]
    vital_deltas: Dict[str, MetricDelta]
    
    # Overall
    verdict: ComparisonVerdict
    verdict_explanation: str
    
    # For investors
    headline: str
    key_improvements: List[str]
    key_concerns: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "comparison": {
                "before": self.scenario_before,
                "after": self.scenario_after,
                "timestamp": self.comparison_timestamp
            },
            "verdict": {
                "result": self.verdict.value,
                "explanation": self.verdict_explanation,
                "headline": self.headline
            },
            "deltas": {
                "risk": self.risk_delta.to_dict(),
                "organs": {k: v.to_dict() for k, v in self.organ_deltas.items()},
                "vitals": {k: v.to_dict() for k, v in self.vital_deltas.items()}
            },
            "summary": {
                "improvements": self.key_improvements,
                "concerns": self.key_concerns
            }
        }


class ScenarioComparisonEngine:
    """
    Compares simulation scenarios.
    
    Use cases:
    - Before/after drug addition
    - Treatment plan comparison
    - Intervention impact analysis
    """
    
    # Thresholds for significance
    RISK_SIGNIFICANT_THRESHOLD = 0.1  # 10% change
    VITAL_SIGNIFICANT_THRESHOLD = 10  # 10 units
    ORGAN_SIGNIFICANT_THRESHOLD = 0.1  # 10% function change
    
    def __init__(self):
        pass
    
    def compare_scenarios(
        self,
        before_state: Dict[str, Any],
        after_state: Dict[str, Any],
        scenario_before: str = "Baseline",
        scenario_after: str = "Intervention"
    ) -> ScenarioComparison:
        """
        Compare two simulation states.
        
        Returns comprehensive delta analysis.
        """
        # Calculate risk delta
        risk_delta = self._calculate_risk_delta(before_state, after_state)
        
        # Calculate organ deltas
        organ_deltas = self._calculate_organ_deltas(before_state, after_state)
        
        # Calculate vital deltas
        vital_deltas = self._calculate_vital_deltas(before_state, after_state)
        
        # Determine overall verdict
        verdict, explanation = self._determine_verdict(risk_delta, organ_deltas, vital_deltas)
        
        # Generate investor narrative
        headline, improvements, concerns = self._generate_narrative(
            risk_delta, organ_deltas, vital_deltas
        )
        
        return ScenarioComparison(
            scenario_before=scenario_before,
            scenario_after=scenario_after,
            comparison_timestamp=datetime.utcnow().isoformat(),
            risk_delta=risk_delta,
            organ_deltas=organ_deltas,
            vital_deltas=vital_deltas,
            verdict=verdict,
            verdict_explanation=explanation,
            headline=headline,
            key_improvements=improvements,
            key_concerns=concerns
        )
    
    def _calculate_risk_delta(
        self,
        before: Dict[str, Any],
        after: Dict[str, Any]
    ) -> MetricDelta:
        """Calculate overall risk delta."""
        before_risk = before.get("overall_risk", before.get("risk_score", 0.5))
        after_risk = after.get("overall_risk", after.get("risk_score", 0.5))
        
        delta = after_risk - before_risk
        delta_percent = (delta / max(0.01, before_risk)) * 100
        
        # For risk, lower is better
        if delta < -self.RISK_SIGNIFICANT_THRESHOLD:
            direction = "improved"
            significance = "high"
        elif delta > self.RISK_SIGNIFICANT_THRESHOLD:
            direction = "worsened"
            significance = "high"
        elif abs(delta) > 0.05:
            direction = "improved" if delta < 0 else "worsened"
            significance = "medium"
        else:
            direction = "unchanged"
            significance = "low"
        
        return MetricDelta(
            metric_name="overall_risk",
            before_value=before_risk,
            after_value=after_risk,
            delta=delta,
            delta_percent=delta_percent,
            direction=direction,
            significance=significance
        )
    
    def _calculate_organ_deltas(
        self,
        before: Dict[str, Any],
        after: Dict[str, Any]
    ) -> Dict[str, MetricDelta]:
        """Calculate organ function deltas."""
        deltas = {}
        
        before_organs = before.get("organ_function", before.get("organ_states", {}))
        after_organs = after.get("organ_function", after.get("organ_states", {}))
        
        all_organs = set(before_organs.keys()) | set(after_organs.keys())
        
        for organ in all_organs:
            before_val = before_organs.get(organ, 1.0)
            after_val = after_organs.get(organ, 1.0)
            
            # Handle dict values
            if isinstance(before_val, dict):
                before_val = before_val.get("function_level", 1.0)
            if isinstance(after_val, dict):
                after_val = after_val.get("function_level", 1.0)
            
            delta = after_val - before_val
            delta_percent = (delta / max(0.01, before_val)) * 100
            
            # For organ function, higher is better
            if delta > self.ORGAN_SIGNIFICANT_THRESHOLD:
                direction = "improved"
            elif delta < -self.ORGAN_SIGNIFICANT_THRESHOLD:
                direction = "worsened"
            else:
                direction = "unchanged"
            
            significance = "high" if abs(delta) > 0.2 else "medium" if abs(delta) > 0.1 else "low"
            
            deltas[organ] = MetricDelta(
                metric_name=f"{organ}_function",
                before_value=before_val,
                after_value=after_val,
                delta=delta,
                delta_percent=delta_percent,
                direction=direction,
                significance=significance
            )
        
        return deltas
    
    def _calculate_vital_deltas(
        self,
        before: Dict[str, Any],
        after: Dict[str, Any]
    ) -> Dict[str, MetricDelta]:
        """Calculate vital sign deltas."""
        deltas = {}
        
        before_vitals = before.get("vitals", {})
        after_vitals = after.get("vitals", {})
        
        vital_metrics = {
            "systolic_bp": {"normal": 120, "direction": "lower_better_if_high"},
            "diastolic_bp": {"normal": 80, "direction": "lower_better_if_high"},
            "heart_rate": {"normal": 72, "direction": "closer_to_normal"},
            "glucose": {"normal": 100, "direction": "closer_to_normal"}
        }
        
        for vital, config in vital_metrics.items():
            before_val = before_vitals.get(vital, before.get(vital, config["normal"]))
            after_val = after_vitals.get(vital, after.get(vital, config["normal"]))
            
            delta = after_val - before_val
            delta_percent = (delta / max(1, before_val)) * 100
            
            # Determine direction based on metric type
            direction = self._evaluate_vital_direction(vital, before_val, after_val, config)
            significance = "high" if abs(delta) > 20 else "medium" if abs(delta) > 10 else "low"
            
            deltas[vital] = MetricDelta(
                metric_name=vital,
                before_value=before_val,
                after_value=after_val,
                delta=delta,
                delta_percent=delta_percent,
                direction=direction,
                significance=significance
            )
        
        return deltas
    
    def _evaluate_vital_direction(
        self,
        vital: str,
        before: float,
        after: float,
        config: Dict
    ) -> str:
        """Evaluate if vital sign change is improvement."""
        normal = config["normal"]
        
        before_dist = abs(before - normal)
        after_dist = abs(after - normal)
        
        if after_dist < before_dist - 5:
            return "improved"
        elif after_dist > before_dist + 5:
            return "worsened"
        return "unchanged"
    
    def _determine_verdict(
        self,
        risk_delta: MetricDelta,
        organ_deltas: Dict[str, MetricDelta],
        vital_deltas: Dict[str, MetricDelta]
    ) -> Tuple[ComparisonVerdict, str]:
        """Determine overall comparison verdict."""
        # Count improvements and worsening
        improvements = 0
        worsenings = 0
        
        if risk_delta.direction == "improved":
            improvements += 2 if risk_delta.significance == "high" else 1
        elif risk_delta.direction == "worsened":
            worsenings += 2 if risk_delta.significance == "high" else 1
        
        for delta in organ_deltas.values():
            if delta.direction == "improved":
                improvements += 1
            elif delta.direction == "worsened":
                worsenings += 1
        
        for delta in vital_deltas.values():
            if delta.direction == "improved":
                improvements += 1
            elif delta.direction == "worsened":
                worsenings += 1
        
        # Determine verdict
        net = improvements - worsenings
        
        if net >= 4:
            verdict = ComparisonVerdict.SIGNIFICANTLY_IMPROVED
            explanation = f"Strong improvement across {improvements} metrics"
        elif net >= 2:
            verdict = ComparisonVerdict.IMPROVED
            explanation = f"Overall improvement with {improvements} improved metrics"
        elif net <= -4:
            verdict = ComparisonVerdict.SIGNIFICANTLY_WORSENED
            explanation = f"Significant decline across {worsenings} metrics"
        elif net <= -2:
            verdict = ComparisonVerdict.WORSENED
            explanation = f"Overall decline with {worsenings} worsened metrics"
        else:
            verdict = ComparisonVerdict.NEUTRAL
            explanation = "Mixed results - benefits and trade-offs balanced"
        
        return verdict, explanation
    
    def _generate_narrative(
        self,
        risk_delta: MetricDelta,
        organ_deltas: Dict[str, MetricDelta],
        vital_deltas: Dict[str, MetricDelta]
    ) -> Tuple[str, List[str], List[str]]:
        """Generate investor-friendly narrative."""
        improvements = []
        concerns = []
        
        # Risk
        if risk_delta.direction == "improved":
            improvements.append(f"Overall risk reduced by {abs(risk_delta.delta_percent):.0f}%")
        elif risk_delta.direction == "worsened":
            concerns.append(f"Overall risk increased by {abs(risk_delta.delta_percent):.0f}%")
        
        # Organs
        for organ, delta in organ_deltas.items():
            if delta.direction == "improved" and delta.significance in ["high", "medium"]:
                improvements.append(f"{organ.replace('_', ' ').title()} function improved")
            elif delta.direction == "worsened" and delta.significance in ["high", "medium"]:
                concerns.append(f"{organ.replace('_', ' ').title()} function declined")
        
        # Vitals
        for vital, delta in vital_deltas.items():
            if delta.direction == "improved" and delta.significance in ["high", "medium"]:
                improvements.append(f"{vital.replace('_', ' ').title()} moved toward normal")
            elif delta.direction == "worsened" and delta.significance in ["high", "medium"]:
                concerns.append(f"{vital.replace('_', ' ').title()} moved away from normal")
        
        # Generate headline
        if len(improvements) > len(concerns):
            headline = f"Intervention shows net positive impact: {len(improvements)} improvements"
        elif len(concerns) > len(improvements):
            headline = f"Intervention shows net negative impact: {len(concerns)} concerns"
        else:
            headline = "Intervention shows mixed results - careful evaluation needed"
        
        return headline, improvements[:5], concerns[:5]
    
    def generate_demo_comparison(
        self,
        intervention_type: str = "add_beta_blocker"
    ) -> ScenarioComparison:
        """Generate demo comparison for investor presentations."""
        demos = {
            "add_beta_blocker": {
                "before": {
                    "overall_risk": 0.45,
                    "vitals": {"systolic_bp": 155, "heart_rate": 92},
                    "organ_function": {"heart": 0.75, "kidney": 0.85}
                },
                "after": {
                    "overall_risk": 0.28,
                    "vitals": {"systolic_bp": 128, "heart_rate": 68},
                    "organ_function": {"heart": 0.82, "kidney": 0.84}
                },
                "scenario_before": "Untreated hypertension",
                "scenario_after": "After metoprolol addition"
            },
            "remove_nsaid": {
                "before": {
                    "overall_risk": 0.52,
                    "vitals": {"systolic_bp": 145, "heart_rate": 78},
                    "organ_function": {"heart": 0.78, "kidney": 0.65, "gi": 0.70}
                },
                "after": {
                    "overall_risk": 0.35,
                    "vitals": {"systolic_bp": 140, "heart_rate": 76},
                    "organ_function": {"heart": 0.80, "kidney": 0.78, "gi": 0.88}
                },
                "scenario_before": "With chronic NSAID use",
                "scenario_after": "After NSAID discontinuation"
            }
        }
        
        demo = demos.get(intervention_type, demos["add_beta_blocker"])
        
        return self.compare_scenarios(
            demo["before"],
            demo["after"],
            demo["scenario_before"],
            demo["scenario_after"]
        )


# Global instance
comparison_engine = ScenarioComparisonEngine()
