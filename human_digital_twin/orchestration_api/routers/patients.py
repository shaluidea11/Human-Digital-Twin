"""
Patient management API endpoints.
"""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from human_digital_twin.shared.database import get_db
from human_digital_twin.data_ingestion import crud, schemas


router = APIRouter()


@router.post("/", response_model=schemas.PatientResponse, status_code=status.HTTP_201_CREATED)
async def create_patient(
    patient_data: schemas.PatientCreate,
    db: AsyncSession = Depends(get_db)
):
    """Create a new patient."""
    patient = await crud.create_patient(db, patient_data)
    return patient


@router.get("/", response_model=List[schemas.PatientResponse])
async def list_patients(
    skip: int = 0,
    limit: int = 100,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db)
):
    """List all patients with pagination."""
    patients = await crud.get_patients(db, skip=skip, limit=limit, active_only=active_only)
    return patients


@router.get("/{patient_id}", response_model=schemas.PatientResponse)
async def get_patient(
    patient_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get a patient by ID."""
    patient = await crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


@router.get("/{patient_id}/summary", response_model=schemas.HealthSummary)
async def get_patient_health_summary(
    patient_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get complete health summary for a patient."""
    patient = await crud.get_patient_with_relations(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    return schemas.HealthSummary(
        patient=schemas.PatientResponse.model_validate(patient),
        allergies=[schemas.AllergyResponse.model_validate(a) for a in patient.allergies],
        medications=[schemas.MedicationResponse.model_validate(m) for m in patient.medications if m.is_active],
        recent_vitals=[schemas.VitalSignResponse.model_validate(v) for v in patient.vitals[:20]],
        recent_labs=[schemas.LabResultResponse.model_validate(l) for l in patient.lab_results[:20]],
        risk_assessments=[schemas.RiskAssessmentResponse.model_validate(r) for r in patient.risk_assessments],
        supplements=[]
    )


@router.patch("/{patient_id}", response_model=schemas.PatientResponse)
async def update_patient(
    patient_id: UUID,
    patient_data: schemas.PatientUpdate,
    db: AsyncSession = Depends(get_db)
):
    """Update a patient."""
    patient = await crud.update_patient(db, patient_id, patient_data)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


@router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_patient(
    patient_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Soft delete a patient."""
    deleted = await crud.delete_patient(db, patient_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Patient not found")


# ============================================================================
# Nested resources
# ============================================================================

@router.post("/{patient_id}/allergies", response_model=schemas.AllergyResponse, status_code=status.HTTP_201_CREATED)
async def add_allergy(
    patient_id: UUID,
    allergy_data: schemas.AllergyCreate,
    db: AsyncSession = Depends(get_db)
):
    """Add an allergy to a patient."""
    patient = await crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    allergy = await crud.create_allergy(db, patient_id, allergy_data)
    return allergy


@router.get("/{patient_id}/allergies", response_model=List[schemas.AllergyResponse])
async def get_patient_allergies(
    patient_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get all allergies for a patient."""
    allergies = await crud.get_patient_allergies(db, patient_id)
    return allergies


@router.post("/{patient_id}/medications", response_model=schemas.MedicationResponse, status_code=status.HTTP_201_CREATED)
async def add_medication(
    patient_id: UUID,
    medication_data: schemas.MedicationCreate,
    db: AsyncSession = Depends(get_db)
):
    """Add a medication to a patient."""
    patient = await crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    medication = await crud.create_medication(db, patient_id, medication_data)
    return medication


@router.get("/{patient_id}/medications", response_model=List[schemas.MedicationResponse])
async def get_patient_medications(
    patient_id: UUID,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db)
):
    """Get medications for a patient."""
    medications = await crud.get_patient_medications(db, patient_id, active_only=active_only)
    return medications


@router.post("/{patient_id}/labs", response_model=schemas.LabResultResponse, status_code=status.HTTP_201_CREATED)
async def add_lab_result(
    patient_id: UUID,
    lab_data: schemas.LabResultCreate,
    db: AsyncSession = Depends(get_db)
):
    """Add a lab result for a patient."""
    patient = await crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    lab = await crud.create_lab_result(db, patient_id, lab_data)
    return lab


@router.get("/{patient_id}/labs", response_model=List[schemas.LabResultResponse])
async def get_patient_labs(
    patient_id: UUID,
    limit: int = 50,
    db: AsyncSession = Depends(get_db)
):
    """Get lab results for a patient."""
    labs = await crud.get_patient_labs(db, patient_id, limit=limit)
    return labs
