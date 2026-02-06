from typing import Dict, Any, Optional
from fhir.resources.patient import Patient
from fhir.resources.bundle import Bundle
from fhir.resources.observation import Observation
from datetime import datetime

class FHIRClient:
    """
    A client to handle ingestion and parsing of HL7 FHIR resources.
    Currently supports: Patient, Observation (Vitals).
    """

    def parse_bundle(self, bundle_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Parses a FHIR Bundle and extracts relevant resources.
        Returns a dictionary of parsed entities.
        """
        try:
            bundle = Bundle.parse_obj(bundle_data)
        except Exception as e:
            print(f"Error parsing bundle: {e}")
            return {}

        parsed_data = {
            "patients": [],
            "observations": []
        }

        if not bundle.entry:
            return parsed_data

        for entry in bundle.entry:
            resource = entry.resource
            if resource.resource_type == "Patient":
                parsed_data["patients"].append(self._parse_patient(resource))
            elif resource.resource_type == "Observation":
                parsed_data["observations"].append(self._parse_observation(resource))
        
        return parsed_data

    def _parse_patient(self, patient: Patient) -> Dict[str, Any]:
        """Extracts core demographic data from a Patient resource."""
        first_name = "Unknown"
        last_name = "Unknown"
        
        if patient.name:
            # simple heuristic: grab first name given + family
            if patient.name[0].given:
                first_name = patient.name[0].given[0]
            if patient.name[0].family:
                last_name = patient.name[0].family

        return {
            "fhir_id": patient.id,
            "first_name": first_name,
            "last_name": last_name,
            "gender": patient.gender,
            "birth_date": patient.birthDate.isoformat() if patient.birthDate else None,
            "telecom": patient.telecom[0].value if patient.telecom else None
        }

    def _parse_observation(self, observation: Observation) -> Dict[str, Any]:
        """Extracts vital signs from an Observation resource."""
        # LOINC Codes for common vitals
        LOINC_MAP = {
            "8867-4": "heart_rate",
            "8480-6": "systolic_bp", # Systolic BP
            "8462-4": "diastolic_bp", # Diastolic BP
            "2708-6": "spo2" 
        }

        code = "unknown"
        value = None
        unit = ""

        if observation.code and observation.code.coding:
            for coding in observation.code.coding:
                if coding.system == "http://loinc.org" and coding.code in LOINC_MAP:
                    code = LOINC_MAP[coding.code]
                    break
        
        if observation.valueQuantity:
            value = observation.valueQuantity.value
            unit = observation.valueQuantity.unit

        return {
            "fhir_id": observation.id,
            "patient_id": observation.subject.reference.split("/")[-1] if observation.subject else None,
            "type": code,
            "value": value,
            "unit": unit,
            "effective_date": observation.effectiveDateTime.isoformat() if observation.effectiveDateTime else datetime.now().isoformat()
        }
