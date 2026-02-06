"""
Event Processor - Entry point for state change events.
Routes to analyzers and orchestrates the full pipeline.
"""
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging
import time

from .schemas import (
    StateChangeEvent, EventType, EventSource, InteractionResult,
    AnalyzedInteraction, ComputedEffects, ClinicalAlert, AlertPriority,
    InteractionCategory, InteractionSeverity,
)

logger = logging.getLogger(__name__)


class EventProcessor:
    """Main entry point for Unified Interaction Engine."""
    
    def __init__(self):
        self._interaction_analyzer = None
        self._effect_computer = None
        self._state_updater = None
    
    @property
    def interaction_analyzer(self):
        if self._interaction_analyzer is None:
            from .interaction_analyzer import InteractionAnalyzer
            self._interaction_analyzer = InteractionAnalyzer()
        return self._interaction_analyzer
    
    @property
    def effect_computer(self):
        if self._effect_computer is None:
            from .effect_computer import EffectComputer
            self._effect_computer = EffectComputer()
        return self._effect_computer
    
    @property
    def state_updater(self):
        if self._state_updater is None:
            from .state_updater import StateUpdater
            self._state_updater = StateUpdater()
        return self._state_updater
    
    async def process_event(
        self, event: StateChangeEvent, current_state: Optional[Any] = None,
        horizon_days: int = 90
    ) -> InteractionResult:
        """Process a state change event through the full pipeline."""
        start_time = time.time()
        logger.info(f"Processing event {event.event_id}: {event.event_type.value}")
        
        try:
            handler = self._get_handler(event.event_type)
            result = await handler(event, current_state, horizon_days)
            result.summary = self._generate_summary(result)
            result.processed_at = datetime.utcnow()
            logger.info(f"Event {event.event_id} processed in {(time.time() - start_time) * 1000:.1f}ms")
            return result
        except Exception as e:
            logger.error(f"Error processing event {event.event_id}: {e}")
            return InteractionResult(event=event, processed_at=datetime.utcnow(),
                                    summary=f"Error: {str(e)}")
    
    def _get_handler(self, event_type: EventType):
        handlers = {
            EventType.NEW_DRUG: self._handle_new_drug,
            EventType.DOSE_CHANGE: self._handle_dose_change,
            EventType.DRUG_STOPPED: self._handle_drug_stopped,
            EventType.MISSED_DOSE: self._handle_missed_dose,
            EventType.NEW_SUPPLEMENT: self._handle_new_supplement,
            EventType.NEW_LAB: self._handle_new_lab,
            EventType.WEARABLE_SIGNAL: self._handle_wearable_signal,
            EventType.LIFESTYLE_CHANGE: self._handle_lifestyle_change,
            EventType.NEW_CONDITION: self._handle_new_condition,
            EventType.FOOD_CONSUMED: self._handle_food_consumed,
        }
        return handlers.get(event_type, self._handle_generic)
    
    async def _handle_new_drug(self, event: StateChangeEvent, state, horizon_days: int) -> InteractionResult:
        """Handle new medication added."""
        drug = event.payload.get("drug_name", "")
        meds = self._extract_medications(state) + [drug]
        
        interactions = await self.interaction_analyzer.analyze_comprehensive(
            medications=meds, supplements=self._extract_supplements(state),
            conditions=self._extract_conditions(state), labs=self._extract_labs(state),
            lifestyle={}, focus_drug=drug
        )
        effects = await self.effect_computer.compute_effects(state, interactions, horizon_days)
        alerts = self._generate_alerts(interactions, effects, event)
        is_blocked, reason = self._check_blocking(interactions)
        
        return InteractionResult(
            event=event, processed_at=datetime.utcnow(), interactions=interactions,
            effects=effects, alerts=alerts, state_change_summary=f"Added {drug}",
            is_blocked=is_blocked, blocking_reason=reason,
            requires_user_attention=len(alerts) > 0,
            requires_doctor_approval=event.source == EventSource.SELF_PRESCRIBED and is_blocked
        )
    
    async def _handle_dose_change(self, event: StateChangeEvent, state, horizon_days: int) -> InteractionResult:
        drug = event.payload.get("drug_name", "")
        old, new = event.payload.get("old_dose", ""), event.payload.get("new_dose", "")
        interactions = await self.interaction_analyzer.analyze_dose_change(drug, old, new, state)
        effects = await self.effect_computer.compute_dose_change_effects(drug, old, new, state, horizon_days)
        alerts = self._generate_alerts(interactions, effects, event)
        return InteractionResult(event=event, processed_at=datetime.utcnow(), interactions=interactions,
                                effects=effects, alerts=alerts, state_change_summary=f"Dose: {drug} {old}→{new}")
    
    async def _handle_drug_stopped(self, event: StateChangeEvent, state, horizon_days: int) -> InteractionResult:
        drug = event.payload.get("drug_name", "")
        interactions = await self.interaction_analyzer.analyze_discontinuation(drug, state, "")
        effects = await self.effect_computer.compute_discontinuation_effects(drug, state, horizon_days)
        alerts = self._generate_alerts(interactions, effects, event)
        return InteractionResult(event=event, processed_at=datetime.utcnow(), interactions=interactions,
                                effects=effects, alerts=alerts, state_change_summary=f"Stopped {drug}")
    
    async def _handle_missed_dose(self, event: StateChangeEvent, state, horizon_days: int) -> InteractionResult:
        drug = event.payload.get("drug_name", "")
        missed = event.payload.get("doses_missed", 1)
        interactions = await self.interaction_analyzer.analyze_missed_dose(drug, missed, state)
        effects = await self.effect_computer.compute_missed_dose_effects(drug, missed, state)
        alerts = self._generate_alerts(interactions, effects, event)
        return InteractionResult(event=event, processed_at=datetime.utcnow(), interactions=interactions,
                                effects=effects, alerts=alerts, state_change_summary=f"Missed {missed}× {drug}")
    
    async def _handle_new_supplement(self, event: StateChangeEvent, state, horizon_days: int) -> InteractionResult:
        supp = event.payload.get("supplement_name", "")
        interactions = await self.interaction_analyzer.analyze_comprehensive(
            medications=self._extract_medications(state),
            supplements=self._extract_supplements(state) + [supp],
            conditions=self._extract_conditions(state), labs=self._extract_labs(state),
            lifestyle={}, focus_supplement=supp
        )
        effects = await self.effect_computer.compute_effects(state, interactions, horizon_days)
        alerts = self._generate_alerts(interactions, effects, event)
        is_blocked, reason = self._check_blocking(interactions)
        return InteractionResult(event=event, processed_at=datetime.utcnow(), interactions=interactions,
                                effects=effects, alerts=alerts, state_change_summary=f"Added {supp}",
                                is_blocked=is_blocked, blocking_reason=reason)
    
    async def _handle_new_lab(self, event: StateChangeEvent, state, horizon_days: int) -> InteractionResult:
        lab, val, unit = event.payload.get("lab_name", ""), event.payload.get("value", 0.0), event.payload.get("unit", "")
        interactions = await self.interaction_analyzer.analyze_new_lab(lab, val, self._extract_medications(state), state)
        effects = await self.effect_computer.compute_lab_impact(lab, val, self._extract_medications(state), state)
        alerts = self._generate_alerts(interactions, effects, event)
        return InteractionResult(event=event, processed_at=datetime.utcnow(), interactions=interactions,
                                effects=effects, alerts=alerts, state_change_summary=f"Lab: {lab}={val}{unit}")
    
    async def _handle_wearable_signal(self, event: StateChangeEvent, state, horizon_days: int) -> InteractionResult:
        sig, val = event.payload.get("signal_type", ""), event.payload.get("value", 0.0)
        interactions = await self.interaction_analyzer.analyze_wearable_signal(sig, val, self._extract_medications(state), state)
        effects = await self.effect_computer.compute_wearable_correlation(sig, val, self._extract_medications(state), state)
        alerts = self._generate_alerts(interactions, effects, event)
        return InteractionResult(event=event, processed_at=datetime.utcnow(), interactions=interactions,
                                effects=effects, alerts=alerts, state_change_summary=f"Wearable: {sig}={val}")
    
    async def _handle_lifestyle_change(self, event: StateChangeEvent, state, horizon_days: int) -> InteractionResult:
        change_type, details = event.payload.get("change_type", ""), event.payload.get("details", {})
        interactions = await self.interaction_analyzer.analyze_lifestyle_change(change_type, details, self._extract_medications(state), state)
        effects = await self.effect_computer.compute_lifestyle_effects(change_type, details, state, horizon_days)
        alerts = self._generate_alerts(interactions, effects, event)
        return InteractionResult(event=event, processed_at=datetime.utcnow(), interactions=interactions,
                                effects=effects, alerts=alerts, state_change_summary=f"Lifestyle: {change_type}")
    
    async def _handle_new_condition(self, event: StateChangeEvent, state, horizon_days: int) -> InteractionResult:
        cond = event.payload.get("condition", "")
        interactions = await self.interaction_analyzer.analyze_new_condition(cond, self._extract_medications(state), state)
        effects = await self.effect_computer.compute_condition_effects(cond, self._extract_medications(state), state, horizon_days)
        alerts = self._generate_alerts(interactions, effects, event)
        is_blocked, reason = self._check_blocking(interactions)
        return InteractionResult(event=event, processed_at=datetime.utcnow(), interactions=interactions,
                                effects=effects, alerts=alerts, state_change_summary=f"Condition: {cond}",
                                is_blocked=is_blocked, blocking_reason=reason, requires_doctor_approval=is_blocked)
    
    async def _handle_food_consumed(self, event: StateChangeEvent, state, horizon_days: int) -> InteractionResult:
        foods = event.payload.get("food_items", [])
        interactions = await self.interaction_analyzer.analyze_food_consumption(foods, self._extract_medications(state), state)
        alerts = self._generate_alerts(interactions, None, event)
        return InteractionResult(event=event, processed_at=datetime.utcnow(), interactions=interactions,
                                alerts=alerts, state_change_summary=f"Food: {', '.join(foods[:3])}")
    
    async def _handle_generic(self, event: StateChangeEvent, state, horizon_days: int) -> InteractionResult:
        return InteractionResult(event=event, processed_at=datetime.utcnow(), summary=f"Generic: {event.event_type.value}")
    
    # Helpers
    def _extract_medications(self, state) -> List[str]:
        return list(state.medications) if state and hasattr(state, 'medications') and state.medications else []
    
    def _extract_supplements(self, state) -> List[str]:
        return list(state.supplements) if state and hasattr(state, 'supplements') and state.supplements else []
    
    def _extract_conditions(self, state) -> List[str]:
        return list(state.conditions) if state and hasattr(state, 'conditions') and state.conditions else []
    
    def _extract_labs(self, state) -> Dict[str, float]:
        return dict(state.labs) if state and hasattr(state, 'labs') and state.labs else {}
    
    def _generate_alerts(self, interactions: List[AnalyzedInteraction], effects, event) -> List[ClinicalAlert]:
        alerts = []
        for i in interactions:
            if i.severity in [InteractionSeverity.CRITICAL, InteractionSeverity.CONTRAINDICATED]:
                alerts.append(ClinicalAlert(
                    alert_id=f"alert_{i.interaction_id}", patient_id=event.patient_id,
                    priority=AlertPriority.CRITICAL, category=i.category,
                    title=f"Critical: {i.item1}+{i.item2}", message=i.description,
                    triggering_event=event.event_id, recommended_actions=[i.recommendation],
                    requires_acknowledgment=True, requires_doctor_review=True
                ))
            elif i.severity == InteractionSeverity.MAJOR:
                alerts.append(ClinicalAlert(
                    alert_id=f"alert_{i.interaction_id}", patient_id=event.patient_id,
                    priority=AlertPriority.HIGH, category=i.category,
                    title=f"Major: {i.item1}+{i.item2}", message=i.description,
                    triggering_event=event.event_id, recommended_actions=[i.recommendation]
                ))
        return alerts
    
    def _check_blocking(self, interactions: List[AnalyzedInteraction]) -> tuple:
        for i in interactions:
            if i.severity == InteractionSeverity.CONTRAINDICATED:
                return True, f"Contraindicated: {i.description}"
        return False, None
    
    def _generate_summary(self, result: InteractionResult) -> str:
        parts = []
        if result.is_blocked: parts.append(f"⛔ {result.blocking_reason}")
        if result.critical_count > 0: parts.append(f"🚨 {result.critical_count} critical")
        if result.major_count > 0: parts.append(f"⚠️ {result.major_count} major")
        if result.effects:
            if result.effects.lab_projections: parts.append(f"📊 {len(result.effects.lab_projections)} labs")
            if result.effects.risk_evolutions: parts.append(f"📈 {len(result.effects.risk_evolutions)} risks")
        if len(result.alerts) > 0: parts.append(f"🔔 {len(result.alerts)} alerts")
        return " | ".join(parts) if parts else "✅ No significant interactions"
