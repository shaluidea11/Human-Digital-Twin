"""
Simulation Engine - Core simulation execution.
"""
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
import logging
import time
import uuid

from .schemas import (
    SimulationAction, SimulationResult, SimulationScenario,
    RiskDelta, SafetyWarning, WarningSeverity,
    TimePointPrediction,
)
from .actions import ActionHandler
from .comparator import BaselineComparator

logger = logging.getLogger(__name__)


class SimulationEngine:
    """
    Core simulation engine for what-if scenarios.
    
    Flow:
    1. Get current state (baseline)
    2. Clone state
    3. Apply hypothetical actions
    4. Run all relevant models
    5. Compute predictions over horizon
    6. Compare against baseline
    7. Return deltas + warnings
    """
    
    def __init__(self):
        self.action_handler = ActionHandler()
        self.comparator = BaselineComparator()
    
    async def simulate(
        self,
        patient_id: str,
        actions: List[SimulationAction],
        horizon_days: int = 90,
        baseline_state: Any = None
    ) -> SimulationResult:
        """
        Run a simulation with specified actions.
        
        Args:
            patient_id: Patient to simulate for
            actions: List of hypothetical actions
            horizon_days: Prediction horizon in days
            baseline_state: Optional baseline state (if not provided, fetches current)
            
        Returns:
            SimulationResult with all deltas and warnings
        """
        start_time = time.time()
        
        # 1. Get baseline state
        if baseline_state is None:
            baseline_state = await self._get_current_state(patient_id)
        
        if baseline_state is None:
            return self._create_error_result(patient_id, "No baseline state available")
        
        # 2. Clone state (for immutable states, we just pass through)
        simulated_state = baseline_state
        
        # 3. Apply all actions
        all_warnings = []
        for action in actions:
            simulated_state, warnings = self.action_handler.apply_action(simulated_state, action)
            all_warnings.extend(warnings)
        
        # 4. Run interaction detection
        interaction_warnings = await self._check_interactions(simulated_state)
        all_warnings.extend(interaction_warnings)
        
        # 5. Run risk models
        simulated_state = await self._run_risk_models(simulated_state)
        
        # 6. Generate trajectories
        baseline_trajectory = await self._generate_trajectory(baseline_state, horizon_days)
        simulated_trajectory = await self._generate_trajectory(simulated_state, horizon_days)
        
        # 7. Compare states
        comparison = self.comparator.compare_states(baseline_state, simulated_state)
        
        # 8. Compute confidence
        confidence = self._compute_confidence(actions, all_warnings, horizon_days)
        
        computation_time = (time.time() - start_time) * 1000
        
        return SimulationResult(
            patient_id=patient_id,
            baseline_state_id=baseline_state.state_id if hasattr(baseline_state, 'state_id') else "",
            simulated_state_id=simulated_state.state_id if hasattr(simulated_state, 'state_id') else "",
            actions_applied=actions,
            delta_organ_risk=comparison["delta_organ_risk"],
            delta_vitals=comparison["delta_vitals"],
            delta_labs=comparison["delta_labs"],
            baseline_trajectory=baseline_trajectory,
            simulated_trajectory=simulated_trajectory,
            safety_warnings=all_warnings,
            confidence_score=confidence,
            horizon_days=horizon_days,
            computation_time_ms=computation_time,
        )
    
    async def simulate_scenario(
        self,
        patient_id: str,
        scenario: SimulationScenario,
        baseline_state: Any = None
    ) -> SimulationResult:
        """Run a named scenario."""
        return await self.simulate(
            patient_id=patient_id,
            actions=scenario.actions,
            horizon_days=scenario.horizon_days,
            baseline_state=baseline_state
        )
    
    async def simulate_add_drug(
        self,
        patient_id: str,
        drug_name: str,
        dose: str = "",
        frequency: str = "",
        horizon_days: int = 90
    ) -> SimulationResult:
        """Quick simulation: what if we add this drug?"""
        action = SimulationAction.add_drug(drug_name, dose, frequency)
        return await self.simulate(patient_id, [action], horizon_days)
    
    async def simulate_remove_drug(
        self,
        patient_id: str,
        drug_name: str,
        horizon_days: int = 90
    ) -> SimulationResult:
        """Quick simulation: what if we stop this drug?"""
        action = SimulationAction.remove_drug(drug_name)
        return await self.simulate(patient_id, [action], horizon_days)
    
    async def simulate_dose_change(
        self,
        patient_id: str,
        drug_name: str,
        new_dose: str,
        horizon_days: int = 90
    ) -> SimulationResult:
        """Quick simulation: what if we change the dose?"""
        action = SimulationAction.change_dose(drug_name, new_dose)
        return await self.simulate(patient_id, [action], horizon_days)
    
    async def simulate_lifestyle_change(
        self,
        patient_id: str,
        param: str,
        value: Any,
        horizon_days: int = 90
    ) -> SimulationResult:
        """Quick simulation: what if lifestyle changes?"""
        from .schemas import LifestyleParam
        try:
            lp = LifestyleParam(param)
        except ValueError:
            lp = LifestyleParam.EXERCISE_LEVEL
        action = SimulationAction.change_lifestyle(lp, value)
        return await self.simulate(patient_id, [action], horizon_days)
    
    async def compare_scenarios(
        self,
        patient_id: str,
        scenario_a: SimulationScenario,
        scenario_b: SimulationScenario
    ) -> Dict[str, Any]:
        """Compare two simulation scenarios."""
        result_a = await self.simulate_scenario(patient_id, scenario_a)
        result_b = await self.simulate_scenario(patient_id, scenario_b)
        
        return {
            "scenario_a": {
                "name": scenario_a.name,
                "result": result_a.to_dict(),
            },
            "scenario_b": {
                "name": scenario_b.name,
                "result": result_b.to_dict(),
            },
            "comparison": self._compare_results(result_a, result_b),
        }
    
    async def _get_current_state(self, patient_id: str) -> Optional[Any]:
        """Get current state for patient."""
        try:
            from digital_twin_state import StateStore, get_state_store
            store = get_state_store()
            return store.get_current_state(patient_id)
        except ImportError:
            logger.warning("digital_twin_state not available, using mock state")
            return self._create_mock_state(patient_id)
    
    def _create_mock_state(self, patient_id: str) -> Any:
        """Create a minimal mock state for testing."""
        from dataclasses import dataclass, field
        from datetime import datetime
        
        @dataclass
        class MockState:
            state_id: str = field(default_factory=lambda: str(uuid.uuid4()))
            patient_id: str = ""
            timestamp: datetime = field(default_factory=datetime.utcnow)
            active_medications: tuple = field(default_factory=tuple)
            active_supplements: tuple = field(default_factory=tuple)
            conditions: tuple = field(default_factory=tuple)
            allergies: tuple = field(default_factory=tuple)
            smoking_status: str = "never"
            alcohol_consumption: str = "none"
            activity_level: str = "moderate"
            vitals: Any = None
            organ_stress: Any = None
            risk_profile: Any = None
            lab_trends: tuple = field(default_factory=tuple)
            
            def derive(self, reason, **changes):
                new_state = MockState(
                    patient_id=self.patient_id,
                    active_medications=changes.get('active_medications', self.active_medications),
                    active_supplements=changes.get('active_supplements', self.active_supplements),
                    conditions=changes.get('conditions', self.conditions),
                    smoking_status=changes.get('smoking_status', self.smoking_status),
                    alcohol_consumption=changes.get('alcohol_consumption', self.alcohol_consumption),
                    activity_level=changes.get('activity_level', self.activity_level),
                )
                return new_state
        
        return MockState(patient_id=patient_id)
    
    async def _check_interactions(self, state: Any) -> List[SafetyWarning]:
        """Check for drug interactions in the simulated state."""
        warnings = []
        
        try:
            # Try to use InteractionAnalyzer
            from unified_interaction_engine import InteractionAnalyzer
            analyzer = InteractionAnalyzer()
            
            medications = list(state.active_medications) if hasattr(state, 'active_medications') else []
            supplements = list(state.active_supplements) if hasattr(state, 'active_supplements') else []
            
            interactions = await analyzer.analyze_drug_drug(medications)
            
            for interaction in interactions:
                severity = WarningSeverity.WARNING
                if hasattr(interaction, 'severity'):
                    if interaction.severity in ('critical', 'contraindicated'):
                        severity = WarningSeverity.BLOCKING
                    elif interaction.severity == 'major':
                        severity = WarningSeverity.CRITICAL
                
                warnings.append(SafetyWarning(
                    severity=severity,
                    category="interaction",
                    title=f"Drug Interaction: {getattr(interaction, 'item1', '')} + {getattr(interaction, 'item2', '')}",
                    description=getattr(interaction, 'description', ''),
                    recommendation=getattr(interaction, 'recommendation', ''),
                ))
        except ImportError:
            # Use fallback high-risk pair checking
            warnings.extend(self._check_high_risk_pairs(state))
        except Exception as e:
            logger.warning(f"Interaction check failed: {e}")
        
        return warnings
    
    def _check_high_risk_pairs(self, state: Any) -> List[SafetyWarning]:
        """Fallback high-risk pair checking."""
        warnings = []
        
        HIGH_RISK_PAIRS = [
            ("warfarin", "aspirin", "Increased bleeding risk"),
            ("warfarin", "ibuprofen", "Increased bleeding risk"),
            ("metformin", "contrast", "Risk of lactic acidosis"),
            ("lisinopril", "potassium", "Risk of hyperkalemia"),
            ("ssri", "maoi", "Serotonin syndrome risk"),
        ]
        
        medications = [m.lower() for m in state.active_medications] if hasattr(state, 'active_medications') else []
        
        for drug1, drug2, risk in HIGH_RISK_PAIRS:
            if any(drug1 in m for m in medications) and any(drug2 in m for m in medications):
                warnings.append(SafetyWarning(
                    severity=WarningSeverity.CRITICAL,
                    category="interaction",
                    title=f"High-Risk Interaction",
                    description=f"{drug1} + {drug2}: {risk}",
                    recommendation="Consult physician before combining",
                ))
        
        return warnings
    
    async def _run_risk_models(self, state: Any) -> Any:
        """Run risk prediction models on the simulated state."""
        try:
            # Try to use existing risk models
            from iril import RiskPredictor
            predictor = RiskPredictor()
            risk_profile = await predictor.predict(state)
            
            if hasattr(state, 'derive'):
                return state.derive(
                    reason="Risk models computed",
                    risk_profile=risk_profile
                )
        except ImportError:
            pass
        except Exception as e:
            logger.warning(f"Risk model execution failed: {e}")
        
        return state
    
    async def _generate_trajectory(
        self,
        state: Any,
        horizon_days: int
    ) -> List[TimePointPrediction]:
        """Generate time-series predictions."""
        trajectory = []
        
        # Generate predictions at key time points
        time_points = [7, 14, 30, 60, 90]
        if horizon_days > 90:
            time_points.extend([180, 365])
        time_points = [t for t in time_points if t <= horizon_days]
        
        base_confidence = 0.85
        
        for days in time_points:
            # Confidence decreases with time
            confidence = base_confidence * (1 - (days / 365) * 0.3)
            
            # Generate mock predictions (would use real models)
            predicted_risks = {}
            if hasattr(state, 'risk_profile') and state.risk_profile:
                for risk in getattr(state.risk_profile, 'risks', []):
                    # Simple extrapolation
                    base_prob = risk.probability if hasattr(risk, 'probability') else 0.1
                    # Risks tend to increase slightly over time if untreated
                    predicted_risks[risk.risk_type] = min(1.0, base_prob * (1 + days * 0.001))
            
            trajectory.append(TimePointPrediction(
                days_from_now=days,
                timestamp=datetime.utcnow() + timedelta(days=days),
                predicted_risks=predicted_risks,
                predicted_labs={},
                predicted_organ_stress={},
                confidence=confidence,
            ))
        
        return trajectory
    
    def _compute_confidence(
        self,
        actions: List[SimulationAction],
        warnings: List[SafetyWarning],
        horizon_days: int
    ) -> float:
        """Compute overall confidence in simulation results."""
        confidence = 0.85
        
        # Reduce confidence for each action (complexity)
        confidence -= len(actions) * 0.02
        
        # Reduce for longer horizons
        if horizon_days > 90:
            confidence -= 0.05
        if horizon_days > 180:
            confidence -= 0.05
        
        # Reduce for warnings
        critical_count = sum(1 for w in warnings if w.severity in (WarningSeverity.CRITICAL, WarningSeverity.BLOCKING))
        confidence -= critical_count * 0.05
        
        return max(0.3, min(0.95, confidence))
    
    def _compare_results(
        self,
        result_a: SimulationResult,
        result_b: SimulationResult
    ) -> Dict[str, Any]:
        """Compare two simulation results."""
        comparison = {
            "warnings_count": {
                "a": len(result_a.safety_warnings),
                "b": len(result_b.safety_warnings),
            },
            "confidence": {
                "a": result_a.confidence_score,
                "b": result_b.confidence_score,
            },
            "overall_improvement": {
                "a": result_a.overall_improvement,
                "b": result_b.overall_improvement,
            },
            "recommendation": "",
        }
        
        # Determine which is better
        a_score = (result_a.confidence_score * 10) - len(result_a.critical_warnings) * 5
        b_score = (result_b.confidence_score * 10) - len(result_b.critical_warnings) * 5
        
        if result_a.overall_improvement:
            a_score += 10
        if result_b.overall_improvement:
            b_score += 10
        
        if a_score > b_score:
            comparison["recommendation"] = "Scenario A appears more favorable"
        elif b_score > a_score:
            comparison["recommendation"] = "Scenario B appears more favorable"
        else:
            comparison["recommendation"] = "Both scenarios are similar"
        
        return comparison
    
    def _create_error_result(self, patient_id: str, error: str) -> SimulationResult:
        """Create an error result."""
        return SimulationResult(
            patient_id=patient_id,
            safety_warnings=[SafetyWarning(
                severity=WarningSeverity.CRITICAL,
                category="error",
                title="Simulation Error",
                description=error,
            )],
            confidence_score=0.0,
        )


# Singleton instance
_engine: Optional[SimulationEngine] = None


def get_simulation_engine() -> SimulationEngine:
    """Get the global simulation engine instance."""
    global _engine
    if _engine is None:
        _engine = SimulationEngine()
    return _engine
