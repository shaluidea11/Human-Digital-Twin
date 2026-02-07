"""
Confidence & Uncertainty Engine.

Every prediction includes:
- Confidence percentage (0-100%)
- Data completeness score
- Uncertainty sources

Honest AI builds trust.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import math


class UncertaintySource(str, Enum):
    """Sources of uncertainty in predictions."""
    MISSING_DATA = "missing_data"
    STALE_DATA = "stale_data"
    EXTRAPOLATION = "extrapolation"
    MODEL_LIMITATION = "model_limitation"
    RARE_CONDITION = "rare_condition"
    DRUG_INTERACTION_UNKNOWN = "drug_interaction_unknown"
    PATIENT_VARIABILITY = "patient_variability"


@dataclass
class DataField:
    """Represents a data field for completeness scoring."""
    name: str
    category: str  # demographics, vitals, labs, medications, history
    weight: float = 1.0  # Importance weight
    recency_hours: Optional[float] = None  # How old the data is
    is_present: bool = False
    value: Optional[Any] = None


@dataclass
class CompletenessScore:
    """Data completeness assessment."""
    overall_percent: float
    category_scores: Dict[str, float]
    missing_critical: List[str]
    missing_optional: List[str]
    stale_data: List[str]
    recommendations: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_percent": round(self.overall_percent, 1),
            "category_scores": {k: round(v, 1) for k, v in self.category_scores.items()},
            "missing_critical": self.missing_critical,
            "missing_optional": self.missing_optional,
            "stale_data": self.stale_data,
            "recommendations": self.recommendations
        }


@dataclass
class ConfidenceReport:
    """Complete confidence assessment for a prediction."""
    confidence_percent: float
    confidence_level: str  # high, medium, low, very_low
    data_completeness: CompletenessScore
    uncertainty_sources: List[Dict[str, Any]]
    interpretation: str
    caveats: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "confidence_percent": round(self.confidence_percent, 1),
            "confidence_level": self.confidence_level,
            "data_completeness": self.data_completeness.to_dict(),
            "uncertainty_sources": self.uncertainty_sources,
            "interpretation": self.interpretation,
            "caveats": self.caveats
        }


class DataCompletenessScorer:
    """
    Calculates data completeness scores.
    
    Critical data gaps reduce confidence significantly.
    """
    
    # Required fields by category with weights
    REQUIRED_FIELDS = {
        "demographics": [
            ("age", 1.0, True),  # (name, weight, is_critical)
            ("sex", 0.8, True),
            ("weight", 0.7, False),
            ("height", 0.5, False),
        ],
        "vitals": [
            ("bp_systolic", 1.0, True),
            ("bp_diastolic", 0.9, True),
            ("heart_rate", 0.9, True),
            ("temperature", 0.5, False),
            ("respiratory_rate", 0.5, False),
            ("oxygen_saturation", 0.6, False),
        ],
        "labs": [
            ("egfr", 1.0, True),
            ("potassium", 0.9, True),
            ("sodium", 0.7, False),
            ("glucose", 0.8, False),
            ("hemoglobin", 0.6, False),
            ("creatinine", 0.8, True),
        ],
        "medications": [
            ("current_medications", 1.0, True),
            ("medication_doses", 0.9, True),
            ("medication_frequency", 0.8, True),
        ],
        "history": [
            ("conditions", 1.0, True),
            ("allergies", 0.9, True),
            ("past_medications", 0.5, False),
            ("family_history", 0.3, False),
        ]
    }
    
    # Staleness thresholds (hours)
    STALENESS_THRESHOLDS = {
        "vitals": 24,  # Vitals older than 24h are stale
        "labs": 168,   # Labs older than 7 days are stale
        "demographics": 8760,  # Demographics: 1 year
        "medications": 72,  # Medications: 3 days
        "history": 8760,  # History: 1 year
    }
    
    def calculate_completeness(
        self,
        patient_data: Dict[str, Any],
        data_timestamps: Optional[Dict[str, float]] = None
    ) -> CompletenessScore:
        """
        Calculate data completeness score.
        
        Args:
            patient_data: Available patient data
            data_timestamps: Optional timestamps for staleness check (hours ago)
            
        Returns:
            CompletenessScore with detailed breakdown
        """
        category_scores = {}
        missing_critical = []
        missing_optional = []
        stale_data = []
        
        timestamps = data_timestamps or {}
        
        for category, fields in self.REQUIRED_FIELDS.items():
            category_weight_sum = 0
            category_present_weight = 0
            
            for field_name, weight, is_critical in fields:
                category_weight_sum += weight
                
                # Check if field is present
                field_value = self._get_nested_value(patient_data, field_name)
                is_present = field_value is not None
                
                if is_present:
                    # Check staleness
                    hours_ago = timestamps.get(field_name, 0)
                    threshold = self.STALENESS_THRESHOLDS.get(category, 168)
                    
                    if hours_ago > threshold:
                        stale_data.append(f"{field_name} ({int(hours_ago/24)} days old)")
                        # Stale data counts as partial
                        staleness_factor = max(0.3, 1 - (hours_ago - threshold) / threshold)
                        category_present_weight += weight * staleness_factor
                    else:
                        category_present_weight += weight
                else:
                    if is_critical:
                        missing_critical.append(field_name)
                    else:
                        missing_optional.append(field_name)
            
            # Calculate category score
            if category_weight_sum > 0:
                category_scores[category] = (category_present_weight / category_weight_sum) * 100
            else:
                category_scores[category] = 100
        
        # Overall score (weighted average of categories)
        category_weights = {
            "demographics": 0.15,
            "vitals": 0.25,
            "labs": 0.25,
            "medications": 0.25,
            "history": 0.10
        }
        
        overall = sum(
            category_scores.get(cat, 0) * weight
            for cat, weight in category_weights.items()
        )
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            missing_critical, missing_optional, stale_data
        )
        
        return CompletenessScore(
            overall_percent=overall,
            category_scores=category_scores,
            missing_critical=missing_critical,
            missing_optional=missing_optional,
            stale_data=stale_data,
            recommendations=recommendations
        )
    
    def _get_nested_value(self, data: Dict, key: str) -> Any:
        """Get value from nested dict using dot notation or flat key."""
        if key in data:
            return data[key]
        
        # Try nested access
        parts = key.split(".")
        current = data
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return None
        return current
    
    def _generate_recommendations(
        self,
        missing_critical: List[str],
        missing_optional: List[str],
        stale_data: List[str]
    ) -> List[str]:
        """Generate actionable recommendations."""
        recommendations = []
        
        if missing_critical:
            recommendations.append(
                f"⚠️ CRITICAL: Collect {', '.join(missing_critical[:3])} for reliable predictions"
            )
        
        if stale_data:
            recommendations.append(
                f"📅 UPDATE: Refresh {', '.join(stale_data[:2])} for current accuracy"
            )
        
        if len(missing_optional) > 3:
            recommendations.append(
                f"💡 OPTIONAL: {len(missing_optional)} additional fields would improve precision"
            )
        
        if not recommendations:
            recommendations.append("✅ Data completeness is good for reliable predictions")
        
        return recommendations


class ConfidenceCalculator:
    """
    Calculates confidence scores for predictions.
    
    Combines:
    - Data completeness
    - Model certainty
    - Historical validation (if available)
    """
    
    def __init__(self):
        self.completeness_scorer = DataCompletenessScorer()
    
    def calculate_confidence(
        self,
        patient_data: Dict[str, Any],
        prediction_type: str,
        model_uncertainty: Optional[float] = None,
        extrapolation_distance: Optional[float] = None,
        rare_factors: Optional[List[str]] = None,
        data_timestamps: Optional[Dict[str, float]] = None
    ) -> ConfidenceReport:
        """
        Calculate comprehensive confidence score.
        
        Args:
            patient_data: Available patient data
            prediction_type: Type of prediction (risk, simulation, interaction)
            model_uncertainty: Model's own uncertainty estimate (0-1)
            extrapolation_distance: How far outside training data (0-1)
            rare_factors: List of rare conditions/factors
            data_timestamps: Timestamps for staleness check
            
        Returns:
            ConfidenceReport with full breakdown
        """
        # Calculate data completeness
        completeness = self.completeness_scorer.calculate_completeness(
            patient_data, data_timestamps
        )
        
        # Start with completeness-based confidence
        base_confidence = completeness.overall_percent
        
        # Track uncertainty sources
        uncertainty_sources = []
        
        # Penalize for missing critical data
        if completeness.missing_critical:
            penalty = len(completeness.missing_critical) * 10
            base_confidence -= penalty
            uncertainty_sources.append({
                "source": UncertaintySource.MISSING_DATA.value,
                "impact": -penalty,
                "details": f"Missing critical: {', '.join(completeness.missing_critical)}"
            })
        
        # Penalize for stale data
        if completeness.stale_data:
            penalty = len(completeness.stale_data) * 5
            base_confidence -= penalty
            uncertainty_sources.append({
                "source": UncertaintySource.STALE_DATA.value,
                "impact": -penalty,
                "details": f"Stale: {', '.join(completeness.stale_data)}"
            })
        
        # Apply model uncertainty if provided
        if model_uncertainty is not None:
            penalty = model_uncertainty * 20
            base_confidence -= penalty
            uncertainty_sources.append({
                "source": UncertaintySource.MODEL_LIMITATION.value,
                "impact": -penalty,
                "details": f"Model uncertainty: {model_uncertainty:.0%}"
            })
        
        # Apply extrapolation penalty
        if extrapolation_distance is not None and extrapolation_distance > 0:
            penalty = extrapolation_distance * 30
            base_confidence -= penalty
            uncertainty_sources.append({
                "source": UncertaintySource.EXTRAPOLATION.value,
                "impact": -penalty,
                "details": f"Extrapolation: {extrapolation_distance:.0%} outside typical range"
            })
        
        # Apply rare factors penalty
        if rare_factors:
            penalty = len(rare_factors) * 8
            base_confidence -= penalty
            uncertainty_sources.append({
                "source": UncertaintySource.RARE_CONDITION.value,
                "impact": -penalty,
                "details": f"Rare factors: {', '.join(rare_factors)}"
            })
        
        # Clamp confidence
        final_confidence = max(5, min(100, base_confidence))
        
        # Determine confidence level
        if final_confidence >= 80:
            level = "high"
        elif final_confidence >= 60:
            level = "medium"
        elif final_confidence >= 40:
            level = "low"
        else:
            level = "very_low"
        
        # Generate interpretation
        interpretation = self._generate_interpretation(
            final_confidence, level, prediction_type, uncertainty_sources
        )
        
        # Generate caveats
        caveats = self._generate_caveats(level, uncertainty_sources, prediction_type)
        
        return ConfidenceReport(
            confidence_percent=final_confidence,
            confidence_level=level,
            data_completeness=completeness,
            uncertainty_sources=uncertainty_sources,
            interpretation=interpretation,
            caveats=caveats
        )
    
    def _generate_interpretation(
        self,
        confidence: float,
        level: str,
        prediction_type: str,
        sources: List[Dict]
    ) -> str:
        """Generate human-readable interpretation."""
        if level == "high":
            return (
                f"High confidence ({confidence:.0f}%) in this {prediction_type}. "
                f"Data quality is good and prediction is within validated range."
            )
        elif level == "medium":
            main_issue = sources[0]["source"] if sources else "data gaps"
            return (
                f"Medium confidence ({confidence:.0f}%). "
                f"Primary uncertainty: {main_issue}. "
                f"Results are useful but should be validated clinically."
            )
        elif level == "low":
            return (
                f"Low confidence ({confidence:.0f}%). "
                f"Multiple uncertainty sources present. "
                f"Use as directional guidance only, not for clinical decisions."
            )
        else:
            return (
                f"Very low confidence ({confidence:.0f}%). "
                f"Significant data gaps or extrapolation. "
                f"Prediction reliability is limited."
            )
    
    def _generate_caveats(
        self,
        level: str,
        sources: List[Dict],
        prediction_type: str
    ) -> List[str]:
        """Generate appropriate caveats."""
        caveats = []
        
        if level in ["low", "very_low"]:
            caveats.append("This prediction has significant uncertainty")
        
        for source in sources:
            if source["source"] == UncertaintySource.MISSING_DATA.value:
                caveats.append("Missing data may affect accuracy")
            elif source["source"] == UncertaintySource.EXTRAPOLATION.value:
                caveats.append("Patient profile is outside typical range")
            elif source["source"] == UncertaintySource.RARE_CONDITION.value:
                caveats.append("Rare conditions may not be well-modeled")
        
        if prediction_type == "simulation":
            caveats.append("Simulations assume typical drug response patterns")
        
        return caveats[:3]  # Limit to 3 caveats


def attach_confidence(
    prediction: Dict[str, Any],
    patient_data: Dict[str, Any],
    prediction_type: str = "risk",
    **kwargs
) -> Dict[str, Any]:
    """
    Convenience function to attach confidence to any prediction.
    
    Args:
        prediction: The prediction/result dictionary
        patient_data: Available patient data
        prediction_type: Type of prediction
        **kwargs: Additional arguments for ConfidenceCalculator
        
    Returns:
        Prediction with 'confidence' field added
    """
    calculator = ConfidenceCalculator()
    confidence = calculator.calculate_confidence(
        patient_data=patient_data,
        prediction_type=prediction_type,
        **kwargs
    )
    
    prediction["confidence"] = confidence.to_dict()
    return prediction
