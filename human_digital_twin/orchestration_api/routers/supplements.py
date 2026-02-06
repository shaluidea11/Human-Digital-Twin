"""
Supplement API endpoints.
"""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from human_digital_twin.shared.database import get_db
from human_digital_twin.data_ingestion import crud
from human_digital_twin.supplement_engine import SupplementDatabase, TimingOptimizer


router = APIRouter()
supplement_db = SupplementDatabase()
timing_optimizer = TimingOptimizer()


class ScheduleRequest(BaseModel):
    supplements: List[str]
    medications: List[str] = []
    wake_time: str = "07:00"
    bed_time: str = "22:00"


class SafetyCheckRequest(BaseModel):
    supplements: List[str]
    medications: List[str] = []


@router.get("/database")
async def list_supplements():
    """List all supplements in the database."""
    supplements = supplement_db.get_all_supplements()
    return {
        "count": len(supplements),
        "supplements": [
            {
                "key": key,
                "name": supp.name,
                "category": supp.category.value,
                "common_dosage": supp.common_dosage,
                "rda": supp.rda,
                "benefits": supp.benefits[:3]
            }
            for key, supp in supplement_db.supplements.items()
        ]
    }


@router.get("/info/{supplement_name}")
async def get_supplement_info(supplement_name: str):
    """Get detailed information about a supplement."""
    info = supplement_db.get_supplement(supplement_name)
    if not info:
        raise HTTPException(status_code=404, detail="Supplement not found")
    
    return {
        "name": info.name,
        "category": info.category.value,
        "common_dosage": info.common_dosage,
        "rda": info.rda,
        "upper_limit": info.upper_limit,
        "timing": [t.value for t in info.timing],
        "benefits": info.benefits,
        "absorption_enhancers": info.absorption_enhancers,
        "absorption_inhibitors": info.absorption_inhibitors,
        "interactions": info.interactions,
        "side_effects": info.side_effects,
        "contraindications": info.contraindications
    }


@router.post("/schedule")
async def create_schedule(request: ScheduleRequest):
    """Generate optimized supplement schedule."""
    schedule = timing_optimizer.optimize_schedule(
        supplements=request.supplements,
        medications=request.medications,
        wake_time=request.wake_time,
        bed_time=request.bed_time
    )
    return schedule


@router.post("/safety-check")
async def check_safety(request: SafetyCheckRequest):
    """Check supplement-medication and supplement-supplement safety."""
    safety = timing_optimizer.check_safety(
        supplements=request.supplements,
        medications=request.medications
    )
    return safety


@router.get("/{patient_id}/schedule")
async def get_patient_schedule(
    patient_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Generate personalized supplement schedule for a patient."""
    patient = await crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    # Get patient's supplements
    supplements = await crud.get_patient_supplements(db, patient_id)
    supplement_names = [s.name.lower().replace(" ", "_") for s in supplements]
    
    # Get patient's medications
    medications = await crud.get_patient_medications(db, patient_id)
    medication_names = [m.name for m in medications]
    
    if not supplement_names:
        return {"message": "No supplements found for patient", "schedule": None}
    
    schedule = timing_optimizer.optimize_schedule(
        supplements=supplement_names,
        medications=medication_names
    )
    
    schedule["patient_id"] = str(patient_id)
    schedule["patient_name"] = patient.full_name
    
    return schedule
