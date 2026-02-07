"""
Organ Visualization Service.

Powers the organ-level visual feedback UI.

Features:
- Color-coded organ stress
- Pulse/glow animations for alerts
- Contributing factor display
"""
from typing import Dict, List, Optional, Any
from datetime import datetime

from .models import (
    OrganVisualState, OrganStatus, Delta, TrendDirection,
    ConfidenceInfo, Explanation, create_confidence, create_delta
)


# Organ display metadata
ORGAN_CONFIG = {
    "heart": {
        "display_name": "Heart",
        "icon": "❤️",
        "healthy_color": "#22c55e",
        "stressed_color": "#eab308",
        "at_risk_color": "#f97316",
        "critical_color": "#ef4444"
    },
    "kidney": {
        "display_name": "Kidneys",
        "icon": "🫘",
        "healthy_color": "#22c55e",
        "stressed_color": "#eab308",
        "at_risk_color": "#f97316",
        "critical_color": "#ef4444"
    },
    "liver": {
        "display_name": "Liver",
        "icon": "🫁",
        "healthy_color": "#22c55e",
        "stressed_color": "#eab308",
        "at_risk_color": "#f97316",
        "critical_color": "#ef4444"
    },
    "brain": {
        "display_name": "Brain",
        "icon": "🧠",
        "healthy_color": "#22c55e",
        "stressed_color": "#eab308",
        "at_risk_color": "#f97316",
        "critical_color": "#ef4444"
    },
    "lungs": {
        "display_name": "Lungs",
        "icon": "🫁",
        "healthy_color": "#22c55e",
        "stressed_color": "#eab308",
        "at_risk_color": "#f97316",
        "critical_color": "#ef4444"
    }
}


