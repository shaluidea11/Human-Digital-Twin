"""
Confidence Engine.

Calculates prediction confidence and data completeness.
All outputs are investor-readable and explainable.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Any, Optional, Tuple
from enum import Enum
from datetime import datetime


class ConfidenceLevel(str, Enum):
    """Confidence level categories."""
    HIGH = "high"        # 80-100%
    MEDIUM = "medium"    # 50-80%
    LOW = "low"          # 20-50%
    VERY_LOW = "very_low"  # 0-20%


@dataclass
class DataField:
    """Single data field with completeness info."""
    name: str
    required: bool
    present: bool
    quality: float = 1.0  # 0-1 quality score
    source: Optional[str] = None


@dataclass
class DataCompletenessScore:
    """Data completeness assessment."""
    total_fields: int
    present_fields: int
    required_fields: int
    required_present: int
    completeness_percent: float
    quality_adjusted_score: float
    missing_fields: List[str]
    recommendations: List[str]
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "completeness": {
                "total_fields": self.total_fields,
                "present_fields": self.present_fields,
                "required_present": f"{self.required_present}/{self.required_fields}",
                "percent": round(self.completeness_percent, 1)
            },
            "quality_adjusted_score": round(self.quality_adjusted_score, 1),
            "missing_fields": self.missing_fields[:5],  # Top 5
            "recommendations": self.recommendations[:3]
        }


@dataclass
class PredictionConfidence:
    """Complete confidence assessment for a prediction."""
    confidence_percent: float
    confidence_level: ConfidenceLevel
    data_completeness: DataCompletenessScore
    
    # Contributing factors
    model_confidence: float
    data_confidence: float
    temporal_confidence: float  # How recent is the data?
    
    # Explanations
    confidence_factors: List[str]
    uncertainty_sources: List[str]
    investor_tooltip: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "confidence": {
                "percent": round(self.confidence_percent, 1),
                "level": self.confidence_level.value,
                "tooltip": self.investor_tooltip
            },
            "factors": {
                "model_confidence": round(self.model_confidence, 1),
                "data_confidence": round(self.data_confidence, 1),
                "temporal_confidence": round(self.temporal_confidence, 1)
            },
            "data_completeness": self.data_completeness.to_dict(),
            "confidence_factors": self.confidence_factors,
            "uncertainty_sources": self.uncertainty_sources
        }


class ConfidenceEngine:
    """
    Calculates prediction confidence with full explainability.
    
    Confidence is derived from:
    - Data completeness
    - Data recency
    - Model applicability
    """
    
    # Required fields for full confidence
    REQUIRED_PATIENT_FIELDS = [
        "age", "sex", "weight", "medications", 
        "conditions", "allergies"
    ]
    
    # Optional but valuable fields
    OPTIONAL_PATIENT_FIELDS = [
        "height", "smoking_status", "alcohol_use",
        "lab_results", "vital_signs", "family_history",
        "egfr", "liver_function"
    ]
    
    def __init__(self):
        self.model_base_confidence = 0.75  # Model's intrinsic confidence
    
    def calculate_data_completeness(
        self,
        patient_data: Dict[str, Any]
    ) -> DataCompletenessScore:
        """Calculate data completeness score."""
        fields = []
        
        # Check required fields
        for fname in self.REQUIRED_PATIENT_FIELDS:
            present = fname in patient_data and patient_data[fname] is not None
            fields.append(DataField(name=fname, required=True, present=present))
        
        # Check optional fields
        for fname in self.OPTIONAL_PATIENT_FIELDS:
            present = fname in patient_data and patient_data[fname] is not None
            fields.append(DataField(name=fname, required=False, present=present))
        
        # Calculate scores
        total = len(fields)
        present = sum(1 for f in fields if f.present)
        required = sum(1 for f in fields if f.required)
        required_present = sum(1 for f in fields if f.required and f.present)
        
        completeness = (present / total) * 100 if total > 0 else 0
        
        # Quality adjustment (penalize missing required fields)
        quality_penalty = (required - required_present) * 10
        quality_adjusted = max(0, completeness - quality_penalty)
        
        # Missing fields and recommendations
        missing = [f.name for f in fields if not f.present]
        recommendations = []
        
        missing_required = [f.name for f in fields if f.required and not f.present]
        if missing_required:
            recommendations.append(f"Add missing required fields: {', '.join(missing_required)}")
        
        if "lab_results" not in patient_data:
            recommendations.append("Add recent lab results for better predictions")
        
        if completeness < 50:
            recommendations.append("Data completeness is low - predictions may be unreliable")
        
        return DataCompletenessScore(
            total_fields=total,
            present_fields=present,
            required_fields=required,
            required_present=required_present,
            completeness_percent=completeness,
            quality_adjusted_score=quality_adjusted,
            missing_fields=missing,
            recommendations=recommendations
        )
    
    def calculate_temporal_confidence(
        self,
        data_timestamp: Optional[datetime] = None,
        max_age_hours: int = 72
    ) -> Tuple[float, str]:
        """
        Calculate confidence based on data recency.
        
        Returns (confidence_factor, explanation)
        """
        if data_timestamp is None:
            return 0.7, "Data timestamp unknown - assuming moderately recent"
        
        age = datetime.utcnow() - data_timestamp
        age_hours = age.total_seconds() / 3600
        
        if age_hours <= 24:
            return 1.0, "Data is recent (within 24 hours)"
        elif age_hours <= 72:
            decay = 1.0 - (age_hours - 24) / 48 * 0.2
            return decay, f"Data is {int(age_hours)} hours old - slight confidence reduction"
        elif age_hours <= 168:  # 1 week
            decay = 0.8 - (age_hours - 72) / 96 * 0.3
            return decay, f"Data is {int(age_hours/24)} days old - confidence reduced"
        else:
            return 0.4, "Data is stale - recommend updating patient information"
    
    def calculate_confidence(
        self,
        patient_data: Dict[str, Any],
        prediction_type: str = "risk",
        data_timestamp: Optional[datetime] = None
    ) -> PredictionConfidence:
        """
        Calculate full prediction confidence.
        
        Returns investor-readable confidence assessment.
        """
        # Data completeness
        completeness = self.calculate_data_completeness(patient_data)
        data_confidence = completeness.quality_adjusted_score
        
        # Temporal confidence
        temporal_conf, temporal_explanation = self.calculate_temporal_confidence(data_timestamp)
        temporal_confidence = temporal_conf * 100
        
        # Model confidence (based on prediction type)
        model_confidence = self._get_model_confidence(prediction_type, patient_data)
        
        # Combined confidence (weighted average)
        weights = {"data": 0.4, "model": 0.35, "temporal": 0.25}
        combined = (
            data_confidence * weights["data"] +
            model_confidence * weights["model"] +
            temporal_confidence * weights["temporal"]
        )
        
        # Determine confidence level
        if combined >= 80:
            level = ConfidenceLevel.HIGH
        elif combined >= 50:
            level = ConfidenceLevel.MEDIUM
        elif combined >= 20:
            level = ConfidenceLevel.LOW
        else:
            level = ConfidenceLevel.VERY_LOW
        
        # Build explanations
        confidence_factors = []
        uncertainty_sources = []
        
        if data_confidence >= 70:
            confidence_factors.append("Complete patient data available")
        else:
            uncertainty_sources.append(f"Data {100-data_confidence:.0f}% incomplete")
        
        if temporal_confidence >= 80:
            confidence_factors.append("Recent data")
        else:
            uncertainty_sources.append(temporal_explanation)
        
        if model_confidence >= 70:
            confidence_factors.append("Prediction type well-supported")
        else:
            uncertainty_sources.append("Limited validation for this prediction type")
        
        # Investor tooltip
        tooltip = self._generate_investor_tooltip(combined, level, completeness)
        
        return PredictionConfidence(
            confidence_percent=combined,
            confidence_level=level,
            data_completeness=completeness,
            model_confidence=model_confidence,
            data_confidence=data_confidence,
            temporal_confidence=temporal_confidence,
            confidence_factors=confidence_factors,
            uncertainty_sources=uncertainty_sources,
            investor_tooltip=tooltip
        )
    
    def _get_model_confidence(
        self,
        prediction_type: str,
        patient_data: Dict[str, Any]
    ) -> float:
        """Get model confidence for prediction type."""
        # Different prediction types have different base confidence
        type_confidence = {
            "interaction_detection": 85,  # Well-validated
            "risk_score": 75,
            "simulation": 70,
            "hospitalization": 65,
            "adherence": 60
        }
        
        base = type_confidence.get(prediction_type, 70)
        
        # Adjust based on patient complexity
        num_meds = len(patient_data.get("medications", []))
        if num_meds > 10:
            base -= 10  # More complex = less confident
        
        return max(40, min(95, base))
    
    def _generate_investor_tooltip(
        self,
        confidence: float,
        level: ConfidenceLevel,
        completeness: DataCompletenessScore
    ) -> str:
        """Generate investor-friendly tooltip."""
        if level == ConfidenceLevel.HIGH:
            return f"High confidence ({confidence:.0f}%): Complete data with validated model"
        elif level == ConfidenceLevel.MEDIUM:
            return f"Medium confidence ({confidence:.0f}%): Partial data or edge case"
        elif level == ConfidenceLevel.LOW:
            if completeness.completeness_percent < 50:
                return f"Low confidence ({confidence:.0f}%): Insufficient patient data"
            return f"Low confidence ({confidence:.0f}%): Prediction reliability limited"
        else:
            return f"Very low confidence ({confidence:.0f}%): Results may be unreliable"


# Global instance
confidence_engine = ConfidenceEngine()
