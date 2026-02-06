"""Shared utilities and base components."""
from .config import settings, get_settings
from .database import Base, get_db, get_db_context, get_mongo_db, init_db, close_db
from .models import (
    Patient, Allergy, Medication, VitalSign, LabResult,
    RiskAssessment, Supplement, DietaryPreference,
    Gender, BloodType, AllergyType, AllergySeverity, VitalType, RiskLevel
)

__all__ = [
    # Config
    "settings", "get_settings",
    # Database
    "Base", "get_db", "get_db_context", "get_mongo_db", "init_db", "close_db",
    # Models
    "Patient", "Allergy", "Medication", "VitalSign", "LabResult",
    "RiskAssessment", "Supplement", "DietaryPreference",
    # Enums
    "Gender", "BloodType", "AllergyType", "AllergySeverity", "VitalType", "RiskLevel"
]