class OrganVisualizationService:
    """
    Service for organ-level visual feedback.
    
    Provides all data needed for organ visualization.
    """
    
    def get_organ_states(
        self,
        simulation_result: Dict[str, Any],
        baseline_states: Optional[Dict[str, float]] = None
    ) -> Dict[str, Any]:
        """
        Get visual states for all organs.
        
        Args:
            simulation_result: Result from simulation
            baseline_states: Optional baseline for delta calculation
            
        Returns:
            Complete organ visualization data
        """
        final_state = simulation_result.get("final_state", {})
        organ_stress = final_state.get("organ_stress", {})
        organ_damage = final_state.get("organ_damage", {})
        
        # Default baseline if not provided
        if baseline_states is None:
            baseline_states = {k: 0.0 for k in organ_stress.keys()}
        
        organs = {}
        overall_risk = simulation_result.get("max_risk_score", 0)
        
        for organ_name in ORGAN_CONFIG.keys():
            stress = organ_stress.get(organ_name, 0)
            damage = organ_damage.get(organ_name, 0) if organ_damage else 0
            baseline = baseline_states.get(organ_name, 0)
            
            organ_state = self._create_organ_state(
                organ_name, stress, damage, baseline
            )
            organs[organ_name] = organ_state
        
        # Build response with required fields
        most_stressed = max(organs.values(), key=lambda o: o["metrics"]["stress_level"])
        
        return {
            "prediction_type": "organ_visualization",
            "timestamp": datetime.utcnow().isoformat(),
            
            # Required fields
            "current_state": {
                "overall_risk": overall_risk,
                "organs_at_risk": sum(1 for o in organs.values() if o["status"] in ["at_risk", "critical"]),
                "most_stressed_organ": most_stressed["organ_name"]
            },
            "future_state": {
                "projected_stress_trend": self._get_trend(organs),
                "recovery_expected": self._estimate_recovery(organs)
            },
            "delta": {
                "overall_stress": {
                    "value": sum(o["delta_from_baseline"]["value"] for o in organs.values()),
                    "direction": self._get_overall_direction(organs)
                }
            },
            "confidence": create_confidence(75).to_dict(),
            "explanation": {
                "headline": self._generate_organ_headline(organs),
                "detail": self._generate_organ_detail(organs),
                "factors": self._get_top_stressors(organs)
            },
            
            # Organ-specific data
            "organs": organs
        }
    
    def get_single_organ(
        self,
        organ_name: str,
        stress: float,
        damage: float = 0,
        baseline: float = 0,
        contributing_drugs: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Get visual state for a single organ."""
        organ_state = self._create_organ_state(
            organ_name, stress, damage, baseline, contributing_drugs
        )
        
        return {
            "prediction_type": "single_organ",
            "timestamp": datetime.utcnow().isoformat(),
            
            "current_state": {
                "stress_level": stress,
                "damage_level": damage
            },
            "future_state": {
                "projected_recovery": max(0, stress - 0.1) if stress > 0.3 else stress,
                "damage_trajectory": "stable" if damage < 0.2 else "accumulating"
            },
            "delta": {
                "from_baseline": create_delta(baseline, stress).to_dict()
            },
            "confidence": create_confidence(80).to_dict(),
            "explanation": organ_state["explanation"],
            
            "organ": organ_state
        }
    
    def _create_organ_state(
        self,
        organ_name: str,
        stress: float,
        damage: float,
        baseline: float,
        contributing_drugs: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Create visual state for an organ."""
        config = ORGAN_CONFIG.get(organ_name, ORGAN_CONFIG["heart"])
        
        # Determine status
        if stress >= 0.7 or damage >= 0.5:
            status = OrganStatus.CRITICAL
            color = config["critical_color"]
            pulse_rate = 2.0  # Fast pulse
        elif stress >= 0.5 or damage >= 0.3:
            status = OrganStatus.AT_RISK
            color = config["at_risk_color"]
            pulse_rate = 1.0
        elif stress >= 0.3 or damage >= 0.1:
            status = OrganStatus.STRESSED
            color = config["stressed_color"]
            pulse_rate = 0.5
        else:
            status = OrganStatus.HEALTHY
            color = config["healthy_color"]
            pulse_rate = 0
        
        # Calculate intensity (for glow effect)
        intensity = min(1.0, stress + damage * 0.5)
        
        # Calculate functional capacity
        functional_capacity = max(0, 1 - (stress * 0.3 + damage * 0.7))
        
        # Calculate delta
        delta = create_delta(baseline, stress)
        
        # Generate stressors
        stressors = contributing_drugs if contributing_drugs else []
        if stress > 0.3:
            stressors.append("Active medication effects")
        if damage > 0.2:
            stressors.append("Accumulated damage")
        
        # Generate explanation
        explanation = self._generate_organ_explanation(
            organ_name, status, stress, damage, stressors
        )
        
        return {
            "organ_name": organ_name,
            "display_name": config["display_name"],
            "icon": config["icon"],
            "status": status.value,
            "metrics": {
                "stress_level": round(stress, 3),
                "damage_level": round(damage, 3),
                "functional_capacity": round(functional_capacity, 3)
            },
            "visual": {
                "color": color,
                "intensity": round(intensity, 2),
                "pulse_rate": pulse_rate,
                "glow": stress > 0.5,
                "shake": status == OrganStatus.CRITICAL
            },
            "delta_from_baseline": delta.to_dict(),
            "stressors": stressors[:3],
            "confidence": create_confidence(78).to_dict(),
            "explanation": explanation.to_dict()
        }
    
    def _generate_organ_explanation(
        self,
        organ_name: str,
        status: OrganStatus,
        stress: float,
        damage: float,
        stressors: List[str]
    ) -> Explanation:
        """Generate explanation for organ state."""
        display_name = ORGAN_CONFIG.get(organ_name, {}).get("display_name", organ_name.title())
        
        if status == OrganStatus.CRITICAL:
            headline = f"⚠️ {display_name}: Critical stress level"
            detail = f"Stress at {stress:.0%}, damage at {damage:.0%}. Immediate attention may be needed."
            action = "Review medications affecting this organ"
        elif status == OrganStatus.AT_RISK:
            headline = f"🔶 {display_name}: Elevated risk"
            detail = f"Stress at {stress:.0%}. Monitoring recommended."
            action = "Consider dose adjustment"
        elif status == OrganStatus.STRESSED:
            headline = f"💛 {display_name}: Mild stress"
            detail = f"Some stress detected ({stress:.0%}), within manageable range."
            action = None
        else:
            headline = f"✅ {display_name}: Healthy"
            detail = "Organ function within normal parameters."
            action = None
        
        return Explanation(
            headline=headline,
            detail=detail,
            factors=stressors[:3],
            action=action
        )
    
    def _get_trend(self, organs: Dict[str, Dict]) -> str:
        """Get overall trend."""
        improving = sum(1 for o in organs.values() if o["delta_from_baseline"]["direction"] == "improving")
        worsening = sum(1 for o in organs.values() if o["delta_from_baseline"]["direction"] == "worsening")
        
        if improving > worsening:
            return "improving"
        elif worsening > improving:
            return "worsening"
        else:
            return "stable"
    
    def _estimate_recovery(self, organs: Dict[str, Dict]) -> str:
        """Estimate recovery time."""
        max_stress = max(o["metrics"]["stress_level"] for o in organs.values())
        
        if max_stress < 0.2:
            return "Not needed"
        elif max_stress < 0.4:
            return "24-48 hours"
        elif max_stress < 0.6:
            return "2-5 days"
        else:
            return "1+ weeks"
    
    def _get_overall_direction(self, organs: Dict[str, Dict]) -> str:
        """Get overall direction of change."""
        total_delta = sum(o["delta_from_baseline"]["value"] for o in organs.values())
        
        if total_delta < -0.1:
            return "improving"
        elif total_delta > 0.1:
            return "worsening"
        else:
            return "stable"
    
    def _generate_organ_headline(self, organs: Dict[str, Dict]) -> str:
        """Generate headline for all organs."""
        critical = [o for o in organs.values() if o["status"] == "critical"]
        at_risk = [o for o in organs.values() if o["status"] == "at_risk"]
        
        if critical:
            return f"⚠️ {len(critical)} organ(s) in critical state"
        elif at_risk:
            return f"🔶 {len(at_risk)} organ(s) at elevated risk"
        else:
            return "✅ All organs within normal parameters"
    
    def _generate_organ_detail(self, organs: Dict[str, Dict]) -> str:
        """Generate detail for all organs."""
        stressed = [
            o["display_name"] for o in organs.values()
            if o["metrics"]["stress_level"] > 0.3
        ]
        
        if stressed:
            return f"Elevated stress in: {', '.join(stressed)}"
        else:
            return "Organ function appears stable across all systems"
    
    def _get_top_stressors(self, organs: Dict[str, Dict]) -> List[str]:
        """Get top stressors across all organs."""
        all_stressors = []
        for organ in organs.values():
            all_stressors.extend(organ.get("stressors", []))
        
        # Deduplicate and return top 3
        seen = set()
        unique = []
        for s in all_stressors:
            if s not in seen:
                seen.add(s)
                unique.append(s)
        
        return unique[:3]
