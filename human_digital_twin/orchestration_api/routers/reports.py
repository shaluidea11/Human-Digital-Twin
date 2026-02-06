"""
Report generation API endpoints.
"""
from uuid import UUID
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession

from human_digital_twin.shared.database import get_db
from human_digital_twin.data_ingestion import crud
from human_digital_twin.risk_prediction import RiskPredictor
from human_digital_twin.pdf_report_engine import ReportGenerator


router = APIRouter()
report_generator = ReportGenerator()
risk_predictor = RiskPredictor()


@router.get("/{patient_id}/html", response_class=HTMLResponse)
async def generate_html_report(
    patient_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Generate HTML health report for a patient."""
    patient = await crud.get_patient_with_relations(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    # Prepare patient data
    patient_data = {
        "name": patient.full_name,
        "dob": patient.date_of_birth.strftime("%B %d, %Y"),
        "age": patient.age,
        "gender": patient.gender.value.title(),
        "blood_type": patient.blood_type.value if patient.blood_type else None,
        "mrn": patient.medical_record_number
    }
    
    # Get health assessment
    assessment_data = {
        "age": patient.age,
        "gender": patient.gender.value,
        "height_cm": float(patient.height_cm) if patient.height_cm else None,
        "weight_kg": float(patient.weight_kg) if patient.weight_kg else None,
        "labs": {}
    }
    
    # Add lab data
    for lab in patient.lab_results[:20]:
        assessment_data["labs"][lab.test_name.lower()] = float(lab.value)
    
    health_assessment = await risk_predictor.assess_all_risks(assessment_data)
    
    # Format allergies
    allergies = [
        {
            "allergen": a.allergen,
            "type": a.allergy_type.value.title(),
            "severity": a.severity.value.title(),
            "reaction": a.reaction
        }
        for a in patient.allergies
    ]
    
    # Format medications
    medications = [
        {
            "name": m.name,
            "dosage": m.dosage,
            "frequency": m.frequency,
            "start_date": m.start_date.strftime("%Y-%m-%d")
        }
        for m in patient.medications if m.is_active
    ]
    
    # Format vitals
    vitals_dict = {}
    for v in patient.vitals[:30]:
        key = v.vital_type.value.replace("_", " ").title()
        if key not in vitals_dict:
            vitals_dict[key] = {
                "type": key,
                "value": float(v.value),
                "unit": v.unit
            }
    vitals = list(vitals_dict.values())
    
    # Format labs
    labs = [
        {
            "name": l.test_name,
            "value": float(l.value),
            "unit": l.unit,
            "reference_range": f"{l.reference_range_low or ''}-{l.reference_range_high or ''}" if l.reference_range_low or l.reference_range_high else "N/A",
            "interpretation": l.interpretation or "Normal"
        }
        for l in patient.lab_results[:15]
    ]
    
    html = report_generator.generate_report_html(
        patient_data=patient_data,
        health_assessment=health_assessment,
        allergies=allergies,
        medications=medications,
        vitals=vitals,
        labs=labs,
        recommendations=health_assessment.get("recommendations", []),
        suggested_tests=health_assessment.get("suggested_tests", [])
    )
    
    return HTMLResponse(content=html)


@router.get("/{patient_id}/pdf")
async def generate_pdf_report(
    patient_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Generate PDF health report for a patient."""
    patient = await crud.get_patient_with_relations(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    # Prepare data (same as HTML endpoint)
    patient_data = {
        "name": patient.full_name,
        "dob": patient.date_of_birth.strftime("%B %d, %Y"),
        "age": patient.age,
        "gender": patient.gender.value.title(),
        "blood_type": patient.blood_type.value if patient.blood_type else None,
        "mrn": patient.medical_record_number
    }
    
    assessment_data = {
        "age": patient.age,
        "gender": patient.gender.value,
        "height_cm": float(patient.height_cm) if patient.height_cm else None,
        "weight_kg": float(patient.weight_kg) if patient.weight_kg else None,
        "labs": {l.test_name.lower(): float(l.value) for l in patient.lab_results[:20]}
    }
    
    health_assessment = await risk_predictor.assess_all_risks(assessment_data)
    
    allergies = [{"allergen": a.allergen, "type": a.allergy_type.value.title(), "severity": a.severity.value.title(), "reaction": a.reaction} for a in patient.allergies]
    medications = [{"name": m.name, "dosage": m.dosage, "frequency": m.frequency, "start_date": m.start_date.strftime("%Y-%m-%d")} for m in patient.medications if m.is_active]
    
    vitals_dict = {}
    for v in patient.vitals[:30]:
        key = v.vital_type.value.replace("_", " ").title()
        if key not in vitals_dict:
            vitals_dict[key] = {"type": key, "value": float(v.value), "unit": v.unit}
    
    labs = [{"name": l.test_name, "value": float(l.value), "unit": l.unit, "reference_range": f"{l.reference_range_low or ''}-{l.reference_range_high or ''}", "interpretation": l.interpretation or "Normal"} for l in patient.lab_results[:15]]
    
    pdf_bytes = report_generator.generate_pdf(
        patient_data=patient_data,
        health_assessment=health_assessment,
        allergies=allergies,
        medications=medications,
        vitals=list(vitals_dict.values()),
        labs=labs,
        recommendations=health_assessment.get("recommendations", []),
        suggested_tests=health_assessment.get("suggested_tests", [])
    )
    
    filename = f"health_report_{patient.last_name}_{datetime.now().strftime('%Y%m%d')}.pdf"
    
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )
