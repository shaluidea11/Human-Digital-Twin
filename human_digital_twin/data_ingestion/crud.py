"""
CRUD operations for patient data.
"""
from datetime import datetime, timedelta
from typing import Optional, Sequence
from uuid import UUID

from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from human_digital_twin.shared.models import (
    Patient, Allergy, Medication, VitalSign, LabResult, 
    RiskAssessment, Supplement, WearableConnection
)
from .schemas import (
    PatientCreate, PatientUpdate, AllergyCreate, MedicationCreate,
    VitalSignCreate, LabResultCreate, SupplementCreate, WearableConnectionCreate
)

# ============================================================================
# Patient CRUD
# ============================================================================

async def create_patient(db: AsyncSession, patient_data: PatientCreate) -> Patient:
    """Create a new patient."""
    patient = Patient(**patient_data.model_dump())
    db.add(patient)
    await db.flush()
    await db.refresh(patient)
    return patient


async def get_patient(db: AsyncSession, patient_id: UUID) -> Optional[Patient]:
    """Get a patient by ID."""
    result = await db.execute(
        select(Patient).where(Patient.id == patient_id)
    )
    return result.scalar_one_or_none()


async def get_patient_with_relations(db: AsyncSession, patient_id: UUID) -> Optional[Patient]:
    """Get a patient with all related data."""
    result = await db.execute(
        select(Patient)
        .options(
            selectinload(Patient.allergies),
            selectinload(Patient.medications),
            selectinload(Patient.vitals),
            selectinload(Patient.lab_results),
            selectinload(Patient.risk_assessments),
        )
        .where(Patient.id == patient_id)
    )
    return result.scalar_one_or_none()


async def get_patients(
    db: AsyncSession, 
    skip: int = 0, 
    limit: int = 100,
    active_only: bool = True
) -> Sequence[Patient]:
    """Get all patients with pagination."""
    query = select(Patient)
    if active_only:
        query = query.where(Patient.is_active == True)
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    return result.scalars().all()


async def update_patient(
    db: AsyncSession, 
    patient_id: UUID, 
    patient_data: PatientUpdate
) -> Optional[Patient]:
    """Update a patient."""
    patient = await get_patient(db, patient_id)
    if not patient:
        return None
    
    for field, value in patient_data.model_dump(exclude_unset=True).items():
        setattr(patient, field, value)
    
    await db.flush()
    await db.refresh(patient)
    return patient


async def delete_patient(db: AsyncSession, patient_id: UUID) -> bool:
    """Soft delete a patient."""
    patient = await get_patient(db, patient_id)
    if not patient:
        return False
    patient.is_active = False
    await db.flush()
    return True


# ============================================================================
# Allergy CRUD
# ============================================================================

async def create_allergy(
    db: AsyncSession, 
    patient_id: UUID, 
    allergy_data: AllergyCreate
) -> Allergy:
    """Create an allergy record for a patient."""
    allergy = Allergy(patient_id=patient_id, **allergy_data.model_dump())
    db.add(allergy)
    await db.flush()
    await db.refresh(allergy)
    return allergy


async def get_patient_allergies(db: AsyncSession, patient_id: UUID) -> Sequence[Allergy]:
    """Get all allergies for a patient."""
    result = await db.execute(
        select(Allergy).where(Allergy.patient_id == patient_id)
    )
    return result.scalars().all()


# ============================================================================
# Medication CRUD
# ============================================================================

async def create_medication(
    db: AsyncSession, 
    patient_id: UUID, 
    medication_data: MedicationCreate
) -> Medication:
    """Create a medication record for a patient."""
    medication = Medication(patient_id=patient_id, **medication_data.model_dump())
    db.add(medication)
    await db.flush()
    await db.refresh(medication)
    return medication


async def get_patient_medications(
    db: AsyncSession, 
    patient_id: UUID,
    active_only: bool = True
) -> Sequence[Medication]:
    """Get medications for a patient."""
    query = select(Medication).where(Medication.patient_id == patient_id)
    if active_only:
        query = query.where(Medication.is_active == True)
    result = await db.execute(query)
    return result.scalars().all()


# ============================================================================
# Vital Signs CRUD
# ============================================================================

async def create_vital_sign(
    db: AsyncSession, 
    patient_id: UUID, 
    vital_data: VitalSignCreate
) -> VitalSign:
    """Create a vital sign record."""
    vital = VitalSign(patient_id=patient_id, **vital_data.model_dump())
    db.add(vital)
    await db.flush()
    await db.refresh(vital)
    return vital


