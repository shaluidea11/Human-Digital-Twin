"""
Interaction Analyzer - 8-category interaction analysis.

Analyzes all categories of interactions using hybrid approach:
- Rule-based for high-risk safety checks (immediate)
- Simulation-based for projections (via IRIL models)
"""
from typing import Dict, List, Any, Optional
import logging

from .schemas import (
    AnalyzedInteraction, InteractionCategory, InteractionSeverity,
)

logger = logging.getLogger(__name__)


class InteractionAnalyzer:
    """Analyzes all 8 categories of interactions."""
    
    def __init__(self):
        # Lazy load existing modules
        self._interaction_detector = None
        self._drug_body_model = None
        self._lab_predictor = None
        self._lifestyle_model = None
        self._contraindication_engine = None
    
    @property
    def interaction_detector(self):
        if self._interaction_detector is None:
            try:
                from human_digital_twin.interaction_engine import InteractionDetector
                self._interaction_detector = InteractionDetector()
            except ImportError:
                logger.warning("InteractionDetector not available")
        return self._interaction_detector
    
    @property
    def drug_body_model(self):
        if self._drug_body_model is None:
            try:
                from human_digital_twin.iril.interaction import DrugBodyModel
                self._drug_body_model = DrugBodyModel()
            except ImportError:
                logger.warning("DrugBodyModel not available")
        return self._drug_body_model
    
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
    def lifestyle_model(self):
        if self._lifestyle_model is None:
            try:
                from human_digital_twin.iril.interaction import LifestyleImpactModel
                self._lifestyle_model = LifestyleImpactModel()
            except ImportError:
                logger.warning("LifestyleImpactModel not available")
        return self._lifestyle_model
    
    @property
    def contraindication_engine(self):
        if self._contraindication_engine is None:
            try:
                from human_digital_twin.iril.safety import ContraindicationEngine
                self._contraindication_engine = ContraindicationEngine()
            except ImportError:
                logger.warning("ContraindicationEngine not available")
        return self._contraindication_engine
    
    # High-risk drug interaction rules (rule-based, immediate)
    HIGH_RISK_PAIRS = {
        ("warfarin", "aspirin"): {"severity": "critical", "mechanism": "Additive bleeding risk",
            "recommendation": "Avoid combination or use under strict supervision"},
        ("warfarin", "ibuprofen"): {"severity": "critical", "mechanism": "Increased bleeding risk",
            "recommendation": "Avoid NSAIDs with warfarin"},
        ("methotrexate", "nsaids"): {"severity": "critical", "mechanism": "Reduced methotrexate clearance",
            "recommendation": "Avoid NSAIDs during methotrexate therapy"},
        ("lithium", "nsaids"): {"severity": "major", "mechanism": "Reduced lithium excretion",
            "recommendation": "Monitor lithium levels closely"},
        ("potassium", "ace_inhibitors"): {"severity": "major", "mechanism": "Risk of hyperkalemia",
            "recommendation": "Monitor potassium levels"},
        ("digoxin", "amiodarone"): {"severity": "major", "mechanism": "Increased digoxin levels",
            "recommendation": "Reduce digoxin dose by 50%"},
    }
    
    # Disease-drug contraindications (rule-based)
    DISEASE_DRUG_RULES = {
        ("nsaids", "heart_failure"): {"severity": "major", "reason": "Fluid retention, worsening HF"},
        ("nsaids", "ckd"): {"severity": "major", "reason": "Nephrotoxicity, reduced GFR"},
        ("metformin", "ckd_stage_4"): {"severity": "critical", "reason": "Lactic acidosis risk"},
        ("beta_blockers", "asthma"): {"severity": "major", "reason": "Bronchospasm risk"},
        ("thiazolidinediones", "heart_failure"): {"severity": "critical", "reason": "Fluid retention"},
    }
    
    # Body function thresholds affecting drug metabolism
    BODY_DRUG_THRESHOLDS = {
        "egfr": {"field": "egfr", "thresholds": [
            (60, "moderate_impairment", "Consider dose adjustment"),
            (30, "severe_impairment", "Dose reduction required"),
            (15, "kidney_failure", "Many drugs contraindicated"),
        ]},
        "alt": {"field": "alt", "thresholds": [
            (80, "elevated", "Monitor hepatic function"),
            (200, "significant_elevation", "Review hepatotoxic drugs"),
            (500, "severe_elevation", "Stop hepatotoxic drugs"),
        ]},
    }
    
    async def analyze_comprehensive(
        self, medications: List[str], supplements: List[str], conditions: List[str],
        labs: Dict[str, float], lifestyle: Dict[str, Any],
        focus_drug: Optional[str] = None, focus_supplement: Optional[str] = None
    ) -> List[AnalyzedInteraction]:
        """Run comprehensive 8-category analysis."""
        interactions = []
        
        # Category 1: Drug ↔ Drug
        interactions.extend(await self._analyze_drug_drug(medications, focus_drug))
        
        # Category 2: Drug ↔ Body
        interactions.extend(await self._analyze_drug_body(medications, labs))
        
        # Category 3: Body ↔ Drug
        interactions.extend(await self._analyze_body_drug(medications, labs))
        
        # Category 4: Drug ↔ Food/Supplement
        interactions.extend(await self._analyze_drug_food_supplement(medications, supplements))
        
        # Category 5: Drug ↔ Lab
        interactions.extend(await self._analyze_drug_lab(medications, labs))
        
        # Category 6: Disease ↔ Drug
        interactions.extend(await self._analyze_disease_drug(medications, conditions))
        
        # Category 7: Lifestyle ↔ Drug
        interactions.extend(await self._analyze_lifestyle_drug(medications, lifestyle))
        
        # Category 8: Compounding (analyze all above for synergistic effects)
        compounding = await self._analyze_compounding(interactions)
        if compounding:
            interactions.extend(compounding)
        
        return interactions
    
    async def _analyze_drug_drug(self, medications: List[str], focus: Optional[str] = None) -> List[AnalyzedInteraction]:
        """Category 1: Drug ↔ Drug interactions."""
        results = []
        meds_lower = [m.lower() for m in medications]
        
        # Use existing InteractionDetector if available
        if self.interaction_detector:
            try:
                report = self.interaction_detector.check_all_interactions(medications, [], [])
                for ddi in report.get("drug_drug_interactions", []):
                    results.append(AnalyzedInteraction(
                        category=InteractionCategory.DRUG_DRUG,
                        severity=self._map_severity(ddi.get("severity", "moderate")),
                        item1=ddi.get("item1", ""), item2=ddi.get("item2", ""),
                        description=ddi.get("description", ""),
                        mechanism=ddi.get("mechanism", ""),
                        clinical_significance=ddi.get("significance", "Monitor closely"),
                        recommendation=ddi.get("recommendation", ""),
                        detection_method="rule_based"
                    ))
            except Exception as e:
                logger.error(f"InteractionDetector error: {e}")
        
        # Check high-risk pairs (rule-based safety net)
        for (d1, d2), info in self.HIGH_RISK_PAIRS.items():
            if d1 in meds_lower and d2 in meds_lower:
                if not any(r.item1.lower() == d1 and r.item2.lower() == d2 for r in results):
                    results.append(AnalyzedInteraction(
                        category=InteractionCategory.DRUG_DRUG,
                        severity=self._map_severity(info["severity"]),
                        item1=d1, item2=d2, description=f"{d1} + {d2}: {info['mechanism']}",
                        mechanism=info["mechanism"], clinical_significance="High-risk combination",
                        recommendation=info["recommendation"], detection_method="rule_based"
                    ))
        
        return results
    
    async def _analyze_drug_body(self, medications: List[str], labs: Dict[str, float]) -> List[AnalyzedInteraction]:
        """Category 2: Drug → Body (organ stress, toxicity)."""
        results = []
        
        if self.drug_body_model:
            try:
                for drug in medications:
                    impacts = self.drug_body_model.predict_organ_impacts(drug)
                    for organ, impact in impacts.items():
                        if impact.get("severity", "none") in ["moderate", "significant", "severe"]:
                            results.append(AnalyzedInteraction(
                                category=InteractionCategory.DRUG_BODY,
                                severity=self._map_severity(impact.get("severity", "moderate")),
                                item1=drug, item2=organ,
                                description=f"{drug} may cause {organ} stress",
                                mechanism=impact.get("mechanism", ""),
                                clinical_significance=impact.get("clinical_note", ""),
                                recommendation=impact.get("recommendation", "Monitor"),
                                detection_method="simulation"
                            ))
            except Exception as e:
                logger.error(f"DrugBodyModel error: {e}")
        
        return results
    
    async def _analyze_body_drug(self, medications: List[str], labs: Dict[str, float]) -> List[AnalyzedInteraction]:
        """Category 3: Body → Drug (organ function modifying drug behavior)."""
        results = []
        
        for lab_name, threshold_info in self.BODY_DRUG_THRESHOLDS.items():
            lab_value = labs.get(lab_name, labs.get(threshold_info["field"], None))
            if lab_value is None:
                continue
            
            for threshold, status, recommendation in threshold_info["thresholds"]:
                if lab_name == "egfr" and lab_value < threshold:
                    for drug in medications:
                        results.append(AnalyzedInteraction(
                            category=InteractionCategory.BODY_DRUG,
                            severity=InteractionSeverity.MAJOR if lab_value < 30 else InteractionSeverity.MODERATE,
                            item1=f"{lab_name}={lab_value}", item2=drug,
                            description=f"Reduced {lab_name} ({lab_value}) affects {drug} clearance",
                            mechanism="Reduced renal clearance",
                            clinical_significance=status,
                            recommendation=recommendation,
                            detection_method="rule_based"
                        ))
                    break
                elif lab_name == "alt" and lab_value > threshold:
                    for drug in medications:
                        results.append(AnalyzedInteraction(
                            category=InteractionCategory.BODY_DRUG,
                            severity=InteractionSeverity.MAJOR if lab_value > 200 else InteractionSeverity.MODERATE,
                            item1=f"{lab_name}={lab_value}", item2=drug,
                            description=f"Elevated {lab_name} ({lab_value}) affects {drug} metabolism",
                            mechanism="Impaired hepatic metabolism",
                            clinical_significance=status,
                            recommendation=recommendation,
                            detection_method="rule_based"
                        ))
                    break
        
        return results
    
    async def _analyze_drug_food_supplement(self, medications: List[str], supplements: List[str]) -> List[AnalyzedInteraction]:
        """Category 4: Drug ↔ Food/Supplement."""
        results = []
        
        if self.interaction_detector:
            try:
                report = self.interaction_detector.check_all_interactions(medications, [], supplements)
                for dsi in report.get("drug_supplement_interactions", []):
                    results.append(AnalyzedInteraction(
                        category=InteractionCategory.DRUG_FOOD_SUPPLEMENT,
                        severity=self._map_severity(dsi.get("severity", "moderate")),
                        item1=dsi.get("item1", ""), item2=dsi.get("item2", ""),
                        description=dsi.get("description", ""),
                        mechanism=dsi.get("mechanism", ""),
                        clinical_significance="Monitor for effects",
                        recommendation=dsi.get("recommendation", ""),
                        detection_method="rule_based"
                    ))
            except Exception as e:
                logger.error(f"InteractionDetector (supplements) error: {e}")
        
        return results
    
    async def _analyze_drug_lab(self, medications: List[str], labs: Dict[str, float]) -> List[AnalyzedInteraction]:
        """Category 5: Drug ↔ Lab (interference or drug-caused changes)."""
        results = []
        
        if self.lab_predictor:
            try:
                for drug in medications:
                    predictions = self.lab_predictor.predict_lab_effects(drug, 90)
                    for lab_name, prediction in predictions.items():
                        if abs(prediction.get("magnitude", 0)) > 0.1:
                            results.append(AnalyzedInteraction(
                                category=InteractionCategory.DRUG_LAB,
                                severity=InteractionSeverity.INFO,
                                item1=drug, item2=lab_name,
                                description=f"{drug} expected to {prediction['direction']} {lab_name}",
                                mechanism=prediction.get("mechanism", "Pharmacological effect"),
                                clinical_significance=f"{prediction['magnitude']*100:.0f}% change expected",
                                recommendation=f"Monitor {lab_name}",
                                detection_method="simulation"
                            ))
            except Exception as e:
                logger.error(f"LabInteractionPredictor error: {e}")
        
        return results
    
    async def _analyze_disease_drug(self, medications: List[str], conditions: List[str]) -> List[AnalyzedInteraction]:
        """Category 6: Disease ↔ Drug (contraindications)."""
        results = []
        meds_lower = [m.lower() for m in medications]
        conds_lower = [c.lower().replace(" ", "_") for c in conditions]
        
        # Check rule-based contraindications
        for (drug_class, condition), info in self.DISEASE_DRUG_RULES.items():
            drug_matches = [m for m in meds_lower if drug_class in m]
            cond_matches = [c for c in conds_lower if condition in c]
            
            if drug_matches and cond_matches:
                results.append(AnalyzedInteraction(
                    category=InteractionCategory.DISEASE_DRUG,
                    severity=self._map_severity(info["severity"]),
                    item1=drug_matches[0], item2=cond_matches[0],
                    description=f"{drug_matches[0]} contraindicated in {cond_matches[0]}",
                    mechanism=info["reason"],
                    clinical_significance="Review medication necessity",
                    recommendation="Consult prescriber for alternatives",
                    detection_method="rule_based"
                ))
        
        # Use ContraindicationEngine if available
        if self.contraindication_engine:
            try:
                for drug in medications:
                    contras = self.contraindication_engine.check_contraindications(drug, conditions, {})
                    for contra in contras:
                        results.append(AnalyzedInteraction(
                            category=InteractionCategory.DISEASE_DRUG,
                            severity=self._map_severity(contra.get("severity", "major")),
                            item1=drug, item2=contra.get("condition", ""),
                            description=contra.get("description", ""),
                            mechanism=contra.get("mechanism", ""),
                            clinical_significance=contra.get("significance", ""),
                            recommendation=contra.get("recommendation", ""),
                            detection_method="rule_based"
                        ))
            except Exception as e:
                logger.error(f"ContraindicationEngine error: {e}")
        
        return results
    
    async def _analyze_lifestyle_drug(self, medications: List[str], lifestyle: Dict[str, Any]) -> List[AnalyzedInteraction]:
        """Category 7: Lifestyle ↔ Drug (sleep, alcohol, stress)."""
        results = []
        
        # Alcohol interactions (rule-based)
        alcohol = lifestyle.get("alcohol_drinks_per_week", 0)
        if alcohol > 7:
            for drug in medications:
                drug_lower = drug.lower()
                if any(x in drug_lower for x in ["metformin", "acetaminophen", "paracetamol", "warfarin"]):
                    results.append(AnalyzedInteraction(
                        category=InteractionCategory.LIFESTYLE_DRUG,
                        severity=InteractionSeverity.MAJOR if "acetaminophen" in drug_lower else InteractionSeverity.MODERATE,
                        item1="alcohol", item2=drug,
                        description=f"Heavy alcohol use interacts with {drug}",
                        mechanism="Hepatic metabolism competition",
                        clinical_significance="Increased risk of adverse effects",
                        recommendation="Reduce alcohol intake",
                        detection_method="rule_based"
                    ))
        
        return results
    
    async def _analyze_compounding(self, interactions: List[AnalyzedInteraction]) -> List[AnalyzedInteraction]:
        """Category 8: Multi-interaction compounding effects."""
        results = []
        
        # Count by severity
        critical = [i for i in interactions if i.severity == InteractionSeverity.CRITICAL]
        major = [i for i in interactions if i.severity == InteractionSeverity.MAJOR]
        
        if len(critical) >= 2 or (len(critical) >= 1 and len(major) >= 2):
            results.append(AnalyzedInteraction(
                category=InteractionCategory.COMPOUNDING,
                severity=InteractionSeverity.CRITICAL,
                item1="multiple_interactions", item2=f"{len(critical)}C+{len(major)}M",
                description=f"Multiple high-risk interactions detected ({len(critical)} critical, {len(major)} major)",
                mechanism="Compounding risk from multiple drug interactions",
                clinical_significance="Synergistic adverse effect potential",
                recommendation="Urgent medication review required",
                detection_method="rule_based"
            ))
        
        return results
    
    # Event-specific analysis methods
    async def analyze_dose_change(self, drug: str, old_dose: str, new_dose: str, state) -> List[AnalyzedInteraction]:
        """Analyze dose change impacts."""
        results = []
        # Check if dose increase for narrow therapeutic index drugs
        narrow_ti = ["warfarin", "digoxin", "lithium", "phenytoin", "theophylline"]
        if drug.lower() in narrow_ti:
            results.append(AnalyzedInteraction(
                category=InteractionCategory.DRUG_BODY,
                severity=InteractionSeverity.MODERATE,
                item1=drug, item2=f"dose:{old_dose}→{new_dose}",
                description=f"Dose change for narrow therapeutic index drug {drug}",
                mechanism="Small dose changes can cause significant effect changes",
                clinical_significance="Monitor for toxicity signs",
                recommendation="Monitor drug levels if available",
                detection_method="rule_based"
            ))
        return results
    
    async def analyze_discontinuation(self, drug: str, state, reason: str) -> List[AnalyzedInteraction]:
        """Analyze drug discontinuation effects."""
        results = []
        rebound_drugs = {
            "beta_blockers": "Rebound hypertension and tachycardia",
            "clonidine": "Severe rebound hypertension",
            "benzodiazepines": "Withdrawal seizures possible",
            "opioids": "Withdrawal symptoms",
            "ssris": "Discontinuation syndrome",
        }
        drug_lower = drug.lower()
        for drug_class, warning in rebound_drugs.items():
            if drug_class.replace("_", " ") in drug_lower or drug_class in drug_lower:
                results.append(AnalyzedInteraction(
                    category=InteractionCategory.DRUG_BODY,
                    severity=InteractionSeverity.MAJOR,
                    item1=drug, item2="discontinuation",
                    description=f"Stopping {drug}: {warning}",
                    mechanism="Physiological dependence or receptor upregulation",
                    clinical_significance="Taper gradually if possible",
                    recommendation="Do not stop abruptly; taper under supervision",
                    detection_method="rule_based"
                ))
        return results
    
    async def analyze_missed_dose(self, drug: str, doses_missed: int, state) -> List[AnalyzedInteraction]:
        """Analyze missed dose impacts."""
        results = []
        critical_meds = ["warfarin", "insulin", "anticonvulsants", "immunosuppressants"]
        if any(c in drug.lower() for c in critical_meds):
            results.append(AnalyzedInteraction(
                category=InteractionCategory.DRUG_BODY,
                severity=InteractionSeverity.MAJOR if doses_missed > 1 else InteractionSeverity.MODERATE,
                item1=drug, item2=f"missed:{doses_missed}",
                description=f"Missed {doses_missed} dose(s) of critical medication {drug}",
                mechanism="Loss of therapeutic effect",
                clinical_significance="Risk of disease exacerbation",
                recommendation="Do not double dose; consult prescriber",
                detection_method="rule_based"
            ))
        return results
    
    async def analyze_new_lab(self, lab: str, value: float, medications: List[str], state) -> List[AnalyzedInteraction]:
        """Analyze how new lab result affects current treatment."""
        return await self._analyze_body_drug(medications, {lab: value})
    
    async def analyze_wearable_signal(self, signal: str, value: float, medications: List[str], state) -> List[AnalyzedInteraction]:
        """Analyze wearable signal for drug correlations."""
        results = []
        if signal == "heart_rate" and value < 50:
            for drug in medications:
                if any(x in drug.lower() for x in ["metoprolol", "atenolol", "beta_blocker", "digoxin"]):
                    results.append(AnalyzedInteraction(
                        category=InteractionCategory.DRUG_BODY,
                        severity=InteractionSeverity.MAJOR,
                        item1=drug, item2=f"bradycardia:HR={value}",
                        description=f"Bradycardia (HR {value}) possibly related to {drug}",
                        mechanism="Rate-lowering drug effect",
                        clinical_significance="May require dose adjustment",
                        recommendation="Evaluate symptoms; consider dose reduction",
                        detection_method="rule_based"
                    ))
        return results
    
    async def analyze_lifestyle_change(self, change_type: str, details: Dict, medications: List[str], state) -> List[AnalyzedInteraction]:
        """Analyze lifestyle change impacts on medications."""
        lifestyle = {change_type: details}
        return await self._analyze_lifestyle_drug(medications, lifestyle)
    
    async def analyze_new_condition(self, condition: str, medications: List[str], state) -> List[AnalyzedInteraction]:
        """Analyze new condition for drug contraindications."""
        return await self._analyze_disease_drug(medications, [condition])
    
    async def analyze_food_consumption(self, foods: List[str], medications: List[str], state) -> List[AnalyzedInteraction]:
        """Analyze food consumption for drug-food interactions."""
        results = []
        if self.interaction_detector:
            try:
                report = self.interaction_detector.check_all_interactions(medications, foods, [])
                for dfi in report.get("drug_food_interactions", []):
                    results.append(AnalyzedInteraction(
                        category=InteractionCategory.DRUG_FOOD_SUPPLEMENT,
                        severity=self._map_severity(dfi.get("severity", "moderate")),
                        item1=dfi.get("item1", ""), item2=dfi.get("item2", ""),
                        description=dfi.get("description", ""),
                        mechanism=dfi.get("mechanism", ""),
                        clinical_significance="May affect drug absorption",
                        recommendation=dfi.get("recommendation", ""),
                        detection_method="rule_based"
                    ))
            except Exception as e:
                logger.error(f"Food interaction check error: {e}")
        return results
    
    def _map_severity(self, severity_str: str) -> InteractionSeverity:
        """Map severity string to enum."""
        mapping = {
            "info": InteractionSeverity.INFO,
            "minor": InteractionSeverity.MINOR,
            "moderate": InteractionSeverity.MODERATE,
            "major": InteractionSeverity.MAJOR,
            "critical": InteractionSeverity.CRITICAL,
            "contraindicated": InteractionSeverity.CONTRAINDICATED,
            "significant": InteractionSeverity.MAJOR,
            "severe": InteractionSeverity.CRITICAL,
        }
        return mapping.get(severity_str.lower(), InteractionSeverity.MODERATE)
