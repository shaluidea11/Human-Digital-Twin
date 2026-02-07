"""
Simulation Controller - Orchestration layer for what-if simulations.

Provides:
- Single simulation execution
- Batch simulation for cohorts
- Time-series trajectory predictions
- ICU mode: high-frequency continual updates

Design Principles:
- Modular: Each simulation type is independent
- Readable: Clear method signatures and documentation
- Extensible: Easy to add new simulation models
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from enum import Enum
import uuid
import copy
import logging
import warnings

# Initialize structured logger for audit compliance
logger = logging.getLogger("human_digital_twin.simulation_controller")


# =============================================================================
# Configuration
# =============================================================================

class SimulationMode(str, Enum):
    """Operational modes for simulation."""
    STANDARD = "standard"
    ICU = "icu"  # High-frequency updates
    COHORT = "cohort"  # Batch processing


@dataclass
class SimulationControllerConfig:
    """
    Configuration for Simulation Controller.
    
    Extensible for different operational modes.
    """
    # Simulation settings
    default_horizon_days: int = 30
    max_horizon_days: int = 365
    time_step_hours: int = 24
    
    # ICU mode
    icu_mode: bool = False
    icu_time_step_minutes: int = 60  # Hourly updates in ICU
    icu_horizon_hours: int = 72  # 3-day lookahead
    
    # Cohort mode
    cohort_mode: bool = False
    max_cohort_size: int = 100
    
    # Model settings
    enable_risk_models: bool = True
    enable_drug_models: bool = True
    enable_lifestyle_models: bool = True


# =============================================================================
# Simulation Action
# =============================================================================

class ActionType(str, Enum):
    """Types of simulation actions."""
    ADD_MEDICATION = "add_medication"
    REMOVE_MEDICATION = "remove_medication"
    CHANGE_DOSE = "change_dose"
    CHANGE_TIMING = "change_timing"
    SET_ADHERENCE = "set_adherence"
    MODIFY_LIFESTYLE = "modify_lifestyle"
    ADD_CONDITION = "add_condition"
    REMOVE_CONDITION = "remove_condition"


@dataclass
class SimulationAction:
    """
    Represents a hypothetical action to simulate.
    
    Examples:
    - Add medication: {"type": "add_medication", "medication": "metformin", "dose": "500mg"}
    - Change lifestyle: {"type": "modify_lifestyle", "parameter": "exercise", "value": "high"}
    """
    action_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    action_type: ActionType = ActionType.ADD_MEDICATION
    
    # Action parameters (varies by type)
    parameters: Dict[str, Any] = field(default_factory=dict)
    
    # Timing
    apply_at: Optional[datetime] = None  # When to apply (None = immediately)
    duration_days: Optional[int] = None  # How long to maintain
    
    # Metadata
    description: str = ""
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "action_id": self.action_id,
            "action_type": self.action_type.value,
            "parameters": self.parameters,
            "apply_at": self.apply_at.isoformat() if self.apply_at else None,
            "duration_days": self.duration_days,
            "description": self.description,
        }


# =============================================================================
# Simulation Result Models
# =============================================================================

@dataclass
class TimePoint:
    """Prediction at a single point in time."""
    timestamp: datetime = field(default_factory=datetime.utcnow)
    day_offset: int = 0
    
    # Predicted values
    vitals: Dict[str, float] = field(default_factory=dict)
    labs: Dict[str, float] = field(default_factory=dict)
    risks: Dict[str, float] = field(default_factory=dict)
    
    # Confidence
    confidence: float = 0.8
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp.isoformat(),
            "day_offset": self.day_offset,
            "vitals": self.vitals,
            "labs": self.labs,
            "risks": self.risks,
            "confidence": self.confidence,
        }


@dataclass
class SimulationTrajectory:
    """
    Time-series trajectory of predictions.
    
    Used for timeline visualization.
    """
    trajectory_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    
    # Time points
    time_points: List[TimePoint] = field(default_factory=list)
    
    # Aggregates
    start_date: datetime = field(default_factory=datetime.utcnow)
    end_date: datetime = field(default_factory=datetime.utcnow)
    horizon_days: int = 30
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "trajectory_id": self.trajectory_id,
            "time_points": [tp.to_dict() for tp in self.time_points],
            "start_date": self.start_date.isoformat(),
            "end_date": self.end_date.isoformat(),
            "horizon_days": self.horizon_days,
        }


@dataclass
class SimulationResult:
    """
    Complete result of a what-if simulation.
    
    Includes:
    - Final predicted state
    - Trajectory over time
    - Risk deltas vs baseline
    - Warnings and recommendations
    """
    simulation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    patient_id: str = ""
    
    # Input
    actions: List[SimulationAction] = field(default_factory=list)
    horizon_days: int = 30
    
    # Output
    baseline_state: Dict[str, Any] = field(default_factory=dict)
    predicted_state: Dict[str, Any] = field(default_factory=dict)
    trajectory: Optional[SimulationTrajectory] = None
    
    # Deltas
    risk_deltas: Dict[str, float] = field(default_factory=dict)  # risk_type -> change
    vital_deltas: Dict[str, float] = field(default_factory=dict)
    lab_deltas: Dict[str, float] = field(default_factory=dict)
    
    # Assessment
    overall_outcome: str = "neutral"  # "beneficial", "neutral", "concerning"
    confidence: float = 0.8
    warnings: List[str] = field(default_factory=list)
    recommendations: List[str] = field(default_factory=list)
    
    # Metadata
    started_at: datetime = field(default_factory=datetime.utcnow)
    completed_at: Optional[datetime] = None
    execution_time_ms: float = 0.0
    mode: SimulationMode = SimulationMode.STANDARD
    
    # Explanation reference
    explanation_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "simulation_id": self.simulation_id,
            "patient_id": self.patient_id,
            "actions": [a.to_dict() for a in self.actions],
            "horizon_days": self.horizon_days,
            "baseline_state": self.baseline_state,
            "predicted_state": self.predicted_state,
            "trajectory": self.trajectory.to_dict() if self.trajectory else None,
            "risk_deltas": self.risk_deltas,
            "vital_deltas": self.vital_deltas,
            "lab_deltas": self.lab_deltas,
            "overall_outcome": self.overall_outcome,
            "confidence": self.confidence,
            "warnings": self.warnings,
            "recommendations": self.recommendations,
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None,
            "execution_time_ms": round(self.execution_time_ms, 2),
            "mode": self.mode.value,
            "explanation_id": self.explanation_id,
        }


# =============================================================================
# Simulation Controller
# =============================================================================

class SimulationController:
    """
    Central orchestrator for what-if simulations.
    
    Provides:
    - Single simulation execution
    - Batch simulation for cohorts
    - Trajectory generation
    - ICU mode support
    
    Usage:
        controller = SimulationController(patient_id="123")
        
        actions = [
            SimulationAction(
                action_type=ActionType.ADD_MEDICATION,
                parameters={"medication": "metformin", "dose": "500mg"}
            )
        ]
        
        result = controller.run_simulation(actions, horizon_days=30)
    """
    
    def __init__(
        self,
        patient_id: str,
        config: Optional[SimulationControllerConfig] = None,
        initial_state: Optional[Dict[str, Any]] = None,
    ):
        self.patient_id = patient_id
        self.config = config or SimulationControllerConfig()
        self._baseline_state = initial_state or self._create_default_state()
        
        # Model registry (extensible)
        # Production: inject validated clinical models
        self._models: Dict[str, Callable] = {}
        self._register_default_models()
        
        logger.info(
            "SimulationController initialized",
            extra={
                "patient_id": patient_id,
                "icu_mode": self.config.icu_mode,
                "has_initial_state": initial_state is not None,
            }
        )
    
    # -------------------------------------------------------------------------
    # Primary Methods
    # -------------------------------------------------------------------------
    
    def run_simulation(
        self,
        actions: List[SimulationAction],
        horizon_days: Optional[int] = None,
        include_trajectory: bool = True,
    ) -> SimulationResult:
        """
        Run a what-if simulation.
        
        Args:
            actions: List of hypothetical actions
            horizon_days: Prediction horizon
            include_trajectory: Whether to generate time-series
        
        Returns:
            SimulationResult with predictions and analysis
        """
        import time
        start_time = time.time()
        
        horizon = horizon_days or self.config.default_horizon_days
        if horizon > self.config.max_horizon_days:
            horizon = self.config.max_horizon_days
        
        result = SimulationResult(
            patient_id=self.patient_id,
            actions=actions,
            horizon_days=horizon,
            baseline_state=copy.deepcopy(self._baseline_state),
            mode=SimulationMode.ICU if self.config.icu_mode else SimulationMode.STANDARD,
        )
        
        # Clone and modify state
        simulated_state = copy.deepcopy(self._baseline_state)
        self._apply_actions(simulated_state, actions)
        
        # Run prediction models
        if self.config.enable_risk_models:
            self._run_risk_models(simulated_state, horizon)
        
        if self.config.enable_drug_models:
            self._run_drug_models(simulated_state, actions)
        
        if self.config.enable_lifestyle_models:
            self._run_lifestyle_models(simulated_state, actions)
        
        result.predicted_state = simulated_state
        
        # Calculate deltas
        result.risk_deltas = self._calculate_risk_deltas(
            self._baseline_state, simulated_state
        )
        result.vital_deltas = self._calculate_vital_deltas(
            self._baseline_state, simulated_state
        )
        
        # Generate trajectory
        if include_trajectory:
            result.trajectory = self._generate_trajectory(
                self._baseline_state, simulated_state, horizon
            )
        
        # Assess outcome
        result.overall_outcome = self._assess_outcome(result)
        result.warnings = self._generate_warnings(result)
        result.recommendations = self._generate_recommendations(result)
        result.confidence = self._calculate_confidence(actions, horizon)
        
        # Finalize
        result.completed_at = datetime.utcnow()
        result.execution_time_ms = (time.time() - start_time) * 1000
        
        return result
    
    def run_batch(
        self,
        patient_simulations: List[Dict[str, Any]],
    ) -> List[SimulationResult]:
        """
        Run simulations for multiple patients (cohort mode).
        
        Args:
            patient_simulations: List of dicts with:
                - patient_id
                - initial_state
                - actions
                - horizon_days (optional)
        
        Returns:
            List of SimulationResult for each patient
        """
        if len(patient_simulations) > self.config.max_cohort_size:
            raise ValueError(
                f"Batch size {len(patient_simulations)} exceeds max {self.config.max_cohort_size}"
            )
        
        results = []
        for sim in patient_simulations:
            controller = SimulationController(
                patient_id=sim["patient_id"],
                config=self.config,
                initial_state=sim.get("initial_state"),
            )
            result = controller.run_simulation(
                actions=sim["actions"],
                horizon_days=sim.get("horizon_days"),
            )
            results.append(result)
        
        return results
    
    def get_trajectory(
        self,
        actions: List[SimulationAction],
        horizon_days: Optional[int] = None,
    ) -> SimulationTrajectory:
        """
        Get only the trajectory without full simulation result.
        
        Args:
            actions: Hypothetical actions
            horizon_days: Prediction horizon
        
        Returns:
            SimulationTrajectory for visualization
        """
        horizon = horizon_days or self.config.default_horizon_days
        
        simulated_state = copy.deepcopy(self._baseline_state)
        self._apply_actions(simulated_state, actions)
        
        return self._generate_trajectory(
            self._baseline_state, simulated_state, horizon
        )
    
    # -------------------------------------------------------------------------
    # ICU Mode
    # -------------------------------------------------------------------------
    
    def enable_icu_mode(self):
        """Enable ICU mode with high-frequency updates."""
        self.config.icu_mode = True
    
    def disable_icu_mode(self):
        """Disable ICU mode."""
        self.config.icu_mode = False
    
    def run_icu_simulation(
        self,
        actions: List[SimulationAction],
    ) -> SimulationResult:
        """
        Run ICU-mode simulation with high-frequency predictions.
        
        Uses smaller time steps and shorter horizon.
        """
        old_icu = self.config.icu_mode
        self.config.icu_mode = True
        
        # Use ICU-specific horizon
        result = self.run_simulation(
            actions=actions,
            horizon_days=self.config.icu_horizon_hours // 24,
        )
        
        self.config.icu_mode = old_icu
        return result
    
    # -------------------------------------------------------------------------
    # State Modification
    # -------------------------------------------------------------------------
    
    def update_baseline(self, new_state: Dict[str, Any]):
        """Update baseline state for future simulations."""
        self._baseline_state = copy.deepcopy(new_state)
    
    def _apply_actions(
        self,
        state: Dict[str, Any],
        actions: List[SimulationAction],
    ):
        """Apply actions to state."""
        for action in actions:
            if action.action_type == ActionType.ADD_MEDICATION:
                if "medications" not in state:
                    state["medications"] = []
                state["medications"].append(action.parameters)
            
            elif action.action_type == ActionType.REMOVE_MEDICATION:
                med_name = action.parameters.get("medication", "")
                state["medications"] = [
                    m for m in state.get("medications", [])
                    if m.get("name", "") != med_name
                ]
            
            elif action.action_type == ActionType.CHANGE_DOSE:
                med_name = action.parameters.get("medication", "")
                for med in state.get("medications", []):
                    if med.get("name", "") == med_name:
                        med["dose"] = action.parameters.get("dose")
            
            elif action.action_type == ActionType.MODIFY_LIFESTYLE:
                if "lifestyle" not in state:
                    state["lifestyle"] = {}
                param = action.parameters.get("parameter", "")
                value = action.parameters.get("value")
                state["lifestyle"][param] = value
            
            elif action.action_type == ActionType.SET_ADHERENCE:
                state["adherence"] = action.parameters.get("adherence", 1.0)
    
    # -------------------------------------------------------------------------
    # Prediction Models
    # -------------------------------------------------------------------------
    
    def _register_default_models(self):
        """Register default prediction models."""
        self._models["risk"] = self._default_risk_model
        self._models["drug"] = self._default_drug_model
        self._models["lifestyle"] = self._default_lifestyle_model
    
    def register_model(self, name: str, model: Callable):
        """Register a custom prediction model."""
        self._models[name] = model
    
    def _run_risk_models(self, state: Dict[str, Any], horizon: int):
        """Run risk prediction models."""
        if "risk" in self._models:
            self._models["risk"](state, horizon)
    
    def _run_drug_models(self, state: Dict[str, Any], actions: List[SimulationAction]):
        """Run drug effect models."""
        if "drug" in self._models:
            self._models["drug"](state, actions)
    
    def _run_lifestyle_models(self, state: Dict[str, Any], actions: List[SimulationAction]):
        """Run lifestyle impact models."""
        if "lifestyle" in self._models:
            self._models["lifestyle"](state, actions)
    
    def _default_risk_model(self, state: Dict[str, Any], horizon: int):
        """
        Default risk prediction model.
        
        WARNING: This is a PLACEHOLDER implementation.
        Production deployments MUST register validated clinical models.
        
        This placeholder:
        - Uses simple heuristics (NOT clinically validated)
        - Should be replaced with ML models trained on clinical data
        - Logs a warning for audit trail
        """
        warnings.warn(
            "Using placeholder risk model - production requires validated clinical model",
            category=UserWarning,
            stacklevel=2,
        )
        logger.warning(
            "Simulation using placeholder risk model",
            extra={
                "patient_id": self.patient_id,
                "horizon_days": horizon,
                "model_type": "placeholder",
            }
        )
        
        # Simplified risk calculation - NOT FOR CLINICAL USE
        base_risk = state.get("risk_profile", {}).get("overall_risk", 0.3)
        
        # Adjust based on medication count (simple heuristic)
        med_count = len(state.get("medications", []))
        med_adjustment = min(0.1, med_count * 0.02)
        
        state["risk_profile"] = state.get("risk_profile", {})
        state["risk_profile"]["predicted_risk"] = base_risk + med_adjustment
        state["risk_profile"]["model_disclaimer"] = "Placeholder model - not for clinical decisions"
    
    def _default_drug_model(self, state: Dict[str, Any], actions: List[SimulationAction]):
        """
        Default drug effect model.
        
        WARNING: NOT IMPLEMENTED.
        Drug modeling requires pharmacokinetic/pharmacodynamic data.
        
        Production requirements:
        - PK/PD model integration
        - Drug-specific dosing curves
        - Patient-specific adjustments (renal/hepatic function)
        """
        if any(a.action_type in [ActionType.ADD_MEDICATION, ActionType.CHANGE_DOSE] for a in actions):
            logger.warning(
                "Drug model not implemented - medication effects not simulated",
                extra={
                    "patient_id": self.patient_id,
                    "affected_actions": [a.action_type.value for a in actions],
                }
            )
            state["simulation_limitations"] = state.get("simulation_limitations", [])
            state["simulation_limitations"].append(
                "Drug effects not modeled - consult pharmacist for medication impact"
            )
    
    def _default_lifestyle_model(self, state: Dict[str, Any], actions: List[SimulationAction]):
        """
        Default lifestyle impact model.
        
        WARNING: NOT IMPLEMENTED.
        Lifestyle modeling requires longitudinal outcome data.
        
        Production requirements:
        - Validated lifestyle-outcome correlations
        - Time-delayed effect modeling
        - Behavior change probability models
        """
        if any(a.action_type == ActionType.MODIFY_LIFESTYLE for a in actions):
            logger.warning(
                "Lifestyle model not implemented - lifestyle effects not simulated",
                extra={
                    "patient_id": self.patient_id,
                    "affected_actions": [a.action_type.value for a in actions if a.action_type == ActionType.MODIFY_LIFESTYLE],
                }
            )
            state["simulation_limitations"] = state.get("simulation_limitations", [])
            state["simulation_limitations"].append(
                "Lifestyle effects not modeled - consult dietitian/exercise physiologist"
            )
    
    # -------------------------------------------------------------------------
    # Analysis
    # -------------------------------------------------------------------------
    
    def _calculate_risk_deltas(
        self,
        baseline: Dict[str, Any],
        predicted: Dict[str, Any],
    ) -> Dict[str, float]:
        """Calculate risk changes."""
        deltas = {}
        
        base_risks = baseline.get("risk_profile", {})
        pred_risks = predicted.get("risk_profile", {})
        
        for key in set(list(base_risks.keys()) + list(pred_risks.keys())):
            base_val = base_risks.get(key, 0)
            pred_val = pred_risks.get(key, 0)
            if isinstance(base_val, (int, float)) and isinstance(pred_val, (int, float)):
                delta = pred_val - base_val
                if abs(delta) > 0.001:
                    deltas[key] = round(delta, 4)
        
        return deltas
    
    def _calculate_vital_deltas(
        self,
        baseline: Dict[str, Any],
        predicted: Dict[str, Any],
    ) -> Dict[str, float]:
        """Calculate vital sign changes."""
        deltas = {}
        
        base_vitals = baseline.get("vitals", {})
        pred_vitals = predicted.get("vitals", {})
        
        for key in set(list(base_vitals.keys()) + list(pred_vitals.keys())):
            base_val = base_vitals.get(key)
            pred_val = pred_vitals.get(key)
            if base_val is not None and pred_val is not None:
                delta = pred_val - base_val
                if abs(delta) > 0.001:
                    deltas[key] = round(delta, 4)
        
        return deltas
    
    def _generate_trajectory(
        self,
        baseline: Dict[str, Any],
        predicted: Dict[str, Any],
        horizon: int,
    ) -> SimulationTrajectory:
        """Generate time-series trajectory."""
        now = datetime.utcnow()
        
        if self.config.icu_mode:
            # Hourly time points for ICU
            step_hours = self.config.icu_time_step_minutes / 60
            num_points = int(self.config.icu_horizon_hours / step_hours)
        else:
            step_hours = self.config.time_step_hours
            num_points = min(horizon, 90)  # Cap at 90 points
        
        time_points = []
        for i in range(num_points + 1):
            progress = i / num_points if num_points > 0 else 1
            
            # Interpolate between baseline and predicted
            tp = TimePoint(
                timestamp=now + timedelta(hours=i * step_hours),
                day_offset=int(i * step_hours / 24),
                confidence=max(0.5, 1.0 - (progress * 0.3)),  # Confidence decreases
            )
            
            # Interpolate vitals
            base_vitals = baseline.get("vitals", {})
            pred_vitals = predicted.get("vitals", {})
            for key in base_vitals:
                base_val = base_vitals.get(key)
                pred_val = pred_vitals.get(key, base_val)
                if base_val is not None and pred_val is not None:
                    tp.vitals[key] = base_val + (pred_val - base_val) * progress
            
            # Interpolate risks
            base_risks = baseline.get("risk_profile", {})
            pred_risks = predicted.get("risk_profile", {})
            for key in base_risks:
                base_val = base_risks.get(key) if isinstance(base_risks.get(key), (int, float)) else None
                pred_val = pred_risks.get(key) if isinstance(pred_risks.get(key), (int, float)) else None
                if base_val is not None:
                    pred_val = pred_val or base_val
                    tp.risks[key] = base_val + (pred_val - base_val) * progress
            
            time_points.append(tp)
        
        return SimulationTrajectory(
            time_points=time_points,
            start_date=now,
            end_date=now + timedelta(days=horizon),
            horizon_days=horizon,
        )
    
    def _assess_outcome(self, result: SimulationResult) -> str:
        """Assess overall simulation outcome."""
        risk_change = sum(result.risk_deltas.values())
        
        if risk_change < -0.05:
            return "beneficial"
        elif risk_change > 0.05:
            return "concerning"
        return "neutral"
    
    def _generate_warnings(self, result: SimulationResult) -> List[str]:
        """Generate warning messages."""
        warnings = []
        
        for risk, delta in result.risk_deltas.items():
            if delta > 0.1:
                warnings.append(f"Significant increase in {risk} risk (+{delta:.1%})")
        
        return warnings
    
    def _generate_recommendations(self, result: SimulationResult) -> List[str]:
        """Generate recommendations."""
        recs = []
        
        if result.overall_outcome == "concerning":
            recs.append("Consider discussing these changes with your healthcare provider")
        
        if result.confidence < 0.6:
            recs.append("Limited data available - predictions have reduced accuracy")
        
        return recs
    
    def _calculate_confidence(
        self,
        actions: List[SimulationAction],
        horizon: int,
    ) -> float:
        """Calculate prediction confidence."""
        base_conf = 0.9
        
        # Reduce for more actions
        action_penalty = min(0.2, len(actions) * 0.05)
        
        # Reduce for longer horizon
        horizon_penalty = min(0.2, horizon / 365 * 0.2)
        
        return max(0.4, base_conf - action_penalty - horizon_penalty)
    
    # -------------------------------------------------------------------------
    # Default State
    # -------------------------------------------------------------------------
    
    def _create_default_state(self) -> Dict[str, Any]:
        """
        Create default state structure.
        
        NOTE: All clinical values are None (unknown) by default.
        Simulations should NOT proceed with fake/placeholder vitals.
        Real patient data must be provided via initial_state parameter.
        """
        return {
            "patient_id": self.patient_id,
            "vitals": {
                "heart_rate": None,  # Unknown - requires real data
                "systolic_bp": None,  # Unknown - requires real data
                "diastolic_bp": None,  # Unknown - requires real data
                "spo2": None,
                "temperature": None,
                "respiratory_rate": None,
            },
            "medications": [],
            "conditions": [],
            "risk_profile": {
                "overall_risk": None,  # Unknown until assessed
            },
            "lifestyle": {},
            "data_completeness": "incomplete",
            "clinical_disclaimer": "Default state - real patient data required for valid simulation",
        }


# =============================================================================
# Factory Function
# =============================================================================

def create_simulation_controller(
    patient_id: str,
    icu_mode: bool = False,
    initial_state: Optional[Dict[str, Any]] = None,
) -> SimulationController:
    """
    Factory function to create configured SimulationController.
    
    Args:
        patient_id: Patient identifier
        icu_mode: Enable ICU mode
        initial_state: Initial state data
    
    Returns:
        Configured SimulationController
    """
    config = SimulationControllerConfig(icu_mode=icu_mode)
    return SimulationController(patient_id, config, initial_state)
