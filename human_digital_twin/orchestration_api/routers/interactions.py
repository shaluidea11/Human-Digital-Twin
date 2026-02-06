"""
Interaction detection API endpoints.
"""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from human_digital_twin.shared.database import get_db
from human_digital_twin.data_ingestion import crud
from human_digital_twin.interaction_engine import InteractionDetector


router = APIRouter()
interaction_detector = InteractionDetector()


class InteractionCheckRequest(BaseModel):
    medications: List[str] = []
    foods: List[str] = []
    supplements: List[str] = []


@router.post("/check")
async def check_interactions(request: InteractionCheckRequest):
    """Check for drug-food-supplement interactions."""
    result = interaction_detector.check_all_interactions(
        medications=request.medications,
        foods=request.foods,
        supplements=request.supplements
    )
    return result


@router.post("/drug-drug")
async def check_drug_drug_interaction(
    drug1: str,
    drug2: str
):
    """Check for interaction between two drugs."""
    interaction = interaction_detector.check_drug_drug(drug1, drug2)
    
    if interaction:
        return {
            "has_interaction": True,
            "severity": interaction.severity.value,
            "description": interaction.description,
            "mechanism": interaction.mechanism,
            "recommendation": interaction.recommendation
        }
    return {"has_interaction": False}


@router.post("/drug-food")
async def check_drug_food_interaction(
    drug: str,
    food: str
):
    """Check for drug-food interaction."""
    interaction = interaction_detector.check_drug_food(drug, food)
    
    if interaction:
        return {
            "has_interaction": True,
            "severity": interaction.severity.value,
            "description": interaction.description,
            "mechanism": interaction.mechanism,
            "recommendation": interaction.recommendation
        }
    return {"has_interaction": False}


@router.get("/{patient_id}/check")
async def check_patient_interactions(
    patient_id: UUID,
    foods: List[str] = [],
    db: AsyncSession = Depends(get_db)
):
    """Check interactions for a patient based on their medications and supplements."""
    patient = await crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    # Get patient's medications
    medications = await crud.get_patient_medications(db, patient_id)
    medication_names = [m.name for m in medications]
    
    # Get patient's supplements
    supplements = await crud.get_patient_supplements(db, patient_id)
    supplement_names = [s.name for s in supplements]
    
    result = interaction_detector.check_all_interactions(
        medications=medication_names,
        foods=foods,
        supplements=supplement_names
    )
    
    result["patient_id"] = str(patient_id)
    result["patient_name"] = patient.full_name
    result["medications_checked"] = medication_names
    result["supplements_checked"] = supplement_names
    
    return result
