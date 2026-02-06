"""
Simulation Mode - What-if scenario engine.

Allows hypothetical actions without modifying real data.
Clones state, applies changes, runs models, produces predicted outcomes.
"""

from .schemas import (
    ActionType,
    SimulationAction,
    SimulationResult,
    RiskDelta,
    VitalsDelta,
    LabDelta,
    SafetyWarning,
    TimePointPrediction,
    SimulationScenario,
)
from .engine import SimulationEngine
from .actions import ActionHandler
from .comparator import BaselineComparator

__all__ = [
    # Core
    "SimulationEngine",
    "ActionHandler",
    "BaselineComparator",
    # Schemas
    "ActionType",
    "SimulationAction",
    "SimulationResult",
    "RiskDelta",
    "VitalsDelta",
    "LabDelta",
    "SafetyWarning",
    "TimePointPrediction",
    "SimulationScenario",
]
