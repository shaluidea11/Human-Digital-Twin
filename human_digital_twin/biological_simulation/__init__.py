"""
Biological Simulation Package.

Provides continuous, deterministic physiological simulation with:
- Continuous curves (not thresholds)
- Organ state memory
- Compounding drug effects
- Feedback loops
"""
from .physiological_curves import PhysiologicalCurves
from .organ_state import OrganState, OrganStateManager
from .compound_effects import CompoundEffectCalculator
from .simulator import BiologicalSimulator

__all__ = [
    "PhysiologicalCurves",
    "OrganState",
    "OrganStateManager",
    "CompoundEffectCalculator",
    "BiologicalSimulator"
]
