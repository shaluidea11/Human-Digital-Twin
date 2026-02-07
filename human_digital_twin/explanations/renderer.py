"""
Explanation Renderers - Human and Machine readable output formats.

Provides renderers for both UI display (markdown) and audits (JSON-LD).
"""
from datetime import datetime
from typing import Dict, Any, Optional, List
import json
import hashlib

from .schemas import (
    CausalExplanationTree, ExplanationNode, NodeType,
    TriggerNode, MechanismNode, EvidenceNode, ModelReference,
    UncertaintyRange,
)


class HumanReadableRenderer:
    """
    Renders CausalExplanationTree to human-readable markdown format.
    
    Designed for UI display with collapsible sections, confidence indicators,
    and plain language descriptions.
    """
    
    # Confidence level thresholds and display
    CONFIDENCE_LEVELS = [
        (0.9, "🟢 Very High", "very-high"),
        (0.75, "🟢 High", "high"),
        (0.5, "🟡 Moderate", "moderate"),
        (0.25, "🟠 Low", "low"),
        (0.0, "🔴 Very Low", "very-low"),
    ]
    
    # Severity icons
    SEVERITY_ICONS = {
        "warning": "⚠️",
        "risk": "📊",
        "suggestion": "💡",
        "safety_validation": "🛡️",
        "interaction": "🔄",
        "simulation": "🔮",
    }
    
    def __init__(self, include_metadata: bool = False, include_ids: bool = False):
        """
        Initialize renderer.
        
        Args:
            include_metadata: Include detailed metadata in output
            include_ids: Include node IDs (useful for debugging)
        """
        self.include_metadata = include_metadata
        self.include_ids = include_ids
    
    def render(self, tree: CausalExplanationTree) -> str:
        """Render the explanation tree to markdown."""
        lines = []
        
        # Header with icon
        icon = self.SEVERITY_ICONS.get(tree.target_type, "📋")
        lines.append(f"# {icon} Explanation: {tree.target_type.replace('_', ' ').title()}")
        lines.append("")
        
        if self.include_ids:
            lines.append(f"*ID: {tree.tree_id}*")
            lines.append("")
        
        # Overall confidence indicator
        conf_display, conf_label, _ = self._get_confidence_display(tree.overall_confidence)
        lines.append(f"**Overall Confidence:** {conf_display} ({tree.overall_confidence:.0%})")
        lines.append("")
        
        # Trigger section
        lines.extend(self._render_trigger(tree.trigger))
        lines.append("")
        
        # Mechanism section
        lines.extend(self._render_mechanism(tree.mechanism))
        lines.append("")
        
        # Evidence section
        if tree.evidence:
            lines.extend(self._render_evidence(tree.evidence))
            lines.append("")
        
        # Affected models section
        if tree.affected_models:
            lines.extend(self._render_models(tree.affected_models))
            lines.append("")
        
        # Uncertainty section
        if tree.uncertainty:
            lines.extend(self._render_uncertainty(tree.uncertainty))
            lines.append("")
        
        # Footer
        lines.append("---")
        lines.append(f"*Generated at: {tree.created_at.strftime('%Y-%m-%d %H:%M:%S UTC')}*")
        
        return "\n".join(lines)
    
    def render_compact(self, tree: CausalExplanationTree) -> str:
        """Render a compact single-paragraph explanation."""
        trigger_desc = tree.trigger.description if tree.trigger else "Unknown trigger"
        mechanism_desc = tree.mechanism.description if tree.mechanism else "Unknown mechanism"
        
        conf_display, _, _ = self._get_confidence_display(tree.overall_confidence)
        
        return (
            f"{trigger_desc}. {mechanism_desc} "
            f"(Confidence: {conf_display} {tree.overall_confidence:.0%})"
        )
    
    def render_summary(self, tree: CausalExplanationTree) -> Dict[str, str]:
        """Render key fields as a summary dict for UI cards."""
        return {
            "type": tree.target_type,
            "trigger": tree.trigger.title if tree.trigger else "Unknown",
            "trigger_description": tree.trigger.description if tree.trigger else "",
            "mechanism": tree.mechanism.title if tree.mechanism else "Unknown",
            "mechanism_description": tree.mechanism.description if tree.mechanism else "",
            "confidence": f"{tree.overall_confidence:.0%}",
            "confidence_level": self._get_confidence_display(tree.overall_confidence)[1],
            "evidence_count": len(tree.evidence),
            "models_used": [m.title for m in tree.affected_models],
        }
    
    def _render_trigger(self, trigger: TriggerNode) -> List[str]:
        """Render trigger section."""
        lines = ["## 🔥 Trigger: What Changed"]
        lines.append("")
        lines.append(f"**{trigger.title}**")
        lines.append("")
        lines.append(trigger.description)
        
        if self.include_metadata and trigger.metadata:
            lines.append("")
            lines.append("<details>")
            lines.append("<summary>Details</summary>")
            lines.append("")
            for key, value in trigger.metadata.items():
                if value is not None:
                    lines.append(f"- **{key}:** {value}")
            lines.append("")
            lines.append("</details>")
        
        return lines
    
    def _render_mechanism(self, mechanism: MechanismNode) -> List[str]:
        """Render mechanism section."""
        lines = ["## ⚙️ Mechanism: Why It Matters"]
        lines.append("")
        
        conf_display, _, _ = self._get_confidence_display(mechanism.confidence)
        lines.append(f"**{mechanism.title}** {conf_display}")
        lines.append("")
        lines.append(mechanism.description)
        
        if self.include_metadata and mechanism.metadata:
            mech_type = mechanism.metadata.get("mechanism_type", "")
            if mech_type:
                lines.append("")
                lines.append(f"*Mechanism type: {mech_type}*")
        
        return lines
    
    def _render_evidence(self, evidence: List[EvidenceNode]) -> List[str]:
        """Render evidence section."""
        lines = ["## 📊 Evidence: Data Used"]
        lines.append("")
        
        for i, ev in enumerate(evidence, 1):
            lines.append(f"### {i}. {ev.title}")
            lines.append("")
            lines.append(ev.description)
            
            # Data points
            data_points = ev.metadata.get("data_points", [])
            if data_points:
                lines.append("")
                lines.append("| Data Point | Value | Unit |")
                lines.append("|------------|-------|------|")
                for dp in data_points[:10]:  # Limit to 10
                    name = dp.get("name", "")
                    value = dp.get("value", "")
                    unit = dp.get("unit", "")
                    lines.append(f"| {name} | {value} | {unit} |")
                
                if len(data_points) > 10:
                    lines.append(f"*...and {len(data_points) - 10} more data points*")
            
            lines.append("")
        
        return lines
    
    def _render_models(self, models: List[ModelReference]) -> List[str]:
        """Render affected models section."""
        lines = ["## 🤖 Models Used"]
        lines.append("")
        
        for model in models:
            version = model.metadata.get("version", "N/A")
            model_type = model.metadata.get("model_type", "unknown")
            contribution = model.metadata.get("contribution_weight", model.confidence)
            
            lines.append(f"- **{model.title}** v{version}")
            lines.append(f"  - Type: {model_type}")
            lines.append(f"  - Contribution: {contribution:.0%}")
        
        return lines
    
    def _render_uncertainty(self, uncertainty: UncertaintyRange) -> List[str]:
        """Render uncertainty section."""
        lines = ["## 📐 Uncertainty Range"]
        lines.append("")
        lines.append(
            f"**{uncertainty.confidence_interval:.0%} Confidence Interval:** "
            f"{uncertainty.lower_bound:.2f} - {uncertainty.upper_bound:.2f}"
        )
        return lines
    
    def _get_confidence_display(self, confidence: float) -> tuple:
        """Get display string for confidence level."""
        for threshold, display, css_class in self.CONFIDENCE_LEVELS:
            if confidence >= threshold:
                return display, display, css_class
        return self.CONFIDENCE_LEVELS[-1]


