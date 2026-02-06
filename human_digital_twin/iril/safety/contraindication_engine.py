"""
ContraindicationEngine - Clinical Contraindication Detection.

Identifies clinical contraindications based on patient conditions,
lab values, and other risk factors.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Any, List, Optional, Set
from enum import Enum

from human_digital_twin.simulation_orchestrator import TwinState
from human_digital_twin.iril.schemas import AlertSeverity


@dataclass
class Contraindication:
    """A clinical contraindication."""
    drug_name: str
    contraindication_type: str  # "absolute", "relative", "caution"
    reason: str
    affected_condition_or_lab: str
    severity: AlertSeverity
    recommendation: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "drug_name": self.drug_name,
            "contraindication_type": self.contraindication_type,
            "reason": self.reason,
            "affected_condition_or_lab": self.affected_condition_or_lab,
            "severity": self.severity.value,
            "recommendation": self.recommendation
        }


class ContraindicationEngine:
    """
    Detects clinical contraindications for medications.
    
    Uses:
    - Condition-based contraindications
    - Lab value-based contraindications
    - Vital sign-based contraindications
    - Age-based contraindications
    """
    
    # Drug contraindications by condition
    # Format: drug -> condition_keyword -> {type, reason, recommendation}
    CONDITION_CONTRAINDICATIONS: Dict[str, Dict[str, Dict[str, str]]] = {
        "metformin": {
            "renal_failure": {
                "type": "absolute",
                "reason": "Risk of lactic acidosis in severe renal impairment",
                "recommendation": "Do not use if eGFR < 30. Use with caution if eGFR 30-45."
            },
            "liver_disease": {
                "type": "relative",
                "reason": "Reduced lactate clearance increases lactic acidosis risk",
                "recommendation": "Avoid in hepatic impairment."
            }
        },
        "nsaids": {
            "renal": {
                "type": "relative",
                "reason": "NSAIDs can worsen renal function",
                "recommendation": "Use lowest effective dose for shortest duration."
            },
            "heart_failure": {
                "type": "relative",
                "reason": "NSAIDs can cause fluid retention and worsen heart failure",
                "recommendation": "Avoid or use with close monitoring."
            },
            "ulcer": {
                "type": "absolute",
                "reason": "High risk of GI bleeding with active ulcer disease",
                "recommendation": "Avoid. Consider acetaminophen instead."
            },
            "bleeding": {
                "type": "relative",
                "reason": "Increased bleeding risk",
                "recommendation": "Use with caution. Avoid with anticoagulants."
            }
        },
        "aspirin": {
            "bleeding": {
                "type": "relative",
                "reason": "Increased bleeding risk",
                "recommendation": "Monitor for signs of bleeding."
            },
            "asthma": {
                "type": "relative",
                "reason": "Can trigger aspirin-exacerbated respiratory disease",
                "recommendation": "Avoid in aspirin-sensitive asthma."
            },
            "reye_syndrome": {
                "type": "absolute",
                "reason": "Reye's syndrome risk in children with viral illness",
                "recommendation": "Do not give to children under 18 with viral illness."
            }
        },
        "warfarin": {
            "bleeding": {
                "type": "relative",
                "reason": "Already elevated bleeding risk",
                "recommendation": "Requires careful INR monitoring."
            },
            "liver_disease": {
                "type": "relative",
                "reason": "Altered protein synthesis affects metabolism",
                "recommendation": "May require dose reduction."
            }
        },
        "beta_blockers": {
            "asthma": {
                "type": "relative",
                "reason": "Can cause bronchospasm",
                "recommendation": "Use cardioselective beta-blockers if needed."
            },
            "bradycardia": {
                "type": "relative",
                "reason": "Can worsen heart rate",
                "recommendation": "Avoid if HR < 50 bpm."
            }
        },
        "ace_inhibitors": {
            "hyperkalemia": {
                "type": "relative",
                "reason": "Can increase potassium levels",
                "recommendation": "Monitor potassium regularly."
            },
            "renal_artery_stenosis": {
                "type": "absolute",
                "reason": "Can cause acute renal failure in bilateral RAS",
                "recommendation": "Contraindicated in bilateral renal artery stenosis."
            },
            "pregnancy": {
                "type": "absolute",
                "reason": "Teratogenic in 2nd and 3rd trimesters",
                "recommendation": "Discontinue immediately if pregnancy confirmed."
            }
        },
        "statins": {
            "liver_disease": {
                "type": "relative",
                "reason": "Can cause hepatotoxicity",
                "recommendation": "Avoid if active liver disease. Monitor LFTs."
            },
            "myopathy": {
                "type": "relative",
                "reason": "Increased risk of statin-induced myopathy",
                "recommendation": "Use lowest effective dose. Monitor CK if symptoms."
            }
        }
    }
    
    # Lab value-based contraindications
    # Format: drug -> lab -> {threshold, operator, type, reason, recommendation}
    LAB_CONTRAINDICATIONS: Dict[str, Dict[str, Dict[str, Any]]] = {
        "metformin": {
            "eGFR": {
                "threshold": 30,
                "operator": "<",
                "type": "absolute",
                "reason": "Contraindicated in severe renal impairment",
                "recommendation": "Do not initiate. Discontinue if eGFR falls below 30."
            },
            "creatinine": {
                "threshold": 1.5,
                "operator": ">",
                "type": "caution",
                "reason": "Elevated creatinine suggests reduced renal function",
                "recommendation": "Check eGFR before initiating."
            }
        },
        "potassium_sparing_diuretics": {
            "potassium": {
                "threshold": 5.0,
                "operator": ">",
                "type": "relative",
                "reason": "Risk of dangerous hyperkalemia",
                "recommendation": "Monitor potassium closely."
            }
        },
        "warfarin": {
            "INR": {
                "threshold": 4.0,
                "operator": ">",
                "type": "caution",
                "reason": "INR already elevated - increased bleeding risk",
                "recommendation": "Hold dose. Reassess when INR stabilizes."
            }
        }
    }
    
    def __init__(self):
        """Initialize the contraindication engine."""
        pass
    
    async def check_contraindications(
        self,
        drug: str,
        current_state: TwinState,
        labs: Optional[Dict[str, float]] = None
    ) -> List[Contraindication]:
        """
        Check for all contraindications for a drug.
        
        Args:
            drug: Drug name to check
            current_state: Patient's current TwinState
            labs: Optional dict of current lab values
            
        Returns:
            List of Contraindication objects
        """
        contraindications = []
        
        drug_lower = drug.lower().replace(" ", "_")
        
        # Check condition-based contraindications
        condition_contras = self._check_condition_contraindications(
            drug_lower, current_state
        )
        contraindications.extend(condition_contras)
        
        # Check lab-based contraindications
        if labs:
            lab_contras = self._check_lab_contraindications(
                drug_lower, labs
            )
            contraindications.extend(lab_contras)
        
        # Check age-based contraindications
        age_contras = self._check_age_contraindications(
            drug_lower, current_state.age
        )
        contraindications.extend(age_contras)
        
        return contraindications
    
    def _check_condition_contraindications(
        self,
        drug: str,
        state: TwinState
    ) -> List[Contraindication]:
        """Check for condition-based contraindications."""
        contraindications = []
        
        # Get patient conditions
        conditions = getattr(state, 'conditions', []) or []
        if hasattr(state, 'medical_history'):
            conditions = conditions + (state.medical_history or [])
        
        condition_text = " ".join(conditions).lower()
        
        # Check if drug has known contraindications
        if drug not in self.CONDITION_CONTRAINDICATIONS:
            # Check by drug class
            drug_class = self._identify_drug_class(drug)
            if drug_class in self.CONDITION_CONTRAINDICATIONS:
                drug = drug_class
            else:
                return []
        
        for condition_keyword, contra_info in self.CONDITION_CONTRAINDICATIONS.get(drug, {}).items():
            if condition_keyword in condition_text:
                severity = self._type_to_severity(contra_info["type"])
                contraindications.append(Contraindication(
                    drug_name=drug,
                    contraindication_type=contra_info["type"],
                    reason=contra_info["reason"],
                    affected_condition_or_lab=condition_keyword,
                    severity=severity,
                    recommendation=contra_info["recommendation"]
                ))
        
        return contraindications
    
    def _check_lab_contraindications(
        self,
        drug: str,
        labs: Dict[str, float]
    ) -> List[Contraindication]:
        """Check for lab value-based contraindications."""
        contraindications = []
        
        if drug not in self.LAB_CONTRAINDICATIONS:
            drug_class = self._identify_drug_class(drug)
            if drug_class in self.LAB_CONTRAINDICATIONS:
                drug = drug_class
            else:
                return []
        
        for lab_name, contra_info in self.LAB_CONTRAINDICATIONS.get(drug, {}).items():
            if lab_name not in labs:
                continue
            
            lab_value = labs[lab_name]
            threshold = contra_info["threshold"]
            operator = contra_info["operator"]
            
            is_violated = False
            if operator == "<" and lab_value < threshold:
                is_violated = True
            elif operator == ">" and lab_value > threshold:
                is_violated = True
            elif operator == "<=" and lab_value <= threshold:
                is_violated = True
            elif operator == ">=" and lab_value >= threshold:
                is_violated = True
            
            if is_violated:
                severity = self._type_to_severity(contra_info["type"])
                contraindications.append(Contraindication(
                    drug_name=drug,
                    contraindication_type=contra_info["type"],
                    reason=f"{contra_info['reason']} (Current {lab_name}: {lab_value})",
                    affected_condition_or_lab=f"{lab_name} {operator} {threshold}",
                    severity=severity,
                    recommendation=contra_info["recommendation"]
                ))
        
        return contraindications
    
    def _check_age_contraindications(
        self,
        drug: str,
        age: int
    ) -> List[Contraindication]:
        """Check for age-based contraindications."""
        contraindications = []
        
        # Aspirin in children
        if drug in ("aspirin", "acetylsalicylic_acid") and age < 18:
            contraindications.append(Contraindication(
                drug_name=drug,
                contraindication_type="absolute",
                reason="Reye's syndrome risk in children with viral illness",
                affected_condition_or_lab="Age < 18",
                severity=AlertSeverity.CRITICAL,
                recommendation="Do not use aspirin in children under 18 with fever or viral illness."
            ))
        
        # Beers criteria drugs in elderly
        if age >= 65:
            beers_drugs = {
                "diphenhydramine": "Anticholinergic - increased risk of confusion, falls",
                "diazepam": "Long-acting benzodiazepine - increased sedation risk",
                "amitriptyline": "Anticholinergic - avoid in elderly"
            }
            if drug in beers_drugs:
                contraindications.append(Contraindication(
                    drug_name=drug,
                    contraindication_type="relative",
                    reason=f"Beers Criteria: {beers_drugs[drug]}",
                    affected_condition_or_lab="Age >= 65",
                    severity=AlertSeverity.WARNING,
                    recommendation="Consider alternative medication more appropriate for elderly."
                ))
        
        return contraindications
    
    def _identify_drug_class(self, drug: str) -> str:
        """Identify drug class for a specific medication."""
        drug_classes = {
            "ibuprofen": "nsaids",
            "naproxen": "nsaids",
            "indomethacin": "nsaids",
            "celecoxib": "nsaids",
            "metoprolol": "beta_blockers",
            "atenolol": "beta_blockers",
            "propranolol": "beta_blockers",
            "lisinopril": "ace_inhibitors",
            "enalapril": "ace_inhibitors",
            "ramipril": "ace_inhibitors",
            "atorvastatin": "statins",
            "simvastatin": "statins",
            "rosuvastatin": "statins",
            "spironolactone": "potassium_sparing_diuretics",
            "eplerenone": "potassium_sparing_diuretics"
        }
        return drug_classes.get(drug, drug)
    
    def _type_to_severity(self, contra_type: str) -> AlertSeverity:
        """Convert contraindication type to severity."""
        if contra_type == "absolute":
            return AlertSeverity.CRITICAL
        elif contra_type == "relative":
            return AlertSeverity.WARNING
        else:
            return AlertSeverity.CAUTION
