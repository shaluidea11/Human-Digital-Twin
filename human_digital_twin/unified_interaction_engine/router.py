"""
Unified Interaction Engine - API Router.

Exposes UIE capabilities via REST endpoints.
"""
from datetime import datetime
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
import logging

from .event_processor import EventProcessor
from .schemas import StateChangeEvent, EventType, EventSource, InteractionResult

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/uie", tags=["Unified Interaction Engine"])

# Singleton processor
_processor = None

def get_processor() -> EventProcessor:
    global _processor
    if _processor is None:
        _processor = EventProcessor()
    return _processor


# Request/Response Models
class NewDrugRequest(BaseModel):
    patient_id: str
    drug_name: str
    dose: str = ""
    frequency: str = ""
    source: str = "user_input"
    
class DoseChangeRequest(BaseModel):
    patient_id: str
    drug_name: str
    old_dose: str
    new_dose: str

class NewLabRequest(BaseModel):
    patient_id: str
    lab_name: str
    value: float
    unit: str = ""

class NewSupplementRequest(BaseModel):
    patient_id: str
    supplement_name: str
    dose: str = ""

class LifestyleChangeRequest(BaseModel):
    patient_id: str
    change_type: str
    details: Dict[str, Any] = Field(default_factory=dict)

class GenericEventRequest(BaseModel):
    event_type: str
    patient_id: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    source: str = "api"

class ComprehensiveAnalysisRequest(BaseModel):
    patient_id: str
    medications: List[str] = Field(default_factory=list)
    supplements: List[str] = Field(default_factory=list)
    conditions: List[str] = Field(default_factory=list)
    labs: Dict[str, float] = Field(default_factory=dict)
    lifestyle: Dict[str, Any] = Field(default_factory=dict)
    horizon_days: int = 90


# Endpoints
@router.post("/event", response_model=Dict[str, Any])
async def process_event(request: GenericEventRequest, background_tasks: BackgroundTasks):
    """Process any state change event through the UIE pipeline."""
    try:
        event = StateChangeEvent(
            event_type=EventType(request.event_type),
            patient_id=request.patient_id,
            payload=request.payload,
            source=EventSource(request.source)
        )
        processor = get_processor()
        result = await processor.process_event(event)
        return result.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Invalid event type: {e}")
    except Exception as e:
        logger.error(f"Event processing error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/drug/new", response_model=Dict[str, Any])
async def process_new_drug(request: NewDrugRequest):
    """Process a new drug being added."""
    event = StateChangeEvent(
        event_type=EventType.NEW_DRUG,
        patient_id=request.patient_id,
        payload={
            "drug_name": request.drug_name,
            "dose": request.dose,
            "frequency": request.frequency
        },
        source=EventSource(request.source)
    )
    processor = get_processor()
    result = await processor.process_event(event)
    return result.to_dict()


@router.post("/drug/dose-change", response_model=Dict[str, Any])
async def process_dose_change(request: DoseChangeRequest):
    """Process a dose change for existing medication."""
    event = StateChangeEvent(
        event_type=EventType.DOSE_CHANGE,
        patient_id=request.patient_id,
        payload={
            "drug_name": request.drug_name,
            "old_dose": request.old_dose,
            "new_dose": request.new_dose
        },
        source=EventSource.USER_INPUT
    )
    processor = get_processor()
    result = await processor.process_event(event)
    return result.to_dict()


@router.post("/lab/new", response_model=Dict[str, Any])
async def process_new_lab(request: NewLabRequest):
    """Process a new lab result."""
    event = StateChangeEvent(
        event_type=EventType.NEW_LAB,
        patient_id=request.patient_id,
        payload={
            "lab_name": request.lab_name,
            "value": request.value,
            "unit": request.unit
        },
        source=EventSource.EHR
    )
    processor = get_processor()
    result = await processor.process_event(event)
    return result.to_dict()