class MachineReadableRenderer:
    """
    Renders CausalExplanationTree to machine-readable JSON-LD format.
    
    Designed for audits with full provenance chain, semantic annotations,
    and integrity verification.
    """
    
    # JSON-LD context for semantic annotations
    JSONLD_CONTEXT = {
        "@vocab": "https://schema.org/",
        "hdtp": "https://human-digital-twin.io/ontology/",
        "prov": "http://www.w3.org/ns/prov#",
        "xsd": "http://www.w3.org/2001/XMLSchema#",
        "tree_id": "@id",
        "created_at": {
            "@id": "prov:generatedAtTime",
            "@type": "xsd:dateTime"
        },
        "trigger": "hdtp:hasTrigger",
        "mechanism": "hdtp:hasMechanism",
        "evidence": "hdtp:hasEvidence",
        "affected_models": "hdtp:usedModel",
        "confidence": "hdtp:hasConfidence",
        "uncertainty": "hdtp:hasUncertainty",
    }
    
    def __init__(
        self,
        include_context: bool = True,
        include_hash: bool = True,
        include_provenance: bool = True
    ):
        """
        Initialize renderer.
        
        Args:
            include_context: Include JSON-LD @context
            include_hash: Include integrity hash
            include_provenance: Include full provenance information
        """
        self.include_context = include_context
        self.include_hash = include_hash
        self.include_provenance = include_provenance
    
    def render(self, tree: CausalExplanationTree) -> Dict[str, Any]:
        """Render the explanation tree to JSON-LD format."""
        result = {}
        
        # Add JSON-LD context
        if self.include_context:
            result["@context"] = self.JSONLD_CONTEXT
        
        # Core identification
        result["@type"] = "hdtp:CausalExplanationTree"
        result["tree_id"] = tree.tree_id
        result["target_type"] = tree.target_type
        result["target_id"] = tree.target_id
        
        # Trigger
        result["trigger"] = self._render_node(tree.trigger, "Trigger")
        
        # Mechanism
        result["mechanism"] = self._render_node(tree.mechanism, "Mechanism")
        
        # Evidence
        result["evidence"] = [
            self._render_node(e, "Evidence") for e in tree.evidence
        ]
        
        # Affected models
        result["affected_models"] = [
            self._render_model(m) for m in tree.affected_models
        ]
        
        # Confidence and uncertainty
        result["overall_confidence"] = tree.overall_confidence
        if tree.uncertainty:
            result["uncertainty"] = tree.uncertainty.to_dict()
        
        # Timestamps
        result["created_at"] = tree.created_at.isoformat()
        
        # Provenance
        if self.include_provenance:
            result["provenance"] = self._generate_provenance(tree)
        
        # Integrity hash
        if self.include_hash:
            result["integrity_hash"] = self._calculate_hash(result)
        
        return result
    
    def render_json(self, tree: CausalExplanationTree, indent: int = 2) -> str:
        """Render to JSON string."""
        return json.dumps(self.render(tree), indent=indent, default=str)
    
    def render_minimal(self, tree: CausalExplanationTree) -> Dict[str, Any]:
        """Render minimal version for API responses."""
        return {
            "tree_id": tree.tree_id,
            "target_type": tree.target_type,
            "target_id": tree.target_id,
            "trigger": {
                "title": tree.trigger.title,
                "description": tree.trigger.description,
            },
            "mechanism": {
                "title": tree.mechanism.title,
                "description": tree.mechanism.description,
                "confidence": tree.mechanism.confidence,
            },
            "evidence_count": len(tree.evidence),
            "models_used": [m.title for m in tree.affected_models],
            "overall_confidence": tree.overall_confidence,
            "uncertainty": tree.uncertainty.to_dict() if tree.uncertainty else None,
        }
    
    def _render_node(self, node: ExplanationNode, node_type: str) -> Dict[str, Any]:
        """Render a single explanation node."""
        return {
            "@type": f"hdtp:{node_type}Node",
            "node_id": node.node_id,
            "type": node.type.value,
            "title": node.title,
            "description": node.description,
            "confidence": node.confidence,
            "metadata": node.metadata,
            "children": [self._render_node(c, "Child") for c in node.children],
        }
    
    def _render_model(self, model: ModelReference) -> Dict[str, Any]:
        """Render a model reference."""
        return {
            "@type": "hdtp:ModelReference",
            "node_id": model.node_id,
            "model_name": model.title,
            "description": model.description,
            "version": model.metadata.get("version", "unknown"),
            "model_type": model.metadata.get("model_type", "unknown"),
            "contribution_weight": model.metadata.get("contribution_weight", model.confidence),
        }
    
    def _generate_provenance(self, tree: CausalExplanationTree) -> Dict[str, Any]:
        """Generate provenance information."""
        return {
            "@type": "prov:Activity",
            "prov:generatedAtTime": tree.created_at.isoformat(),
            "prov:wasGeneratedBy": {
                "@type": "prov:SoftwareAgent",
                "name": "CausalExplanationSystem",
                "version": "1.0.0",
            },
            "prov:used": [
                {
                    "@type": "prov:Entity",
                    "name": model.title,
                    "version": model.metadata.get("version", "unknown"),
                }
                for model in tree.affected_models
            ],
            "evidence_sources": [
                {
                    "title": e.title,
                    "source": e.metadata.get("source", "unknown"),
                    "data_point_count": len(e.metadata.get("data_points", [])),
                }
                for e in tree.evidence
            ],
        }
    
    def _calculate_hash(self, data: Dict[str, Any]) -> str:
        """Calculate integrity hash for the explanation."""
        # Create deterministic JSON for hashing
        hashable_data = {
            k: v for k, v in data.items() 
            if k not in ("integrity_hash", "@context")
        }
        json_str = json.dumps(hashable_data, sort_keys=True, default=str)
        return hashlib.sha256(json_str.encode()).hexdigest()
    
    def verify_integrity(self, data: Dict[str, Any]) -> bool:
        """Verify integrity of a rendered explanation."""
        if "integrity_hash" not in data:
            return False
        
        stored_hash = data["integrity_hash"]
        calculated_hash = self._calculate_hash(data)
        return stored_hash == calculated_hash


