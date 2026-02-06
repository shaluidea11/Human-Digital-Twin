"""
DrugBodyModel - Drug ↔ Body Interaction Modeling.

Models how drugs affect the body beyond simple drug-drug interactions.
Considers patient-specific factors like age, weight, organ function.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Any, List, Optional, Tuple

from human_digital_twin.simulation_orchestrator import TwinState
from human_digital_twin.iril.schemas import AlertSeverity


@dataclass
class BodyResponse:
    """
    Response of the body to a drug.
    """
    drug_name: str
    response_type: str  # "therapeutic", "adverse", "allergic", "none"
    affected_systems: List[str]  # e.g., ["cardiovascular", "renal", "hepatic"]
    severity: str
    onset_hours: float
    duration_hours: float
    description: str
    recommendations: List[str]
    patient_specific_factors: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "drug_name": self.drug_name,
            "response_type": self.response_type,
            "affected_systems": self.affected_systems,
            "severity": self.severity,
            "onset_hours": self.onset_hours,
            "duration_hours": self.duration_hours,
            "description": self.description,
            "recommendations": self.recommendations,
            "patient_specific_factors": self.patient_specific_factors
        }


@dataclass
class OrganImpact:
    """
    Impact of a drug on a specific organ system.
    """
    organ_system: str
    drug_name: str
    impact_type: str  # "stress", "protection", "neutral"
    magnitude: float  # 0-1 scale
    is_reversible: bool
    monitoring_needed: List[str]  # Labs or vitals to monitor
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "organ_system": self.organ_system,
            "drug_name": self.drug_name,
            "impact_type": self.impact_type,
            "magnitude": self.magnitude,
            "is_reversible": self.is_reversible,
            "monitoring_needed": self.monitoring_needed
        }


class DrugBodyModel:
    """
    Models drug ↔ body interactions beyond simple drug-drug.
    
    Considers:
    - Patient-specific pharmacodynamics
    - Age-related sensitivity changes
    - Organ function effects on drug response
    - Comorbidity impacts
    - Genetic factors (when available)
    """
    
    # Drug effects on organ systems
    # Format: drug -> organ -> {type, magnitude, reversible, monitoring}
    DRUG_ORGAN_EFFECTS: Dict[str, Dict[str, Dict[str, Any]]] = {
        "metformin": {
            "renal": {
                "type": "neutral",
                "magnitude": 0.0,
                "reversible": True,
                "monitoring": ["creatinine", "eGFR"],
                "contraindicated_if_impaired": True,
                "impairment_threshold": 30  # eGFR < 30
            },
            "hepatic": {
                "type": "protection",
                "magnitude": 0.1,
                "reversible": True,
                "monitoring": ["ALT", "AST"]
            },
            "gastrointestinal": {
                "type": "stress",
                "magnitude": 0.3,
                "reversible": True,
                "monitoring": [],
                "common_side_effects": ["nausea", "diarrhea", "abdominal discomfort"]
            }
        },
        "atorvastatin": {
            "hepatic": {
                "type": "stress",
                "magnitude": 0.2,
                "reversible": True,
                "monitoring": ["ALT", "AST"],
                "contraindicated_if_impaired": True
            },
            "muscular": {
                "type": "stress",
                "magnitude": 0.15,
                "reversible": True,
                "monitoring": ["CK"],
                "rare_effects": ["myopathy", "rhabdomyolysis"]
            }
        },
        "lisinopril": {
            "renal": {
                "type": "protection",
                "magnitude": 0.2,
                "reversible": True,
                "monitoring": ["creatinine", "potassium"]
            },
            "cardiovascular": {
                "type": "protection",
                "magnitude": 0.3,
                "reversible": True,
                "monitoring": ["blood_pressure"]
            }
        },
        "warfarin": {
            "hepatic": {
                "type": "neutral",
                "magnitude": 0.0,
                "reversible": True,
                "monitoring": ["INR", "PT"]
            },
            "hematologic": {
                "type": "stress",
                "magnitude": 0.4,
                "reversible": True,
                "monitoring": ["INR", "hemoglobin"],
                "risks": ["bleeding"]
            }
        },
        "ibuprofen": {
            "renal": {
                "type": "stress",
                "magnitude": 0.25,
                "reversible": True,
                "monitoring": ["creatinine", "BUN"]
            },
            "gastrointestinal": {
                "type": "stress",
                "magnitude": 0.35,
                "reversible": True,
                "monitoring": [],
                "risks": ["ulcer", "GI bleeding"]
            },
            "cardiovascular": {
                "type": "stress",
                "magnitude": 0.1,
                "reversible": True,
                "monitoring": ["blood_pressure"]
            }
        },
        "acetaminophen": {
            "hepatic": {
                "type": "stress",
                "magnitude": 0.3,
                "reversible": True,
                "monitoring": ["ALT", "AST"],
                "dose_dependent": True,
                "max_daily_mg": 3000
            }
        }
    }
    
    # Age-related sensitivity adjustments
    AGE_SENSITIVITY = {
        "elderly": {  # > 65
            "sedatives": 1.5,
            "anticholinergics": 1.4,
            "anticoagulants": 1.3,
            "opioids": 1.4,
            "default": 1.2
        },
        "pediatric": {  # < 18
            "fluoroquinolones": 1.5,
            "tetracyclines": 1.5,
            "default": 1.1
        }
    }
    
    # Condition-specific contraindications
    CONDITION_CONTRAINDICATIONS: Dict[str, List[str]] = {
        "renal_failure": ["metformin", "nsaids", "lithium"],
        "liver_disease": ["acetaminophen_high_dose", "atorvastatin", "valproate"],
        "heart_failure": ["nsaids", "thiazolidinediones"],
        "bleeding_disorder": ["aspirin", "warfarin", "nsaids"],
        "asthma": ["beta_blockers", "aspirin", "nsaids"]
    }
    
    def __init__(self):
        """Initialize the drug-body model."""
        pass
    
    async def predict_body_response(
        self,
        drug: str,
        current_state: TwinState,
        dose_mg: Optional[float] = None
    ) -> BodyResponse:
        """
        Predict how the patient's body will respond to a drug.
        
        Args:
            drug: Drug name
            current_state: Patient's current TwinState
            dose_mg: Optional dose for dose-dependent effects
            
        Returns:
            BodyResponse with predicted effects
        """
        drug_lower = drug.lower().replace(" ", "_")
        
        # Get affected organ systems
        affected_systems = []
        if drug_lower in self.DRUG_ORGAN_EFFECTS:
            affected_systems = list(self.DRUG_ORGAN_EFFECTS[drug_lower].keys())
        
        # Check for contraindications
        contraindications = self._check_contraindications(drug_lower, current_state)
        
        # Determine response type
        if contraindications:
            response_type = "adverse"
            severity = "high"
            description = f"Drug may be contraindicated: {', '.join(contraindications)}"
        else:
            response_type = "therapeutic"
            severity = "low"
            description = f"Expected therapeutic response with monitoring for {', '.join(affected_systems)}"
        
        # Get patient-specific factors
        patient_factors = self._identify_patient_factors(current_state, drug_lower)
        
        # Calculate onset and duration
        onset = 1.0
        duration = 24.0
        
        # Generate recommendations
        recommendations = self._generate_body_recommendations(
            drug_lower, affected_systems, patient_factors
        )
        
        return BodyResponse(
            drug_name=drug,
            response_type=response_type,
            affected_systems=affected_systems,
            severity=severity,
            onset_hours=onset,
            duration_hours=duration,
            description=description,
            recommendations=recommendations,
            patient_specific_factors=patient_factors
        )
    
    async def assess_organ_impacts(
        self,
        drugs: List[str],
        current_state: TwinState
    ) -> List[OrganImpact]:
        """
        Assess cumulative impact of all drugs on organ systems.
        
        Args:
            drugs: List of current medications
            current_state: Patient's TwinState
            
        Returns:
            List of OrganImpact objects
        """
        # Aggregate impacts by organ
        organ_impacts: Dict[str, Dict[str, Any]] = {}
        
        for drug in drugs:
            drug_lower = drug.lower().replace(" ", "_")
            
            if drug_lower not in self.DRUG_ORGAN_EFFECTS:
                continue
            
            for organ, effect in self.DRUG_ORGAN_EFFECTS[drug_lower].items():
                if organ not in organ_impacts:
                    organ_impacts[organ] = {
                        "drugs": [],
                        "total_stress": 0,
                        "total_protection": 0,
                        "monitoring": set(),
                        "reversible": True
                    }
                
                organ_impacts[organ]["drugs"].append(drug)
                
                if effect["type"] == "stress":
                    organ_impacts[organ]["total_stress"] += effect["magnitude"]
                elif effect["type"] == "protection":
                    organ_impacts[organ]["total_protection"] += effect["magnitude"]
                
                organ_impacts[organ]["monitoring"].update(effect.get("monitoring", []))
                organ_impacts[organ]["reversible"] &= effect.get("reversible", True)
        
        # Convert to OrganImpact objects
        impacts = []
        for organ, data in organ_impacts.items():
            net_impact = data["total_stress"] - data["total_protection"]
            
            if net_impact > 0.1:
                impact_type = "stress"
            elif net_impact < -0.1:
                impact_type = "protection"
            else:
                impact_type = "neutral"
            
            impacts.append(OrganImpact(
                organ_system=organ,
                drug_name=", ".join(data["drugs"]),
                impact_type=impact_type,
                magnitude=abs(net_impact),
                is_reversible=data["reversible"],
                monitoring_needed=list(data["monitoring"])
            ))
        
        return impacts
    
    def get_age_sensitivity_factor(
        self,
        age: int,
        drug_class: str
    ) -> float:
        """
        Get age-related sensitivity adjustment factor.
        
        Args:
            age: Patient age
            drug_class: Drug class (e.g., "sedatives", "anticoagulants")
            
        Returns:
            Sensitivity multiplier (1.0 = normal, >1 = increased sensitivity)
        """
        if age > 65:
            sensitivity = self.AGE_SENSITIVITY.get("elderly", {})
            return sensitivity.get(drug_class, sensitivity.get("default", 1.0))
        elif age < 18:
            sensitivity = self.AGE_SENSITIVITY.get("pediatric", {})
            return sensitivity.get(drug_class, sensitivity.get("default", 1.0))
        else:
            return 1.0
    
    def _check_contraindications(
        self,
        drug: str,
        state: TwinState
    ) -> List[str]:
        """Check for condition-based contraindications."""
        contraindications = []
        
        # Get patient conditions
        conditions = getattr(state, 'conditions', []) or []
        if hasattr(state, 'medical_history'):
            conditions = conditions + (state.medical_history or [])
        
        for condition, contraindicated_drugs in self.CONDITION_CONTRAINDICATIONS.items():
            if drug in contraindicated_drugs:
                # Check if patient has this condition
                condition_keywords = condition.replace("_", " ").split()
                for patient_condition in conditions:
                    if any(kw in patient_condition.lower() for kw in condition_keywords):
                        contraindications.append(f"Contraindicated with {condition}")
                        break
        
        return contraindications
    
    def _identify_patient_factors(
        self,
        state: TwinState,
        drug: str
    ) -> List[str]:
        """Identify patient-specific factors affecting drug response."""
        factors = []
        
        # Age factors
        if state.age > 65:
            factors.append("Age > 65: May require dose adjustment")
        elif state.age < 18:
            factors.append("Pediatric patient: Verify age-appropriate dosing")
        
        # Weight factors
        if hasattr(state, 'bmi') and state.bmi:
            if state.bmi > 30:
                factors.append("BMI > 30: May affect drug distribution")
            elif state.bmi < 18.5:
                factors.append("Low BMI: May require dose reduction")
        
        # Renal function
        if drug in self.DRUG_ORGAN_EFFECTS:
            if "renal" in self.DRUG_ORGAN_EFFECTS[drug]:
                renal_data = self.DRUG_ORGAN_EFFECTS[drug]["renal"]
                if renal_data.get("contraindicated_if_impaired"):
                    factors.append(f"Renal function monitoring required (threshold eGFR: {renal_data.get('impairment_threshold', 'N/A')})")
        
        return factors
    
    def _generate_body_recommendations(
        self,
        drug: str,
        affected_systems: List[str],
        patient_factors: List[str]
    ) -> List[str]:
        """Generate recommendations based on body response."""
        recommendations = []
        
        if "renal" in affected_systems:
            recommendations.append("Monitor renal function (creatinine, eGFR)")
        
        if "hepatic" in affected_systems:
            recommendations.append("Monitor liver function (ALT, AST)")
        
        if "gastrointestinal" in affected_systems:
            recommendations.append("Take with food to reduce GI side effects")
        
        if "hematologic" in affected_systems:
            recommendations.append("Watch for signs of bleeding; regular INR monitoring")
        
        if any("Age > 65" in f for f in patient_factors):
            recommendations.append("Consider lower starting dose due to age")
        
        if not recommendations:
            recommendations.append("No specific precautions identified")
        
        return recommendations
