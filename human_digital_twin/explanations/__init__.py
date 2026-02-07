"""
Causal Explanations - Structured explanation trees for AI decisions.

Generates human and machine-readable explanations for warnings, risks, and suggestions.
"""

from .schemas import (
    ExplanationNode, NodeType, CausalExplanationTree,
    TriggerNode, MechanismNode, EvidenceNode, ModelReference,
    UncertaintyRange,
)
from .builder import ExplanationBuilder
from .renderer import HumanReadableRenderer, MachineReadableRenderer

__all__ = [
    # Core
    "ExplanationBuilder",
    "HumanReadableRenderer",
    "MachineReadableRenderer",
    # Schemas
    "ExplanationNode",
    "NodeType",
    "CausalExplanationTree",
    "TriggerNode",
    "MechanismNode",
    "EvidenceNode",
    "ModelReference",
    "UncertaintyRange",
]
