"""
Effect Computer - Time-series effect projection.

Uses existing IRIL models to compute effects over time horizons.
"""
from datetime import datetime
from typing import Dict, List, Any, Optional
import logging

from .schemas import (
    AnalyzedInteraction, ComputedEffects, LabProjection,
    RiskEvolution, CompoundingResult, InteractionSeverity,
)

logger = logging.getLogger(__name__)


class EffectComputer:
    """Computes effects over time using existing IRIL/SimulationOrchestrator."""
    
    def __init__(self):
        self._physiological_model = None
        self._lab_predictor = None
        self._lifestyle_model = None
        self._risk_predictor = None
        self._temporal_predictor = None
    
    @property
    def physiological_model(self):
        if self._physiological_model is None:
            try:
                from human_digital_twin.iril.core import PhysiologicalModel
                self._physiological_model = PhysiologicalModel()
            except ImportError:
                logger.warning("PhysiologicalModel not available")
        return self._physiological_model
    
    @property
    def lab_predictor(self):
        if self._lab_predictor is None:
            try:
                from human_digital_twin.iril.interaction import LabInteractionPredictor
                self._lab_predictor = LabInteractionPredictor()
            except ImportError:
                logger.warning("LabInteractionPredictor not available")
        return self._lab_predictor
    
    @property
    def temporal_predictor(self):
        if self._temporal_predictor is None:
            try:
                from human_digital_twin.iril.core import TemporalRiskPredictor
                self._temporal_predictor = TemporalRiskPredictor()
            except ImportError:
                logger.warning("TemporalRiskPredictor not available")
        return self._temporal_predictor
    
    @property
    def risk_predictor(self):
        if self._risk_predictor is None:
            try:
                from human_digital_twin.risk_prediction import RiskPredictor
                self._risk_predictor = RiskPredictor()
            except ImportError:
                logger.warning("RiskPredictor not available")
        return self._risk_predictor
    
    async def compute_effects(
        self, current_state: Any, interactions: List[AnalyzedInteraction],
        horizon_days: int = 90, new_drug: str = None, new_supplement: str = None
    ) -> ComputedEffects:
        """Compute combined effects over time horizon."""
        start_time = datetime.utcnow()
        patient_id = current_state.patient_id if current_state and hasattr(current_state, 'patient_id') else "unknown"
        
        effects = ComputedEffects(
            patient_id=patient_id,
            computed_at=start_time,
            horizon_days=horizon_days
        )
        
        # Extract current medications and labs from state
        meds = list(current_state.medications) if current_state and hasattr(current_state, 'medications') else []
        labs = dict(current_state.labs) if current_state and hasattr(current_state, 'labs') else {}
        
        if new_drug and new_drug not in meds:
            meds.append(new_drug)
        
        # Compute lab projections
        effects.lab_projections = await self._compute_lab_projections(meds, labs, horizon_days)
        
        # Compute risk evolutions
        effects.risk_evolutions = await self._compute_risk_evolutions(current_state, interactions, horizon_days)
        
        # Compute compounding effects
        effects.compounding_result = self._compute_compounding(interactions)
        
        # Extract immediate concerns from interactions
        effects.immediate_concerns = [
            i.description for i in interactions 
            if i.severity in [InteractionSeverity.CRITICAL, InteractionSeverity.CONTRAINDICATED]
        ]
        
        # Generate monitoring recommendations
        effects.monitoring_recommendations = self._generate_monitoring_recs(interactions, effects.lab_projections)
        
        effects.computation_time_ms = (datetime.utcnow() - start_time).total_seconds() * 1000
        return effects
    
    async def _compute_lab_projections(
        self, medications: List[str], current_labs: Dict[str, float], horizon_days: int
    ) -> List[LabProjection]:
        """Project lab value changes from medications."""
        projections = []
        
        if self.lab_predictor:
            try:
                for drug in medications:
                    predictions = self.lab_predictor.predict_lab_effects(drug, horizon_days)
                    for lab_name, pred in predictions.items():
                        current = current_labs.get(lab_name, pred.get("baseline", 100))
                        magnitude = pred.get("magnitude", 0)
                        direction = pred.get("direction", "stable")
                        
                        if direction == "decrease":
                            projected = current * (1 - magnitude)
                        elif direction == "increase":
                            projected = current * (1 + magnitude)
                        else:
                            projected = current
                        
                        if abs(projected - current) / max(current, 1) > 0.05:  # >5% change
                            projections.append(LabProjection(
                                lab_name=lab_name,
                                current_value=current,
                                projected_value=round(projected, 2),
                                unit=pred.get("unit", ""),
                                change_percent=round((projected - current) / max(current, 1) * 100, 1),
                                direction=direction,
                                confidence_interval=(projected * 0.9, projected * 1.1),
                                contributing_factors=[drug],
                                time_to_effect_days=pred.get("onset_days", 14)
                            ))
            except Exception as e:
                logger.error(f"Lab projection error: {e}")
        
        return projections
    
    async def _compute_risk_evolutions(
        self, state: Any, interactions: List[AnalyzedInteraction], horizon_days: int
    ) -> List[RiskEvolution]:
        """Compute how risks evolve over time."""
        evolutions = []
        
        if self.temporal_predictor and state:
            try:
                forecast = await self.temporal_predictor.predict_all_risks(state, horizon_days)
                for risk_type, trajectory in forecast.items():
                    if isinstance(trajectory, dict):
                        evolutions.append(RiskEvolution(
                            risk_type=risk_type,
                            current_probability=trajectory.get("current", 0.2),
                            projected_probability=trajectory.get("projected", 0.2),
                            trajectory=trajectory.get("trajectory", []),
                            time_points_days=trajectory.get("time_points", [30, 90, 180, 365]),
                            trend=self._determine_trend(trajectory),
                            confidence=0.75
                        ))
            except Exception as e:
                logger.error(f"Risk evolution error: {e}")
        
        # Add risk impact from critical interactions
        critical_count = len([i for i in interactions if i.severity in 
                             [InteractionSeverity.CRITICAL, InteractionSeverity.CONTRAINDICATED]])
        if critical_count > 0:
            evolutions.append(RiskEvolution(
                risk_type="adverse_event",
                current_probability=0.1,
                projected_probability=min(0.5, 0.1 + critical_count * 0.15),
                trajectory=[0.1, 0.2, 0.3, 0.4],
                time_points_days=[7, 30, 60, 90],
                trend="worsening",
                confidence=0.6
            ))
        
        return evolutions
    
    def _compute_compounding(self, interactions: List[AnalyzedInteraction]) -> CompoundingResult:
        """Analyze compounding effects of multiple interactions."""
        critical = [i for i in interactions if i.severity == InteractionSeverity.CRITICAL]
        major = [i for i in interactions if i.severity == InteractionSeverity.MAJOR]
        
        synergistic = []
        antagonistic = []
        
        # Check for synergistic effects (multiple similar mechanisms)
        mechanisms = [i.mechanism.lower() for i in interactions if i.mechanism]
        if mechanisms.count("bleeding risk") > 1:
            synergistic.append({"effect": "cumulative_bleeding_risk", "magnitude": "high"})
        if mechanisms.count("hepatotoxicity") > 1:
            synergistic.append({"effect": "cumulative_hepatotoxicity", "magnitude": "high"})
        
        # Calculate net risk modifier
        net_modifier = 1.0
        net_modifier += len(critical) * 0.3
        net_modifier += len(major) * 0.15
        net_modifier += len(synergistic) * 0.2
        
        return CompoundingResult(
            interactions_analyzed=len(interactions),
            synergistic_effects=synergistic,
            antagonistic_effects=antagonistic,
            net_risk_modifier=round(net_modifier, 2),
            compounding_explanation=self._generate_compounding_explanation(synergistic, critical, major),
            requires_clinical_review=len(critical) >= 2 or len(synergistic) > 0
        )
    
    def _determine_trend(self, trajectory: Dict) -> str:
        current = trajectory.get("current", 0.2)
        projected = trajectory.get("projected", 0.2)
        if projected < current * 0.9:
            return "improving"
        elif projected > current * 1.1:
            return "worsening"
        return "stable"
    
    def _generate_compounding_explanation(self, synergistic, critical, major) -> str:
        parts = []
        if len(critical) > 0:
            parts.append(f"{len(critical)} critical interactions present")
        if len(major) > 0:
            parts.append(f"{len(major)} major interactions")
        if synergistic:
            effects = [s["effect"] for s in synergistic]
            parts.append(f"Synergistic risks: {', '.join(effects)}")
        return ". ".join(parts) if parts else "No significant compounding detected"
    
    def _generate_monitoring_recs(self, interactions, projections) -> List[str]:
        recs = set()
        for i in interactions:
            if i.severity in [InteractionSeverity.MAJOR, InteractionSeverity.CRITICAL]:
                recs.add(f"Monitor for {i.item1}/{i.item2} interaction effects")
        for p in projections:
            if abs(p.change_percent) > 15:
                recs.add(f"Recheck {p.lab_name} in {p.time_to_effect_days} days")
        return list(recs)[:5]
    
    # Event-specific methods
    async def compute_dose_change_effects(self, drug, old_dose, new_dose, state, horizon_days) -> ComputedEffects:
        effects = await self.compute_effects(state, [], horizon_days)
        effects.monitoring_recommendations.append(f"Monitor response to {drug} dose change")
        return effects
    
    async def compute_discontinuation_effects(self, drug, state, horizon_days) -> ComputedEffects:
        effects = await self.compute_effects(state, [], horizon_days)
        effects.immediate_concerns.append(f"Monitor for withdrawal/rebound from stopping {drug}")
        return effects
    
    async def compute_missed_dose_effects(self, drug, doses_missed, state) -> ComputedEffects:
        return ComputedEffects(
            patient_id=state.patient_id if state else "unknown",
            computed_at=datetime.utcnow(),
            horizon_days=7,
            immediate_concerns=[f"{drug}: {doses_missed} dose(s) missed"],
            monitoring_recommendations=["Resume normal dosing; do not double up"]
        )
    
    async def compute_lab_impact(self, lab_name, value, medications, state) -> ComputedEffects:
        effects = ComputedEffects(
            patient_id=state.patient_id if state else "unknown",
            computed_at=datetime.utcnow(),
            horizon_days=30
        )
        # Check for dose adjustment needs based on lab
        if lab_name.lower() in ["egfr", "creatinine"]:
            effects.monitoring_recommendations.append("Review renally-cleared drug doses")
        return effects
    
    async def compute_wearable_correlation(self, signal_type, value, medications, state) -> ComputedEffects:
        return ComputedEffects(
            patient_id=state.patient_id if state else "unknown",
            computed_at=datetime.utcnow(),
            horizon_days=7,
            monitoring_recommendations=[f"Continue monitoring {signal_type}"]
        )
    
    async def compute_lifestyle_effects(self, change_type, details, state, horizon_days) -> ComputedEffects:
        return await self.compute_effects(state, [], horizon_days)
    
    async def compute_condition_effects(self, condition, medications, state, horizon_days) -> ComputedEffects:
        effects = await self.compute_effects(state, [], horizon_days)
        effects.immediate_concerns.append(f"Review all medications for compatibility with {condition}")
        return effects
