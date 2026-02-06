"""
Core data models for the Human Digital Twin Platform.
Defines SQLAlchemy models for patients, health records, medications, etc.
"""
import uuid
from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Optional, List, Dict

from sqlalchemy import (
    Boolean, Date, DateTime, Enum as SQLEnum, ForeignKey, Integer,
    Numeric, String, Text, func, JSON, Uuid
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


# ============================================================================
# Enums
# ============================================================================

class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"
    UNKNOWN = "unknown"


class BloodType(str, Enum):
    A_POSITIVE = "A+"
    A_NEGATIVE = "A-"
    B_POSITIVE = "B+"
    B_NEGATIVE = "B-"
    AB_POSITIVE = "AB+"
    AB_NEGATIVE = "AB-"
    O_POSITIVE = "O+"
    O_NEGATIVE = "O-"
    UNKNOWN = "unknown"


class AllergyType(str, Enum):
    DRUG = "drug"
    FOOD = "food"
    ENVIRONMENTAL = "environmental"
    OTHER = "other"


class AllergySeverity(str, Enum):
    MILD = "mild"
    MODERATE = "moderate"
    SEVERE = "severe"
    LIFE_THREATENING = "life_threatening"


class VitalType(str, Enum):
    HEART_RATE = "heart_rate"
    BLOOD_PRESSURE_SYSTOLIC = "bp_systolic"
    BLOOD_PRESSURE_DIASTOLIC = "bp_diastolic"
    TEMPERATURE = "temperature"
    RESPIRATORY_RATE = "respiratory_rate"
    OXYGEN_SATURATION = "oxygen_saturation"
    BLOOD_GLUCOSE = "blood_glucose"
    WEIGHT = "weight"
    HEIGHT = "height"
    BMI = "bmi"
    STEPS = "steps"
    SLEEP_DURATION = "sleep_duration"
    CALORIES_BURNED = "calories_burned"


class RiskLevel(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


# ============================================================================
# Core Models
# ============================================================================

class Patient(Base):
    """Patient entity - central to the digital twin."""
    __tablename__ = "patients"
    
    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # Demographics
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    gender: Mapped[Gender] = mapped_column(SQLEnum(Gender), default=Gender.UNKNOWN)
    blood_type: Mapped[Optional[BloodType]] = mapped_column(SQLEnum(BloodType), nullable=True)
    
    # Contact
    email: Mapped[Optional[str]] = mapped_column(String(255), unique=True, nullable=True)
    phone: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    
    # Physical attributes
    height_cm: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    weight_kg: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    
    # Medical identifiers
    medical_record_number: Mapped[Optional[str]] = mapped_column(String(50), unique=True, nullable=True)
    fhir_id: Mapped[Optional[str]] = mapped_column(String(100), unique=True, nullable=True)
    
    # Metadata
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Relationships
    allergies: Mapped[list["Allergy"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    medications: Mapped[list["Medication"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    vitals: Mapped[list["VitalSign"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    lab_results: Mapped[list["LabResult"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    risk_assessments: Mapped[list["RiskAssessment"]] = relationship(back_populates="patient", cascade="all, delete-orphan")
    
    @property
    def age(self) -> int:
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )
    
    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


class Allergy(Base):
    """Patient allergies - critical for interaction detection."""
    __tablename__ = "allergies"
    
    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"))
    
    allergen: Mapped[str] = mapped_column(String(200), nullable=False)
    allergy_type: Mapped[AllergyType] = mapped_column(SQLEnum(AllergyType))
    severity: Mapped[AllergySeverity] = mapped_column(SQLEnum(AllergySeverity))
    reaction: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Codes
    snomed_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    
    onset_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    
    patient: Mapped["Patient"] = relationship(back_populates="allergies")


class Medication(Base):
    """Active and historical medications."""
    __tablename__ = "medications"
    
    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"))
    
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    generic_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    dosage: Mapped[str] = mapped_column(String(100), nullable=False)
    frequency: Mapped[str] = mapped_column(String(100), nullable=False)
    route: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # oral, injection, etc.
    
    # Drug codes
    rxnorm_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    ndc_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    
    # Dates
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    # Prescribing info
    prescriber: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    patient: Mapped["Patient"] = relationship(back_populates="medications")


class VitalSign(Base):
    """Time-series vital signs data."""
    __tablename__ = "vital_signs"
    
    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"))
    
    vital_type: Mapped[VitalType] = mapped_column(SQLEnum(VitalType), nullable=False)
    value: Mapped[Decimal] = mapped_column(Numeric(10, 3), nullable=False)
    unit: Mapped[str] = mapped_column(String(20), nullable=False)
    
    # Metadata
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # device, manual, etc.
    device_id: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Quality flags
    is_valid: Mapped[bool] = mapped_column(Boolean, default=True)
    confidence: Mapped[Optional[Decimal]] = mapped_column(Numeric(3, 2), nullable=True)
    
    patient: Mapped["Patient"] = relationship(back_populates="vitals")


class LabResult(Base):
    """Laboratory test results."""
    __tablename__ = "lab_results"
    
    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"))
    
    # Test identification
    test_name: Mapped[str] = mapped_column(String(200), nullable=False)
    loinc_code: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Results
    value: Mapped[Decimal] = mapped_column(Numeric(12, 4), nullable=False)
    unit: Mapped[str] = mapped_column(String(50), nullable=False)
    reference_range_low: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 4), nullable=True)
    reference_range_high: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 4), nullable=True)
    interpretation: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)  # normal, high, low
    
    # Dates
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    resulted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Lab info
    lab_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    ordering_provider: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    
    patient: Mapped["Patient"] = relationship(back_populates="lab_results")


class RiskAssessment(Base):
    """AI-generated health risk assessments."""
    __tablename__ = "risk_assessments"
    
    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"))
    
    # Risk identification
    risk_type: Mapped[str] = mapped_column(String(100), nullable=False)  # diabetes, cardiovascular, etc.
    risk_level: Mapped[RiskLevel] = mapped_column(SQLEnum(RiskLevel), nullable=False)
    probability: Mapped[Decimal] = mapped_column(Numeric(5, 4), nullable=False)  # 0.0000 - 1.0000
    
    # Model info
    model_name: Mapped[str] = mapped_column(String(100), nullable=False)
    model_version: Mapped[str] = mapped_column(String(20), nullable=False)
    
    # Contributing factors
    factors: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    recommendations: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    
    # Validity
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    valid_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    patient: Mapped["Patient"] = relationship(back_populates="risk_assessments")


class Supplement(Base):
    """Supplements and vitamins being taken."""
    __tablename__ = "supplements"
    
    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"))
    
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    dosage: Mapped[str] = mapped_column(String(100), nullable=False)
    frequency: Mapped[str] = mapped_column(String(100), nullable=False)
    timing: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)  # morning, with meals, etc.
    
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class DietaryPreference(Base):
    """Patient dietary preferences and restrictions."""
    __tablename__ = "dietary_preferences"
    
    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"))
    
    diet_type: Mapped[str] = mapped_column(String(50), nullable=False)  # vegetarian, vegan, keto, etc.
    restrictions: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    preferences: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    calorie_target: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    protein_target_g: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    carb_target_g: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    fat_target_g: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class WearableConnection(Base):
    """OAuth connections for wearable providers."""
    __tablename__ = "wearable_connections"
    
    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"))
    
    provider: Mapped[str] = mapped_column(String(50), nullable=False)  # apple, fitbit, etc.
    access_token: Mapped[str] = mapped_column(Text, nullable=False)
    refresh_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    scopes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class VitalsStream(Base):
    """High-frequency wearable data stream."""
    __tablename__ = "vitals_stream"

    # Composite primary key usually recommended for TimescaleDB, but using UUID for compat
    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    patient_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("patients.id", ondelete="CASCADE"), index=True)
    
    time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    
    # Metrics
    heart_rate: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    steps: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    calories: Mapped[Optional[Decimal]] = mapped_column(Numeric(10, 2), nullable=True)
    sleep_minutes: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    
    source: Mapped[str] = mapped_column(String(50), default='google_fit')
    raw_data: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
