"""
Business Intelligence Package.

Business-facing intelligence layer that wraps around medical logic
without modifying it. Provides:
- Confidence & uncertainty scoring
- Adherence modeling
- Cost & outcome predictions
- Explainable AI narratives
"""
from .confidence import ConfidenceCalculator, DataCompletenessScorer
from .adherence import AdherenceSimulator, AdherenceProfile
from .outcomes import OutcomePredictor, CostLens
from .narratives import NarrativeGenerator

__all__ = [
    "ConfidenceCalculator",
    "DataCompletenessScorer",
    "AdherenceSimulator",
    "AdherenceProfile",
    "OutcomePredictor",
    "CostLens",
    "NarrativeGenerator"
]
