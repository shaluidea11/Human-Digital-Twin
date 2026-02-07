"""
Explanation Schemas - Data models for causal explanation trees.
"""
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional, Any, Union
from enum import Enum
import uuid


class NodeType(str, Enum):
    """Types of explanation nodes."""
    TRIGGER = "trigger"
    MECHANISM = "mechanism"
    EVIDENCE = "evidence"
    MODEL = "model"
    CONCLUSION = "conclusion"
    CONTEXT = "context"


@dataclass(frozen=True)
class UncertaintyRange:
    """Uncertainty range for a prediction."""
    lower_bound: float
    upper_bound: float
    confidence_interval: float = 0.95  # e.g., 95% CI
    
    def to_dict(self) -> Dict[str, float]:
        return {
            "lower": self.lower_bound,
            "upper": self.upper_bound,
            "ci": self.confidence_interval
        }


@dataclass
class ExplanationNode:
    """
    A single node in the explanation tree.
    """
    node_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    type: NodeType = NodeType.CONTEXT
    title: str = ""
    description: str = ""
    confidence: float = 1.0
    children: List["ExplanationNode"] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def add_child(self, node: "ExplanationNode") -> None:
        self.children.append(node)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "node_id": self.node_id,
            "type": self.type.value,
            "title": self.title,
            "description": self.description,
            "confidence": self.confidence,
            "children": [c.to_dict() for c in self.children],
            "metadata": self.metadata,
        }


@dataclass
class TriggerNode(ExplanationNode):
    """Represents what triggered the event."""
    def __post_init__(self):
        if self.type != NodeType.TRIGGER:
            object.__setattr__(self, 'type', NodeType.TRIGGER)


@dataclass
class MechanismNode(ExplanationNode):
    """Represents the causal mechanism."""
    def __post_init__(self):
        if self.type != NodeType.MECHANISM:
            object.__setattr__(self, 'type', NodeType.MECHANISM)


@dataclass
class EvidenceNode(ExplanationNode):
    """Represents supporting data/evidence."""
    def __post_init__(self):
        if self.type != NodeType.EVIDENCE:
            object.__setattr__(self, 'type', NodeType.EVIDENCE)


@dataclass
class ModelReference(ExplanationNode):
    """Represents the model that made the prediction."""
    def __post_init__(self):
        if self.type != NodeType.MODEL:
            object.__setattr__(self, 'type', NodeType.MODEL)


@dataclass
class CausalExplanationTree:
    """
    Complete causal explanation tree.
    """
    tree_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    target_type: str = ""  # "warning", "risk", "suggestion"
    target_id: str = ""
    
    # Core components
    trigger: TriggerNode = field(default_factory=lambda: TriggerNode(title="Unknown Trigger"))
    mechanism: MechanismNode = field(default_factory=lambda: MechanismNode(title="Unknown Mechanism"))
    affected_models: List[ModelReference] = field(default_factory=list)
    evidence: List[EvidenceNode] = field(default_factory=list)
    
    # Meta
    overall_confidence: float = 0.0
    uncertainty: Optional[UncertaintyRange] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "tree_id": self.tree_id,
            "target_type": self.target_type,
            "target_id": self.target_id,
            "trigger": self.trigger.to_dict(),
            "mechanism": self.mechanism.to_dict(),
            "affected_models": [m.to_dict() for m in self.affected_models],
            "evidence": [e.to_dict() for e in self.evidence],
            "overall_confidence": self.overall_confidence,
            "uncertainty": self.uncertainty.to_dict() if self.uncertainty else None,
            "created_at": self.created_at.isoformat(),
        }