@router.post("/supplement/new", response_model=Dict[str, Any])
async def process_new_supplement(request: NewSupplementRequest):
    """Process a new supplement being added."""
    event = StateChangeEvent(
        event_type=EventType.NEW_SUPPLEMENT,
        patient_id=request.patient_id,
        payload={
            "supplement_name": request.supplement_name,
            "dose": request.dose
        },
        source=EventSource.SELF_PRESCRIBED
    )
    processor = get_processor()
    result = await processor.process_event(event)
    return result.to_dict()


@router.post("/lifestyle/change", response_model=Dict[str, Any])
async def process_lifestyle_change(request: LifestyleChangeRequest):
    """Process a lifestyle change event."""
    event = StateChangeEvent(
        event_type=EventType.LIFESTYLE_CHANGE,
        patient_id=request.patient_id,
        payload={
            "change_type": request.change_type,
            "details": request.details
        },
        source=EventSource.USER_INPUT
    )
    processor = get_processor()
    result = await processor.process_event(event)
    return result.to_dict()


@router.post("/analyze/comprehensive", response_model=Dict[str, Any])
async def comprehensive_analysis(request: ComprehensiveAnalysisRequest):
    """
    Run comprehensive 8-category analysis without triggering state change.
    Useful for "what-if" scenarios.
    """
    try:
        from .interaction_analyzer import InteractionAnalyzer
        from .effect_computer import EffectComputer
        
        analyzer = InteractionAnalyzer()
        computer = EffectComputer()
        
        # Run analysis
        interactions = await analyzer.analyze_comprehensive(
            medications=request.medications,
            supplements=request.supplements,
            conditions=request.conditions,
            labs=request.labs,
            lifestyle=request.lifestyle
        )
        
        # Compute effects
        effects = await computer.compute_effects(
            current_state=None,  # No state for what-if
            interactions=interactions,
            horizon_days=request.horizon_days
        )
        
        return {
            "patient_id": request.patient_id,
            "analyzed_at": datetime.utcnow().isoformat(),
            "interactions": [i.to_dict() for i in interactions],
            "effects": effects.to_dict(),
            "summary": {
                "total_interactions": len(interactions),
                "critical": len([i for i in interactions if i.severity.value in ["critical", "contraindicated"]]),
                "major": len([i for i in interactions if i.severity.value == "major"]),
                "immediate_concerns": effects.immediate_concerns,
                "monitoring_recommendations": effects.monitoring_recommendations
            }
        }
    except Exception as e:
        logger.error(f"Comprehensive analysis error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/simulate/intervention", response_model=Dict[str, Any])
async def simulate_intervention(request: NewDrugRequest):
    """
    Simulate adding a drug without actually changing state.
    Returns projected interactions and effects.
    """
    try:
        from .interaction_analyzer import InteractionAnalyzer
        from .effect_computer import EffectComputer
        
        analyzer = InteractionAnalyzer()
        computer = EffectComputer()
        
        # Simulate adding the new drug
        interactions = await analyzer.analyze_comprehensive(
            medications=[request.drug_name],
            supplements=[],
            conditions=[],
            labs={},
            lifestyle={},
            focus_drug=request.drug_name
        )
        
        effects = await computer.compute_effects(
            current_state=None,
            interactions=interactions,
            horizon_days=90,
            new_drug=request.drug_name
        )
        
        is_blocked = any(i.severity.value == "contraindicated" for i in interactions)
        
        return {
            "patient_id": request.patient_id,
            "simulated_drug": request.drug_name,
            "is_blocked": is_blocked,
            "interactions": [i.to_dict() for i in interactions],
            "effects": effects.to_dict(),
            "recommendation": "Review before proceeding" if len(interactions) > 0 else "Safe to proceed"
        }
    except Exception as e:
        logger.error(f"Simulation error: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "Unified Interaction Engine",
        "timestamp": datetime.utcnow().isoformat()
    }
