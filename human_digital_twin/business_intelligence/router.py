"""
Business Intelligence API Router.

Exposes business-facing intelligence endpoints:
- Confidence scoring
- Adherence modeling
- Outcome predictions
- Narrative generation
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any

from .confidence import ConfidenceCalculator, attach_confidence
from .adherence import AdherenceSimulator, AdherenceProfile
from .outcomes import OutcomePredictor, CostLens
from .narratives import NarrativeGenerator, Audience

router = APIRouter(prefix="/business_intelligence", tags=["Business Intelligence"])


# ============================================================================
# Request/Response Models
# ============================================================================

class ConfidenceRequest(BaseModel):
    """Request for confidence calculation."""
    patient_data: Dict[str, Any]
    prediction_type: str = "risk"
    model_uncertainty: Optional[float] = None
    rare_factors: Optional[List[str]] = None


class AdherenceProfileRequest(BaseModel):
    """Request for adherence profile estimation."""
    patient_age: float
    conditions: List[str]
    num_medications: int
    dosing_frequency: str = "once_daily"
    has_reminders: bool = False
    has_caregiver: bool = False


class AdherenceSimulationRequest(BaseModel):
    """Request for adherence simulation."""
    drugs: List[Dict[str, Any]]  # [{drug_name, dose_mg, frequency_hours}]
    duration_hours: float = 168  # 1 week
    adherence_rate: float = 0.8


class OutcomePredictionRequest(BaseModel):
    """Request for outcome prediction."""
    patient_age: float
    conditions: List[str]
    medications: List[Dict[str, Any]]
    recent_hospitalization: bool = False
    recent_ed_visit: bool = False
    adherence_rate: float = 0.8
    egfr: Optional[float] = None
    risk_score: Optional[float] = None


class NarrativeRequest(BaseModel):
    """Request for narrative generation."""
    simulation_result: Dict[str, Any]
    audience: str = "doctor"
    patient_context: Optional[Dict[str, Any]] = None


# ============================================================================
# Endpoints
# ============================================================================

@router.post("/confidence")
async def calculate_confidence(request: ConfidenceRequest) -> Dict[str, Any]:
    """
    Calculate confidence score for a prediction.
    
    Returns confidence %, data completeness, and uncertainty sources.
    """
    calculator = ConfidenceCalculator()
    result = calculator.calculate_confidence(
        patient_data=request.patient_data,
        prediction_type=request.prediction_type,
        model_uncertainty=request.model_uncertainty,
        rare_factors=request.rare_factors
    )
    return result.to_dict()


@router.post("/adherence/profile")
async def estimate_adherence_profile(request: AdherenceProfileRequest) -> Dict[str, Any]:
    """
    Estimate a patient's likely adherence profile.
    
    Based on demographic and clinical factors.
    """
    simulator = AdherenceSimulator()
    profile = simulator.estimate_adherence_profile(
        patient_age=request.patient_age,
        conditions=request.conditions,
        num_medications=request.num_medications,
        dosing_frequency=request.dosing_frequency,
        has_reminders=request.has_reminders,
        has_caregiver=request.has_caregiver
    )
    return {
        "adherence_rate": round(profile.overall_adherence_rate * 100, 1),
        "adherence_level": profile.adherence_level.value,
        "factors": {
            "dose_timing_variation_hours": profile.dose_timing_variation,
            "weekend_penalty": profile.weekend_penalty,
            "reminder_bonus": profile.reminder_system_bonus,
            "caregiver_bonus": profile.caregiver_support_bonus
        }
    }


@router.post("/adherence/simulate")
async def simulate_adherence(request: AdherenceSimulationRequest) -> Dict[str, Any]:
    """
    Simulate medication adherence patterns.
    
    Returns events timeline and pharmacokinetic impact.
    """
    simulator = AdherenceSimulator()
    profile = AdherenceProfile(overall_adherence_rate=request.adherence_rate)
    
    result = simulator.simulate_adherence(
        profile=profile,
        drugs=request.drugs,
        duration_hours=request.duration_hours
    )
    return result.to_dict()


@router.post("/adherence/compare")
async def compare_adherence_scenarios(
    drugs: List[Dict[str, Any]],
    duration_hours: float = 168
) -> Dict[str, Any]:
    """
    Compare multiple adherence scenarios.
    
    Shows impact of perfect vs poor adherence.
    """
    simulator = AdherenceSimulator()
    results = simulator.compare_adherence_scenarios(
        drugs=drugs,
        duration_hours=duration_hours
    )
    return {
        name: result.to_dict()
        for name, result in results.items()
    }


@router.post("/outcomes/predict")
async def predict_outcomes(request: OutcomePredictionRequest) -> Dict[str, Any]:
    """
    Predict health outcomes and costs.
    
    Returns hospitalization risk, costs, and recommendations.
    """
    predictor = OutcomePredictor()
    report = predictor.predict_outcomes(
        patient_age=request.patient_age,
        conditions=request.conditions,
        medications=request.medications,
        recent_hospitalization=request.recent_hospitalization,
        recent_ed_visit=request.recent_ed_visit,
        adherence_rate=request.adherence_rate,
        egfr=request.egfr,
        risk_score=request.risk_score
    )
    return report.to_dict()


@router.post("/outcomes/payer_view")
async def get_payer_view(request: OutcomePredictionRequest) -> Dict[str, Any]:
    """
    Get outcome predictions formatted for payers.
    
    Emphasizes costs and ROI potential.
    """
    predictor = OutcomePredictor()
    report = predictor.predict_outcomes(
        patient_age=request.patient_age,
        conditions=request.conditions,
        medications=request.medications,
        recent_hospitalization=request.recent_hospitalization,
        recent_ed_visit=request.recent_ed_visit,
        adherence_rate=request.adherence_rate,
        egfr=request.egfr,
        risk_score=request.risk_score
    )
    lens = CostLens()
    return lens.payer_view(report)


@router.post("/narrative")
async def generate_narrative(request: NarrativeRequest) -> Dict[str, Any]:
    """
    Generate audience-appropriate explanation.
    
    Same data, different language for different stakeholders.
    """
    generator = NarrativeGenerator()
    
    try:
        audience = Audience(request.audience.lower())
    except ValueError:
        raise HTTPException(400, f"Invalid audience. Valid: {[a.value for a in Audience]}")
    
    narrative = generator.generate_narrative(
        simulation_result=request.simulation_result,
        audience=audience,
        patient_context=request.patient_context
    )
    return narrative.to_dict()


@router.post("/narrative/all")
async def generate_all_narratives(request: NarrativeRequest) -> Dict[str, Any]:
    """
    Generate narratives for all audiences.
    
    Returns doctor, investor, patient, payer, and researcher versions.
    """
    generator = NarrativeGenerator()
    narratives = generator.generate_all_narratives(
        simulation_result=request.simulation_result,
        patient_context=request.patient_context
    )
    return {
        name: narrative.to_dict()
        for name, narrative in narratives.items()
    }


@router.get("/audiences")
async def list_audiences() -> Dict[str, Any]:
    """List available narrative audiences."""
    return {
        "audiences": [
            {"id": a.value, "description": f"{a.value.title()} audience"}
            for a in Audience
        ]
    }
