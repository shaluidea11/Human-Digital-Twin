"""
Predictive UI Package.

UI-optimized APIs for frontend visualization.

Core principle: "This system predicts futures"
Not: "This system shows charts"

Every response includes:
- Current state
- Future delta
- Confidence
- Explanation
"""
from .models import (
    TimelineState,
    ComparisonResult,
    OrganVisualState,
    PredictiveResponse
)
from .timeline import TimelineService
from .comparison import ComparisonService
from .organs import OrganVisualizationService

__all__ = [
    "TimelineState",
    "ComparisonResult",
    "OrganVisualState",
    "PredictiveResponse",
    "TimelineService",
    "ComparisonService",
    "OrganVisualizationService"
]
