from human_digital_twin.ehr_integration.fhir_ingestion import FHIRClient
from human_digital_twin.ehr_integration.patient_mapper import PatientMapper
import json

# Sample Bundle Mocking what Epic/Cerner would send
mock_bundle = {
    "resourceType": "Bundle",
    "type": "transaction",
    "entry": [
        {
            "resource": {
                "resourceType": "Patient",
                "id": "example-patient",
                "name": [
                    {
                        "use": "official",
                        "family": "Chalmers",
                        "given": ["Peter", "James"]
                    }
                ],
                "gender": "male",
                "birthDate": "1974-12-25",
                "telecom": [
                    {
                        "system": "email",
                        "value": "peter.chalmers@example.com"
                    }
                ]
            }
        },
        {
            "resource": {
                "resourceType": "Observation",
                "id": "heart-rate-obs",
                "status": "final",
                "code": {
                    "coding": [
                        {
                            "system": "http://loinc.org",
                            "code": "8867-4",
                            "display": "Heart rate"
                        }
                    ]
                },
                "subject": {
                    "reference": "Patient/example-patient"
                },
                "valueQuantity": {
                    "value": 72,
                    "unit": "beats/minute",
                    "system": "http://unitsofmeasure.org",
                    "code": "/min"
                },
                "effectiveDateTime": "2024-02-06T10:00:00Z"
            }
        }
    ]
}

def test_parser():
    print("Testing FHIR Parser...")
    client = FHIRClient()
    parsed = client.parse_bundle(mock_bundle)
    
    print("Parsed Data:")
    print(json.dumps(parsed, indent=2))
    
    assert len(parsed['patients']) == 1
    assert parsed['patients'][0]['name'] == "Peter Chalmers"
    assert len(parsed['observations']) == 1
    assert parsed['observations'][0]['type'] == "heart_rate"
    assert parsed['observations'][0]['value'] == 72
    print("✅ Parser Verification Passed!")

if __name__ == "__main__":
    test_parser()
