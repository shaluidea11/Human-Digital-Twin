"""
Action Handlers - Apply simulation actions to state.
"""
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import logging

from .schemas import (
    SimulationAction, ActionType, LifestyleParam,
    SafetyWarning, WarningSeverity,
)

logger = logging.getLogger(__name__)


class ActionHandler:
    """
    Handles applying simulation actions to a cloned state.
    """
    
    def __init__(self):
        self._handlers = {
            ActionType.ADD_DRUG: self._handle_add_drug,
            ActionType.REMOVE_DRUG: self._handle_remove_drug,
            ActionType.CHANGE_DOSE: self._handle_change_dose,
            ActionType.CHANGE_LIFESTYLE: self._handle_change_lifestyle,
            ActionType.DELAY_TREATMENT: self._handle_delay_treatment,
            ActionType.ACCELERATE_TREATMENT: self._handle_accelerate_treatment,
            ActionType.CHANGE_ADHERENCE: self._handle_change_adherence,
            ActionType.ADD_CONDITION: self._handle_add_condition,
            ActionType.REMOVE_CONDITION: self._handle_remove_condition,
        }
    
    def apply_action(
        self,
        state: Any,  # UnifiedDigitalTwinState
        action: SimulationAction
    ) -> tuple:  # (new_state, List[SafetyWarning])
        """
        Apply a single action to a state.
        
        Returns:
            Tuple of (new_state, list of warnings)
        """
        handler = self._handlers.get(action.action_type)
        if not handler:
            logger.warning(f"Unknown action type: {action.action_type}")
            return state, []
        
        return handler(state, action)
    
    def apply_actions(
        self,
        state: Any,
        actions: List[SimulationAction]
    ) -> tuple:  # (new_state, List[SafetyWarning])
        """Apply multiple actions sequentially."""
        all_warnings = []
        current_state = state
        
        for action in actions:
            current_state, warnings = self.apply_action(current_state, action)
            all_warnings.extend(warnings)
        
        return current_state, all_warnings
    
    def _handle_add_drug(
        self,
        state: Any,
        action: SimulationAction
    ) -> tuple:
        """Add a new medication."""
        drug_name = action.target
        dose = action.parameters.get("dose", "")
        frequency = action.parameters.get("frequency", "")
        warnings = []
        
        # Check if already taking
        if drug_name.lower() in [m.lower() for m in state.active_medications]:
            warnings.append(SafetyWarning(
                severity=WarningSeverity.INFO,
                category="duplicate",
                title=f"Already taking {drug_name}",
                description=f"Patient is already on {drug_name}",
                recommendation="Consider dose adjustment instead",
                caused_by_action=action.action_id
            ))
        
        # Create new state with medication added
        new_meds = tuple(list(state.active_medications) + [drug_name])
        
        # Use derive if available
        if hasattr(state, 'derive'):
            from digital_twin_state import TriggerType
            new_state = state.derive(
                reason=f"Simulation: Add {drug_name}",
                trigger_type=TriggerType.SIMULATION,
                active_medications=new_meds
            )
        else:
            # Fallback for basic state objects
            new_state = self._clone_with_changes(state, {"active_medications": new_meds})
        
        return new_state, warnings
    
    def _handle_remove_drug(
        self,
        state: Any,
        action: SimulationAction
    ) -> tuple:
        """Remove a medication."""
        drug_name = action.target
        warnings = []
        
        # Check if currently taking
        current_meds = [m.lower() for m in state.active_medications]
        if drug_name.lower() not in current_meds:
            warnings.append(SafetyWarning(
                severity=WarningSeverity.INFO,
                category="not_found",
                title=f"Not taking {drug_name}",
                description=f"Patient is not currently on {drug_name}",
                caused_by_action=action.action_id
            ))
            return state, warnings
        
        # Remove medication
        new_meds = tuple(m for m in state.active_medications if m.lower() != drug_name.lower())
        
        if hasattr(state, 'derive'):
            from digital_twin_state import TriggerType
            new_state = state.derive(
                reason=f"Simulation: Stop {drug_name}",
                trigger_type=TriggerType.SIMULATION,
                active_medications=new_meds
            )
        else:
            new_state = self._clone_with_changes(state, {"active_medications": new_meds})
        
        return new_state, warnings
    
    def _handle_change_dose(
        self,
        state: Any,
        action: SimulationAction
    ) -> tuple:
        """Change medication dose."""
        drug_name = action.target
        new_dose = action.parameters.get("new_dose", "")
        warnings = []
        
        # For now, just log the dose change
        # In a full implementation, this would update medication_exposure
        logger.info(f"Simulation: Change {drug_name} dose to {new_dose}")
        
        # The state doesn't change structurally for dose changes
        # but we'd update medication_exposure in a full implementation
        if hasattr(state, 'derive'):
            from digital_twin_state import TriggerType
            new_state = state.derive(
                reason=f"Simulation: Change {drug_name} to {new_dose}",
                trigger_type=TriggerType.SIMULATION,
            )
        else:
            new_state = state
        
        return new_state, warnings
    
    def _handle_change_lifestyle(
        self,
        state: Any,
        action: SimulationAction
    ) -> tuple:
        """Change a lifestyle parameter."""
        param = action.target
        value = action.parameters.get("value")
        warnings = []
        
        changes = {}
        
        if param == LifestyleParam.SMOKING_STATUS.value:
            changes["smoking_status"] = value
            if value == "never" or value == "former":
                # Beneficial change
                pass
        elif param == LifestyleParam.ALCOHOL_CONSUMPTION.value:
            changes["alcohol_consumption"] = value
        elif param == LifestyleParam.EXERCISE_LEVEL.value:
            changes["activity_level"] = value
        
        if hasattr(state, 'derive') and changes:
            from digital_twin_state import TriggerType
            new_state = state.derive(
                reason=f"Simulation: Change {param} to {value}",
                trigger_type=TriggerType.SIMULATION,
                **changes
            )
        else:
            new_state = state
        
        return new_state, warnings
    
    def _handle_delay_treatment(
        self,
        state: Any,
        action: SimulationAction
    ) -> tuple:
        """Delay starting a treatment."""
        drug_name = action.target
        delay_days = action.parameters.get("delay_days", 0)
        warnings = []
        
        if delay_days > 30:
            warnings.append(SafetyWarning(
                severity=WarningSeverity.WARNING,
                category="delay_risk",
                title=f"Significant treatment delay",
                description=f"Delaying {drug_name} by {delay_days} days may impact outcomes",
                recommendation="Consult physician before delaying treatment",
                caused_by_action=action.action_id
            ))
        
        # Remove the drug from active (simulating delay)
        new_meds = tuple(m for m in state.active_medications if m.lower() != drug_name.lower())
        
        if hasattr(state, 'derive'):
            from digital_twin_state import TriggerType
            new_state = state.derive(
                reason=f"Simulation: Delay {drug_name} by {delay_days} days",
                trigger_type=TriggerType.SIMULATION,
                active_medications=new_meds
            )
        else:
            new_state = state
        
        return new_state, warnings
    
    def _handle_accelerate_treatment(
        self,
        state: Any,
        action: SimulationAction
    ) -> tuple:
        """Start treatment earlier."""
        drug_name = action.target
        warnings = []
        
        # Add the drug immediately
        new_meds = tuple(list(state.active_medications) + [drug_name])
        
        if hasattr(state, 'derive'):
            from digital_twin_state import TriggerType
            new_state = state.derive(
                reason=f"Simulation: Accelerate {drug_name}",
                trigger_type=TriggerType.SIMULATION,
                active_medications=new_meds
            )
        else:
            new_state = self._clone_with_changes(state, {"active_medications": new_meds})
        
        return new_state, warnings
    
    def _handle_change_adherence(
        self,
        state: Any,
        action: SimulationAction
    ) -> tuple:
        """Change medication adherence level."""
        drug_name = action.target
        adherence = action.parameters.get("adherence", 100)
        warnings = []
        
        if adherence < 50:
            warnings.append(SafetyWarning(
                severity=WarningSeverity.WARNING,
                category="adherence",
                title=f"Low adherence warning",
                description=f"{adherence}% adherence to {drug_name} may significantly reduce effectiveness",
                recommendation="Discuss adherence barriers with patient",
                caused_by_action=action.action_id
            ))
        elif adherence < 80:
            warnings.append(SafetyWarning(
                severity=WarningSeverity.CAUTION,
                category="adherence",
                title=f"Suboptimal adherence",
                description=f"{adherence}% adherence to {drug_name} may reduce effectiveness",
                caused_by_action=action.action_id
            ))
        
        # Adherence would be tracked in medication_exposure
        # For now, we note it in the state derivation
        if hasattr(state, 'derive'):
            from digital_twin_state import TriggerType
            new_state = state.derive(
                reason=f"Simulation: {drug_name} adherence at {adherence}%",
                trigger_type=TriggerType.SIMULATION,
            )
        else:
            new_state = state
        
        return new_state, warnings
    
    def _handle_add_condition(
        self,
        state: Any,
        action: SimulationAction
    ) -> tuple:
        """Add a medical condition."""
        condition = action.target
        warnings = []
        
        new_conditions = tuple(list(state.conditions) + [condition])
        
        if hasattr(state, 'derive'):
            from digital_twin_state import TriggerType
            new_state = state.derive(
                reason=f"Simulation: Add condition {condition}",
                trigger_type=TriggerType.SIMULATION,
                conditions=new_conditions
            )
        else:
            new_state = self._clone_with_changes(state, {"conditions": new_conditions})
        
        return new_state, warnings
    
    def _handle_remove_condition(
        self,
        state: Any,
        action: SimulationAction
    ) -> tuple:
        """Remove a medical condition."""
        condition = action.target
        warnings = []
        
        new_conditions = tuple(c for c in state.conditions if c.lower() != condition.lower())
        
        if hasattr(state, 'derive'):
            from digital_twin_state import TriggerType
            new_state = state.derive(
                reason=f"Simulation: Remove condition {condition}",
                trigger_type=TriggerType.SIMULATION,
                conditions=new_conditions
            )
        else:
            new_state = self._clone_with_changes(state, {"conditions": new_conditions})
        
        return new_state, warnings
    
    def _clone_with_changes(self, state: Any, changes: Dict[str, Any]) -> Any:
        """Basic clone for states that don't have derive()."""
        # Attempt to create a modified copy
        # This is a fallback for non-frozen dataclasses
        try:
            state_dict = state.__dict__.copy() if hasattr(state, '__dict__') else {}
            state_dict.update(changes)
            return type(state)(**state_dict)
        except Exception as e:
            logger.warning(f"Could not clone state: {e}")
            return state
