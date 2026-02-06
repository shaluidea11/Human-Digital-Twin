from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from human_digital_twin.shared.database import get_db
from human_digital_twin.ehr_integration.patient_mapper import PatientMapper
from pydantic import BaseModel
from typing import Dict, Any

router = APIRouter(prefix="/ehr", tags=["EHR Integration"])

class FHIRBundleRequest(BaseModel):
    bundle: Dict[str, Any]

@router.post("/ingest/fhir")
async def ingest_fhir_bundle(request: FHIRBundleRequest, db: Session = Depends(get_db)):
    """
    Webhook to receive a FHIR Bundle (Patient + Observations).
    Syncs demographics and vitals to the Twin Database.
    """
    try:
        mapper = PatientMapper(db)
        results = mapper.sync_bundle(request.bundle)
        return {"status": "success", "results": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
