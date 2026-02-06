"""
Unified Interaction Engine (UIE) - Middleware between data ingestion and UI.

Orchestrates all existing models (IRIL, SimulationOrchestrator, InteractionDetector)
to compute comprehensive multi-category interaction effects.
"""

from .schemas import (
    StateChangeEvent,
    EventType,
    EventSource,
    InteractionResult,
    AnalyzedInteraction,
    InteractionCategory,
    InteractionSeverity,
    ComputedEffects,
    LabProjection,
    RiskEvolution,
    CompoundingResult,
    ClinicalAlert,
    AlertPriority,
)
from .event_processor import EventProcessor
from .interaction_analyzer import InteractionAnalyzer
from .effect_computer import EffectComputer
from .state_updater import StateUpdater

__all__ = [
    # Core classes
    "EventProcessor",
    "InteractionAnalyzer",
    "EffectComputer",
    "StateUpdater",
    # Schemas
    "StateChangeEvent",
    "EventType",
    "EventSource",
    "InteractionResult",
    "AnalyzedInteraction",
    "InteractionCategory",
    "InteractionSeverity",
    "ComputedEffects",
    "LabProjection",
    "RiskEvolution",
    "CompoundingResult",
    "ClinicalAlert",
    "AlertPriority",
]
