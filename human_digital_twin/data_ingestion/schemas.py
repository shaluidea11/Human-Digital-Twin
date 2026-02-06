"""
Pydantic schemas for API request/response validation.
"""
from datetime import date, datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from human_digital_twin.shared.models import (
    Gender, BloodType, AllergyType, AllergySeverity, VitalType, RiskLevel
)


# ============================================================================
# Base Schemas
# ============================================================================

class BaseSchema(BaseModel):
    """Base schema with common config."""
    model_config = ConfigDict(from_attributes=True)


# ============================================================================
# Patient Schemas
# ============================================================================

class PatientCreate(BaseModel):
    """Schema for creating a new patient."""
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    date_of_birth: date
    gender: Gender = Gender.UNKNOWN
    blood_type: Optional[BloodType] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    height_cm: Optional[Decimal] = Field(None, gt=0, lt=300)
    weight_kg: Optional[Decimal] = Field(None, gt=0, lt=500)
    medical_record_number: Optional[str] = None


class PatientUpdate(BaseModel):
    """Schema for updating a patient."""
    first_name: Optional[str] = Field(None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(None, min_length=1, max_length=100)
    gender: Optional[Gender] = None
    blood_type: Optional[BloodType] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(None, max_length=20)
    height_cm: Optional[Decimal] = Field(None, gt=0, lt=300)
    weight_kg: Optional[Decimal] = Field(None, gt=0, lt=500)


class PatientResponse(BaseSchema):
    """Schema for patient response."""
    id: UUID
    first_name: str
    last_name: str
    date_of_birth: date
    gender: Gender
    blood_type: Optional[BloodType]
    email: Optional[str]
    phone: Optional[str]
    height_cm: Optional[Decimal]
    weight_kg: Optional[Decimal]
    medical_record_number: Optional[str]
    fhir_id: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ============================================================================
# Allergy Schemas
# ============================================================================

class AllergyCreate(BaseModel):
    """Schema for creating an allergy record."""
    allergen: str = Field(..., min_length=1, max_length=200)
    allergy_type: AllergyType
    severity: AllergySeverity
    reaction: Optional[str] = None
    snomed_code: Optional[str] = None
    onset_date: Optional[date] = None
    verified: bool = False


class AllergyResponse(BaseSchema):
    """Schema for allergy response."""
    id: UUID
    patient_id: UUID
    allergen: str
    allergy_type: AllergyType
    severity: AllergySeverity
    reaction: Optional[str]
    snomed_code: Optional[str]
    onset_date: Optional[date]
    verified: bool
    created_at: datetime


# ============================================================================
# Medication Schemas
# ============================================================================

class MedicationCreate(BaseModel):
    """Schema for creating a medication record."""
    name: str = Field(..., min_length=1, max_length=200)
    generic_name: Optional[str] = None
    dosage: str = Field(..., min_length=1, max_length=100)
    frequency: str = Field(..., min_length=1, max_length=100)
    route: Optional[str] = None
    rxnorm_code: Optional[str] = None
    ndc_code: Optional[str] = None
    start_date: date
    end_date: Optional[date] = None
    prescriber: Optional[str] = None
    reason: Optional[str] = None
    notes: Optional[str] = None


class MedicationResponse(BaseSchema):
    """Schema for medication response."""
    id: UUID
    patient_id: UUID
    name: str
    generic_name: Optional[str]
    dosage: str
    frequency: str
    route: Optional[str]
    rxnorm_code: Optional[str]
    ndc_code: Optional[str]
    start_date: date
    end_date: Optional[date]
    is_active: bool
    prescriber: Optional[str]
    reason: Optional[str]
    notes: Optional[str]
    created_at: datetime


# ============================================================================
# Vital Signs Schemas
# ============================================================================

class VitalSignCreate(BaseModel):
    """Schema for creating a vital sign record."""
    vital_type: VitalType
    value: Decimal
    unit: str = Field(..., min_length=1, max_length=20)
    recorded_at: datetime
    source: Optional[str] = None
    device_id: Optional[str] = None


class VitalSignBatchCreate(BaseModel):
    """Schema for batch creating vital signs."""
    vitals: list[VitalSignCreate]


class VitalSignResponse(BaseSchema):
    """Schema for vital sign response."""
    id: UUID
    patient_id: UUID
    vital_type: VitalType
    value: Decimal
    unit: str
    recorded_at: datetime
    source: Optional[str]
    device_id: Optional[str]
    is_valid: bool


# ============================================================================
# Lab Result Schemas
# ============================================================================

class LabResultCreate(BaseModel):
    """Schema for creating a lab result."""
    test_name: str = Field(..., min_length=1, max_length=200)
    loinc_code: Optional[str] = None
    category: Optional[str] = None
    value: Decimal
    unit: str = Field(..., min_length=1, max_length=50)
    reference_range_low: Optional[Decimal] = None
    reference_range_high: Optional[Decimal] = None
    interpretation: Optional[str] = None
    collected_at: datetime
    resulted_at: Optional[datetime] = None
    lab_name: Optional[str] = None
    ordering_provider: Optional[str] = None


class LabResultResponse(BaseSchema):
    """Schema for lab result response."""
    id: UUID
    patient_id: UUID
    test_name: str
    loinc_code: Optional[str]
    category: Optional[str]
    value: Decimal
    unit: str
    reference_range_low: Optional[Decimal]
    reference_range_high: Optional[Decimal]
    interpretation: Optional[str]
    collected_at: datetime
    resulted_at: Optional[datetime]
    lab_name: Optional[str]
    ordering_provider: Optional[str]


# ============================================================================
# Risk Assessment Schemas
# ============================================================================

class RiskAssessmentResponse(BaseSchema):
    """Schema for risk assessment response."""
    id: UUID
    patient_id: UUID
    risk_type: str
    risk_level: RiskLevel
    probability: Decimal
    model_name: str
    model_version: str
    factors: Optional[dict]
    recommendations: Optional[list]
    assessed_at: datetime
    valid_until: Optional[datetime]


# ============================================================================
# Supplement Schemas
# ============================================================================

class SupplementCreate(BaseModel):
    """Schema for creating a supplement record."""
    name: str = Field(..., min_length=1, max_length=200)
    dosage: str = Field(..., min_length=1, max_length=100)
    frequency: str = Field(..., min_length=1, max_length=100)
    timing: Optional[str] = None
    start_date: date
    end_date: Optional[date] = None
    reason: Optional[str] = None


class SupplementResponse(BaseSchema):
    """Schema for supplement response."""
    id: UUID
    patient_id: UUID
    name: str
    dosage: str
    frequency: str
    timing: Optional[str]
    start_date: date
    end_date: Optional[date]
    is_active: bool
    reason: Optional[str]
    created_at: datetime


# ============================================================================
# Health Summary Schema
# ============================================================================

class HealthSummary(BaseModel):
    """Complete health summary for a patient."""
    patient: PatientResponse
    allergies: list[AllergyResponse] = []
    medications: list[MedicationResponse] = []
    recent_vitals: list[VitalSignResponse] = []
    recent_labs: list[LabResultResponse] = []
    risk_assessments: list[RiskAssessmentResponse] = []

# ============================================================================
# Wearable Integration Schemas
# ============================================================================

class DeviceConnect(BaseModel):
    """Schema for connecting a wearable device."""
    provider: str = Field(..., description="Provider name (apple, fitbit, garmin, google)")
    auth_token: Optional[str] = Field(None, description="OAuth token if available")

class DeviceStatus(BaseModel):
    """Schema for device status response."""
    status: str
    provider: Optional[str] = None
    device_id: Optional[str] = None

class WearableVitals(BaseModel):
    """Schema for live wearable vitals."""
    status: str
    timestamp: datetime
    heart_rate: Optional[int] = None
    spo2: Optional[float] = None
    steps: Optional[int] = None
    calories: Optional[int] = None
    device_battery: Optional[int] = None


class WearableConnectionCreate(BaseModel):
    """Schema for creating a wearable connection."""
    provider: str = Field(..., min_length=1, max_length=50)
    access_token: str = Field(..., min_length=1)
    refresh_token: Optional[str] = None
    expires_at: Optional[datetime] = None
    scopes: Optional[str] = None


class WearableConnectionResponse(BaseSchema):
    """Schema for wearable connection response."""
    id: UUID
    patient_id: UUID
    provider: str
    is_active: bool
    last_sync_at: Optional[datetime]
    created_at: datetime
