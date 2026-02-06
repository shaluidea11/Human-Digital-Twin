"""
Explanation Engine - Generates human-readable, clinically defensible explanations.

This module is critical for:
1. Investor presentations - Clear value propositions
2. Regulatory compliance - Explainable AI requirements
3. Clinical trust - Doctors need to understand recommendations
"""
from typing import Dict, Any, List, Optional
from datetime import datetime

from .twin_state import TwinState, RiskProfile, Interaction


class ExplanationEngine:
    """
    Generates human-readable explanations for all platform outputs.
    
    Every computation in the platform should have an explanation that:
    - Is understandable by non-technical stakeholders
    - Cites the relevant clinical factors
    - Provides actionable recommendations
    - Maintains clinical accuracy
    """
    
    def __init__(self):
        """Initialize the explanation engine."""
        self.risk_templates = {
            "low": "Based on your health profile, your {risk_name} risk is LOW ({probability:.0%}). {positive_factors}",
            "moderate": "Your {risk_name} risk is MODERATE ({probability:.0%}), primarily due to {key_factors}. Consider: {recommendations}",
            "high": "⚠️ Your {risk_name} risk is ELEVATED ({probability:.0%}). Key factors: {key_factors}. Recommended actions: {recommendations}",
            "critical": "🚨 CRITICAL: Your {risk_name} risk requires immediate attention ({probability:.0%}). {key_factors}. Seek medical consultation immediately."
        }
        
        self.interaction_templates = {
            "minor": "ℹ️ Minor interaction between {item1} and {item2}: {description}",
            "moderate": "⚠️ Moderate interaction: {item1} + {item2}. {mechanism}. Recommendation: {recommendation}",
            "major": "🚨 Major interaction: {item1} and {item2} should not be taken together. {mechanism}. {recommendation}",
            "contraindicated": "❌ CONTRAINDICATED: {item1} and {item2} must not be combined. {mechanism}. Consult your doctor immediately."
        }
    
    def explain_risk(self, risk: Dict[str, Any]) -> str:
        """
        Generate natural language explanation for a risk assessment.
        
        Args:
            risk: Risk assessment dictionary with type, level, probability, factors
            
        Returns:
            Human-readable explanation
        """
        risk_level = risk.get("risk_level", "unknown")
        template = self.risk_templates.get(risk_level, self.risk_templates["moderate"])
        
        factors = risk.get("factors", [])
        recommendations = risk.get("recommendations", [])
        
        key_factors = ", ".join(factors[:3]) if factors else "general health indicators"
        rec_text = "; ".join(recommendations[:2]) if recommendations else "maintain current lifestyle"
        
        # Find positive factors for low risk
        positive_factors = ""
        if risk_level == "low" and factors:
            positive_factors = f"Protective factors include: {', '.join(factors[:2])}"
        
        return template.format(
            risk_name=risk.get("display_name", risk.get("type", "Health")),
            probability=risk.get("probability", 0),
            key_factors=key_factors,
            recommendations=rec_text,
            positive_factors=positive_factors
        )
    
    def explain_interaction(self, interaction: Interaction) -> str:
        """
        Generate explanation for a detected interaction.
        
        Args:
            interaction: Interaction object
            
        Returns:
            Human-readable explanation with severity-appropriate formatting
        """
        severity = interaction.severity.lower() if isinstance(interaction.severity, str) else str(interaction.severity)
        template = self.interaction_templates.get(severity, self.interaction_templates["moderate"])
        
        return template.format(
            item1=interaction.item1,
            item2=interaction.item2,
            description=interaction.description,
            mechanism=interaction.mechanism,
            recommendation=interaction.recommendation
        )
    
    def generate_state_summary(self, state: TwinState) -> Dict[str, Any]:
        """
        Generate a comprehensive, investor/judge-ready summary of a TwinState.
        
        This summary is designed to be:
        - Understandable by non-medical professionals
        - Comprehensive yet concise
        - Actionable with clear next steps
        
        Args:
            state: Complete TwinState to summarize
            
        Returns:
            Structured summary with all key insights
        """
        summary = {
            "generated_at": datetime.utcnow().isoformat(),
            "patient_overview": {
                "name": f"{state.first_name} {state.last_name}",
                "age": state.age,
                "gender": state.gender
            },
            "health_score": None,
            "risk_summary": [],
            "interaction_alerts": [],
            "supplement_guidance": None,
            "next_steps": [],
            "narrative": ""
        }
        
        # Health Score
        if state.risk_profile:
            summary["health_score"] = {
                "score": state.risk_profile.overall_score,
                "interpretation": state.risk_profile.score_interpretation,
                "color": self._get_score_color(state.risk_profile.overall_score)
            }
            
            # Risk summaries
            for risk in state.risk_profile.risks:
                summary["risk_summary"].append({
                    "name": risk.display_name,
                    "level": risk.risk_level,
                    "probability": f"{risk.probability:.0%}",
                    "explanation": self.explain_risk({
                        "display_name": risk.display_name,
                        "risk_level": risk.risk_level,
                        "probability": risk.probability,
                        "factors": list(risk.factors),
                        "recommendations": list(risk.recommendations)
                    })
                })
            
            # Next steps from recommendations
            summary["next_steps"] = list(state.risk_profile.top_recommendations)[:5]
        
        # Interaction Alerts
        if state.active_interactions:
            for interaction in state.active_interactions:
                alert = {
                    "severity": interaction.severity,
                    "items": f"{interaction.item1} + {interaction.item2}",
                    "explanation": self.explain_interaction(interaction)
                }
                summary["interaction_alerts"].append(alert)
        
        # Supplement Guidance
        if state.supplement_schedule:
            summary["supplement_guidance"] = {
                "morning_routine": list(state.supplement_schedule.morning_empty) + 
                                   list(state.supplement_schedule.morning_with_breakfast),
                "afternoon": list(state.supplement_schedule.afternoon),
                "evening_routine": list(state.supplement_schedule.evening_with_dinner) + 
                                   list(state.supplement_schedule.bedtime),
                "warnings": list(state.supplement_schedule.warnings)
            }
        
        # Generate narrative
        summary["narrative"] = self._generate_narrative(state, summary)
        
        return summary
    
    def _get_score_color(self, score: int) -> str:
        """Get color coding for health score."""
        if score >= 85:
            return "green"
        elif score >= 70:
            return "lime"
        elif score >= 50:
            return "yellow"
        elif score >= 30:
            return "orange"
        else:
            return "red"
    
    def _generate_narrative(self, state: TwinState, summary: Dict[str, Any]) -> str:
        """Generate a cohesive narrative summary."""
        lines = []
        
        # Opening
        lines.append(f"Health Summary for {state.first_name} {state.last_name}")
        lines.append("=" * 50)
        lines.append("")
        
        # Health Score
        if summary["health_score"]:
            score = summary["health_score"]["score"]
            lines.append(f"Overall Health Score: {score}/100")
            lines.append(f"Assessment: {summary['health_score']['interpretation']}")
            lines.append("")
        
        # Major Risks
        high_risks = [r for r in summary["risk_summary"] if r["level"] in ("high", "critical")]
        if high_risks:
            lines.append("⚠️ PRIORITY ATTENTION AREAS:")
            for risk in high_risks:
                lines.append(f"  • {risk['name']} ({risk['probability']} risk)")
            lines.append("")
        
        # Critical Interactions
        major_interactions = [a for a in summary["interaction_alerts"] 
                            if a["severity"] in ("major", "contraindicated")]
        if major_interactions:
            lines.append("🚨 CRITICAL INTERACTIONS DETECTED:")
            for alert in major_interactions:
                lines.append(f"  • {alert['items']}: {alert['explanation']}")
            lines.append("")
        
        # Positive Notes
        low_risks = [r for r in summary["risk_summary"] if r["level"] == "low"]
        if low_risks:
            lines.append("✅ POSITIVE INDICATORS:")
            for risk in low_risks[:3]:
                lines.append(f"  • Low {risk['name'].lower()} risk")
            lines.append("")
        
        # Next Steps
        if summary["next_steps"]:
            lines.append("📋 RECOMMENDED ACTIONS:")
            for i, step in enumerate(summary["next_steps"][:5], 1):
                lines.append(f"  {i}. {step}")
            lines.append("")
        
        return "\n".join(lines)
    
    def explain_scenario_comparison(
        self,
        comparison: Dict[str, Any],
        scenario_name: str
    ) -> str:
        """
        Generate explanation for a scenario comparison (what-if analysis).
        
        Args:
            comparison: State comparison dictionary from SimulationEngine
            scenario_name: Human-readable scenario description
            
        Returns:
            Narrative explanation of scenario impact
        """
        lines = []
        lines.append(f"📊 Scenario Analysis: {scenario_name}")
        lines.append("=" * 50)
        lines.append("")
        
        # Time period
        days = comparison.get("time_delta_days", 0)
        if days > 0:
            lines.append(f"Projection Period: {days} days")
            lines.append("")
        
        # Health score impact
        if "health_score_delta" in comparison:
            delta = comparison["health_score_delta"]
            before = delta["before"]
            after = delta["after"]
            change = delta["delta"]
            
            if change > 0:
                lines.append(f"✅ Health Score IMPROVES: {before} → {after} (+{change} points)")
            elif change < 0:
                lines.append(f"⚠️ Health Score DECREASES: {before} → {after} ({change} points)")
            else:
                lines.append(f"➡️ Health Score UNCHANGED: {before}")
            lines.append("")
        
        # Risk changes
        if "risk_deltas" in comparison:
            improved = []
            worsened = []
            
            for risk_type, delta in comparison["risk_deltas"].items():
                if delta["delta"] < -0.02:  # More than 2% improvement
                    improved.append(f"{risk_type}: {delta['before']:.0%} → {delta['after']:.0%}")
                elif delta["delta"] > 0.02:  # More than 2% worsening
                    worsened.append(f"{risk_type}: {delta['before']:.0%} → {delta['after']:.0%}")
            
            if improved:
                lines.append("📈 RISK REDUCTIONS:")
                for item in improved:
                    lines.append(f"  • {item}")
                lines.append("")
            
            if worsened:
                lines.append("📉 INCREASED RISKS:")
                for item in worsened:
                    lines.append(f"  • {item}")
                lines.append("")
        
        # Medication changes
        if "medication_changes" in comparison:
            changes = comparison["medication_changes"]
            if changes.get("added"):
                lines.append(f"💊 Medications Added: {', '.join(changes['added'])}")
            if changes.get("removed"):
                lines.append(f"❌ Medications Removed: {', '.join(changes['removed'])}")
            lines.append("")
        
        # New interactions
        if "interaction_changes" in comparison:
            int_changes = comparison["interaction_changes"]
            if int_changes.get("new"):
                lines.append("⚠️ NEW INTERACTIONS TO MONITOR:")
                for interaction in int_changes["new"]:
                    lines.append(f"  • {interaction['item1']} + {interaction['item2']}: {interaction['description']}")
                lines.append("")
        
        return "\n".join(lines)
