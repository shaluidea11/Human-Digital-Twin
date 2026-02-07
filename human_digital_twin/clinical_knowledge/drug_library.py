"""
Drug Knowledge Base.

Clinically-informed drug taxonomy for investor credibility.

NOTE: These are LITERATURE-REFERENCED parameters for simulation,
NOT clinical prescribing guidance. Values are illustrative.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum


class DrugClass(str, Enum):
    """Pharmacological drug classes."""
    # Cardiovascular
    ACE_INHIBITOR = "ace_inhibitor"
    ARB = "arb"
    BETA_BLOCKER = "beta_blocker"
    CALCIUM_CHANNEL_BLOCKER = "ccb"
    DIURETIC_LOOP = "diuretic_loop"
    DIURETIC_THIAZIDE = "diuretic_thiazide"
    DIURETIC_POTASSIUM_SPARING = "diuretic_k_sparing"
    STATIN = "statin"
    ANTICOAGULANT = "anticoagulant"
    ANTIPLATELET = "antiplatelet"
    
    # Metabolic
    METFORMIN = "metformin"
    SULFONYLUREA = "sulfonylurea"
    DPP4_INHIBITOR = "dpp4_inhibitor"
    SGLT2_INHIBITOR = "sglt2_inhibitor"
    GLP1_AGONIST = "glp1_agonist"
    INSULIN = "insulin"
    
    # Pain/Inflammation
    NSAID = "nsaid"
    OPIOID = "opioid"
    ACETAMINOPHEN = "acetaminophen"
    CORTICOSTEROID = "corticosteroid"
    
    # CNS
    SSRI = "ssri"
    SNRI = "snri"
    BENZODIAZEPINE = "benzodiazepine"
    ANTIPSYCHOTIC = "antipsychotic"
    
    # Other
    PPI = "ppi"
    ANTIBIOTIC = "antibiotic"
    THYROID = "thyroid"


@dataclass
class DrugProfile:
    """
    Drug simulation profile with literature references.
    
    NOTE: These parameters are for SIMULATION PLAUSIBILITY,
    not clinical accuracy. References indicate source of estimates.
    """
    name: str
    drug_class: DrugClass
    
    # Pharmacokinetics (ILLUSTRATIVE)
    half_life_hours: float  # Elimination half-life
    time_to_peak_hours: float  # Tmax
    bioavailability: float  # 0-1
    protein_binding: float  # 0-1
    
    # Organ effects (RELATIVE, not absolute)
    kidney_load: float  # 0-1, renal clearance dependence
    liver_load: float  # 0-1, hepatic metabolism dependence
    cardiac_effect: float  # -1 to 1, negative = protective
    
    # Simulation parameters
    typical_dose_mg: float
    max_daily_dose_mg: float
    onset_hours: float
    duration_hours: float
    
    # Literature reference (for credibility)
    reference: str
    reference_year: int
    
    # Interaction profile
    cyp_substrate: List[str] = field(default_factory=list)  # CYP450 metabolism
    cyp_inhibitor: List[str] = field(default_factory=list)
    cyp_inducer: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "drug_class": self.drug_class.value,
            "pharmacokinetics": {
                "half_life_hours": self.half_life_hours,
                "time_to_peak_hours": self.time_to_peak_hours,
                "bioavailability": self.bioavailability,
                "protein_binding": self.protein_binding
            },
            "organ_effects": {
                "kidney_load": self.kidney_load,
                "liver_load": self.liver_load,
                "cardiac_effect": self.cardiac_effect
            },
            "dosing": {
                "typical_dose_mg": self.typical_dose_mg,
                "max_daily_dose_mg": self.max_daily_dose_mg,
                "onset_hours": self.onset_hours,
                "duration_hours": self.duration_hours
            },
            "reference": f"{self.reference} ({self.reference_year})",
            "cyp_profile": {
                "substrate": self.cyp_substrate,
                "inhibitor": self.cyp_inhibitor,
                "inducer": self.cyp_inducer
            }
        }


# ============================================================================
# DRUG LIBRARY
# Literature-referenced for investor credibility
# ============================================================================

DRUG_LIBRARY: Dict[str, DrugProfile] = {
    
    # =========================================================================
    # ACE INHIBITORS
    # Reference: Goodman & Gilman's, 13th ed.
    # =========================================================================
    
    "lisinopril": DrugProfile(
        name="Lisinopril",
        drug_class=DrugClass.ACE_INHIBITOR,
        half_life_hours=12,
        time_to_peak_hours=6,
        bioavailability=0.25,
        protein_binding=0.0,  # Minimal
        kidney_load=0.9,  # Renally cleared
        liver_load=0.1,
        cardiac_effect=-0.3,  # Protective
        typical_dose_mg=10,
        max_daily_dose_mg=40,
        onset_hours=1,
        duration_hours=24,
        reference="Goodman & Gilman's Pharmacological Basis of Therapeutics",
        reference_year=2018
    ),
    
    "enalapril": DrugProfile(
        name="Enalapril",
        drug_class=DrugClass.ACE_INHIBITOR,
        half_life_hours=11,
        time_to_peak_hours=4,
        bioavailability=0.60,
        protein_binding=0.50,
        kidney_load=0.85,
        liver_load=0.3,  # Prodrug, hepatic activation
        cardiac_effect=-0.3,
        typical_dose_mg=10,
        max_daily_dose_mg=40,
        onset_hours=1,
        duration_hours=24,
        reference="Goodman & Gilman's",
        reference_year=2018
    ),
    
    # =========================================================================
    # BETA BLOCKERS
    # Reference: Katzung Basic & Clinical Pharmacology, 14th ed.
    # =========================================================================
    
    "metoprolol": DrugProfile(
        name="Metoprolol",
        drug_class=DrugClass.BETA_BLOCKER,
        half_life_hours=3.5,
        time_to_peak_hours=1.5,
        bioavailability=0.50,
        protein_binding=0.12,
        kidney_load=0.05,
        liver_load=0.95,  # Extensive hepatic metabolism
        cardiac_effect=-0.4,  # HR reduction
        typical_dose_mg=50,
        max_daily_dose_mg=400,
        onset_hours=1,
        duration_hours=12,
        reference="Katzung Basic & Clinical Pharmacology",
        reference_year=2017,
        cyp_substrate=["CYP2D6"]
    ),
    
    "carvedilol": DrugProfile(
        name="Carvedilol",
        drug_class=DrugClass.BETA_BLOCKER,
        half_life_hours=7,
        time_to_peak_hours=1.5,
        bioavailability=0.25,
        protein_binding=0.98,
        kidney_load=0.02,
        liver_load=0.98,
        cardiac_effect=-0.5,  # Strong HR reduction
        typical_dose_mg=12.5,
        max_daily_dose_mg=50,
        onset_hours=1,
        duration_hours=12,
        reference="Katzung Basic & Clinical Pharmacology",
        reference_year=2017,
        cyp_substrate=["CYP2D6", "CYP2C9"]
    ),
    
    # =========================================================================
    # DIURETICS
    # Reference: DiPiro Pharmacotherapy, 11th ed.
    # =========================================================================
    
    "furosemide": DrugProfile(
        name="Furosemide",
        drug_class=DrugClass.DIURETIC_LOOP,
        half_life_hours=1.5,
        time_to_peak_hours=1,
        bioavailability=0.50,
        protein_binding=0.95,
        kidney_load=0.65,
        liver_load=0.35,
        cardiac_effect=0.0,  # Indirect via volume
        typical_dose_mg=40,
        max_daily_dose_mg=600,
        onset_hours=0.5,
        duration_hours=6,
        reference="DiPiro Pharmacotherapy: A Pathophysiologic Approach",
        reference_year=2020
    ),
    
    "spironolactone": DrugProfile(
        name="Spironolactone",
        drug_class=DrugClass.DIURETIC_POTASSIUM_SPARING,
        half_life_hours=1.4,  # Active metabolites longer
        time_to_peak_hours=3,
        bioavailability=0.90,
        protein_binding=0.90,
        kidney_load=0.1,
        liver_load=0.9,
        cardiac_effect=-0.2,  # Mild protective
        typical_dose_mg=25,
        max_daily_dose_mg=200,
        onset_hours=2,
        duration_hours=24,
        reference="DiPiro Pharmacotherapy",
        reference_year=2020
    ),
    
    # =========================================================================
    # DIABETES MEDICATIONS
    # Reference: ADA Standards of Medical Care in Diabetes
    # =========================================================================
    
    "metformin": DrugProfile(
        name="Metformin",
        drug_class=DrugClass.METFORMIN,
        half_life_hours=5,
        time_to_peak_hours=2.5,
        bioavailability=0.55,
        protein_binding=0.0,
        kidney_load=0.95,  # Renally cleared, unchanged
        liver_load=0.05,
        cardiac_effect=0.0,
        typical_dose_mg=500,
        max_daily_dose_mg=2550,
        onset_hours=2,
        duration_hours=12,
        reference="ADA Standards of Medical Care in Diabetes",
        reference_year=2023
    ),
    
    "empagliflozin": DrugProfile(
        name="Empagliflozin",
        drug_class=DrugClass.SGLT2_INHIBITOR,
        half_life_hours=12,
        time_to_peak_hours=1.5,
        bioavailability=0.78,
        protein_binding=0.86,
        kidney_load=0.55,
        liver_load=0.45,
        cardiac_effect=-0.3,  # Cardioprotective per EMPA-REG
        typical_dose_mg=10,
        max_daily_dose_mg=25,
        onset_hours=1,
        duration_hours=24,
        reference="EMPA-REG OUTCOME Trial, NEJM",
        reference_year=2015
    ),
    
    # =========================================================================
    # NSAIDs
    # Reference: FDA Drug Safety Communication
    # =========================================================================
    
    "ibuprofen": DrugProfile(
        name="Ibuprofen",
        drug_class=DrugClass.NSAID,
        half_life_hours=2,
        time_to_peak_hours=1,
        bioavailability=0.80,
        protein_binding=0.99,
        kidney_load=0.1,
        liver_load=0.9,
        cardiac_effect=0.2,  # Slight CV risk
        typical_dose_mg=400,
        max_daily_dose_mg=3200,
        onset_hours=0.5,
        duration_hours=6,
        reference="FDA Drug Safety Communication",
        reference_year=2015,
        cyp_substrate=["CYP2C9"]
    ),
    
    # =========================================================================
    # STATINS
    # Reference: ACC/AHA Cholesterol Guidelines
    # =========================================================================
    
    "atorvastatin": DrugProfile(
        name="Atorvastatin",
        drug_class=DrugClass.STATIN,
        half_life_hours=14,
        time_to_peak_hours=2,
        bioavailability=0.14,
        protein_binding=0.98,
        kidney_load=0.02,
        liver_load=0.98,
        cardiac_effect=-0.2,  # LDL reduction
        typical_dose_mg=20,
        max_daily_dose_mg=80,
        onset_hours=2,
        duration_hours=24,
        reference="ACC/AHA Cholesterol Guidelines",
        reference_year=2018,
        cyp_substrate=["CYP3A4"]
    ),
}


class DrugKnowledgeBase:
    """
    Access to drug simulation parameters.
    
    Provides literature-referenced parameters for simulation credibility.
    """
    
    def __init__(self):
        self.drugs = DRUG_LIBRARY
    
    def get_drug(self, name: str) -> Optional[DrugProfile]:
        """Get drug profile by name (case-insensitive)."""
        return self.drugs.get(name.lower())
    
    def get_by_class(self, drug_class: DrugClass) -> List[DrugProfile]:
        """Get all drugs in a class."""
        return [d for d in self.drugs.values() if d.drug_class == drug_class]
    
    def get_all_classes(self) -> Dict[str, int]:
        """Get count of drugs per class."""
        counts = {}
        for drug in self.drugs.values():
            class_name = drug.drug_class.value
            counts[class_name] = counts.get(class_name, 0) + 1
        return counts
    
    def get_high_kidney_load(self, threshold: float = 0.7) -> List[DrugProfile]:
        """Get drugs with high renal dependence."""
        return [d for d in self.drugs.values() if d.kidney_load >= threshold]
    
    def get_high_liver_load(self, threshold: float = 0.7) -> List[DrugProfile]:
        """Get drugs with high hepatic dependence."""
        return [d for d in self.drugs.values() if d.liver_load >= threshold]
    
    def get_cyp_interactions(self, substrate: str) -> Dict[str, List[str]]:
        """Find potential CYP-mediated interactions."""
        inhibitors = []
        inducers = []
        
        for drug in self.drugs.values():
            if substrate in drug.cyp_inhibitor:
                inhibitors.append(drug.name)
            if substrate in drug.cyp_inducer:
                inducers.append(drug.name)
        
        return {"inhibitors": inhibitors, "inducers": inducers}
    
    def list_all(self) -> Dict[str, Any]:
        """List all drugs with summary."""
        return {
            "total_drugs": len(self.drugs),
            "classes": self.get_all_classes(),
            "drugs": [d.to_dict() for d in self.drugs.values()]
        }


# Global instance
drug_kb = DrugKnowledgeBase()
