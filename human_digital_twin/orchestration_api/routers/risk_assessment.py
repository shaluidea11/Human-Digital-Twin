"""
Risk Assessment API endpoints.
"""
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from human_digital_twin.shared.database import get_db
from human_digital_twin.data_ingestion import crud, schemas
from human_digital_twin.risk_prediction.predictor import RiskPredictor


router = APIRouter()
risk_predictor = RiskPredictor()


@router.get("/{patient_id}/assess")
async def assess_patient_risks(
    patient_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Run comprehensive risk assessment for a patient.
    Analyzes diabetes, cardiovascular, and deficiency risks.
    """
    patient = await crud.get_patient_with_relations(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    # Get patient data for risk assessment
    patient_data = {
        "age": patient.age,
        "gender": patient.gender.value,
        "height_cm": float(patient.height_cm) if patient.height_cm else None,
        "weight_kg": float(patient.weight_kg) if patient.weight_kg else None,
    }
    
    # Get recent vitals
    vitals = await crud.get_patient_vitals(db, patient_id, hours=168)  # Last week
    vitals_data = {}
    for vital in vitals:
        key = vital.vital_type.value
        if key not in vitals_data:
            vitals_data[key] = []
        vitals_data[key].append(float(vital.value))
    
    # Average vitals
    for key, values in vitals_data.items():
        patient_data[key] = sum(values) / len(values) if values else None
    
    # Get recent labs
    labs = await crud.get_patient_labs(db, patient_id, limit=50)
    labs_data = {}
    for lab in labs:
        labs_data[lab.test_name.lower()] = float(lab.value)
    patient_data["labs"] = labs_data
    
    # Run risk predictions
    risk_results = await risk_predictor.assess_all_risks(patient_data)
    
    return {
        "patient_id": str(patient_id),
        "patient_name": patient.full_name,
        "assessed_at": risk_results.get("assessed_at"),
        "overall_health_score": risk_results.get("overall_score", 75),
        "risks": risk_results.get("risks", []),
        "recommendations": risk_results.get("recommendations", []),
        "suggested_tests": risk_results.get("suggested_tests", [])
    }


@router.get("/{patient_id}/diabetes")
async def assess_diabetes_risk(
    patient_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Assess diabetes risk for a patient."""
    patient = await crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    patient_data = {
        "age": patient.age,
        "gender": patient.gender.value,
        "bmi": float(patient.weight_kg) / ((float(patient.height_cm) / 100) ** 2) if patient.weight_kg and patient.height_cm else None
    }
    
    risk = await risk_predictor.predict_diabetes_risk(patient_data)
    return risk


@router.get("/{patient_id}/cardiovascular")
async def assess_cardiovascular_risk(
    patient_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Assess cardiovascular risk for a patient."""
    patient = await crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    vitals = await crud.get_patient_vitals(db, patient_id, hours=168)
    
    patient_data = {
        "age": patient.age,
        "gender": patient.gender.value,
    }
    
    for vital in vitals:
        if vital.vital_type.value == "bp_systolic":
            patient_data["systolic_bp"] = float(vital.value)
        elif vital.vital_type.value == "bp_diastolic":
            patient_data["diastolic_bp"] = float(vital.value)
    
    risk = await risk_predictor.predict_cardiovascular_risk(patient_data)
    return risk


@router.get("/{patient_id}/deficiencies")
async def assess_deficiency_risks(
    patient_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Assess vitamin and mineral deficiency risks."""
    patient = await crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    labs = await crud.get_patient_labs(db, patient_id, limit=50)
    
    patient_data = {
        "age": patient.age,
        "gender": patient.gender.value,
        "labs": {lab.test_name.lower(): float(lab.value) for lab in labs}
    }
    
    risks = await risk_predictor.predict_deficiency_risks(patient_data)
    return risks
