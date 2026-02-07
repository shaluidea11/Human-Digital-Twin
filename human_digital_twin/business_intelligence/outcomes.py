"""
Cost & Outcome Lens.

Non-clinical predictions that payers care about:
- Hospitalization likelihood
- Avoidable risk
- Resource utilization
- Cost-effectiveness signals

Does NOT make clinical recommendations.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum
import math


class OutcomeCategory(str, Enum):
    """Categories of health outcomes."""
    HOSPITALIZATION = "hospitalization"
    ED_VISIT = "ed_visit"
    READMISSION = "readmission"
    ADVERSE_EVENT = "adverse_event"
    DISEASE_PROGRESSION = "disease_progression"


@dataclass
class OutcomePrediction:
    """A predicted outcome with probability and impact."""
    category: OutcomeCategory
    probability: float  # 0-1
    timeframe_days: int
    is_avoidable: bool
    avoidable_through: Optional[str] = None
    estimated_cost: Optional[float] = None
    risk_factors: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category.value,
            "probability_percent": round(self.probability * 100, 1),
            "timeframe_days": self.timeframe_days,
            "is_avoidable": self.is_avoidable,
            "avoidable_through": self.avoidable_through,
            "estimated_cost_usd": self.estimated_cost,
            "risk_factors": self.risk_factors
        }


@dataclass
class CostProjection:
    """Projected healthcare costs."""
    timeframe_days: int
    baseline_cost: float
    avoidable_cost: float
    total_projected: float
    cost_drivers: List[Dict[str, Any]]
    potential_savings: float
    savings_interventions: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "timeframe_days": self.timeframe_days,
            "baseline_cost_usd": round(self.baseline_cost, 2),
            "avoidable_cost_usd": round(self.avoidable_cost, 2),
            "total_projected_usd": round(self.total_projected, 2),
            "cost_drivers": self.cost_drivers,
            "potential_savings_usd": round(self.potential_savings, 2),
            "savings_interventions": self.savings_interventions
        }


@dataclass
class OutcomeReport:
    """Complete outcome and cost analysis."""
    patient_id: Optional[str]
    predictions: List[OutcomePrediction]
    cost_projection: CostProjection
    risk_tier: str  # low, moderate, high, very_high
    summary: str
    recommendations: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "patient_id": self.patient_id,
            "risk_tier": self.risk_tier,
            "predictions": [p.to_dict() for p in self.predictions],
            "cost_projection": self.cost_projection.to_dict(),
            "summary": self.summary,
            "recommendations": self.recommendations
        }


class OutcomePredictor:
    """
    Predicts health outcomes and hospitalization risk.
    
    Based on validated risk models (LACE, HOSPITAL, etc.)
    but simplified for demonstration.
    """
    
    # Average costs by event type (USD)
    EVENT_COSTS = {
        OutcomeCategory.HOSPITALIZATION: 15000,
        OutcomeCategory.ED_VISIT: 2500,
        OutcomeCategory.READMISSION: 18000,
        OutcomeCategory.ADVERSE_EVENT: 8000,
        OutcomeCategory.DISEASE_PROGRESSION: 5000,
    }
    
    # Base rates by condition (30-day)
    CONDITION_BASE_RATES = {
        "heart_failure": {"hospitalization": 0.25, "readmission": 0.20},
        "copd": {"hospitalization": 0.20, "ed_visit": 0.15},
        "diabetes": {"hospitalization": 0.10, "ed_visit": 0.12},
        "hypertension": {"hospitalization": 0.05, "ed_visit": 0.08},
        "ckd": {"hospitalization": 0.18, "ed_visit": 0.10},
        "depression": {"hospitalization": 0.08, "ed_visit": 0.10},
    }
    
    def predict_outcomes(
        self,
        patient_age: float,
        conditions: List[str],
        medications: List[Dict[str, Any]],
        recent_hospitalization: bool = False,
        recent_ed_visit: bool = False,
        adherence_rate: float = 0.8,
        egfr: Optional[float] = None,
        risk_score: Optional[float] = None
    ) -> OutcomeReport:
        """
        Predict health outcomes for a patient.
        
        Args:
            patient_age: Patient age
            conditions: List of conditions
            medications: Current medications
            recent_hospitalization: Hospitalization in last 30 days
            recent_ed_visit: ED visit in last 30 days
            adherence_rate: Medication adherence rate
            egfr: Kidney function
            risk_score: Risk score from simulation (optional)
            
        Returns:
            OutcomeReport with predictions and costs
        """
        predictions = []
        
        # Calculate hospitalization risk
        hosp_risk = self._calculate_hospitalization_risk(
            patient_age, conditions, recent_hospitalization, 
            adherence_rate, egfr, risk_score
        )
        
        predictions.append(OutcomePrediction(
            category=OutcomeCategory.HOSPITALIZATION,
            probability=hosp_risk["probability"],
            timeframe_days=30,
            is_avoidable=hosp_risk["avoidable_fraction"] > 0.3,
            avoidable_through=hosp_risk["intervention"],
            estimated_cost=self.EVENT_COSTS[OutcomeCategory.HOSPITALIZATION] * hosp_risk["probability"],
            risk_factors=hosp_risk["risk_factors"]
        ))
        
        # Calculate ED visit risk
        ed_risk = self._calculate_ed_risk(
            patient_age, conditions, recent_ed_visit, adherence_rate
        )
        
        predictions.append(OutcomePrediction(
            category=OutcomeCategory.ED_VISIT,
            probability=ed_risk["probability"],
            timeframe_days=30,
            is_avoidable=ed_risk["avoidable_fraction"] > 0.3,
            avoidable_through=ed_risk["intervention"],
            estimated_cost=self.EVENT_COSTS[OutcomeCategory.ED_VISIT] * ed_risk["probability"],
            risk_factors=ed_risk["risk_factors"]
        ))
        
        # Calculate adverse event risk
        ae_risk = self._calculate_adverse_event_risk(
            medications, egfr, patient_age, risk_score
        )
        
        if ae_risk["probability"] > 0.05:
            predictions.append(OutcomePrediction(
                category=OutcomeCategory.ADVERSE_EVENT,
                probability=ae_risk["probability"],
                timeframe_days=30,
                is_avoidable=True,
                avoidable_through=ae_risk["intervention"],
                estimated_cost=self.EVENT_COSTS[OutcomeCategory.ADVERSE_EVENT] * ae_risk["probability"],
                risk_factors=ae_risk["risk_factors"]
            ))
        
        # Calculate cost projection
        cost_projection = self._calculate_costs(predictions, patient_age, conditions)
        
        # Determine risk tier
        max_prob = max(p.probability for p in predictions)
        if max_prob >= 0.30:
            risk_tier = "very_high"
        elif max_prob >= 0.20:
            risk_tier = "high"
        elif max_prob >= 0.10:
            risk_tier = "moderate"
        else:
            risk_tier = "low"
        
        # Generate summary and recommendations
        summary = self._generate_summary(predictions, risk_tier, cost_projection)
        recommendations = self._generate_recommendations(predictions, adherence_rate)
        
        return OutcomeReport(
            patient_id=None,
            predictions=predictions,
            cost_projection=cost_projection,
            risk_tier=risk_tier,
            summary=summary,
            recommendations=recommendations
        )
    
    def _calculate_hospitalization_risk(
        self,
        age: float,
        conditions: List[str],
        recent_hosp: bool,
        adherence: float,
        egfr: Optional[float],
        risk_score: Optional[float]
    ) -> Dict[str, Any]:
        """Calculate 30-day hospitalization risk."""
        # Base risk from conditions
        base = 0.05
        for cond in conditions:
            base += self.CONDITION_BASE_RATES.get(cond.lower(), {}).get("hospitalization", 0.02)
        
        risk_factors = []
        
        # Age adjustment
        if age > 75:
            base *= 1.5
            risk_factors.append(f"Age {int(age)} (>75)")
        elif age > 65:
            base *= 1.2
        
        # Recent hospitalization (huge factor)
        if recent_hosp:
            base *= 2.0
            risk_factors.append("Recent hospitalization (<30 days)")
        
        # Adherence impact
        if adherence < 0.7:
            base *= 1.5
            risk_factors.append(f"Low adherence ({adherence:.0%})")
        
        # Kidney function
        if egfr is not None and egfr < 30:
            base *= 1.4
            risk_factors.append(f"Low eGFR ({int(egfr)})")
        
        # Risk score from simulation
        if risk_score is not None and risk_score > 0.5:
            base *= (1 + risk_score * 0.5)
            risk_factors.append(f"Elevated simulation risk ({risk_score:.0%})")
        
        # Clamp
        probability = min(0.8, base)
        
        # Calculate avoidable fraction
        avoidable = 0.3  # Base 30% avoidable
        if adherence < 0.8:
            avoidable += 0.2  # Poor adherence is very avoidable
        if recent_hosp:
            avoidable += 0.15  # Readmissions often avoidable
        
        return {
            "probability": probability,
            "avoidable_fraction": min(0.7, avoidable),
            "intervention": "Care management + adherence support" if adherence < 0.8 else "Close monitoring",
            "risk_factors": risk_factors[:4]
        }
    
    def _calculate_ed_risk(
        self,
        age: float,
        conditions: List[str],
        recent_ed: bool,
        adherence: float
    ) -> Dict[str, Any]:
        """Calculate 30-day ED visit risk."""
        base = 0.08
        risk_factors = []
        
        for cond in conditions:
            base += self.CONDITION_BASE_RATES.get(cond.lower(), {}).get("ed_visit", 0.02)
        
        if recent_ed:
            base *= 1.8
            risk_factors.append("Recent ED visit")
        
        if adherence < 0.7:
            base *= 1.3
            risk_factors.append("Medication non-adherence")
        
        probability = min(0.5, base)
        
        return {
            "probability": probability,
            "avoidable_fraction": 0.4,
            "intervention": "Nurse hotline + symptom education",
            "risk_factors": risk_factors
        }
    
    def _calculate_adverse_event_risk(
        self,
        medications: List[Dict],
        egfr: Optional[float],
        age: float,
        risk_score: Optional[float]
    ) -> Dict[str, Any]:
        """Calculate adverse drug event risk."""
        base = 0.02
        risk_factors = []
        
        # Polypharmacy
        if len(medications) >= 5:
            base += 0.05 * (len(medications) - 4)
            risk_factors.append(f"Polypharmacy ({len(medications)} medications)")
        
        # High-risk drug classes
        high_risk_classes = {"nsaid", "anticoagulant", "opioid", "benzodiazepine"}
        for med in medications:
            if med.get("drug_class", "").lower() in high_risk_classes:
                base += 0.05
                risk_factors.append(f"High-risk medication: {med.get('drug_name')}")
        
        # Renal impairment
        if egfr is not None and egfr < 45:
            base += 0.08
            risk_factors.append("Renal impairment affecting drug clearance")
        
        # Age
        if age > 75:
            base += 0.05
        
        # Simulation risk
        if risk_score is not None and risk_score > 0.6:
            base += risk_score * 0.1
        
        return {
            "probability": min(0.4, base),
            "avoidable_fraction": 0.6,
            "intervention": "Medication review + deprescribing",
            "risk_factors": risk_factors[:3]
        }
    
    def _calculate_costs(
        self,
        predictions: List[OutcomePrediction],
        age: float,
        conditions: List[str]
    ) -> CostProjection:
        """Calculate cost projection."""
        # Baseline chronic care cost (monthly)
        baseline = 500 + len(conditions) * 150
        if age > 75:
            baseline *= 1.3
        
        # Avoidable costs from predictions
        avoidable = 0
        cost_drivers = []
        
        for pred in predictions:
            expected_cost = pred.estimated_cost or 0
            if pred.is_avoidable:
                avoidable += expected_cost * 0.5  # 50% avoidable
            
            if expected_cost > 100:
                cost_drivers.append({
                    "category": pred.category.value,
                    "expected_cost": round(expected_cost, 2),
                    "probability": pred.probability
                })
        
        total = baseline + sum(p.estimated_cost or 0 for p in predictions)
        
        # Savings through interventions
        potential_savings = avoidable * 0.6  # 60% of avoidable can be saved
        
        interventions = []
        if potential_savings > 500:
            interventions.append("Care management program")
        if any(p.category == OutcomeCategory.ADVERSE_EVENT for p in predictions):
            interventions.append("Medication therapy management")
        if any("adherence" in (p.avoidable_through or "").lower() for p in predictions):
            interventions.append("Adherence support program")
        
        return CostProjection(
            timeframe_days=30,
            baseline_cost=baseline,
            avoidable_cost=avoidable,
            total_projected=total,
            cost_drivers=cost_drivers,
            potential_savings=potential_savings,
            savings_interventions=interventions
        )
    
    def _generate_summary(
        self,
        predictions: List[OutcomePrediction],
        risk_tier: str,
        costs: CostProjection
    ) -> str:
        """Generate executive summary."""
        top_risk = max(predictions, key=lambda p: p.probability)
        
        return (
            f"{risk_tier.upper()} RISK: "
            f"{top_risk.probability:.0%} probability of {top_risk.category.value} in 30 days. "
            f"Projected cost: ${costs.total_projected:,.0f}. "
            f"Potential savings: ${costs.potential_savings:,.0f} through intervention."
        )
    
    def _generate_recommendations(
        self,
        predictions: List[OutcomePrediction],
        adherence: float
    ) -> List[str]:
        """Generate actionable recommendations."""
        recs = []
        
        for pred in sorted(predictions, key=lambda p: -p.probability):
            if pred.probability > 0.15 and pred.is_avoidable:
                recs.append(f"Address {pred.category.value} risk: {pred.avoidable_through}")
        
        if adherence < 0.8:
            recs.append("Implement adherence support (reminders, simplification)")
        
        return recs[:3]


class CostLens:
    """
    Wrapper for presenting cost/outcome data.
    
    Different views for different stakeholders.
    """
    
    def __init__(self, outcome_predictor: Optional[OutcomePredictor] = None):
        self.predictor = outcome_predictor or OutcomePredictor()
    
    def payer_view(self, report: OutcomeReport) -> Dict[str, Any]:
        """Format for payers/insurers."""
        return {
            "member_risk_tier": report.risk_tier,
            "projected_30_day_cost": report.cost_projection.total_projected,
            "avoidable_cost_opportunity": report.cost_projection.avoidable_cost,
            "recommended_programs": report.cost_projection.savings_interventions,
            "roi_potential": f"{(report.cost_projection.potential_savings / max(1, report.cost_projection.total_projected)) * 100:.0f}%"
        }
    
    def provider_view(self, report: OutcomeReport) -> Dict[str, Any]:
        """Format for healthcare providers."""
        return {
            "clinical_risk_tier": report.risk_tier,
            "key_risks": [
                {"event": p.category.value, "probability": f"{p.probability:.0%}"}
                for p in sorted(report.predictions, key=lambda x: -x.probability)[:3]
            ],
            "care_gaps": [
                p.avoidable_through for p in report.predictions 
                if p.is_avoidable and p.probability > 0.1
            ],
            "suggested_actions": report.recommendations
        }
    
    def executive_view(self, report: OutcomeReport) -> Dict[str, Any]:
        """Format for executives/investors."""
        return {
            "population_health_signal": report.risk_tier,
            "financial_exposure": f"${report.cost_projection.total_projected:,.0f}",
            "intervention_opportunity": f"${report.cost_projection.potential_savings:,.0f}",
            "summary": report.summary
        }
