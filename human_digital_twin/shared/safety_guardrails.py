"""
Safety Guardrails - Medical safety constraints and language enforcement.

Ensures all system outputs are:
- Suggestions, never commands
- Flagged for self-prescription scenarios
- Display uncertainty for incomplete data
- Include appropriate disclaimers
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any, Set
from enum import Enum
import re
import uuid


# =============================================================================
# Enums and Constants
# =============================================================================

class SelfPrescriptionFlag(str, Enum):
    """Self-prescription scenario flags."""
    NONE = "none"                           # Doctor-prescribed
    SELF_INITIATED = "self_initiated"       # User wants to start
    SELF_MODIFIED = "self_modified"         # User wants to change dose/timing  
    OTC_CONSIDERATION = "otc_consideration" # Considering OTC medication
    SUPPLEMENT_SELF = "supplement_self"     # Supplement without doctor advice
    HIGH_RISK_SELF = "high_risk_self"      # High-risk category self-prescribed


class DataCompleteness(str, Enum):
    """Data completeness levels for uncertainty display."""
    COMPLETE = "complete"           # All required data available
    MOSTLY_COMPLETE = "mostly"      # >75% data available
    PARTIAL = "partial"             # 50-75% data available
    LIMITED = "limited"             # 25-50% data available
    INSUFFICIENT = "insufficient"   # <25% data available


class DisclaimerType(str, Enum):
    """Types of medical disclaimers."""
    GENERAL = "general"
    SIMULATION = "simulation"
    RISK_PREDICTION = "risk_prediction"
    DRUG_INTERACTION = "drug_interaction"
    SELF_PRESCRIPTION = "self_prescription"
    EMERGENCY = "emergency"


# =============================================================================
# Disclaimer Templates
# =============================================================================

DISCLAIMERS = {
    DisclaimerType.GENERAL: (
        "This information is for educational purposes only and is not a substitute "
        "for professional medical advice, diagnosis, or treatment. Always consult "
        "your healthcare provider for medical decisions."
    ),
    DisclaimerType.SIMULATION: (
        "Simulation results are predictions based on available data and models. "
        "Actual outcomes may vary. Discuss any changes with your healthcare provider "
        "before acting on simulation results."
    ),
    DisclaimerType.RISK_PREDICTION: (
        "Risk predictions are estimates based on population-level data and may not "
        "fully reflect individual circumstances. Regular check-ups with your "
        "healthcare provider are essential."
    ),
    DisclaimerType.DRUG_INTERACTION: (
        "Potential interactions identified should be discussed with your pharmacist "
        "or healthcare provider. Do not stop or modify medications without "
        "professional guidance."
    ),
    DisclaimerType.SELF_PRESCRIPTION: (
        "⚠️ SELF-PRESCRIPTION DETECTED: This scenario involves self-initiated "
        "medication. We strongly recommend consulting a healthcare provider before "
        "starting, stopping, or changing any medication or supplement."
    ),
    DisclaimerType.EMERGENCY: (
        "🚨 If you are experiencing a medical emergency, call emergency services "
        "immediately (911 in the US). Do not rely on this application for "
        "emergency medical decisions."
    ),
}


# =============================================================================
# Command-to-Suggestion Conversion
# =============================================================================

# Words that indicate commands (to be converted to suggestions)
COMMAND_WORDS = {
    "take": "consider taking",
    "stop": "consider discussing with your doctor about stopping",
    "increase": "may benefit from discussing an increase of",
    "decrease": "may benefit from discussing a decrease of",
    "start": "consider starting",
    "begin": "consider beginning",
    "use": "consider using",
    "avoid": "you may want to avoid",
    "do": "you may want to",
    "don't": "you may want to avoid",
    "must": "it may be helpful to",
    "should": "you might consider",
    "need to": "it may be beneficial to",
    "have to": "you might want to",
}

# Phrases that are too directive
DIRECTIVE_PHRASES = [
    (r"\byou must\b", "it may be helpful if you"),
    (r"\byou should\b", "you might consider"),
    (r"\byou need to\b", "it may be beneficial to"),
    (r"\bdo not\b", "you may want to avoid"),
    (r"\bstop taking\b", "consider discussing with your doctor about stopping"),
    (r"\bstart taking\b", "consider consulting your doctor about starting"),
    (r"\bincrease your\b", "consider discussing with your doctor about increasing your"),
    (r"\bdecrease your\b", "consider discussing with your doctor about decreasing your"),
]


class SafetyGuardrails:
    """
    Enforces medical safety constraints on all system outputs.
    
    Key responsibilities:
    - Convert commands to suggestions
    - Flag self-prescription scenarios
    - Display uncertainty appropriately
    - Inject required disclaimers
    """
    
    def __init__(self):
        self.command_pattern = re.compile(
            r'\b(' + '|'.join(re.escape(w) for w in COMMAND_WORDS.keys()) + r')\b',
            re.IGNORECASE
        )
    
    # -------------------------------------------------------------------------
    # Language Conversion
    # -------------------------------------------------------------------------
    
    def to_suggestion(self, text: str) -> str:
        """
        Convert directive/command language to suggestion language.
        
        Examples:
            "Take 500mg daily" -> "Consider taking 500mg daily"
            "Stop this medication" -> "Consider discussing with your doctor about stopping this medication"
        """
        result = text
        
        # Apply phrase replacements first
        for pattern, replacement in DIRECTIVE_PHRASES:
            result = re.sub(pattern, replacement, result, flags=re.IGNORECASE)
        
        # Apply word replacements
        for command, suggestion in COMMAND_WORDS.items():
            # Only replace if at word boundary and not already converted
            pattern = rf'\b{re.escape(command)}\b'
            if re.search(pattern, result, re.IGNORECASE):
                # Check if already has "consider" before it
                if not re.search(rf'consider\s+{re.escape(command)}', result, re.IGNORECASE):
                    result = re.sub(pattern, suggestion, result, flags=re.IGNORECASE, count=1)
        
        return result
    
    def ensure_suggestion_language(self, recommendations: List[str]) -> List[str]:
        """Apply suggestion conversion to a list of recommendations."""
        return [self.to_suggestion(rec) for rec in recommendations]
    
    # -------------------------------------------------------------------------
    # Self-Prescription Detection
    # -------------------------------------------------------------------------
    
    def detect_self_prescription(
        self,
        source: str,
        item_type: str = "medication",
        item_name: str = "",
        high_risk_categories: Optional[Set[str]] = None
    ) -> SelfPrescriptionFlag:
        """
        Detect and classify self-prescription scenarios.
        
        Args:
            source: Prescription source ("doctor", "self", "otc", etc.)
            item_type: Type of item ("medication", "supplement", "otc")
            item_name: Name of the item
            high_risk_categories: Set of high-risk drug categories
        
        Returns:
            SelfPrescriptionFlag indicating the type of self-prescription
        """
        source_lower = source.lower()
        item_type_lower = item_type.lower()
        
        # Doctor-prescribed is never flagged
        if source_lower in ("doctor", "doctor_prescribed", "physician"):
            return SelfPrescriptionFlag.NONE
        
        # High-risk self-prescription
        if high_risk_categories:
            item_lower = item_name.lower()
            for category in high_risk_categories:
                if category.lower() in item_lower:
                    return SelfPrescriptionFlag.HIGH_RISK_SELF
        
        # OTC consideration
        if source_lower in ("otc", "otc_purchase", "over_the_counter"):
            return SelfPrescriptionFlag.OTC_CONSIDERATION
        
        # Supplement self-prescribed
        if item_type_lower in ("supplement", "vitamin", "herbal"):
            return SelfPrescriptionFlag.SUPPLEMENT_SELF
        
        # General self-initiated
        if source_lower in ("self", "self_prescribed", "patient"):
            return SelfPrescriptionFlag.SELF_INITIATED
        
        return SelfPrescriptionFlag.NONE
    
    def get_self_prescription_warning(self, flag: SelfPrescriptionFlag) -> Optional[str]:
        """Get appropriate warning message for self-prescription flag."""
        warnings = {
            SelfPrescriptionFlag.HIGH_RISK_SELF: (
                "⚠️ HIGH RISK: This item belongs to a high-risk category that typically "
                "requires professional medical supervision. Please consult a healthcare "
                "provider before use."
            ),
            SelfPrescriptionFlag.SELF_INITIATED: (
                "⚠️ SELF-PRESCRIPTION: You are considering starting this medication "
                "without a doctor's prescription. We recommend discussing this with "
                "a healthcare provider first."
            ),
            SelfPrescriptionFlag.SELF_MODIFIED: (
                "⚠️ SELF-MODIFICATION: Changing medication doses without medical "
                "guidance may be harmful. Please consult your healthcare provider."
            ),
            SelfPrescriptionFlag.OTC_CONSIDERATION: (
                "ℹ️ OTC MEDICATION: While available over-the-counter, this medication "
                "may interact with other treatments. Consider checking with a pharmacist."
            ),
            SelfPrescriptionFlag.SUPPLEMENT_SELF: (
                "ℹ️ SELF-PRESCRIBED SUPPLEMENT: Supplements can interact with "
                "medications. Consider discussing with your healthcare provider."
            ),
        }
        return warnings.get(flag)
    
    # -------------------------------------------------------------------------
    # Uncertainty Display
    # -------------------------------------------------------------------------
    
    def assess_data_completeness(
        self,
        required_fields: List[str],
        available_data: Dict[str, Any]
    ) -> DataCompleteness:
        """
        Assess data completeness for uncertainty display.
        
        Args:
            required_fields: List of field names that should be present
            available_data: Dict of available data
        
        Returns:
            DataCompleteness level
        """
        if not required_fields:
            return DataCompleteness.COMPLETE
        
        present = sum(1 for f in required_fields if f in available_data and available_data[f] is not None)
        ratio = present / len(required_fields)
        
        if ratio >= 0.95:
            return DataCompleteness.COMPLETE
        elif ratio >= 0.75:
            return DataCompleteness.MOSTLY_COMPLETE
        elif ratio >= 0.5:
            return DataCompleteness.PARTIAL
        elif ratio >= 0.25:
            return DataCompleteness.LIMITED
        else:
            return DataCompleteness.INSUFFICIENT
    
    def get_uncertainty_message(
        self,
        completeness: DataCompleteness,
        missing_fields: Optional[List[str]] = None
    ) -> str:
        """Get appropriate uncertainty message based on data completeness."""
        messages = {
            DataCompleteness.COMPLETE: "",
            DataCompleteness.MOSTLY_COMPLETE: (
                "ℹ️ Some data points were unavailable. Results are based on "
                "available information."
            ),
            DataCompleteness.PARTIAL: (
                "⚠️ Limited data available. These results have reduced accuracy "
                "and should be interpreted with caution."
            ),
            DataCompleteness.LIMITED: (
                "⚠️ Significant data gaps exist. Results are preliminary estimates "
                "only. Additional data would improve accuracy."
            ),
            DataCompleteness.INSUFFICIENT: (
                "❌ Insufficient data for reliable analysis. Please provide more "
                "information for meaningful results."
            ),
        }
        
        message = messages.get(completeness, "")
        
        if missing_fields and completeness not in (DataCompleteness.COMPLETE, DataCompleteness.MOSTLY_COMPLETE):
            missing_str = ", ".join(missing_fields[:5])
            if len(missing_fields) > 5:
                missing_str += f" (+{len(missing_fields) - 5} more)"
            message += f" Missing: {missing_str}"
        
        return message
    
    def get_confidence_adjustment(self, completeness: DataCompleteness) -> float:
        """Get confidence adjustment factor based on data completeness."""
        adjustments = {
            DataCompleteness.COMPLETE: 1.0,
            DataCompleteness.MOSTLY_COMPLETE: 0.9,
            DataCompleteness.PARTIAL: 0.7,
            DataCompleteness.LIMITED: 0.5,
            DataCompleteness.INSUFFICIENT: 0.3,
        }
        return adjustments.get(completeness, 0.5)
    
    # -------------------------------------------------------------------------
    # Disclaimer Injection
    # -------------------------------------------------------------------------
    
    def get_disclaimer(self, disclaimer_type: DisclaimerType) -> str:
        """Get disclaimer text by type."""
        return DISCLAIMERS.get(disclaimer_type, DISCLAIMERS[DisclaimerType.GENERAL])
    
    def get_required_disclaimers(
        self,
        is_simulation: bool = False,
        is_risk_prediction: bool = False,
        is_drug_related: bool = False,
        self_prescription_flag: SelfPrescriptionFlag = SelfPrescriptionFlag.NONE
    ) -> List[str]:
        """Get list of required disclaimers based on context."""
        disclaimers = [DISCLAIMERS[DisclaimerType.GENERAL]]
        
        if is_simulation:
            disclaimers.append(DISCLAIMERS[DisclaimerType.SIMULATION])
        
        if is_risk_prediction:
            disclaimers.append(DISCLAIMERS[DisclaimerType.RISK_PREDICTION])
        
        if is_drug_related:
            disclaimers.append(DISCLAIMERS[DisclaimerType.DRUG_INTERACTION])
        
        if self_prescription_flag != SelfPrescriptionFlag.NONE:
            disclaimers.insert(0, DISCLAIMERS[DisclaimerType.SELF_PRESCRIPTION])
        
        return disclaimers


# =============================================================================
# Safe Response Builder
# =============================================================================

@dataclass
class SafeResponse:
    """
    A response that has been processed through safety guardrails.
    
    Includes all required safety metadata for audit and display.
    """
    content: Any
    
    # Safety metadata
    self_prescription_flag: SelfPrescriptionFlag = SelfPrescriptionFlag.NONE
    self_prescription_warning: Optional[str] = None
    data_completeness: DataCompleteness = DataCompleteness.COMPLETE
    uncertainty_message: str = ""
    confidence_adjustment: float = 1.0
    
    # Disclaimers
    disclaimers: List[str] = field(default_factory=list)
    
    # Audit
    guardrail_applied_at: datetime = field(default_factory=datetime.utcnow)
    guardrail_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "content": self.content,
            "safety_metadata": {
                "self_prescription_flag": self.self_prescription_flag.value,
                "self_prescription_warning": self.self_prescription_warning,
                "data_completeness": self.data_completeness.value,
                "uncertainty_message": self.uncertainty_message,
                "confidence_adjustment": self.confidence_adjustment,
            },
            "disclaimers": self.disclaimers,
            "guardrail_id": self.guardrail_id,
            "guardrail_applied_at": self.guardrail_applied_at.isoformat(),
        }


class SafeResponseBuilder:
    """Builder for creating safe, compliant responses."""
    
    def __init__(self, guardrails: Optional[SafetyGuardrails] = None):
        self.guardrails = guardrails or SafetyGuardrails()
        self._content = None
        self._self_prescription_flag = SelfPrescriptionFlag.NONE
        self._data_completeness = DataCompleteness.COMPLETE
        self._missing_fields: List[str] = []
        self._context_flags = {
            "is_simulation": False,
            "is_risk_prediction": False,
            "is_drug_related": False,
        }
    
    def with_content(self, content: Any) -> "SafeResponseBuilder":
        """Set the response content."""
        self._content = content
        return self
    
    def check_self_prescription(
        self,
        source: str,
        item_type: str = "medication",
        item_name: str = "",
        high_risk_categories: Optional[Set[str]] = None
    ) -> "SafeResponseBuilder":
        """Check for self-prescription scenario."""
        self._self_prescription_flag = self.guardrails.detect_self_prescription(
            source, item_type, item_name, high_risk_categories
        )
        return self
    
    def assess_data(
        self,
        required_fields: List[str],
        available_data: Dict[str, Any]
    ) -> "SafeResponseBuilder":
        """Assess data completeness."""
        self._data_completeness = self.guardrails.assess_data_completeness(
            required_fields, available_data
        )
        self._missing_fields = [f for f in required_fields if f not in available_data or available_data[f] is None]
        return self
    
    def for_simulation(self) -> "SafeResponseBuilder":
        """Mark as simulation context."""
        self._context_flags["is_simulation"] = True
        return self
    
    def for_risk_prediction(self) -> "SafeResponseBuilder":
        """Mark as risk prediction context."""
        self._context_flags["is_risk_prediction"] = True
        return self
    
    def for_drug_related(self) -> "SafeResponseBuilder":
        """Mark as drug-related context."""
        self._context_flags["is_drug_related"] = True
        return self
    
    def build(self) -> SafeResponse:
        """Build the safe response."""
        # Get self-prescription warning
        sp_warning = self.guardrails.get_self_prescription_warning(self._self_prescription_flag)
        
        # Get uncertainty message
        uncertainty_msg = self.guardrails.get_uncertainty_message(
            self._data_completeness, self._missing_fields
        )
        
        # Get confidence adjustment
        conf_adj = self.guardrails.get_confidence_adjustment(self._data_completeness)
        
        # Get required disclaimers
        disclaimers = self.guardrails.get_required_disclaimers(
            is_simulation=self._context_flags["is_simulation"],
            is_risk_prediction=self._context_flags["is_risk_prediction"],
            is_drug_related=self._context_flags["is_drug_related"],
            self_prescription_flag=self._self_prescription_flag,
        )
        
        return SafeResponse(
            content=self._content,
            self_prescription_flag=self._self_prescription_flag,
            self_prescription_warning=sp_warning,
            data_completeness=self._data_completeness,
            uncertainty_message=uncertainty_msg,
            confidence_adjustment=conf_adj,
            disclaimers=disclaimers,
        )


# =============================================================================
# Utility Functions
# =============================================================================

def apply_safety_guardrails(
    content: Any,
    source: str = "doctor",
    item_type: str = "medication",
    item_name: str = "",
    required_fields: Optional[List[str]] = None,
    available_data: Optional[Dict[str, Any]] = None,
    is_simulation: bool = False,
    is_risk_prediction: bool = False,
    is_drug_related: bool = False,
) -> SafeResponse:
    """
    Convenience function to apply all safety guardrails at once.
    
    Returns a SafeResponse with all safety metadata populated.
    """
    builder = SafeResponseBuilder()
    builder.with_content(content)
    
    # Check self-prescription
    builder.check_self_prescription(source, item_type, item_name)
    
    # Assess data completeness
    if required_fields and available_data:
        builder.assess_data(required_fields, available_data)
    
    # Set context
    if is_simulation:
        builder.for_simulation()
    if is_risk_prediction:
        builder.for_risk_prediction()
    if is_drug_related:
        builder.for_drug_related()
    
    return builder.build()
