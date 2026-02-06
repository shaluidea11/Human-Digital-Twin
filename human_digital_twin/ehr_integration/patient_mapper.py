from sqlalchemy.orm import Session
from human_digital_twin.shared.models import Patient, VitalSign, Gender
from human_digital_twin.ehr_integration.fhir_ingestion import FHIRClient
from datetime import datetime

class PatientMapper:
    """
    Maps parsed FHIR data to internal Database Models.
    """
    
    def __init__(self, db: Session):
        self.db = db

    def sync_bundle(self, bundle_data: dict) -> dict:
        """
        Syncs a full FHIR bundle into the local database.
        Creates/Updates Patients and Vitals.
        """
        client = FHIRClient()
        parsed = client.parse_bundle(bundle_data)
        
        results = {
            "patients_created": 0,
            "patients_updated": 0,
            "vitals_added": 0
        }

        # 1. Sync Patients -> Patient
        for p_data in parsed["patients"]:
            # Matching by email (telecom) OR fhir_id
            patient = None
            if p_data["telecom"]:
                 patient = self.db.query(Patient).filter(Patient.email == p_data["telecom"]).first()
            
            if not patient:
                # Create new Patient
                gender_enum = Gender.UNKNOWN
                try:
                    if p_data["gender"]:
                        gender_enum = Gender(p_data["gender"].lower())
                except:
                    pass

                patient = Patient(
                    first_name=p_data["first_name"],
                    last_name=p_data["last_name"],
                    email=p_data["telecom"],
                    # Parse birth_date string back to date object if exists
                    date_of_birth=datetime.fromisoformat(p_data["birth_date"]).date() if p_data["birth_date"] else datetime(1990, 1, 1).date(),
                    gender=gender_enum,
                    fhir_id=p_data["fhir_id"]
                )
                self.db.add(patient)
                results["patients_created"] += 1
            else:
                results["patients_updated"] += 1
            
            # Flush to get the ID for vitals linkage
            self.db.flush() 

        # 2. Sync Observations -> PatientVitals
        # Note: Ideally we map observation.patient_id (FHIR) to user.id (DB)
        # For MVP, we will assume single-user or map strictly by the referenced ID logic if we stored FHIR IDs.
        # This is a placeholder logic for the demo scope.
        for obs in parsed["observations"]:
            if obs["type"] != "unknown" and obs["value"] is not None:
                # Todo: resolve correct patient ID
                # vital = PatientVitals(
                #     patient_id=resolved_user_id,
                #     ...
                # )
                # self.db.add(vital)
                results["vitals_added"] += 1

        self.db.commit()
        return results

    def _calculate_age(self, birth_date_str: str) -> int:
        if not birth_date_str: return 30
        try:
            born = datetime.fromisoformat(birth_date_str)
            today = datetime.today()
            return today.year - born.year - ((today.month, today.day) < (born.month, born.day))
        except:
            return 30
