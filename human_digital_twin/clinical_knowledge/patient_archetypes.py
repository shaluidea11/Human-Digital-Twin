"""
Patient Archetype Library.

Pre-built patient profiles for demos and simulation testing.

NOTE: These are FICTIONAL composite patients for demonstration.
They represent common clinical phenotypes, not real individuals.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum


class PatientArchetype(str, Enum):
    """Common patient phenotypes for simulation."""
    HEALTHY_ADULT = "healthy_adult"
    ELDERLY_POLYPHARMACY = "elderly_polypharmacy"
    HEART_FAILURE = "heart_failure"
    DIABETIC_CKD = "diabetic_ckd"
    HYPERTENSIVE = "hypertensive"
    POST_MI = "post_mi"
    COPD = "copd"


@dataclass
class PatientProfile:
    """
    A patient archetype for simulation.
    
    Composite profile representing a common clinical phenotype.
    """
    archetype: PatientArchetype
    name: str
    description: str
    
    # Demographics
    age: int
    sex: str  # M/F
    weight_kg: float
    height_cm: float
    
    # Baseline vitals
    baseline_hr: int  # Heart rate
    baseline_sbp: int  # Systolic BP
    baseline_dbp: int  # Diastolic BP
    
    # Organ function
    egfr: float  # mL/min/1.73m²
    alt: float  # U/L
    ejection_fraction: Optional[float] = None  # %
    
    # Conditions
    conditions: List[str] = field(default_factory=list)
    
    # Current medications
    medications: List[Dict[str, Any]] = field(default_factory=list)
    
    # Simulation narrative
    scenario: str = ""
    investor_story: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "archetype": self.archetype.value,
            "name": self.name,
            "description": self.description,
            "demographics": {
                "age": self.age,
                "sex": self.sex,
                "weight_kg": self.weight_kg,
                "height_cm": self.height_cm,
                "bmi": round(self.weight_kg / (self.height_cm / 100) ** 2, 1)
            },
            "vitals": {
                "heart_rate": self.baseline_hr,
                "blood_pressure": f"{self.baseline_sbp}/{self.baseline_dbp}"
            },
            "organ_function": {
                "egfr": self.egfr,
                "alt": self.alt,
                "ejection_fraction": self.ejection_fraction
            },
            "conditions": self.conditions,
            "medications": self.medications,
            "scenario": self.scenario,
            "investor_story": self.investor_story
        }
    
    def to_simulation_input(self) -> Dict[str, Any]:
        """Convert to simulation engine input format."""
        return {
            "patient_age": self.age,
            "patient_weight": self.weight_kg,
            "egfr": self.egfr,
            "baseline_vitals": {
                "heart_rate": self.baseline_hr,
                "systolic_bp": self.baseline_sbp,
                "diastolic_bp": self.baseline_dbp
            },
            "medications": [
                {
                    "drug_name": m["drug"],
                    "dose_mg": m["dose_mg"],
                    "frequency_hours": m.get("frequency_hours", 24)
                }
                for m in self.medications
            ],
            "conditions": self.conditions
        }


# ============================================================================
# PATIENT ARCHETYPES
# ============================================================================

PATIENT_ARCHETYPES: Dict[str, PatientProfile] = {
    
    "healthy_adult": PatientProfile(
        archetype=PatientArchetype.HEALTHY_ADULT,
        name="Alex Chen",
        description="Healthy 35-year-old with no significant medical history",
        age=35,
        sex="M",
        weight_kg=75,
        height_cm=178,
        baseline_hr=72,
        baseline_sbp=118,
        baseline_dbp=76,
        egfr=105,
        alt=25,
        conditions=[],
        medications=[],
        scenario="Baseline healthy patient for comparison",
        investor_story="Reference case showing normal physiology simulation"
    ),
    
    "elderly_polypharmacy": PatientProfile(
        archetype=PatientArchetype.ELDERLY_POLYPHARMACY,
        name="Margaret Williams",
        description="78-year-old with multiple chronic conditions on 8+ medications",
        age=78,
        sex="F",
        weight_kg=65,
        height_cm=162,
        baseline_hr=68,
        baseline_sbp=142,
        baseline_dbp=82,
        egfr=48,  # Stage 3a CKD
        alt=28,
        conditions=["hypertension", "type2_diabetes", "osteoarthritis", "atrial_fibrillation", "gerd"],
        medications=[
            {"drug": "lisinopril", "dose_mg": 10, "frequency_hours": 24},
            {"drug": "metoprolol", "dose_mg": 25, "frequency_hours": 12},
            {"drug": "metformin", "dose_mg": 500, "frequency_hours": 12},
            {"drug": "warfarin", "dose_mg": 5, "frequency_hours": 24},
            {"drug": "omeprazole", "dose_mg": 20, "frequency_hours": 24},
            {"drug": "atorvastatin", "dose_mg": 20, "frequency_hours": 24},
            {"drug": "acetaminophen", "dose_mg": 500, "frequency_hours": 8},
            {"drug": "calcium", "dose_mg": 600, "frequency_hours": 12}
        ],
        scenario="Complex elderly patient where interaction detection is critical",
        investor_story="This is WHO we built this for. 40% of hospitalizations in this population are medication-related. Our platform detects the warfarin-NSAID interaction that kills 16,000 Americans annually."
    ),
    
    "heart_failure": PatientProfile(
        archetype=PatientArchetype.HEART_FAILURE,
        name="Robert Johnson",
        description="65-year-old with HFrEF on guideline-directed medical therapy",
        age=65,
        sex="M",
        weight_kg=88,
        height_cm=175,
        baseline_hr=72,
        baseline_sbp=108,
        baseline_dbp=68,
        egfr=55,
        alt=32,
        ejection_fraction=35,
        conditions=["heart_failure", "hypertension", "type2_diabetes"],
        medications=[
            {"drug": "lisinopril", "dose_mg": 20, "frequency_hours": 24},
            {"drug": "carvedilol", "dose_mg": 25, "frequency_hours": 12},
            {"drug": "spironolactone", "dose_mg": 25, "frequency_hours": 24},
            {"drug": "furosemide", "dose_mg": 40, "frequency_hours": 12},
            {"drug": "empagliflozin", "dose_mg": 10, "frequency_hours": 24}
        ],
        scenario="Heart failure patient where fluid balance and cardiac output are critical",
        investor_story="Heart failure is a $30B market. This patient's digital twin predicts decompensation BEFORE it happens, reducing the $15,000 average hospitalization cost."
    ),
    
    "diabetic_ckd": PatientProfile(
        archetype=PatientArchetype.DIABETIC_CKD,
        name="Maria Garcia",
        description="58-year-old with T2DM and Stage 4 CKD",
        age=58,
        sex="F",
        weight_kg=72,
        height_cm=160,
        baseline_hr=78,
        baseline_sbp=138,
        baseline_dbp=84,
        egfr=22,  # Stage 4 CKD
        alt=24,
        conditions=["type2_diabetes", "ckd", "hypertension", "anemia"],
        medications=[
            {"drug": "lisinopril", "dose_mg": 5, "frequency_hours": 24},  # Reduced for CKD
            {"drug": "insulin_glargine", "dose_mg": 20, "frequency_hours": 24},
            {"drug": "empagliflozin", "dose_mg": 10, "frequency_hours": 24},
            {"drug": "calcium_carbonate", "dose_mg": 500, "frequency_hours": 8}
        ],
        scenario="Kidney disease patient requiring dose adjustments for renal function",
        investor_story="37 million Americans have CKD. Renally-cleared drugs accumulate dangerously. Our simulation adjusts for eGFR automatically - something EHRs don't do."
    ),
    
    "post_mi": PatientProfile(
        archetype=PatientArchetype.POST_MI,
        name="James Miller",
        description="52-year-old, 3 weeks post-STEMI with 2 stents",
        age=52,
        sex="M",
        weight_kg=95,
        height_cm=180,
        baseline_hr=64,
        baseline_sbp=122,
        baseline_dbp=78,
        egfr=85,
        alt=42,
        ejection_fraction=45,
        conditions=["post_mi", "hyperlipidemia", "hypertension"],
        medications=[
            {"drug": "aspirin", "dose_mg": 81, "frequency_hours": 24},
            {"drug": "clopidogrel", "dose_mg": 75, "frequency_hours": 24},
            {"drug": "atorvastatin", "dose_mg": 80, "frequency_hours": 24},
            {"drug": "metoprolol", "dose_mg": 50, "frequency_hours": 12},
            {"drug": "lisinopril", "dose_mg": 10, "frequency_hours": 24}
        ],
        scenario="Post-MI patient on dual antiplatelet where bleeding risk is critical",
        investor_story="Post-MI patients on DAPT have 2-3% annual major bleeding risk. Adding an NSAID for pain increases this 3-fold. Our platform catches this in real-time."
    ),
}


class PatientArchetypeLibrary:
    """
    Access to patient archetypes for simulation demos.
    """
    
    def __init__(self):
        self.patients = PATIENT_ARCHETYPES
    
    def get_patient(self, archetype_key: str) -> Optional[PatientProfile]:
        """Get patient by archetype key."""
        return self.patients.get(archetype_key)
    
    def list_all(self) -> List[Dict[str, Any]]:
        """List all patients."""
        return [
            {
                "key": key,
                "name": p.name,
                "archetype": p.archetype.value,
                "description": p.description,
                "age": p.age,
                "medication_count": len(p.medications),
                "condition_count": len(p.conditions)
            }
            for key, p in self.patients.items()
        ]
    
    def get_investor_demos(self) -> List[Dict[str, Any]]:
        """Get patients with investor stories."""
        return [
            {
                "key": key,
                "name": p.name,
                "scenario": p.scenario,
                "investor_story": p.investor_story,
                "simulation_input": p.to_simulation_input()
            }
            for key, p in self.patients.items()
            if p.investor_story
        ]


# Global instance
patient_library = PatientArchetypeLibrary()
