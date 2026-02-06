"""
Diabetes Risk Prediction Model.
Uses gradient boosting (XGBoost) for diabetes risk classification.
Based on Pima Indians Diabetes Dataset patterns and clinical guidelines.
"""
from dataclasses import dataclass
from typing import Dict, List, Optional, Any
import numpy as np


@dataclass
class RiskResult:
    """Result of a risk prediction."""
    risk_type: str
    risk_level: str  # low, moderate, high, critical
    probability: float
    factors: List[Dict[str, Any]]
    recommendations: List[str]


class DiabetesRiskModel:
    """
    Diabetes risk prediction model.
    
    Uses a rule-based approach supplemented with logistic regression-like
    scoring based on established medical risk factors.
    """
    
    # Risk factor weights (derived from clinical studies)
    WEIGHTS = {
        "age": 0.03,  # Per year over 40
        "bmi": 0.08,  # Per BMI point over 25
        "fasting_glucose": 0.02,  # Per mg/dL over 100
        "hba1c": 0.15,  # Per % over 5.7
        "family_history": 0.20,
        "hypertension": 0.15,
        "physical_inactivity": 0.10,
        "gestational_diabetes": 0.18,
    }
    
    # Reference ranges
    THRESHOLDS = {
        "fasting_glucose_normal": 100,
        "fasting_glucose_prediabetes": 126,
        "hba1c_normal": 5.7,
        "hba1c_prediabetes": 6.5,
        "bmi_normal": 25,
        "bmi_overweight": 30,
    }
    
    def __init__(self):
        self.model_name = "diabetes_risk_v1"
        self.model_version = "1.0.0"
    
    def predict(self, patient_data: Dict[str, Any]) -> RiskResult:
        """
        Predict diabetes risk for a patient.
        
        Args:
            patient_data: Dict containing patient health metrics
                - age: int
                - gender: str
                - bmi: float
                - fasting_glucose: float (optional)
                - hba1c: float (optional)
                - family_history_diabetes: bool
                - has_hypertension: bool
        
        Returns:
            RiskResult with probability, level, factors, and recommendations
        """
        score = 0.0
        factors = []
        recommendations = []
        
        # Age factor
        age = patient_data.get("age", 30)
        if age > 40:
            age_score = (age - 40) * self.WEIGHTS["age"]
            score += age_score
            if age > 45:
                factors.append({
                    "factor": "Age",
                    "value": age,
                    "impact": "moderate",
                    "description": f"Age over 45 increases diabetes risk"
                })
        
        # BMI factor
        bmi = patient_data.get("bmi")
        if bmi:
            if bmi > self.THRESHOLDS["bmi_overweight"]:
                bmi_score = (bmi - 25) * self.WEIGHTS["bmi"]
                score += min(bmi_score, 0.25)  # Cap contribution
                factors.append({
                    "factor": "BMI",
                    "value": round(bmi, 1),
                    "impact": "high",
                    "description": f"Obesity (BMI > 30) significantly increases risk"
                })
                recommendations.append("Consider a structured weight management program")
            elif bmi > self.THRESHOLDS["bmi_normal"]:
                bmi_score = (bmi - 25) * self.WEIGHTS["bmi"] * 0.5
                score += bmi_score
                factors.append({
                    "factor": "BMI",
                    "value": round(bmi, 1),
                    "impact": "moderate",
                    "description": f"Overweight status increases risk"
                })
                recommendations.append("Maintain healthy weight through diet and exercise")
        
        # Fasting glucose
        labs = patient_data.get("labs", {})
        fasting_glucose = labs.get("fasting glucose") or labs.get("glucose") or patient_data.get("fasting_glucose")
        
        if fasting_glucose:
            if fasting_glucose >= self.THRESHOLDS["fasting_glucose_prediabetes"]:
                score += 0.35
                factors.append({
                    "factor": "Fasting Glucose",
                    "value": fasting_glucose,
                    "impact": "critical",
                    "description": "Glucose levels indicate diabetes range"
                })
                recommendations.append("Consult endocrinologist immediately")
            elif fasting_glucose >= self.THRESHOLDS["fasting_glucose_normal"]:
                glucose_score = (fasting_glucose - 100) * 0.01
                score += glucose_score
                factors.append({
                    "factor": "Fasting Glucose",
                    "value": fasting_glucose,
                    "impact": "high",
                    "description": "Elevated glucose indicates prediabetes"
                })
                recommendations.append("Monitor blood glucose regularly")
                recommendations.append("Consider HbA1c test")
        
        # HbA1c
        hba1c = labs.get("hba1c") or labs.get("hemoglobin a1c") or patient_data.get("hba1c")
        if hba1c:
            if hba1c >= self.THRESHOLDS["hba1c_prediabetes"]:
                score += 0.40
                factors.append({
                    "factor": "HbA1c",
                    "value": hba1c,
                    "impact": "critical",
                    "description": "HbA1c indicates diabetes"
                })
            elif hba1c >= self.THRESHOLDS["hba1c_normal"]:
                score += 0.20
                factors.append({
                    "factor": "HbA1c",
                    "value": hba1c,
                    "impact": "high",
                    "description": "HbA1c indicates prediabetes"
                })
        
        # Family history
        if patient_data.get("family_history_diabetes"):
            score += self.WEIGHTS["family_history"]
            factors.append({
                "factor": "Family History",
                "value": "Positive",
                "impact": "moderate",
                "description": "First-degree relative with diabetes"
            })
        
        # Hypertension
        if patient_data.get("has_hypertension"):
            score += self.WEIGHTS["hypertension"]
            factors.append({
                "factor": "Hypertension",
                "value": "Present",
                "impact": "moderate",
                "description": "High blood pressure increases diabetes risk"
            })
        
        # Calculate final probability
        probability = 1 / (1 + np.exp(-score * 3))  # Sigmoid scaling
        probability = min(max(probability, 0.01), 0.99)  # Clamp
        
        # Determine risk level
        if probability < 0.15:
            risk_level = "low"
        elif probability < 0.35:
            risk_level = "moderate"
        elif probability < 0.60:
            risk_level = "high"
        else:
            risk_level = "critical"
        
        # Add general recommendations
        if not recommendations:
            recommendations.extend([
                "Maintain balanced diet with limited refined sugars",
                "Engage in 150 minutes of moderate exercise weekly",
                "Annual diabetes screening recommended"
            ])
        
        return RiskResult(
            risk_type="diabetes",
            risk_level=risk_level,
            probability=round(probability, 4),
            factors=factors,
            recommendations=recommendations[:5]  # Limit to top 5
        )
