"""
Explanation Builder - Fluent API for constructing Causal Explanation Trees.

Provides factory methods and method chaining for building complete
explanations for warnings, risks, and suggestions.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Any, Optional, Union
import uuid

from .schemas import (
    CausalExplanationTree, ExplanationNode, NodeType,
    TriggerNode, MechanismNode, EvidenceNode, ModelReference,
    UncertaintyRange,
)


@dataclass
class DataPoint:
    """A single data point used as evidence."""
    name: str
    value: Any
    unit: str = ""
    timestamp: Optional[datetime] = None
    source: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None,
            "source": self.source,
        }


class ExplanationBuilder:
    """
    Fluent builder for constructing Causal Explanation Trees.
    
    Usage:
        explanation = (
            ExplanationBuilder.for_warning("warn-123")
            .with_trigger("Drug Added", "Metformin was added to treatment")
            .with_mechanism(
                "Hypoglycemia Risk",
                "Metformin combined with sulfonylureas increases hypoglycemia risk",
                confidence=0.85
            )
            .add_evidence("Current HbA1c", "Lab value indicates diabetes control", [
                DataPoint("HbA1c", 7.2, "%", source="lab_results")
            ])
            .add_affected_model("DiabetesRiskModel", "1.2.0", contribution=0.7)
            .with_uncertainty(0.15, 0.35, ci=0.95)
            .build()
        )
    """
    
    def __init__(self, target_type: str, target_id: str):
        """Initialize builder with target type and ID."""
        self._tree_id = str(uuid.uuid4())
        self._target_type = target_type
        self._target_id = target_id
        
        # Core components
        self._trigger: Optional[TriggerNode] = None
        self._mechanism: Optional[MechanismNode] = None
        self._evidence: List[EvidenceNode] = []
        self._affected_models: List[ModelReference] = []
        
        # Meta
        self._uncertainty: Optional[UncertaintyRange] = None
        self._overall_confidence: float = 0.0
        self._created_at = datetime.utcnow()
    
    # =========================================================================
    # Factory Methods
    # =========================================================================
    
    @classmethod
    def for_warning(cls, target_id: str) -> "ExplanationBuilder":
        """Create builder for a warning explanation."""
        return cls("warning", target_id)
    
    @classmethod
    def for_risk(cls, target_id: str) -> "ExplanationBuilder":
        """Create builder for a risk prediction explanation."""
        return cls("risk", target_id)
    
    @classmethod
    def for_suggestion(cls, target_id: str) -> "ExplanationBuilder":
        """Create builder for a suggestion/recommendation explanation."""
        return cls("suggestion", target_id)
    
    @classmethod
    def for_safety_validation(cls, target_id: str) -> "ExplanationBuilder":
        """Create builder for a safety validation explanation."""
        return cls("safety_validation", target_id)
    
    @classmethod
    def for_interaction(cls, target_id: str) -> "ExplanationBuilder":
        """Create builder for a drug/supplement interaction explanation."""
        return cls("interaction", target_id)
    
    @classmethod
    def for_simulation(cls, target_id: str) -> "ExplanationBuilder":
        """Create builder for a simulation result explanation."""
        return cls("simulation", target_id)
    
    # =========================================================================
    # Trigger
    # =========================================================================
    
    def with_trigger(
        self,
        title: str,
        description: str,
        metadata: Optional[Dict[str, Any]] = None,
        confidence: float = 1.0
    ) -> "ExplanationBuilder":
        """
        Set the trigger (what changed).
        
        Args:
            title: Brief title, e.g., "Drug Added", "Lab Value Changed"
            description: Detailed description of the change
            metadata: Additional context (drug name, old/new values, etc.)
            confidence: How certain we are this is the correct trigger
        """
        self._trigger = TriggerNode(
            title=title,
            description=description,
            confidence=confidence,
            metadata=metadata or {},
        )
        return self
    
    def with_trigger_drug_change(
        self,
        drug_name: str,
        action: str,  # "added", "removed", "dose_changed"
        old_dose: Optional[str] = None,
        new_dose: Optional[str] = None
    ) -> "ExplanationBuilder":
        """Convenience method for drug-related triggers."""
        if action == "added":
            title = "Drug Added"
            desc = f"{drug_name} was added to the treatment regimen"
            if new_dose:
                desc += f" at {new_dose}"
        elif action == "removed":
            title = "Drug Removed"
            desc = f"{drug_name} was removed from the treatment regimen"
        elif action == "dose_changed":
            title = "Dose Changed"
            desc = f"{drug_name} dose changed"
            if old_dose and new_dose:
                desc += f" from {old_dose} to {new_dose}"
        else:
            title = "Drug Change"
            desc = f"Change in {drug_name} treatment"
        
        return self.with_trigger(title, desc, {
            "drug_name": drug_name,
            "action": action,
            "old_dose": old_dose,
            "new_dose": new_dose,
        })
    
    def with_trigger_lab_change(
        self,
        lab_name: str,
        old_value: Optional[float] = None,
        new_value: float = 0,
        unit: str = ""
    ) -> "ExplanationBuilder":
        """Convenience method for lab value triggers."""
        title = "Lab Value Changed"
        if old_value is not None:
            desc = f"{lab_name} changed from {old_value} to {new_value} {unit}".strip()
        else:
            desc = f"{lab_name} reported at {new_value} {unit}".strip()
        
        return self.with_trigger(title, desc, {
            "lab_name": lab_name,
            "old_value": old_value,
            "new_value": new_value,
            "unit": unit,
        })
    
    def with_trigger_lifestyle_change(
        self,
        parameter: str,
        old_value: Any = None,
        new_value: Any = None
    ) -> "ExplanationBuilder":
        """Convenience method for lifestyle triggers."""
        title = "Lifestyle Change"
        if old_value and new_value:
            desc = f"{parameter} changed from {old_value} to {new_value}"
        else:
            desc = f"Change in {parameter}"
        
        return self.with_trigger(title, desc, {
            "parameter": parameter,
            "old_value": old_value,
            "new_value": new_value,
        })
    
    # =========================================================================
    # Mechanism
    # =========================================================================
    
    def with_mechanism(
        self,
        title: str,
        description: str,
        confidence: float = 0.8,
        mechanism_type: str = "clinical",
        metadata: Optional[Dict[str, Any]] = None
    ) -> "ExplanationBuilder":
        """
        Set the mechanism (why it matters).
        
        Args:
            title: Brief title, e.g., "Hypoglycemia Risk", "Drug Interaction"
            description: Detailed explanation of the causal mechanism
            confidence: How certain we are about this mechanism
            mechanism_type: "clinical", "pharmacological", "physiological"
            metadata: Additional context
        """
        self._mechanism = MechanismNode(
            title=title,
            description=description,
            confidence=confidence,
            metadata={
                "mechanism_type": mechanism_type,
                **(metadata or {}),
            },
        )
        return self
    
    def with_mechanism_interaction(
        self,
        item1: str,
        item2: str,
        interaction_description: str,
        severity: str = "moderate",
        confidence: float = 0.85
    ) -> "ExplanationBuilder":
        """Convenience method for drug/supplement interaction mechanisms."""
        title = f"{item1}-{item2} Interaction"
        return self.with_mechanism(
            title=title,
            description=interaction_description,
            confidence=confidence,
            mechanism_type="pharmacological",
            metadata={
                "item1": item1,
                "item2": item2,
                "severity": severity,
            }
        )
    
    def with_mechanism_contraindication(
        self,
        drug: str,
        condition: str,
        reason: str,
        confidence: float = 0.9
    ) -> "ExplanationBuilder":
        """Convenience method for contraindication mechanisms."""
        title = f"Contraindication: {drug} with {condition}"
        return self.with_mechanism(
            title=title,
            description=reason,
            confidence=confidence,
            mechanism_type="clinical",
            metadata={
                "drug": drug,
                "condition": condition,
            }
        )
    
    # =========================================================================
    # Evidence
    # =========================================================================
    
    def add_evidence(
        self,
        title: str,
        description: str,
        data_points: Optional[List[DataPoint]] = None,
        confidence: float = 1.0,
        source: str = ""
    ) -> "ExplanationBuilder":
        """
        Add evidence supporting this explanation.
        
        Args:
            title: Brief title, e.g., "Current Lab Values", "Medication List"
            description: How this evidence supports the conclusion
            data_points: Raw data points used as evidence
            confidence: How reliable is this evidence
            source: Where this evidence came from
        """
        evidence_node = EvidenceNode(
            title=title,
            description=description,
            confidence=confidence,
            metadata={
                "source": source,
                "data_points": [dp.to_dict() for dp in (data_points or [])],
            },
        )
        self._evidence.append(evidence_node)
        return self
    
    def add_evidence_from_labs(
        self,
        lab_values: Dict[str, Any],
        lab_descriptions: Optional[Dict[str, str]] = None
    ) -> "ExplanationBuilder":
        """Add lab values as evidence."""
        data_points = []
        for name, value in lab_values.items():
            if isinstance(value, dict):
                dp = DataPoint(
                    name=name,
                    value=value.get("value"),
                    unit=value.get("unit", ""),
                    source="lab_results"
                )
            else:
                dp = DataPoint(name=name, value=value, source="lab_results")
            data_points.append(dp)
        
        return self.add_evidence(
            title="Laboratory Values",
            description="Patient lab results used in this analysis",
            data_points=data_points,
            source="EHR/Lab System"
        )
    
    def add_evidence_from_medications(
        self,
        medications: List[str]
    ) -> "ExplanationBuilder":
        """Add current medications as evidence."""
        data_points = [
            DataPoint(name=med, value="active", source="medication_list")
            for med in medications
        ]
        return self.add_evidence(
            title="Current Medications",
            description=f"Patient is currently taking {len(medications)} medications",
            data_points=data_points,
            source="Medication List"
        )
    
    def add_evidence_from_conditions(
        self,
        conditions: List[str]
    ) -> "ExplanationBuilder":
        """Add patient conditions as evidence."""
        data_points = [
            DataPoint(name=cond, value="active", source="problem_list")
            for cond in conditions
        ]
        return self.add_evidence(
            title="Patient Conditions",
            description=f"Patient has {len(conditions)} relevant conditions",
            data_points=data_points,
            source="Problem List"
        )
    
    def add_evidence_custom(
        self,
        title: str,
        description: str,
        values: Dict[str, Any],
        source: str = ""
    ) -> "ExplanationBuilder":
        """Add custom evidence with key-value pairs."""
        data_points = [
            DataPoint(name=k, value=v, source=source)
            for k, v in values.items()
        ]
        return self.add_evidence(
            title=title,
            description=description,
            data_points=data_points,
            source=source
        )
    
    # =========================================================================
    # Affected Models
    # =========================================================================
    
    def add_affected_model(
        self,
        model_name: str,
        version: str = "1.0.0",
        contribution: float = 1.0,
        model_type: str = "rule_based",
        description: str = ""
    ) -> "ExplanationBuilder":
        """
        Add a model that contributed to this prediction.
        
        Args:
            model_name: Name of the model
            version: Model version
            contribution: How much this model contributed (0-1)
            model_type: "rule_based", "ml", "hybrid"
            description: Brief description of what the model does
        """
        model_ref = ModelReference(
            title=model_name,
            description=description or f"{model_name} prediction model",
            confidence=contribution,
            metadata={
                "version": version,
                "model_type": model_type,
                "contribution_weight": contribution,
            },
        )
        self._affected_models.append(model_ref)
        return self
    
    # =========================================================================
    # Uncertainty and Confidence
    # =========================================================================
    
    def with_uncertainty(
        self,
        lower_bound: float,
        upper_bound: float,
        confidence_interval: float = 0.95
    ) -> "ExplanationBuilder":
        """
        Set uncertainty range for the prediction.
        
        Args:
            lower_bound: Lower bound of prediction
            upper_bound: Upper bound of prediction
            confidence_interval: Confidence interval (e.g., 0.95 for 95%)
        """
        self._uncertainty = UncertaintyRange(
            lower_bound=lower_bound,
            upper_bound=upper_bound,
            confidence_interval=confidence_interval,
        )
        return self
    
    def with_confidence(self, confidence: float) -> "ExplanationBuilder":
        """Set overall confidence for this explanation."""
        self._overall_confidence = max(0.0, min(1.0, confidence))
        return self
    
    # =========================================================================
    # Build
    # =========================================================================
    
    def build(self) -> CausalExplanationTree:
        """
        Build the final CausalExplanationTree.
        
        If confidence not explicitly set, calculates from components.
        """
        # Calculate aggregate confidence if not explicitly set
        if self._overall_confidence == 0.0:
            self._overall_confidence = self._calculate_aggregate_confidence()
        
        # Ensure we have at least placeholder trigger and mechanism
        if not self._trigger:
            self._trigger = TriggerNode(
                title="Unknown Trigger",
                description="Trigger could not be determined",
                confidence=0.5,
            )
        
        if not self._mechanism:
            self._mechanism = MechanismNode(
                title="Unknown Mechanism",
                description="Mechanism could not be determined",
                confidence=0.5,
            )
        
        return CausalExplanationTree(
            tree_id=self._tree_id,
            target_type=self._target_type,
            target_id=self._target_id,
            trigger=self._trigger,
            mechanism=self._mechanism,
            affected_models=self._affected_models,
            evidence=self._evidence,
            overall_confidence=self._overall_confidence,
            uncertainty=self._uncertainty,
            created_at=self._created_at,
        )
    
    def _calculate_aggregate_confidence(self) -> float:
        """Calculate aggregate confidence from all components."""
        confidences = []
        weights = []
        
        # Trigger confidence (weight: 1.0)
        if self._trigger:
            confidences.append(self._trigger.confidence)
            weights.append(1.0)
        
        # Mechanism confidence (weight: 1.5 - most important)
        if self._mechanism:
            confidences.append(self._mechanism.confidence)
            weights.append(1.5)
        
        # Evidence average (weight: 1.2)
        if self._evidence:
            avg_evidence = sum(e.confidence for e in self._evidence) / len(self._evidence)
            confidences.append(avg_evidence)
            weights.append(1.2)
        
        # Model contributions (weight: 1.0)
        if self._affected_models:
            avg_model = sum(m.confidence for m in self._affected_models) / len(self._affected_models)
            confidences.append(avg_model)
            weights.append(1.0)
        
        if not confidences:
            return 0.5  # Default
        
        # Weighted average
        weighted_sum = sum(c * w for c, w in zip(confidences, weights))
        total_weight = sum(weights)
        
        return weighted_sum / total_weight


# =============================================================================
# Quick Factory Functions
# =============================================================================

def explain_drug_interaction(
    interaction_id: str,
    drug1: str,
    drug2: str,
    description: str,
    severity: str,
    evidence_data: Optional[Dict[str, Any]] = None,
    confidence: float = 0.85
) -> CausalExplanationTree:
    """
    Quick factory for drug interaction explanations.
    """
    builder = (
        ExplanationBuilder.for_interaction(interaction_id)
        .with_trigger_drug_change(drug1, "added")
        .with_mechanism_interaction(drug1, drug2, description, severity, confidence)
        .add_affected_model("InteractionDetector", "2.1.0", contribution=0.9, model_type="rule_based")
    )
    
    if evidence_data:
        builder.add_evidence_custom("Interaction Data", "Source reference data", evidence_data)
    
    return builder.build()


def explain_risk_prediction(
    risk_id: str,
    risk_type: str,
    probability: float,
    factors: List[str],
    model_name: str,
    model_version: str,
    patient_data: Optional[Dict[str, Any]] = None
) -> CausalExplanationTree:
    """
    Quick factory for risk prediction explanations.
    """
    builder = (
        ExplanationBuilder.for_risk(risk_id)
        .with_trigger("Risk Assessment", f"Automatic {risk_type} risk assessment performed")
        .with_mechanism(
            f"{risk_type.title()} Risk Factors",
            f"Based on {len(factors)} contributing factors: {', '.join(factors[:3])}...",
            confidence=probability
        )
        .add_affected_model(model_name, model_version, contribution=1.0, model_type="ml")
        .with_uncertainty(max(0, probability - 0.1), min(1, probability + 0.1), 0.95)
    )
    
    if patient_data:
        builder.add_evidence_from_labs(patient_data.get("labs", {}))
    
    # Add factors as evidence
    builder.add_evidence(
        title="Risk Factors",
        description="Contributing factors identified",
        data_points=[DataPoint(name=f, value="contributing") for f in factors],
        source="Risk Model"
    )
    
    return builder.build()


def explain_safety_warning(
    warning_id: str,
    severity: str,
    reason: str,
    recommendation: str,
    trigger_action: Optional[str] = None,
    related_items: Optional[List[str]] = None
) -> CausalExplanationTree:
    """
    Quick factory for safety warning explanations.
    """
    builder = (
        ExplanationBuilder.for_warning(warning_id)
        .with_trigger(
            "Safety Check Triggered",
            trigger_action or "Automatic safety validation performed"
        )
        .with_mechanism(
            f"Safety Concern ({severity})",
            reason,
            confidence=0.9 if severity in ("critical", "contraindicated") else 0.8
        )
        .add_affected_model("SafetyValidator", "1.0.0", contribution=1.0, model_type="rule_based")
    )
    
    if related_items:
        builder.add_evidence(
            title="Related Items",
            description="Items involved in this safety concern",
            data_points=[DataPoint(name=item, value="involved") for item in related_items]
        )
    
    builder.add_evidence(
        title="Recommendation",
        description=recommendation,
        source="SafetyValidator"
    )
    
    return builder.build()