class ExplanationFormatter:
    """
    Utility class for formatting explanations in various contexts.
    """
    
    @staticmethod
    def to_alert_message(tree: CausalExplanationTree) -> str:
        """Format as a clinical alert message."""
        severity_emoji = {
            "warning": "⚠️",
            "risk": "📊",
            "suggestion": "💡",
            "safety_validation": "🛡️",
            "interaction": "🔄",
            "simulation": "🔮",
        }
        
        emoji = severity_emoji.get(tree.target_type, "📋")
        trigger = tree.trigger.title if tree.trigger else "Unknown"
        mechanism = tree.mechanism.description if tree.mechanism else "Unknown mechanism"
        
        return f"{emoji} **{trigger}**: {mechanism}"
    
    @staticmethod
    def to_ui_tooltip(tree: CausalExplanationTree) -> str:
        """Format as a UI tooltip."""
        lines = []
        
        if tree.trigger:
            lines.append(f"Trigger: {tree.trigger.title}")
        if tree.mechanism:
            lines.append(f"Reason: {tree.mechanism.description}")
        lines.append(f"Confidence: {tree.overall_confidence:.0%}")
        
        return "\n".join(lines)
    
    @staticmethod
    def to_audit_log_entry(tree: CausalExplanationTree) -> Dict[str, Any]:
        """Format as an audit log entry."""
        return {
            "timestamp": tree.created_at.isoformat(),
            "explanation_id": tree.tree_id,
            "target_type": tree.target_type,
            "target_id": tree.target_id,
            "trigger": tree.trigger.title if tree.trigger else None,
            "mechanism": tree.mechanism.title if tree.mechanism else None,
            "confidence": tree.overall_confidence,
            "models": [m.title for m in tree.affected_models],
            "evidence_count": len(tree.evidence),
        }
