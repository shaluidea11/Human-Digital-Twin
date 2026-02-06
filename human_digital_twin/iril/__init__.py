"""
IRIL - Interaction & Response Intelligence Layer

A continuous, living simulation tied to patient twin state.
Understands interactions between drugs, body, labs, lifestyle, and time.
"""
from .core.continuous_monitor import ContinuousMonitor
from .core.physiological_model import PhysiologicalModel
from .core.temporal_predictor import TemporalRiskPredictor
from .interaction.drug_body_model import DrugBodyModel
from .interaction.lab_predictor import LabInteractionPredictor
from .interaction.lifestyle_impact import LifestyleImpactModel
from .safety.prescription_validator import SafetyValidator, PrescriptionSource
from .schemas import (
    IRILState,
    DrugEffect,
    LabPrediction,
    LifestyleProjection,
    SafetyValidation,
    RiskTrajectory
)

__all__ = [
    # Core
    "ContinuousMonitor",
    "PhysiologicalModel",
    "TemporalRiskPredictor",
    # Interaction
    "DrugBodyModel",
    "LabInteractionPredictor", 
    "LifestyleImpactModel",
    # Safety
    "SafetyValidator",
    "PrescriptionSource",
    # Schemas
    "IRILState",
    "DrugEffect",
    "LabPrediction",
    "LifestyleProjection",
    "SafetyValidation",
    "RiskTrajectory"
]
