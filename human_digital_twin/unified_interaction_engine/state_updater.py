"""
State Updater - TwinState mutation with audit trail.

Updates TwinState with computed interaction effects while
maintaining lineage via derive().
"""
from datetime import datetime
from typing import Dict, List, Any, Optional
import logging

from .schemas import (
    ComputedEffects, ClinicalAlert, AlertPriority, InteractionCategory,
)

logger = logging.getLogger(__name__)


class StateUpdater:
    """Updates TwinState with computed interaction effects."""
    
    def __init__(self):
        self._simulation_engine = None
    
    @property
    def simulation_engine(self):
        if self._simulation_engine is None:
            try:
                from human_digital_twin.simulation_orchestrator import SimulationEngine
                self._simulation_engine = SimulationEngine()
            except ImportError:
                logger.warning("SimulationEngine not available")
        return self._simulation_engine
    
    async def apply_effects(
        self, current_state: Any, effects: ComputedEffects, reason: str
    ) -> Optional[Any]:
        """
        Create new TwinState with effects applied.
        Uses TwinState.derive() to maintain audit trail.
        """
        if current_state is None:
            logger.warning("Cannot apply effects: no current state")
            return None
        
        try:
            # Build changes dict from effects
            changes = {}
            
            # Update projected labs
            if effects.lab_projections:
                projected_labs = dict(current_state.labs) if hasattr(current_state, 'labs') and current_state.labs else {}
                for proj in effects.lab_projections:
                    projected_labs[f"{proj.lab_name}_projected"] = proj.projected_value
                changes["projected_labs"] = projected_labs
            
            # Update risk projections
            if effects.risk_evolutions:
                risk_projections = {}
                for evo in effects.risk_evolutions:
                    risk_projections[evo.risk_type] = {
                        "current": evo.current_probability,
                        "projected": evo.projected_probability,
                        "trend": evo.trend
                    }
                changes["risk_projections"] = risk_projections
            
            # Add alerts to state
            if effects.immediate_concerns:
                changes["active_alerts"] = effects.immediate_concerns[:5]
            
            # Add monitoring recommendations
            if effects.monitoring_recommendations:
                changes["monitoring_needed"] = effects.monitoring_recommendations
            
            # Derive new state with changes
            if hasattr(current_state, 'derive'):
                new_state = current_state.derive(reason=reason, **changes)
                logger.info(f"Derived new state {new_state.state_id} from {current_state.state_id}")
                return new_state
            else:
                logger.warning("State does not support derive()")
                return None
                
        except Exception as e:
            logger.error(f"Error applying effects: {e}")
            return None
    
    async def generate_alerts(
        self, old_state: Any, new_state: Any, effects: ComputedEffects
    ) -> List[ClinicalAlert]:
        """Generate alerts for significant state changes."""
        alerts = []
        patient_id = new_state.patient_id if new_state and hasattr(new_state, 'patient_id') else "unknown"
        
        # Alert for immediate concerns
        for idx, concern in enumerate(effects.immediate_concerns[:3]):
            alerts.append(ClinicalAlert(
                alert_id=f"state_alert_{datetime.utcnow().timestamp()}_{idx}",
                patient_id=patient_id,
                priority=AlertPriority.HIGH,
                category=InteractionCategory.COMPOUNDING,
                title="State Update Alert",
                message=concern,
                recommended_actions=effects.monitoring_recommendations[:2],
                requires_acknowledgment=True
            ))
        
        # Alert for significant risk changes
        for evo in effects.risk_evolutions:
            if evo.trend == "worsening" and evo.projected_probability > evo.current_probability * 1.25:
                alerts.append(ClinicalAlert(
                    alert_id=f"risk_alert_{evo.risk_type}_{datetime.utcnow().timestamp()}",
                    patient_id=patient_id,
                    priority=AlertPriority.MEDIUM,
                    category=InteractionCategory.COMPOUNDING,
                    title=f"Increasing {evo.risk_type.replace('_', ' ').title()} Risk",
                    message=f"Risk projected to increase from {evo.current_probability:.0%} to {evo.projected_probability:.0%}",
                    recommended_actions=["Review contributing factors"],
                    requires_acknowledgment=False
                ))
        
        return alerts
    
    async def rollback_state(self, state: Any, to_parent: bool = True) -> Optional[Any]:
        """
        Rollback to a previous state if needed.
        Useful for reversing problematic changes.
        """
        if state is None or not hasattr(state, 'parent_state_id'):
            return None
        
        # In a real implementation, this would fetch the parent state from storage
        logger.info(f"Rollback requested from {state.state_id} to parent {state.parent_state_id}")
        return None  # Placeholder - would fetch from state store
    
    def compute_state_delta(self, old_state: Any, new_state: Any) -> Dict[str, Any]:
        """Compute the difference between two states."""
        delta = {
            "from_state": old_state.state_id if old_state and hasattr(old_state, 'state_id') else None,
            "to_state": new_state.state_id if new_state and hasattr(new_state, 'state_id') else None,
            "changes": []
        }
        
        if old_state and new_state:
            # Compare key attributes
            attrs = ['medications', 'supplements', 'conditions', 'labs']
            for attr in attrs:
                old_val = getattr(old_state, attr, None)
                new_val = getattr(new_state, attr, None)
                if old_val != new_val:
                    delta["changes"].append({
                        "field": attr,
                        "old": str(old_val)[:100] if old_val else None,
                        "new": str(new_val)[:100] if new_val else None
                    })
        
        return delta
