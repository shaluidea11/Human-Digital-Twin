"""
Simulation Engine - Orchestrates all modules to compute and simulate patient state.

This is the core orchestration layer that aggregates data from all existing
services (risk prediction, nutrition, supplements, interactions) into a
unified TwinState representation.
"""
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import uuid

from .twin_state import (
    TwinState, VitalsSnapshot, RiskProfile, RiskScore,
    Interaction, SupplementSchedule, ActivityLevel
)

# Import existing services (DO NOT MODIFY THESE)
from human_digital_twin.risk_prediction.predictor import RiskPredictor
from human_digital_twin.nutrition_ai.nutrient_analyzer import NutrientAnalyzer
from human_digital_twin.supplement_engine.timing_optimizer import TimingOptimizer
from human_digital_twin.interaction_engine.interaction_detector import InteractionDetector


class SimulationEngine:
    """
    Orchestrates all platform modules to compute and simulate patient state.
    
    This engine:
    1. Aggregates data from wearables, EHR, and manual entry
    2. Runs risk assessment models
    3. Checks for interactions
    4. Optimizes supplement timing
    5. Projects state forward in time for simulations
    
    All operations are read-only on existing modules - no modifications.
    """
    
    def __init__(self):
        """Initialize the simulation engine with all required services."""
        self.risk_predictor = RiskPredictor()
        self.nutrient_analyzer = NutrientAnalyzer()
        self.timing_optimizer = TimingOptimizer()
        self.interaction_detector = InteractionDetector()
    
    async def compute_current_state(
        self,
        patient_id: str,
        patient_data: Dict[str, Any],
        vitals_data: Optional[Dict[str, Any]] = None,
        medications: Optional[List[str]] = None,
        supplements: Optional[List[str]] = None,
        foods: Optional[List[str]] = None
    ) -> TwinState:
        """
        Compute the current unified state of a patient's digital twin.
        
        This aggregates all available data sources and runs all relevant
        models to produce a complete TwinState snapshot.
        
        Args:
            patient_id: Unique patient identifier
            patient_data: Demographics and baseline health data
            vitals_data: Current vital signs (from wearables or manual entry)
            medications: List of current medications
            supplements: List of current supplements
            foods: Recent food intake (for interaction checking)
            
        Returns:
            Complete TwinState with all computed values
        """
        medications = medications or []
        supplements = supplements or []
        foods = foods or []
        
        # 1. Create vitals snapshot
        vitals = VitalsSnapshot.from_dict(vitals_data or {})
        
        # 2. Compute risk profile
        risk_result = await self.risk_predictor.assess_all_risks(patient_data)
        risk_profile = RiskProfile.from_dict(risk_result)
        
        # 3. Check for interactions
        interaction_result = self.interaction_detector.check_all_interactions(
            medications=medications,
            foods=foods,
            supplements=supplements
        )
        
        active_interactions = tuple(
            Interaction.from_dict({
                "type": i.type.value if hasattr(i.type, 'value') else str(i.type),
                "severity": i.severity.value if hasattr(i.severity, 'value') else str(i.severity),
                "item1": i.item1,
                "item2": i.item2,
                "description": i.description,
                "mechanism": i.mechanism,
                "recommendation": i.recommendation
            })
            for i in interaction_result.get("interactions", [])
        )
        
        # 4. Optimize supplement schedule
        schedule_result = self.timing_optimizer.optimize_schedule(
            supplements=supplements,
            medications=medications
        )
        
        supplement_schedule = SupplementSchedule.from_dict({
            "morning_empty": [s.name for s in schedule_result.morning_empty],
            "morning_with_breakfast": [s.name for s in schedule_result.morning_with_breakfast],
            "afternoon": [s.name for s in schedule_result.afternoon],
            "evening_with_dinner": [s.name for s in schedule_result.evening_with_dinner],
            "bedtime": [s.name for s in schedule_result.bedtime],
            "warnings": list(schedule_result.warnings)
        })
        
        # 5. Build and return TwinState
        return TwinState(
            state_id=str(uuid.uuid4()),
            patient_id=patient_id,
            timestamp=datetime.utcnow(),
            first_name=patient_data.get("first_name", ""),
            last_name=patient_data.get("last_name", ""),
            age=patient_data.get("age", 0),
            gender=patient_data.get("gender", "unknown"),
            date_of_birth=patient_data.get("date_of_birth"),
            vitals=vitals,
            medications=tuple(medications),
            supplements=tuple(supplements),
            allergies=tuple(patient_data.get("allergies", [])),
            conditions=tuple(patient_data.get("conditions", [])),
            activity_level=ActivityLevel(patient_data.get("activity_level", "moderate")),
            smoking_status=patient_data.get("smoking_status", "never"),
            alcohol_consumption=patient_data.get("alcohol_consumption", "none"),
            risk_profile=risk_profile,
            active_interactions=active_interactions,
            supplement_schedule=supplement_schedule
        )
    
    async def step_forward(
        self,
        state: TwinState,
        delta_days: int,
        interventions: Optional[List[Dict[str, Any]]] = None
    ) -> TwinState:
        """
        Simulate patient state N days into the future.
        
        This projects the current state forward in time, optionally applying
        interventions (medication changes, lifestyle modifications, etc.)
        and recalculating risk scores based on the projected timeline.
        
        Args:
            state: Current TwinState to simulate from
            delta_days: Number of days to simulate forward
            interventions: List of interventions to apply
                [{"type": "add_medication", "target": "metformin"}, ...]
                
        Returns:
            Projected TwinState at t + delta_days
        """
        interventions = interventions or []
        
        # Start with current state data
        projected_medications = list(state.medications)
        projected_supplements = list(state.supplements)
        lifestyle_changes = {}
        
        # Apply interventions
        for intervention in interventions:
            int_type = intervention.get("type")
            target = intervention.get("target", "")
            
            if int_type == "add_medication":
                if target and target not in projected_medications:
                    projected_medications.append(target)
            elif int_type == "remove_medication":
                if target in projected_medications:
                    projected_medications.remove(target)
            elif int_type == "add_supplement":
                if target and target not in projected_supplements:
                    projected_supplements.append(target)
            elif int_type == "remove_supplement":
                if target in projected_supplements:
                    projected_supplements.remove(target)
            elif int_type == "change_activity":
                lifestyle_changes["activity_level"] = intervention.get("value", "moderate")
            elif int_type == "change_smoking":
                lifestyle_changes["smoking_status"] = intervention.get("value", "never")
            elif int_type == "change_diet":
                # Could affect nutrient deficiencies, weight, etc.
                lifestyle_changes["diet_quality"] = intervention.get("value", "moderate")
        
        # Project age forward
        projected_age = state.age + (delta_days // 365)
        
        # Build patient data for risk recalculation
        projected_patient_data = {
            "first_name": state.first_name,
            "last_name": state.last_name,
            "age": projected_age,
            "gender": state.gender,
            "date_of_birth": state.date_of_birth,
            "weight_kg": state.vitals.weight_kg if state.vitals else None,
            "height_cm": state.vitals.height_cm if state.vitals else None,
            "bmi": state.vitals.bmi if state.vitals else None,
            "systolic_bp": state.vitals.systolic_bp if state.vitals else None,
            "diastolic_bp": state.vitals.diastolic_bp if state.vitals else None,
            "allergies": list(state.allergies),
            "conditions": list(state.conditions),
            "activity_level": lifestyle_changes.get("activity_level", 
                state.activity_level.value if isinstance(state.activity_level, ActivityLevel) else state.activity_level),
            "smoking_status": lifestyle_changes.get("smoking_status", state.smoking_status),
            "alcohol_consumption": state.alcohol_consumption,
            "medications": projected_medications
        }
        
        # Apply medication effects to risk factors
        # This is a simplified model - real implementation would use pharmacological models
        if "metformin" in [m.lower() for m in projected_medications]:
            # Metformin reduces diabetes risk
            projected_patient_data["on_diabetes_medication"] = True
        
        if "statin" in [m.lower() for m in projected_medications] or \
           any("statin" in m.lower() for m in projected_medications):
            # Statins reduce cardiovascular risk
            projected_patient_data["on_statin"] = True
        
        # Recalculate risk with projected data
        projected_risk = await self.risk_predictor.assess_all_risks(projected_patient_data)
        risk_profile = RiskProfile.from_dict(projected_risk)
        
        # Check interactions with new medication list
        interaction_result = self.interaction_detector.check_all_interactions(
            medications=projected_medications,
            foods=[],
            supplements=projected_supplements
        )
        
        active_interactions = tuple(
            Interaction.from_dict({
                "type": i.type.value if hasattr(i.type, 'value') else str(i.type),
                "severity": i.severity.value if hasattr(i.severity, 'value') else str(i.severity),
                "item1": i.item1,
                "item2": i.item2,
                "description": i.description,
                "mechanism": i.mechanism,
                "recommendation": i.recommendation
            })
            for i in interaction_result.get("interactions", [])
        )
        
        # Build intervention description for lineage
        intervention_desc = ", ".join([
            f"{i['type']}: {i.get('target', i.get('value', ''))}"
            for i in interventions
        ]) if interventions else "time progression only"
        
        # Create derived state
        return state.derive(
            reason=f"Simulated {delta_days} days forward with {intervention_desc}",
            age=projected_age,
            medications=tuple(projected_medications),
            supplements=tuple(projected_supplements),
            activity_level=ActivityLevel(lifestyle_changes.get("activity_level", state.activity_level.value if isinstance(state.activity_level, ActivityLevel) else state.activity_level)),
            smoking_status=lifestyle_changes.get("smoking_status", state.smoking_status),
            risk_profile=risk_profile,
            active_interactions=active_interactions
        )
    
    async def compare_states(
        self,
        state_before: TwinState,
        state_after: TwinState
    ) -> Dict[str, Any]:
        """
        Compare two TwinStates and generate a delta report.
        
        Useful for showing the impact of interventions or time progression.
        
        Args:
            state_before: Baseline state
            state_after: Comparison state
            
        Returns:
            Detailed comparison with deltas for all metrics
        """
        comparison = {
            "baseline_state_id": state_before.state_id,
            "comparison_state_id": state_after.state_id,
            "time_delta_days": (state_after.timestamp - state_before.timestamp).days,
            "changes": []
        }
        
        # Risk score changes
        if state_before.risk_profile and state_after.risk_profile:
            score_delta = state_after.risk_profile.overall_score - state_before.risk_profile.overall_score
            comparison["health_score_delta"] = {
                "before": state_before.risk_profile.overall_score,
                "after": state_after.risk_profile.overall_score,
                "delta": score_delta,
                "interpretation": "improved" if score_delta > 0 else "worsened" if score_delta < 0 else "unchanged"
            }
            
            # Individual risk changes
            before_risks = {r.risk_type: r.probability for r in state_before.risk_profile.risks}
            after_risks = {r.risk_type: r.probability for r in state_after.risk_profile.risks}
            
            risk_deltas = {}
            for risk_type in set(before_risks.keys()) | set(after_risks.keys()):
                before_prob = before_risks.get(risk_type, 0)
                after_prob = after_risks.get(risk_type, 0)
                risk_deltas[risk_type] = {
                    "before": round(before_prob, 3),
                    "after": round(after_prob, 3),
                    "delta": round(after_prob - before_prob, 3)
                }
            comparison["risk_deltas"] = risk_deltas
        
        # Medication changes
        meds_added = set(state_after.medications) - set(state_before.medications)
        meds_removed = set(state_before.medications) - set(state_after.medications)
        if meds_added or meds_removed:
            comparison["medication_changes"] = {
                "added": list(meds_added),
                "removed": list(meds_removed)
            }
        
        # Supplement changes
        supps_added = set(state_after.supplements) - set(state_before.supplements)
        supps_removed = set(state_before.supplements) - set(state_after.supplements)
        if supps_added or supps_removed:
            comparison["supplement_changes"] = {
                "added": list(supps_added),
                "removed": list(supps_removed)
            }
        
        # New interactions
        before_interactions = {(i.item1, i.item2) for i in state_before.active_interactions}
        after_interactions = {(i.item1, i.item2) for i in state_after.active_interactions}
        
        new_interactions = []
        for interaction in state_after.active_interactions:
            if (interaction.item1, interaction.item2) not in before_interactions:
                new_interactions.append({
                    "severity": interaction.severity,
                    "item1": interaction.item1,
                    "item2": interaction.item2,
                    "description": interaction.description
                })
        
        resolved_interactions = []
        for interaction in state_before.active_interactions:
            if (interaction.item1, interaction.item2) not in after_interactions:
                resolved_interactions.append({
                    "item1": interaction.item1,
                    "item2": interaction.item2
                })
        
        if new_interactions or resolved_interactions:
            comparison["interaction_changes"] = {
                "new": new_interactions,
                "resolved": resolved_interactions
            }
        
        return comparison
