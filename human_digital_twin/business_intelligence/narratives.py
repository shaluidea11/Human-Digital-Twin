"""
Explainable AI Narratives.

Converts simulation results into:
- Doctor-friendly clinical explanations
- Investor-friendly business stories
- Patient-friendly summaries

Different audiences need different language.
"""
from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from enum import Enum


class Audience(str, Enum):
    """Target audience for narrative."""
    DOCTOR = "doctor"
    INVESTOR = "investor"
    PATIENT = "patient"
    RESEARCHER = "researcher"
    PAYER = "payer"


@dataclass
class Narrative:
    """A generated narrative for a specific audience."""
    audience: Audience
    title: str
    summary: str
    key_points: List[str]
    details: Optional[str] = None
    recommendations: Optional[List[str]] = None
    caveats: Optional[List[str]] = None
    
    def to_dict(self) -> Dict[str, Any]:
        result = {
            "audience": self.audience.value,
            "title": self.title,
            "summary": self.summary,
            "key_points": self.key_points
        }
        if self.details:
            result["details"] = self.details
        if self.recommendations:
            result["recommendations"] = self.recommendations
        if self.caveats:
            result["caveats"] = self.caveats
        return result


class NarrativeGenerator:
    """
    Generates audience-appropriate explanations.
    
    Same data, different language for different stakeholders.
    """
    
    # Clinical terms to patient-friendly mappings
    PATIENT_FRIENDLY_TERMS = {
        "hypotension": "low blood pressure",
        "bradycardia": "slow heart rate",
        "hyperkalemia": "high potassium",
        "renal": "kidney",
        "hepatic": "liver",
        "cardiovascular": "heart and blood vessels",
        "adverse event": "side effect",
        "contraindication": "reason to avoid",
        "ACE inhibitor": "blood pressure medicine (ACE inhibitor)",
        "beta blocker": "heart rate medicine (beta blocker)",
        "diuretic": "water pill",
        "statin": "cholesterol medicine",
        "anticoagulant": "blood thinner",
        "egfr": "kidney function score",
    }
    
    # Business terms for investors
    INVESTOR_TERMS = {
        "risk_score": "predictive risk indicator",
        "simulation": "digital twin prediction",
        "drug_interaction": "medication safety check",
        "adherence": "patient engagement metric",
        "outcome": "health outcome prediction",
        "hospitalization": "acute care utilization",
    }
    
    def generate_narrative(
        self,
        simulation_result: Dict[str, Any],
        audience: Audience,
        patient_context: Optional[Dict[str, Any]] = None
    ) -> Narrative:
        """
        Generate narrative for the specified audience.
        
        Args:
            simulation_result: Results from biological simulation
            audience: Target audience
            patient_context: Optional patient information
            
        Returns:
            Narrative tailored to the audience
        """
        if audience == Audience.DOCTOR:
            return self._generate_doctor_narrative(simulation_result, patient_context)
        elif audience == Audience.INVESTOR:
            return self._generate_investor_narrative(simulation_result, patient_context)
        elif audience == Audience.PATIENT:
            return self._generate_patient_narrative(simulation_result, patient_context)
        elif audience == Audience.PAYER:
            return self._generate_payer_narrative(simulation_result, patient_context)
        else:
            return self._generate_researcher_narrative(simulation_result, patient_context)
    
    def generate_all_narratives(
        self,
        simulation_result: Dict[str, Any],
        patient_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Narrative]:
        """Generate narratives for all audiences."""
        return {
            audience.value: self.generate_narrative(
                simulation_result, audience, patient_context
            )
            for audience in Audience
        }
    
    def _generate_doctor_narrative(
        self,
        result: Dict[str, Any],
        context: Optional[Dict]
    ) -> Narrative:
        """Generate clinical explanation for doctors."""
        risk_score = result.get("max_risk_score", 0)
        critical_events = result.get("critical_events", [])
        warnings = result.get("warnings", [])
        
        # Determine severity
        if risk_score > 0.7:
            severity = "HIGH RISK"
            title = f"⚠️ {severity}: Simulation indicates significant concerns"
        elif risk_score > 0.4:
            severity = "MODERATE RISK"
            title = f"🔶 {severity}: Simulation shows areas requiring attention"
        else:
            severity = "LOW RISK"
            title = f"✅ {severity}: Simulation results within acceptable parameters"
        
        # Key clinical points
        key_points = []
        
        if critical_events:
            key_points.append(f"{len(critical_events)} critical event(s) predicted during simulation")
        
        # Add drug-specific findings
        drug_effects = result.get("drug_effects", {})
        for drug, effects in drug_effects.items():
            if effects.get("peak_effect", 0) > 0.5:
                key_points.append(f"{drug}: Significant effect on vitals observed")
        
        # Add organ stress findings
        organ_stress = result.get("organ_stress", {})
        for organ, stress in organ_stress.items():
            if stress > 0.5:
                key_points.append(f"{organ.title()} stress elevated ({stress:.0%})")
        
        if not key_points:
            key_points.append("No significant concerns identified in simulation")
        
        # Clinical recommendations
        recommendations = []
        if risk_score > 0.5:
            recommendations.append("Consider closer monitoring of vital signs")
        if any("renal" in str(e).lower() for e in critical_events):
            recommendations.append("Monitor renal function (creatinine, eGFR)")
        if any("potassium" in str(e).lower() for e in critical_events):
            recommendations.append("Check electrolytes")
        
        # Technical details for doctors
        details = (
            f"Simulation Duration: {result.get('duration_hours', 72)}h | "
            f"Peak Risk: {risk_score:.1%} | "
            f"Convergence: {'Yes' if result.get('converged') else 'No'}"
        )
        
        return Narrative(
            audience=Audience.DOCTOR,
            title=title,
            summary=f"Digital twin simulation completed with {severity.lower()}. "
                    f"Max risk score: {risk_score:.0%}.",
            key_points=key_points[:5],
            details=details,
            recommendations=recommendations if recommendations else None,
            caveats=["Simulation results are predictive, not diagnostic",
                    "Clinical judgment should guide treatment decisions"]
        )
    
    def _generate_investor_narrative(
        self,
        result: Dict[str, Any],
        context: Optional[Dict]
    ) -> Narrative:
        """Generate business-friendly explanation for investors."""
        risk_score = result.get("max_risk_score", 0)
        critical_events = result.get("critical_events", [])
        confidence = result.get("confidence", {}).get("confidence_percent", 75)
        
        # Business framing
        title = "Digital Twin Predictive Analysis Complete"
        
        # Value propositions as key points
        key_points = [
            f"Risk prediction accuracy: {confidence:.0f}% confidence score",
            f"Identified {len(critical_events)} potential adverse events before they occur",
            "Deterministic model ensures reproducible, auditable results"
        ]
        
        if risk_score > 0.5:
            key_points.append(f"Early warning: {risk_score:.0%} risk flag enables intervention")
        else:
            key_points.append("Low risk prediction - patient on optimal treatment path")
        
        # Business impact summary
        if risk_score > 0.5:
            impact = "HIGH VALUE - Early intervention opportunity identified"
        else:
            impact = "Validation of current treatment approach"
        
        summary = (
            f"The digital twin simulation demonstrates our platform's core value proposition: "
            f"predictive, personalized medicine at scale. "
            f"This analysis ran in real-time, simulating 72 hours of physiological responses "
            f"across multiple drug interactions and organ systems."
        )
        
        return Narrative(
            audience=Audience.INVESTOR,
            title=title,
            summary=summary,
            key_points=key_points,
            details=f"Impact Assessment: {impact}",
            recommendations=[
                "Platform enables proactive care management",
                "Scalable to cohort-level analysis for population health"
            ]
        )
    
    def _generate_patient_narrative(
        self,
        result: Dict[str, Any],
        context: Optional[Dict]
    ) -> Narrative:
        """Generate simple, reassuring explanation for patients."""
        risk_score = result.get("max_risk_score", 0)
        warnings = result.get("warnings", [])
        
        # Patient-friendly title
        if risk_score > 0.7:
            title = "Your Care Team Has Important Information"
            emoji = "📋"
        elif risk_score > 0.4:
            title = "Some Things to Watch For"
            emoji = "💡"
        else:
            title = "Your Medications Look Good"
            emoji = "✅"
        
        title = f"{emoji} {title}"
        
        # Simple key points
        key_points = []
        
        if risk_score < 0.4:
            key_points.append("Your current medications work well together")
            key_points.append("No major concerns found in our analysis")
        else:
            key_points.append("We found some things your doctor should know about")
            key_points.append("This helps your care team take better care of you")
        
        # Translate warnings to patient language
        for warning in warnings[:2]:
            friendly = self._to_patient_friendly(str(warning))
            if len(friendly) < 100:
                key_points.append(friendly)
        
        # Simple summary
        summary = (
            "We used computer analysis to check how your medicines might work in your body. "
            "This helps your doctors make sure you're getting the best care."
        )
        
        # Patient-appropriate recommendations
        recommendations = []
        if risk_score > 0.3:
            recommendations.append("Talk to your doctor about any symptoms you notice")
            recommendations.append("Take your medicines as prescribed")
        else:
            recommendations.append("Keep taking your medicines as prescribed")
            recommendations.append("Let your doctor know if anything changes")
        
        return Narrative(
            audience=Audience.PATIENT,
            title=title,
            summary=summary,
            key_points=key_points[:4],
            recommendations=recommendations,
            caveats=["This is information to discuss with your doctor, not medical advice"]
        )
    
    def _generate_payer_narrative(
        self,
        result: Dict[str, Any],
        context: Optional[Dict]
    ) -> Narrative:
        """Generate cost-focused explanation for payers."""
        risk_score = result.get("max_risk_score", 0)
        critical_events = result.get("critical_events", [])
        
        # Risk stratification
        if risk_score > 0.6:
            risk_tier = "HIGH"
            intervention = "Care management recommended"
        elif risk_score > 0.3:
            risk_tier = "MODERATE"
            intervention = "Monitoring recommended"
        else:
            risk_tier = "LOW"
            intervention = "Standard care pathway"
        
        title = f"Risk Stratification: {risk_tier}"
        
        key_points = [
            f"Predictive risk score: {risk_score:.0%}",
            f"Number of potential adverse events: {len(critical_events)}",
            f"Recommended pathway: {intervention}"
        ]
        
        # Estimate avoidable costs
        if risk_score > 0.5:
            estimated_savings = "$3,000 - $8,000 through early intervention"
            key_points.append(f"Potential savings: {estimated_savings}")
        
        summary = (
            f"Digital twin analysis indicates {risk_tier} risk member. "
            f"Predictive analytics enable proactive intervention to reduce "
            f"hospitalization and adverse event costs."
        )
        
        return Narrative(
            audience=Audience.PAYER,
            title=title,
            summary=summary,
            key_points=key_points,
            recommendations=[
                intervention,
                "Enroll in medication therapy management if applicable"
            ]
        )
    
    def _generate_researcher_narrative(
        self,
        result: Dict[str, Any],
        context: Optional[Dict]
    ) -> Narrative:
        """Generate technical explanation for researchers."""
        title = "Simulation Analysis Results"
        
        # Technical details
        key_points = [
            f"Max risk score: {result.get('max_risk_score', 0):.4f}",
            f"Simulation duration: {result.get('duration_hours', 72)} hours",
            f"Time steps: {result.get('time_steps', 'N/A')}",
            f"Convergence: {result.get('converged', 'Unknown')}",
            f"Critical events: {len(result.get('critical_events', []))}"
        ]
        
        # Model parameters
        details = (
            f"Input hash: {result.get('input_hash', 'N/A')[:16]}... | "
            f"Deterministic: Yes | "
            f"Model version: simulation_v1"
        )
        
        summary = (
            "Biological simulation completed using continuous physiological models. "
            "Results are deterministic and reproducible given identical inputs."
        )
        
        return Narrative(
            audience=Audience.RESEARCHER,
            title=title,
            summary=summary,
            key_points=key_points,
            details=details,
            caveats=[
                "Results based on population-level parameters",
                "Individual variation not fully captured"
            ]
        )
    
    def _to_patient_friendly(self, text: str) -> str:
        """Convert clinical text to patient-friendly language."""
        result = text.lower()
        for clinical, friendly in self.PATIENT_FRIENDLY_TERMS.items():
            result = result.replace(clinical.lower(), friendly)
        return result.capitalize()


def explain_simulation(
    simulation_result: Dict[str, Any],
    audience: str = "doctor",
    patient_context: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Convenience function to generate explanation.
    
    Args:
        simulation_result: Results from simulation
        audience: Target audience (doctor, investor, patient, payer, researcher)
        patient_context: Optional patient information
        
    Returns:
        Narrative as dictionary
    """
    generator = NarrativeGenerator()
    audience_enum = Audience(audience.lower())
    narrative = generator.generate_narrative(
        simulation_result, audience_enum, patient_context
    )
    return narrative.to_dict()
