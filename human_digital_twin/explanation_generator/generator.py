"""
Explanation Generator - Unified explanation generation for all system outputs.

Provides:
- Explanation generation for any output type
- Multiple formats (compact, full, tooltip)
- Risk explanations
- Interaction explanations
- Simulation explanations

Design Principles:
- Modular: Each explanation type is independent
- Readable: Clear method signatures and documentation
- Extensible: Easy to add new explanation types
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from enum import Enum
import uuid
import logging

# Initialize structured logger
logger = logging.getLogger("human_digital_twin.explanation_generator")

# Import from existing explanations module with graceful fallback
try:
    from human_digital_twin.explanations.builder import CausalExplanationTreeBuilder
    from human_digital_twin.explanations.renderer import (
        HumanReadableRenderer,
        MachineReadableRenderer,
    )
    from human_digital_twin.explanations.schemas import NodeType, CausalExplanationTree
    _EXPLANATIONS_AVAILABLE = True
except ImportError as e:
    logger.warning(
        f"Explanations module not available: {e}. "
        "Using fallback implementation. "
        "For full functionality, ensure human_digital_twin.explanations is installed."
    )
    _EXPLANATIONS_AVAILABLE = False
    
    # Fallback types for when explanations module is not available
    class CausalExplanationTree:
        """Fallback placeholder for CausalExplanationTree."""
        def __init__(self, root_description: str = ""):
            self.root_description = root_description
        
        def to_dict(self) -> Dict[str, Any]:
            return {"description": self.root_description, "children": []}
    
    class CausalExplanationTreeBuilder:
        """Fallback placeholder for CausalExplanationTreeBuilder."""
        def __init__(self, root_description: str = ""):
            self.root_description = root_description
            self._factors = []
            self._evidence = []
        
        def because(self, reason: str) -> "CausalExplanationTreeBuilder":
            self._factors.append(reason)
            return self
        
        def with_evidence(self, evidence: str) -> "CausalExplanationTreeBuilder":
            self._evidence.append(evidence)
            return self
        
        def build(self) -> CausalExplanationTree:
            return CausalExplanationTree(self.root_description)
    
    class HumanReadableRenderer:
        """Fallback placeholder for HumanReadableRenderer."""
        def render(self, tree: CausalExplanationTree) -> str:
            return tree.root_description if hasattr(tree, 'root_description') else str(tree)
    
    class MachineReadableRenderer:
        """Fallback placeholder for MachineReadableRenderer."""
        def render(self, tree: CausalExplanationTree) -> Dict[str, Any]:
            return tree.to_dict() if hasattr(tree, 'to_dict') else {}


# =============================================================================
# Configuration
# =============================================================================

class ExplanationFormat(str, Enum):
    """Output formats for explanations."""
    COMPACT = "compact"      # Brief tooltip-style
    FULL = "full"            # Complete explanation
    TOOLTIP = "tooltip"      # Ultra-brief for hover
    MARKDOWN = "markdown"    # Markdown formatted
    JSON_LD = "json_ld"      # Machine-readable


class ExplanationContext(str, Enum):
    """Context types for explanations."""
    RISK = "risk"
    INTERACTION = "interaction"
    SIMULATION = "simulation"
    WARNING = "warning"
    RECOMMENDATION = "recommendation"
    PREDICTION = "prediction"


# =============================================================================
# Explanation Output Models
# =============================================================================

@dataclass
class ExplanationOutput:
    """
    Unified output for explanations.
    
    Works across all formats and contexts.
    """
    explanation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # Content
    summary: str = ""  # One-line summary
    details: str = ""  # Full explanation
    
    # Structure
    factors: List[Dict[str, Any]] = field(default_factory=list)  # Contributing factors
    evidence: List[str] = field(default_factory=list)  # Supporting evidence
    
    # Metadata
    context: ExplanationContext = ExplanationContext.PREDICTION
    format: ExplanationFormat = ExplanationFormat.COMPACT
    confidence: float = 0.8
    
    # Source
    source_type: str = ""  # What was being explained
    source_id: Optional[str] = None  # ID of source object
    
    # Tree reference
    tree: Optional[CausalExplanationTree] = None
    
    # Timestamps
    generated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "explanation_id": self.explanation_id,
            "summary": self.summary,
            "details": self.details,
            "factors": self.factors,
            "evidence": self.evidence,
            "context": self.context.value,
            "format": self.format.value,
            "confidence": self.confidence,
            "source_type": self.source_type,
            "source_id": self.source_id,
            "generated_at": self.generated_at.isoformat(),
        }


# =============================================================================
# Explanation Generator
# =============================================================================

class ExplanationGenerator:
    """
    Unified explanation generation for all system outputs.
    
    Wraps CausalExplanationTreeBuilder with:
    - Simplified API
    - Multiple output formats
    - Context-aware explanations
    
    Usage:
        generator = ExplanationGenerator()
        
        # Explain a risk assessment
        explanation = generator.explain_risk(
            risk_type="cardiovascular",
            risk_value=0.35,
            factors=[{"name": "hypertension", "contribution": 0.4}]
        )
        
        # Get tooltip version
        tooltip = generator.explain_risk(
            risk_type="cardiovascular",
            risk_value=0.35,
            format=ExplanationFormat.TOOLTIP
        )
    """
    
    def __init__(self):
        self.builder = CausalExplanationTreeBuilder
        self.human_renderer = HumanReadableRenderer()
        self.machine_renderer = MachineReadableRenderer()
    
    # -------------------------------------------------------------------------
    # Generic Explanation
    # -------------------------------------------------------------------------
    
    def explain(
        self,
        subject: str,
        outcome: str,
        factors: Optional[List[Dict[str, Any]]] = None,
        evidence: Optional[List[str]] = None,
        context: ExplanationContext = ExplanationContext.PREDICTION,
        format: ExplanationFormat = ExplanationFormat.COMPACT,
        confidence: float = 0.8,
    ) -> ExplanationOutput:
        """
        Generate explanation for any output.
        
        Args:
            subject: What is being explained (e.g., "diabetes risk")
            outcome: The result being explained (e.g., "elevated at 35%")
            factors: Contributing factors with weights
            evidence: Supporting evidence items
            context: Type of explanation context
            format: Output format
            confidence: Overall confidence
        
        Returns:
            ExplanationOutput with formatted explanation
        """
        factors = factors or []
        evidence = evidence or []
        
        # Build explanation tree
        tree = self._build_tree(subject, outcome, factors, evidence)
        
        # Generate output based on format
        output = ExplanationOutput(
            context=context,
            format=format,
            confidence=confidence,
            source_type=subject,
            tree=tree,
            factors=factors,
            evidence=evidence,
        )
        
        if format == ExplanationFormat.TOOLTIP:
            output.summary = self._generate_tooltip(subject, outcome)
            output.details = ""
        elif format == ExplanationFormat.COMPACT:
            output.summary = self._generate_summary(subject, outcome, factors)
            output.details = self._generate_brief_details(factors)
        elif format == ExplanationFormat.FULL:
            output.summary = self._generate_summary(subject, outcome, factors)
            output.details = self._generate_full_details(subject, outcome, factors, evidence)
        elif format == ExplanationFormat.MARKDOWN:
            output.summary = self._generate_summary(subject, outcome, factors)
            output.details = self.human_renderer.render(tree)
        elif format == ExplanationFormat.JSON_LD:
            output.summary = self._generate_summary(subject, outcome, factors)
            output.details = str(self.machine_renderer.render(tree))
        
        return output
    
    # -------------------------------------------------------------------------
    # Specialized Explanations
    # -------------------------------------------------------------------------
    
    def explain_risk(
        self,
        risk_type: str,
        risk_value: float,
        factors: Optional[List[Dict[str, Any]]] = None,
        format: ExplanationFormat = ExplanationFormat.COMPACT,
    ) -> ExplanationOutput:
        """
        Generate explanation for a risk assessment.
        
        Args:
            risk_type: Type of risk (e.g., "cardiovascular")
            risk_value: Risk value (0-1)
            factors: Contributing risk factors
            format: Output format
        
        Returns:
            ExplanationOutput for the risk
        """
        severity = self._risk_to_severity(risk_value)
        outcome = f"{severity} ({risk_value:.0%})"
        
        return self.explain(
            subject=f"{risk_type} risk",
            outcome=outcome,
            factors=factors,
            context=ExplanationContext.RISK,
            format=format,
            confidence=0.85,
        )
    
    def explain_interaction(
        self,
        item1: str,
        item2: str,
        severity: str,
        mechanism: str,
        recommendation: str,
        format: ExplanationFormat = ExplanationFormat.COMPACT,
    ) -> ExplanationOutput:
        """
        Generate explanation for a drug/food/supplement interaction.
        
        Args:
            item1: First item (e.g., drug name)
            item2: Second item
            severity: Interaction severity
            mechanism: How the interaction occurs
            recommendation: What to do about it
        
        Returns:
            ExplanationOutput for the interaction
        """
        factors = [
            {"name": "mechanism", "value": mechanism},
            {"name": "recommendation", "value": recommendation},
        ]
        
        return self.explain(
            subject=f"interaction between {item1} and {item2}",
            outcome=f"{severity} interaction detected",
            factors=factors,
            context=ExplanationContext.INTERACTION,
            format=format,
            confidence=0.9,
        )
    
    def explain_simulation(
        self,
        actions: List[Dict[str, Any]],
        outcome: str,
        risk_changes: Dict[str, float],
        format: ExplanationFormat = ExplanationFormat.COMPACT,
    ) -> ExplanationOutput:
        """
        Generate explanation for a simulation result.
        
        Args:
            actions: Simulated actions
            outcome: Overall outcome ("beneficial", "neutral", "concerning")
            risk_changes: Risk deltas from simulation
            format: Output format
        
        Returns:
            ExplanationOutput for the simulation
        """
        factors = [
            {"name": f"{risk} risk", "change": delta}
            for risk, delta in risk_changes.items()
        ]
        
        action_summary = f"{len(actions)} action(s)"
        
        return self.explain(
            subject=f"simulation of {action_summary}",
            outcome=f"{outcome} outcome predicted",
            factors=factors,
            context=ExplanationContext.SIMULATION,
            format=format,
            confidence=0.75,
        )
    
    def explain_warning(
        self,
        warning_type: str,
        message: str,
        severity: str = "moderate",
        format: ExplanationFormat = ExplanationFormat.COMPACT,
    ) -> ExplanationOutput:
        """
        Generate explanation for a warning.
        
        Args:
            warning_type: Type of warning
            message: Warning message
            severity: Warning severity
            format: Output format
        
        Returns:
            ExplanationOutput for the warning
        """
        return self.explain(
            subject=warning_type,
            outcome=message,
            factors=[{"severity": severity}],
            context=ExplanationContext.WARNING,
            format=format,
            confidence=0.9,
        )
    
    def explain_recommendation(
        self,
        recommendation: str,
        rationale: str,
        supporting_evidence: Optional[List[str]] = None,
        format: ExplanationFormat = ExplanationFormat.COMPACT,
    ) -> ExplanationOutput:
        """
        Generate explanation for a recommendation.
        
        Args:
            recommendation: The recommendation text
            rationale: Why this is recommended
            supporting_evidence: Evidence supporting the recommendation
            format: Output format
        
        Returns:
            ExplanationOutput for the recommendation
        """
        return self.explain(
            subject="recommendation",
            outcome=recommendation,
            factors=[{"rationale": rationale}],
            evidence=supporting_evidence,
            context=ExplanationContext.RECOMMENDATION,
            format=format,
            confidence=0.8,
        )
    
    # -------------------------------------------------------------------------
    # Format Helpers
    # -------------------------------------------------------------------------
    
    def to_tooltip(self, explanation: ExplanationOutput) -> str:
        """Convert explanation to tooltip format."""
        return explanation.summary
    
    def to_overlay(self, explanation: ExplanationOutput) -> Dict[str, Any]:
        """Convert explanation to overlay format for UI."""
        return {
            "id": explanation.explanation_id,
            "title": explanation.summary,
            "content": explanation.details,
            "factors": explanation.factors[:5],  # Limit for overlay
            "confidence": explanation.confidence,
        }
    
    # -------------------------------------------------------------------------
    # Internal Methods
    # -------------------------------------------------------------------------
    
    def _build_tree(
        self,
        subject: str,
        outcome: str,
        factors: List[Dict[str, Any]],
        evidence: List[str],
    ) -> CausalExplanationTree:
        """Build causal explanation tree."""
        builder = self.builder(f"{subject}: {outcome}")
        
        # Add factors as contributing nodes
        for i, factor in enumerate(factors[:10]):  # Limit to 10
            name = factor.get("name", f"factor_{i}")
            value = factor.get("value", factor.get("contribution", ""))
            builder.because(f"{name}: {value}")
        
        # Add evidence
        for ev in evidence[:5]:  # Limit to 5
            builder.with_evidence(ev)
        
        return builder.build()
    
    def _generate_tooltip(self, subject: str, outcome: str) -> str:
        """Generate ultra-brief tooltip."""
        return f"{subject}: {outcome}"
    
    def _generate_summary(
        self,
        subject: str,
        outcome: str,
        factors: List[Dict[str, Any]],
    ) -> str:
        """Generate one-line summary."""
        if factors:
            top_factor = factors[0].get("name", "multiple factors")
            return f"{subject} is {outcome}, primarily due to {top_factor}"
        return f"{subject} is {outcome}"
    
    def _generate_brief_details(self, factors: List[Dict[str, Any]]) -> str:
        """Generate brief details."""
        if not factors:
            return ""
        
        lines = ["Contributing factors:"]
        for f in factors[:3]:
            name = f.get("name", "Unknown")
            value = f.get("value", f.get("contribution", ""))
            lines.append(f"• {name}: {value}")
        
        return "\n".join(lines)
    
    def _generate_full_details(
        self,
        subject: str,
        outcome: str,
        factors: List[Dict[str, Any]],
        evidence: List[str],
    ) -> str:
        """Generate full detailed explanation."""
        sections = [
            f"## {subject.title()}",
            f"**Outcome:** {outcome}",
            "",
        ]
        
        if factors:
            sections.append("### Contributing Factors")
            for f in factors:
                name = f.get("name", "Unknown")
                value = f.get("value", f.get("contribution", ""))
                sections.append(f"- **{name}**: {value}")
            sections.append("")
        
        if evidence:
            sections.append("### Supporting Evidence")
            for ev in evidence:
                sections.append(f"- {ev}")
        
        return "\n".join(sections)
    
    def _risk_to_severity(self, risk_value: float) -> str:
        """Convert risk value to severity label."""
        if risk_value >= 0.7:
            return "high"
        elif risk_value >= 0.4:
            return "moderate"
        elif risk_value >= 0.2:
            return "low"
        return "minimal"


# =============================================================================
# Factory Function
# =============================================================================

def create_explanation_generator() -> ExplanationGenerator:
    """
    Factory function to create ExplanationGenerator.
    
    Returns:
        Configured ExplanationGenerator
    """
    return ExplanationGenerator()
