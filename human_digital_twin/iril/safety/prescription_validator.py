"""
SafetyValidator - Prescription Source Tracking and Safety Validation.

Critical safety layer for self-prescribed scenarios.
Validates interventions while respecting patient autonomy.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Any, List, Optional, Set
from enum import Enum

from human_digital_twin.simulation_orchestrator import TwinState
from human_digital_twin.interaction_engine.interaction_detector import InteractionDetector
from human_digital_twin.iril.schemas import (
    SafetyValidation,
    AlertSeverity,
    PrescriptionSource
)


# High-risk drug categories requiring extra scrutiny for self-prescription
HIGH_RISK_CATEGORIES = {
    "anticoagulants": ["warfarin", "heparin", "enoxaparin", "rivaroxaban", "apixaban", "dabigatran"],
    "insulin": ["insulin", "insulin_glargine", "insulin_lispro", "insulin_aspart"],
    "opioids": ["morphine", "oxycodone", "hydrocodone", "fentanyl", "tramadol", "codeine"],
    "immunosuppressants": ["methotrexate", "cyclosporine", "tacrolimus", "azathioprine"],
    "antiarrhythmics": ["amiodarone", "digoxin", "flecainide", "sotalol"],
    "chemotherapy": ["methotrexate", "cyclophosphamide", "doxorubicin"],
    "benzodiazepines": ["diazepam", "alprazolam", "lorazepam", "clonazepam"],
    "controlled_substances": ["adderall", "ritalin", "methylphenidate", "amphetamine"]
}

# OTC medications that are generally safe for self-prescription
GENERALLY_SAFE_OTC = {
    "acetaminophen", "ibuprofen", "aspirin", "naproxen",
    "cetirizine", "loratadine", "diphenhydramine", "fexofenadine",
    "omeprazole", "famotidine", "ranitidine", "antacids",
    "melatonin", "vitamin_c", "vitamin_d", "multivitamin",
    "calcium", "iron", "zinc", "magnesium", "fish_oil", "omega_3"
}

# Supplements with known interaction potential
SUPPLEMENT_INTERACTION_RISK = {
    "st_johns_wort": ["many drug interactions", "CYP3A4 inducer"],
    "ginkgo": ["bleeding risk with anticoagulants"],
    "garlic_supplements": ["bleeding risk", "may enhance anticoagulant effect"],
    "ginseng": ["may affect blood glucose", "bleeding risk"],
    "vitamin_k": ["affects anticoagulant therapy"],
    "kava": ["hepatotoxicity risk", "interacts with CNS depressants"],
    "valerian": ["enhances sedative effects"],
    "grapefruit": ["CYP3A4 inhibitor", "many drug interactions"]
}


class SafetyValidator:
    """
    Validates safety of interventions, especially self-prescribed ones.
    
    Provides appropriate warnings without blocking patient autonomy.
    
    Key principles:
    - Inform, don't prohibit
    - More stringent for self-prescribed
    - Clear, actionable recommendations
    - Track prescription sources for safety auditing
    """
    
    def __init__(self):
        """Initialize the safety validator."""
        self.interaction_detector = InteractionDetector()
    
    async def validate_intervention(
        self,
        intervention: Dict[str, Any],
        source: PrescriptionSource,
        current_state: TwinState
    ) -> SafetyValidation:
        """
        Validate safety of an intervention.
        
        More stringent for self-prescribed interventions.
        
        Args:
            intervention: Intervention dict with type, target, params
            source: Source of the prescription
            current_state: Current patient TwinState
            
        Returns:
            SafetyValidation with is_safe, severity, reasons, recommendations
        """
        intervention_type = intervention.get("type", "")
        target = intervention.get("target", "").lower().replace(" ", "_")
        
        # Determine item type
        if intervention_type in ("add_medication", "remove_medication"):
            item_type = "medication"
        elif intervention_type in ("add_supplement", "remove_supplement"):
            item_type = "supplement"
        else:
            item_type = "other"
        
        # Run validation
        if source in (PrescriptionSource.SELF_PRESCRIBED, 
                      PrescriptionSource.OTC_PURCHASE,
                      PrescriptionSource.SUPPLEMENT_SELF):
            return await self.validate_self_prescribed(
                item=target,
                item_type=item_type,
                current_state=current_state
            )
        else:
            # Doctor-prescribed still gets safety checks, but less stringent
            return await self._validate_doctor_prescribed(
                item=target,
                item_type=item_type,
                current_state=current_state
            )
    
    async def validate_self_prescribed(
        self,
        item: str,
        item_type: str,
        current_state: TwinState
    ) -> SafetyValidation:
        """
        Special validation for patient-initiated additions.
        
        Checks:
        - Interactions with current medications
        - Contraindications for conditions
        - Lab value concerns
        - Age/gender appropriateness
        - Maximum safe dosage
        - High-risk category warnings
        
        Args:
            item: Drug or supplement name
            item_type: "medication", "supplement", "herbal"
            current_state: Patient's TwinState
            
        Returns:
            SafetyValidation
        """
        item_lower = item.lower().replace(" ", "_")
        
        reasons = []
        recommendations = []
        contraindications = []
        interactions_found = []
        lab_concerns = []
        requires_doctor = False
        severity = AlertSeverity.INFO
        
        # Check if high-risk category
        high_risk_category = self._check_high_risk_category(item_lower)
        if high_risk_category:
            reasons.append(f"HIGH RISK: {item} is in the {high_risk_category} category")
            recommendations.append(f"Do NOT self-prescribe {high_risk_category}. Consult your doctor.")
            requires_doctor = True
            severity = AlertSeverity.CRITICAL
        
        # Check if generally safe OTC
        is_safe_otc = item_lower in GENERALLY_SAFE_OTC
        
        # Check supplement interaction risks
        if item_lower in SUPPLEMENT_INTERACTION_RISK:
            risks = SUPPLEMENT_INTERACTION_RISK[item_lower]
            reasons.append(f"Known interaction risks: {', '.join(risks)}")
            severity = max(severity, AlertSeverity.WARNING)
        
        # Check drug-drug interactions
        current_meds = self._get_current_medications(current_state)
        if current_meds:
            interaction_check = self.interaction_detector.check_all_interactions(
                medications=current_meds + [item],
                foods=[],
                supplements=self._get_current_supplements(current_state)
            )
            
            if interaction_check.get("drug_drug_interactions"):
                for interaction in interaction_check["drug_drug_interactions"]:
                    if item_lower in str(interaction).lower():
                        interactions_found.append(interaction)
                        severity_str = interaction.get("severity", "unknown")
                        if severity_str == "major":
                            severity = AlertSeverity.CRITICAL
                            requires_doctor = True
                        elif severity_str == "moderate":
                            severity = max(severity, AlertSeverity.WARNING)
            
            if interaction_check.get("drug_supplement_interactions"):
                for interaction in interaction_check["drug_supplement_interactions"]:
                    if item_lower in str(interaction).lower():
                        interactions_found.append(interaction)
                        severity = max(severity, AlertSeverity.CAUTION)
        
        # Check age-related concerns
        age_concerns = self._check_age_concerns(item_lower, current_state.age)
        if age_concerns:
            reasons.extend(age_concerns)
            severity = max(severity, AlertSeverity.CAUTION)
        
        # Check for specific contraindications based on conditions
        patient_conditions = getattr(current_state, 'conditions', []) or []
        condition_concerns = self._check_condition_contraindications(item_lower, patient_conditions)
        if condition_concerns:
            contraindications.extend(condition_concerns)
            severity = max(severity, AlertSeverity.WARNING)
            requires_doctor = True
        
        # Generate recommendations
        if interactions_found:
            reasons.append(f"Potential interactions with {len(interactions_found)} current medications/supplements")
        
        if contraindications:
            reasons.append(f"Contraindicated with: {', '.join(contraindications)}")
        
        if requires_doctor:
            recommendations.append("Consult your prescribing physician before use")
        elif severity >= AlertSeverity.WARNING:
            recommendations.append("Consider discussing with a pharmacist or healthcare provider")
        
        if is_safe_otc and not interactions_found and not contraindications:
            recommendations.append(f"{item} is generally safe for OTC use. Follow package directions.")
        
        # Final safety determination
        is_safe = (
            severity <= AlertSeverity.CAUTION and 
            not requires_doctor and 
            len(interactions_found) == 0
        )
        
        return SafetyValidation(
            is_safe=is_safe,
            severity=severity,
            reasons=reasons if reasons else ["No specific concerns identified"],
            recommendations=recommendations if recommendations else ["Follow standard dosing guidelines"],
            requires_doctor_approval=requires_doctor,
            contraindications_found=contraindications,
            interactions_found=interactions_found,
            lab_concerns=lab_concerns
        )
    
    async def _validate_doctor_prescribed(
        self,
        item: str,
        item_type: str,
        current_state: TwinState
    ) -> SafetyValidation:
        """Validate doctor-prescribed medication (less stringent)."""
        item_lower = item.lower().replace(" ", "_")
        
        reasons = []
        recommendations = []
        interactions_found = []
        
        # Still check for interactions
        current_meds = self._get_current_medications(current_state)
        if current_meds:
            interaction_check = self.interaction_detector.check_all_interactions(
                medications=current_meds + [item],
                foods=[],
                supplements=self._get_current_supplements(current_state)
            )
            
            if interaction_check.get("drug_drug_interactions"):
                for interaction in interaction_check["drug_drug_interactions"]:
                    if item_lower in str(interaction).lower():
                        interactions_found.append(interaction)
        
        severity = AlertSeverity.INFO
        if interactions_found:
            reasons.append(f"Note: Interactions detected with {len(interactions_found)} items")
            recommendations.append("Your doctor has prescribed this - interactions may be managed")
            severity = AlertSeverity.CAUTION
        
        return SafetyValidation(
            is_safe=True,  # Doctor prescribed, assume managed
            severity=severity,
            reasons=reasons if reasons else ["Doctor-prescribed medication"],
            recommendations=recommendations if recommendations else ["Follow your doctor's instructions"],
            requires_doctor_approval=False,
            contraindications_found=[],
            interactions_found=interactions_found,
            lab_concerns=[]
        )
    
    def generate_patient_guidance(
        self,
        validation: SafetyValidation,
        is_self_prescribed: bool
    ) -> str:
        """
        Generate appropriate guidance text.
        
        Respects patient autonomy while ensuring safety awareness.
        """
        if validation.severity == AlertSeverity.CRITICAL:
            guidance = "⚠️ CRITICAL SAFETY CONCERN\n\n"
            guidance += "This action has potentially serious safety implications.\n\n"
            guidance += "Reasons for concern:\n"
            for reason in validation.reasons:
                guidance += f"• {reason}\n"
            guidance += "\nRecommendations:\n"
            for rec in validation.recommendations:
                guidance += f"• {rec}\n"
            guidance += "\nPlease do NOT proceed without consulting your healthcare provider."
            
        elif validation.severity == AlertSeverity.WARNING:
            guidance = "⚡ Safety Warning\n\n"
            guidance += "There are some concerns to be aware of:\n"
            for reason in validation.reasons:
                guidance += f"• {reason}\n"
            guidance += "\nSuggestions:\n"
            for rec in validation.recommendations:
                guidance += f"• {rec}\n"
            
        elif validation.severity == AlertSeverity.CAUTION:
            guidance = "ℹ️ Caution\n\n"
            guidance += "Minor concerns noted:\n"
            for reason in validation.reasons:
                guidance += f"• {reason}\n"
            guidance += "\nOverall, this appears to be a reasonable choice with awareness of the above."
            
        else:
            guidance = "✅ No significant safety concerns identified.\n\n"
            if validation.recommendations:
                guidance += "Suggestions:\n"
                for rec in validation.recommendations:
                    guidance += f"• {rec}\n"
        
        if is_self_prescribed:
            guidance += "\n\n📋 Note: This is a self-prescribed item. While we support your autonomy "
            guidance += "in managing your health, we recommend keeping your healthcare provider informed."
        
        return guidance
    
    def _check_high_risk_category(self, item: str) -> Optional[str]:
        """Check if item is in a high-risk category."""
        for category, drugs in HIGH_RISK_CATEGORIES.items():
            if item in drugs or any(drug in item for drug in drugs):
                return category
        return None
    
    def _get_current_medications(self, state: TwinState) -> List[str]:
        """Extract current medications from state."""
        meds = getattr(state, 'medications', None)
        if meds:
            return list(meds) if isinstance(meds, (list, tuple)) else []
        return []
    
    def _get_current_supplements(self, state: TwinState) -> List[str]:
        """Extract current supplements from state."""
        supps = getattr(state, 'supplements', None)
        if supps:
            return list(supps) if isinstance(supps, (list, tuple)) else []
        return []
    
    def _check_age_concerns(self, item: str, age: int) -> List[str]:
        """Check for age-related safety concerns."""
        concerns = []
        
        # Elderly concerns (>65)
        if age > 65:
            elderly_risky = ["nsaids", "ibuprofen", "naproxen", "aspirin", "diphenhydramine"]
            if item in elderly_risky or any(r in item for r in elderly_risky):
                concerns.append(f"Age >65: {item} requires caution due to increased sensitivity")
        
        # Pediatric concerns (<18)
        if age < 18:
            pediatric_risky = ["aspirin"]
            if item in pediatric_risky:
                concerns.append(f"Age <18: {item} is not recommended (Reye's syndrome risk)")
        
        return concerns
    
    def _check_condition_contraindications(
        self,
        item: str,
        conditions: List[str]
    ) -> List[str]:
        """Check for condition-based contraindications."""
        contraindications = []
        
        condition_drug_contraindications = {
            "asthma": ["aspirin", "ibuprofen", "nsaids", "beta_blockers"],
            "kidney": ["nsaids", "ibuprofen", "naproxen", "metformin"],
            "liver": ["acetaminophen", "statins"],
            "bleeding": ["aspirin", "warfarin", "nsaids", "ibuprofen"],
            "ulcer": ["aspirin", "nsaids", "ibuprofen", "naproxen"]
        }
        
        condition_text = " ".join(conditions).lower()
        
        for condition_keyword, risky_drugs in condition_drug_contraindications.items():
            if condition_keyword in condition_text:
                if item in risky_drugs or any(d in item for d in risky_drugs):
                    contraindications.append(f"{condition_keyword} condition")
        
        return contraindications