async def create_vital_signs_batch(
    db: AsyncSession, 
    patient_id: UUID, 
    vitals_data: list[VitalSignCreate]
) -> list[VitalSign]:
    """Create multiple vital signs at once."""
    vitals = [
        VitalSign(patient_id=patient_id, **v.model_dump())
        for v in vitals_data
    ]
    db.add_all(vitals)
    await db.flush()
    for v in vitals:
        await db.refresh(v)
    return vitals


async def get_patient_vitals(
    db: AsyncSession, 
    patient_id: UUID,
    hours: int = 24
) -> Sequence[VitalSign]:
    """Get recent vital signs for a patient."""
    cutoff = datetime.utcnow() - timedelta(hours=hours)
    result = await db.execute(
        select(VitalSign)
        .where(
            and_(
                VitalSign.patient_id == patient_id,
                VitalSign.recorded_at >= cutoff
            )
        )
        .order_by(VitalSign.recorded_at.desc())
    )
    return result.scalars().all()


# ============================================================================
# Lab Results CRUD
# ============================================================================

async def create_lab_result(
    db: AsyncSession, 
    patient_id: UUID, 
    lab_data: LabResultCreate
) -> LabResult:
    """Create a lab result record."""
    lab = LabResult(patient_id=patient_id, **lab_data.model_dump())
    db.add(lab)
    await db.flush()
    await db.refresh(lab)
    return lab


async def get_patient_labs(
    db: AsyncSession, 
    patient_id: UUID,
    limit: int = 50
) -> Sequence[LabResult]:
    """Get recent lab results for a patient."""
    result = await db.execute(
        select(LabResult)
        .where(LabResult.patient_id == patient_id)
        .order_by(LabResult.collected_at.desc())
        .limit(limit)
    )
    return result.scalars().all()


# ============================================================================
# Supplement CRUD
# ============================================================================

async def create_supplement(
    db: AsyncSession, 
    patient_id: UUID, 
    supplement_data: SupplementCreate
) -> Supplement:
    """Create a supplement record."""
    supplement = Supplement(patient_id=patient_id, **supplement_data.model_dump())
    db.add(supplement)
    await db.flush()
    await db.refresh(supplement)
    return supplement


async def get_patient_supplements(
    db: AsyncSession, 
    patient_id: UUID,
    active_only: bool = True
) -> Sequence[Supplement]:
    """Get supplements for a patient."""
    query = select(Supplement).where(Supplement.patient_id == patient_id)
    if active_only:
        query = query.where(Supplement.is_active == True)
    result = await db.execute(query)
    return result.scalars().all()


# ============================================================================
# Wearable Connection CRUD
# ============================================================================

async def create_wearable_connection(
    db: AsyncSession, 
    patient_id: UUID, 
    connection_data: WearableConnectionCreate
) -> WearableConnection:
    """Create or update a wearable connection."""
    # Check if connection exists for this provider
    result = await db.execute(
        select(WearableConnection).where(
            and_(
                WearableConnection.patient_id == patient_id,
                WearableConnection.provider == connection_data.provider
            )
        )
    )
    existing = result.scalar_one_or_none()
    
    if existing:
        # Update existing
        for field, value in connection_data.model_dump(exclude_unset=True).items():
            setattr(existing, field, value)
        existing.is_active = True
        existing.updated_at = datetime.utcnow()
        await db.flush()
        await db.refresh(existing)
        return existing
    else:
        # Create new
        connection = WearableConnection(patient_id=patient_id, **connection_data.model_dump())
        db.add(connection)
        await db.flush()
        await db.refresh(connection)
        return connection


async def get_patient_connections(
    db: AsyncSession, 
    patient_id: UUID
) -> Sequence[WearableConnection]:
    """Get all connections for a patient."""
    result = await db.execute(
        select(WearableConnection)
        .where(WearableConnection.patient_id == patient_id)
        .where(WearableConnection.is_active == True)
    )
    return result.scalars().all()


async def get_connection_by_provider(
    db: AsyncSession,
    patient_id: UUID,
    provider: str
) -> Optional[WearableConnection]:
    """Get connection for a specific provider."""
    result = await db.execute(
        select(WearableConnection).where(
            and_(
                WearableConnection.patient_id == patient_id,
                WearableConnection.provider == provider
            )
        )
    )
    return result.scalar_one_or_none()
