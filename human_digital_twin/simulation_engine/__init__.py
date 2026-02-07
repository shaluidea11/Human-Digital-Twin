"""
Simulation Engine Package.

Enhanced biological realism with:
- Continuous physiological curves
- Organ state memory
- Compounding drug effects
- Deterministic, explainable calculations
"""
from .continuous_physiology import (
    BloodPressureModel, HeartRateModel, RenalFunctionModel, GlucoseModel,
    sigmoid, hill_equation, smooth_threshold
)
from .organ_memory import OrganState, OrganStateManager, OrganSystem
from .compounding_effects import (
    CompoundingCalculator, PhysiologicalVariable, DrugEffect
)
from .integrated_simulator import IntegratedSimulator, SimulationState


__all__ = [
    # Continuous physiology
    "BloodPressureModel",
    "HeartRateModel", 
    "RenalFunctionModel",
    "GlucoseModel",
    "sigmoid",
    "hill_equation",
    "smooth_threshold",
    
    # Organ memory
    "OrganState",
    "OrganStateManager",
    "OrganSystem",
    
    # Compounding effects
    "CompoundingCalculator",
    "PhysiologicalVariable",
    "DrugEffect",
    
    # Integrated simulator
    "IntegratedSimulator",
    "SimulationState"
]
