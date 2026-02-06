"""
Digital Twin State - Unified patient state representation.

This module provides a comprehensive, immutable state object that represents
a patient's digital twin across current, historical, and predicted states.
"""

from .components import (
    VitalsState,
    OrganScore,
    OrganStressProfile,
    MedicationExposure,
    LabTrend,
    ConfidentRisk,
    RiskProfileWithConfidence,
)
from .prediction_horizon import PredictionHorizon
from .causality import CausalityRecord, EvidenceReference
from .timeline import StateTimeline
from .unified_state import UnifiedDigitalTwinState
from .state_store import StateStore

__all__ = [
    # Core state
    "UnifiedDigitalTwinState",
    # Components
    "VitalsState",
    "OrganScore",
    "OrganStressProfile",
    "MedicationExposure",
    "LabTrend",
    "ConfidentRisk",
    "RiskProfileWithConfidence",
    # Predictions
    "PredictionHorizon",
    # Explainability
    "CausalityRecord",
    "EvidenceReference",
    # Timeline
    "StateTimeline",
    # Persistence
    "StateStore",
]
