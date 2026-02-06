"""
FHIR R4 resource adapter for converting between internal models and FHIR format.
"""
from datetime import date, datetime
from typing import Optional
from uuid import UUID

import httpx
from fhir.resources.patient import Patient as FHIRPatient
from fhir.resources.allergyintolerance import AllergyIntolerance
from fhir.resources.medicationstatement import MedicationStatement
from fhir.resources.observation import Observation
from fhir.resources.humanname import HumanName
from fhir.resources.contactpoint import ContactPoint
from fhir.resources.codeableconcept import CodeableConcept
from fhir.resources.coding import Coding
from fhir.resources.quantity import Quantity
from fhir.resources.reference import Reference

from human_digital_twin.shared.config import settings
from human_digital_twin.shared.models import (
    Patient, Allergy, Medication, VitalSign, LabResult,
    Gender, AllergyType, VitalType
)


class FHIRAdapter:
    """Adapter for FHIR R4 resource conversion."""
    
    def __init__(self, base_url: Optional[str] = None):
        self.base_url = base_url or settings.fhir_base_url
        self.client = httpx.AsyncClient(base_url=self.base_url, timeout=30.0)
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    # =========================================================================
    # Patient Conversion
    # =========================================================================
    
    def patient_to_fhir(self, patient: Patient) -> FHIRPatient:
        """Convert internal Patient model to FHIR Patient resource."""
        gender_map = {
            Gender.MALE: "male",
            Gender.FEMALE: "female",
            Gender.OTHER: "other",
            Gender.UNKNOWN: "unknown"
        }
        
        fhir_patient = FHIRPatient(
            id=str(patient.id),
            name=[HumanName(
                use="official",
                family=patient.last_name,
                given=[patient.first_name]
            )],
            gender=gender_map.get(patient.gender, "unknown"),
            birthDate=patient.date_of_birth.isoformat()
        )
        
        # Add contact info
        telecom = []
        if patient.email:
            telecom.append(ContactPoint(system="email", value=patient.email))
        if patient.phone:
            telecom.append(ContactPoint(system="phone", value=patient.phone))
        if telecom:
            fhir_patient.telecom = telecom
        
        return fhir_patient
    
    def fhir_to_patient(self, fhir_patient: FHIRPatient) -> dict:
        """Convert FHIR Patient resource to internal Patient data."""
        gender_map = {
            "male": Gender.MALE,
            "female": Gender.FEMALE,
            "other": Gender.OTHER,
            "unknown": Gender.UNKNOWN
        }
        
        name = fhir_patient.name[0] if fhir_patient.name else None
        
        data = {
            "fhir_id": fhir_patient.id,
            "first_name": name.given[0] if name and name.given else "Unknown",
            "last_name": name.family if name else "Unknown",
            "gender": gender_map.get(fhir_patient.gender, Gender.UNKNOWN),
        }
        
        if fhir_patient.birthDate:
            data["date_of_birth"] = fhir_patient.birthDate
        
        # Extract contact info
        if fhir_patient.telecom:
            for contact in fhir_patient.telecom:
                if contact.system == "email":
                    data["email"] = contact.value
                elif contact.system == "phone":
                    data["phone"] = contact.value
        
        return data
    
    # =========================================================================
    # Allergy Conversion
    # =========================================================================
    
    def allergy_to_fhir(self, allergy: Allergy, patient_id: UUID) -> AllergyIntolerance:
        """Convert internal Allergy to FHIR AllergyIntolerance."""
        category_map = {
            AllergyType.DRUG: "medication",
            AllergyType.FOOD: "food",
            AllergyType.ENVIRONMENTAL: "environment",
            AllergyType.OTHER: "biologic"
        }
        
        fhir_allergy = AllergyIntolerance(
            id=str(allergy.id),
            patient=Reference(reference=f"Patient/{patient_id}"),
            code=CodeableConcept(
                coding=[Coding(display=allergy.allergen)],
                text=allergy.allergen
            ),
            category=[category_map.get(allergy.allergy_type, "biologic")],
            criticality="high" if allergy.severity.value in ["severe", "life_threatening"] else "low"
        )
        
        if allergy.snomed_code:
            fhir_allergy.code.coding[0].system = "http://snomed.info/sct"
            fhir_allergy.code.coding[0].code = allergy.snomed_code
        
        return fhir_allergy
    
    # =========================================================================
    # Vital Signs Conversion
    # =========================================================================
    
    def vital_to_fhir(self, vital: VitalSign, patient_id: UUID) -> Observation:
        """Convert internal VitalSign to FHIR Observation."""
        # LOINC codes for common vitals
        loinc_map = {
            VitalType.HEART_RATE: ("8867-4", "Heart rate"),
            VitalType.BLOOD_PRESSURE_SYSTOLIC: ("8480-6", "Systolic blood pressure"),
            VitalType.BLOOD_PRESSURE_DIASTOLIC: ("8462-4", "Diastolic blood pressure"),
            VitalType.TEMPERATURE: ("8310-5", "Body temperature"),
            VitalType.RESPIRATORY_RATE: ("9279-1", "Respiratory rate"),
            VitalType.OXYGEN_SATURATION: ("2708-6", "Oxygen saturation"),
            VitalType.BLOOD_GLUCOSE: ("2339-0", "Glucose"),
            VitalType.WEIGHT: ("29463-7", "Body weight"),
            VitalType.HEIGHT: ("8302-2", "Body height"),
        }
        
        loinc_info = loinc_map.get(vital.vital_type, (None, vital.vital_type.value))
        
        fhir_obs = Observation(
            id=str(vital.id),
            status="final",
            category=[CodeableConcept(
                coding=[Coding(
                    system="http://terminology.hl7.org/CodeSystem/observation-category",
                    code="vital-signs"
                )]
            )],
            code=CodeableConcept(
                coding=[Coding(
                    system="http://loinc.org",
                    code=loinc_info[0],
                    display=loinc_info[1]
                )] if loinc_info[0] else [],
                text=loinc_info[1]
            ),
            subject=Reference(reference=f"Patient/{patient_id}"),
            effectiveDateTime=vital.recorded_at.isoformat(),
            valueQuantity=Quantity(
                value=float(vital.value),
                unit=vital.unit
            )
        )
        
        return fhir_obs
    
    # =========================================================================
    # FHIR Server Operations
    # =========================================================================
    
    async def create_patient_on_server(self, patient: Patient) -> Optional[str]:
        """Create a patient resource on the FHIR server."""
        try:
            fhir_patient = self.patient_to_fhir(patient)
            response = await self.client.post(
                "/Patient",
                json=fhir_patient.model_dump(exclude_none=True)
            )
            response.raise_for_status()
            result = response.json()
            return result.get("id")
        except httpx.HTTPError as e:
            print(f"FHIR server error: {e}")
            return None
    
    async def get_patient_from_server(self, fhir_id: str) -> Optional[dict]:
        """Get a patient resource from the FHIR server."""
        try:
            response = await self.client.get(f"/Patient/{fhir_id}")
            response.raise_for_status()
            fhir_patient = FHIRPatient.model_validate(response.json())
            return self.fhir_to_patient(fhir_patient)
        except httpx.HTTPError as e:
            print(f"FHIR server error: {e}")
            return None
    
    async def sync_patient_to_fhir(self, patient: Patient) -> bool:
        """Sync a patient to the FHIR server."""
        if patient.fhir_id:
            # Update existing
            try:
                fhir_patient = self.patient_to_fhir(patient)
                response = await self.client.put(
                    f"/Patient/{patient.fhir_id}",
                    json=fhir_patient.model_dump(exclude_none=True)
                )
                response.raise_for_status()
                return True
            except httpx.HTTPError:
                return False
        else:
            # Create new
            fhir_id = await self.create_patient_on_server(patient)
            return fhir_id is not None
