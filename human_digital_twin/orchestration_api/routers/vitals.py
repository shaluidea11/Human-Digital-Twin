"""
Vital signs API endpoints.
"""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from human_digital_twin.shared.database import get_db
from human_digital_twin.data_ingestion import crud, schemas


router = APIRouter()


@router.post("/{patient_id}", response_model=schemas.VitalSignResponse, status_code=status.HTTP_201_CREATED)
async def record_vital(
    patient_id: UUID,
    vital_data: schemas.VitalSignCreate,
    db: AsyncSession = Depends(get_db)
):
    """Record a vital sign for a patient."""
    patient = await crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    vital = await crud.create_vital_sign(db, patient_id, vital_data)
    return vital


@router.post("/{patient_id}/batch", response_model=List[schemas.VitalSignResponse], status_code=status.HTTP_201_CREATED)
async def record_vitals_batch(
    patient_id: UUID,
    vitals_data: schemas.VitalSignBatchCreate,
    db: AsyncSession = Depends(get_db)
):
    """Record multiple vital signs at once (from wearables)."""
    patient = await crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    vitals = await crud.create_vital_signs_batch(db, patient_id, vitals_data.vitals)
    return vitals


@router.get("/{patient_id}", response_model=List[schemas.VitalSignResponse])
async def get_vitals(
    patient_id: UUID,
    hours: int = 24,
    db: AsyncSession = Depends(get_db)
):
    """Get recent vital signs for a patient."""
    vitals = await crud.get_patient_vitals(db, patient_id, hours=hours)
    return vitals


@router.get("/{patient_id}/latest")
async def get_latest_vitals(
    patient_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get the latest value for each vital type."""
    from human_digital_twin.shared.models import VitalType
    from sqlalchemy import select, func
    from human_digital_twin.shared.models import VitalSign
    
    # Get latest vital for each type
    latest_vitals = {}
    for vital_type in VitalType:
        result = await db.execute(
            select(VitalSign)
            .where(VitalSign.patient_id == patient_id)
            .where(VitalSign.vital_type == vital_type)
            .order_by(VitalSign.recorded_at.desc())
            .limit(1)
        )
        vital = result.scalar_one_or_none()
        if vital:
            latest_vitals[vital_type.value] = {
                "value": float(vital.value),
                "unit": vital.unit,
                "recorded_at": vital.recorded_at.isoformat(),
                "source": vital.source
            }
    
    return latest_vitals
