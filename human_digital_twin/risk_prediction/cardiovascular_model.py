"""
Cardiovascular Risk Prediction Model.
Based on Framingham Risk Score and ACC/AHA guidelines.
"""
from dataclasses import dataclass
from typing import Dict, List, Any
import numpy as np

from .diabetes_model import RiskResult


class CardiovascularRiskModel:
    """
    Cardiovascular disease risk prediction.
    
    Implements modified Framingham Risk Score with additional factors.
    Predicts 10-year risk of cardiovascular events.
    """
    
    # Framingham-based coefficients (simplified)
    COEFFICIENTS = {
        "male": {
            "age": 0.04826,
            "total_cholesterol": 0.00950,
            "hdl_cholesterol": -0.02610,
            "systolic_bp_treated": 0.01773,
            "systolic_bp_untreated": 0.01130,
            "smoking": 0.52873,
            "diabetes": 0.69154,
        },
        "female": {
            "age": 0.03950,
            "total_cholesterol": 0.00726,
            "hdl_cholesterol": -0.02820,
            "systolic_bp_treated": 0.01510,
            "systolic_bp_untreated": 0.00940,
            "smoking": 0.46573,
            "diabetes": 0.58930,
        }
    }
    
    # Blood pressure categories (ACC/AHA 2017)
    BP_CATEGORIES = {
        "normal": (0, 120, 0, 80),
        "elevated": (120, 130, 0, 80),
        "hypertension_stage1": (130, 140, 80, 90),
        "hypertension_stage2": (140, 180, 90, 120),
        "hypertension_crisis": (180, 300, 120, 200),
    }
    
    def __init__(self):
        self.model_name = "cardiovascular_risk_v1"
        self.model_version = "1.0.0"
    
    def _classify_bp(self, systolic: float, diastolic: float) -> str:
        """Classify blood pressure into categories."""
        if systolic >= 180 or diastolic >= 120:
            return "hypertension_crisis"
        elif systolic >= 140 or diastolic >= 90:
            return "hypertension_stage2"
        elif systolic >= 130 or diastolic >= 80:
            return "hypertension_stage1"
        elif systolic >= 120:
            return "elevated"
        else:
            return "normal"
    
    def predict(self, patient_data: Dict[str, Any]) -> RiskResult:
        """
        Predict 10-year cardiovascular disease risk.
        
        Args:
            patient_data: Dict containing:
                - age: int
                - gender: str ('male' or 'female')
                - systolic_bp: float
                - diastolic_bp: float (optional)
                - total_cholesterol: float (optional)
                - hdl_cholesterol: float (optional)
                - is_smoker: bool
                - has_diabetes: bool
                - on_bp_medication: bool
        
        Returns:
            RiskResult with 10-year CVD probability
        """
        factors = []
        recommendations = []
        
        age = patient_data.get("age", 50)
        gender = patient_data.get("gender", "male").lower()
        if gender not in ["male", "female"]:
            gender = "male"
        
        coeff = self.COEFFICIENTS[gender]
        
        # Start with age-based baseline
        score = age * coeff["age"]
        
        # Blood pressure analysis
        systolic = patient_data.get("systolic_bp") or patient_data.get("bp_systolic")
        diastolic = patient_data.get("diastolic_bp") or patient_data.get("bp_diastolic")
        
        if systolic:
            bp_category = self._classify_bp(systolic, diastolic or 80)
            on_bp_meds = patient_data.get("on_bp_medication", False)
            
            if on_bp_meds:
                score += systolic * coeff["systolic_bp_treated"] / 100
            else:
                score += systolic * coeff["systolic_bp_untreated"] / 100
            
            if bp_category in ["hypertension_stage2", "hypertension_crisis"]:
                factors.append({
                    "factor": "Blood Pressure",
                    "value": f"{systolic}/{diastolic}" if diastolic else f"{systolic}/--",
                    "impact": "critical" if bp_category == "hypertension_crisis" else "high",
                    "description": f"Stage 2 hypertension significantly increases CVD risk"
                })
                recommendations.append("Blood pressure management is critical")
                recommendations.append("Consider cardiology consultation")
            elif bp_category == "hypertension_stage1":
                factors.append({
                    "factor": "Blood Pressure",
                    "value": f"{systolic}/{diastolic}" if diastolic else f"{systolic}/--",
                    "impact": "moderate",
                    "description": "Stage 1 hypertension increases CVD risk"
                })
                recommendations.append("Lifestyle modifications for blood pressure control")
        
        # Cholesterol
        labs = patient_data.get("labs", {})
        total_chol = labs.get("total cholesterol") or patient_data.get("total_cholesterol")
        hdl = labs.get("hdl cholesterol") or labs.get("hdl") or patient_data.get("hdl_cholesterol")
        ldl = labs.get("ldl cholesterol") or labs.get("ldl")
        
        if total_chol:
            score += total_chol * coeff["total_cholesterol"] / 100
            if total_chol > 240:
                factors.append({
                    "factor": "Total Cholesterol",
                    "value": total_chol,
                    "impact": "high",
                    "description": "High total cholesterol (>240 mg/dL)"
                })
                recommendations.append("Consider statin therapy evaluation")
        
        if hdl:
            score += hdl * coeff["hdl_cholesterol"] / 10
            if hdl < 40:
                factors.append({
                    "factor": "HDL Cholesterol",
                    "value": hdl,
                    "impact": "high",
                    "description": "Low HDL cholesterol increases risk"
                })
                recommendations.append("Increase physical activity to raise HDL")
        
        if ldl and ldl > 160:
            factors.append({
                "factor": "LDL Cholesterol",
                "value": ldl,
                "impact": "high",
                "description": "High LDL cholesterol (>160 mg/dL)"
            })
        
        # Smoking
        if patient_data.get("is_smoker"):
            score += coeff["smoking"]
            factors.append({
                "factor": "Smoking",
                "value": "Current smoker",
                "impact": "high",
                "description": "Smoking doubles cardiovascular disease risk"
            })
            recommendations.insert(0, "Smoking cessation is the highest priority intervention")
        
        # Diabetes
        if patient_data.get("has_diabetes"):
            score += coeff["diabetes"]
            factors.append({
                "factor": "Diabetes",
                "value": "Present",
                "impact": "high",
                "description": "Diabetes significantly increases CVD risk"
            })
        
        # Calculate 10-year probability
        probability = 1 - np.exp(-np.exp(score - 5.0))  # Adjusted baseline
        probability = min(max(probability, 0.01), 0.99)
        
        # Determine risk level based on ACC/AHA guidelines
        if probability < 0.05:
            risk_level = "low"
        elif probability < 0.075:
            risk_level = "moderate"  # Borderline
        elif probability < 0.20:
            risk_level = "high"  # Intermediate
        else:
            risk_level = "critical"  # High
        
        # Add general recommendations if none specific
        if not recommendations:
            recommendations = [
                "Heart-healthy diet (Mediterranean or DASH)",
                "Regular aerobic exercise (150 min/week moderate intensity)",
                "Annual lipid panel screening"
            ]
        
        return RiskResult(
            risk_type="cardiovascular",
            risk_level=risk_level,
            probability=round(probability, 4),
            factors=factors,
            recommendations=recommendations[:5]
        )
