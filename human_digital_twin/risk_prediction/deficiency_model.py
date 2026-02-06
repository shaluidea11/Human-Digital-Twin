"""
Vitamin and Mineral Deficiency Risk Model.
Detects potential nutrient deficiencies based on labs and symptoms.
"""
from typing import Dict, List, Any
from dataclasses import dataclass

from .diabetes_model import RiskResult


@dataclass
class DeficiencyInfo:
    """Information about a nutrient deficiency."""
    nutrient: str
    lab_markers: List[str]
    normal_range: tuple
    symptoms: List[str]
    risk_factors: List[str]
    recommendations: List[str]


class DeficiencyRiskModel:
    """
    Vitamin and mineral deficiency risk prediction.
    
    Analyzes lab values and patient characteristics to identify
    potential nutrient deficiencies.
    """
    
    DEFICIENCIES = {
        "vitamin_d": DeficiencyInfo(
            nutrient="Vitamin D",
            lab_markers=["vitamin d", "25-hydroxyvitamin d", "25(oh)d"],
            normal_range=(30, 100),  # ng/mL
            symptoms=["fatigue", "bone pain", "muscle weakness", "depression"],
            risk_factors=["limited sun exposure", "dark skin", "obesity", "elderly"],
            recommendations=[
                "Vitamin D3 supplementation (1000-4000 IU daily based on levels)",
                "15-20 minutes of sun exposure daily",
                "Include vitamin D rich foods (fatty fish, fortified dairy)"
            ]
        ),
        "vitamin_b12": DeficiencyInfo(
            nutrient="Vitamin B12",
            lab_markers=["vitamin b12", "b12", "cobalamin"],
            normal_range=(200, 900),  # pg/mL
            symptoms=["fatigue", "numbness", "memory issues", "weakness"],
            risk_factors=["vegetarian/vegan diet", "elderly", "metformin use", "pernicious anemia"],
            recommendations=[
                "B12 supplementation (1000 mcg daily if deficient)",
                "Include B12 rich foods (meat, fish, dairy, fortified cereals)",
                "Consider methylcobalamin form for better absorption"
            ]
        ),
        "iron": DeficiencyInfo(
            nutrient="Iron",
            lab_markers=["iron", "ferritin", "serum iron"],
            normal_range=(12, 150),  # ng/mL for ferritin
            symptoms=["fatigue", "pallor", "shortness of breath", "brittle nails"],
            risk_factors=["heavy menstruation", "vegetarian diet", "GI conditions"],
            recommendations=[
                "Iron supplementation with vitamin C for absorption",
                "Include iron-rich foods (red meat, spinach, legumes)",
                "Avoid calcium and tea with iron-rich meals"
            ]
        ),
        "folate": DeficiencyInfo(
            nutrient="Folate (Vitamin B9)",
            lab_markers=["folate", "folic acid", "serum folate"],
            normal_range=(2.7, 17),  # ng/mL
            symptoms=["fatigue", "mouth sores", "gray hair", "tongue swelling"],
            risk_factors=["pregnancy", "alcohol use", "malabsorption"],
            recommendations=[
                "Folic acid supplementation (400-800 mcg daily)",
                "Eat folate-rich foods (leafy greens, citrus, beans)",
                "Critical for women of childbearing age"
            ]
        ),
        "calcium": DeficiencyInfo(
            nutrient="Calcium",
            lab_markers=["calcium", "serum calcium", "total calcium"],
            normal_range=(8.5, 10.5),  # mg/dL
            symptoms=["muscle cramps", "numbness", "brittle nails", "osteoporosis"],
            risk_factors=["lactose intolerance", "postmenopausal", "vitamin D deficiency"],
            recommendations=[
                "Calcium supplementation (1000-1200 mg daily)",
                "Include dairy or fortified alternatives",
                "Take with vitamin D for absorption"
            ]
        ),
        "magnesium": DeficiencyInfo(
            nutrient="Magnesium",
            lab_markers=["magnesium", "serum magnesium", "mg"],
            normal_range=(1.7, 2.2),  # mg/dL
            symptoms=["muscle cramps", "fatigue", "irregular heartbeat", "numbness"],
            risk_factors=["diabetes", "alcohol use", "diuretic use", "GI diseases"],
            recommendations=[
                "Magnesium supplementation (200-400 mg daily)",
                "Eat magnesium-rich foods (nuts, seeds, whole grains)",
                "Consider glycinate or citrate forms for better absorption"
            ]
        ),
        "zinc": DeficiencyInfo(
            nutrient="Zinc",
            lab_markers=["zinc", "serum zinc"],
            normal_range=(60, 120),  # mcg/dL
            symptoms=["hair loss", "poor wound healing", "loss of taste", "frequent infections"],
            risk_factors=["vegetarian diet", "GI disorders", "chronic illness"],
            recommendations=[
                "Zinc supplementation (15-30 mg daily if deficient)",
                "Include zinc-rich foods (oysters, beef, pumpkin seeds)",
                "Don't take with iron supplements (compete for absorption)"
            ]
        ),
        "omega_3": DeficiencyInfo(
            nutrient="Omega-3 Fatty Acids",
            lab_markers=["omega-3 index", "epa", "dha"],
            normal_range=(8, 12),  # % for omega-3 index
            symptoms=["dry skin", "poor memory", "joint pain", "depression"],
            risk_factors=["low fish intake", "vegetarian diet"],
            recommendations=[
                "Fish oil supplementation (1000-2000 mg EPA+DHA daily)",
                "Eat fatty fish 2-3 times weekly (salmon, mackerel, sardines)",
                "Consider algae-based omega-3 for vegetarians"
            ]
        ),
    }
    
    def __init__(self):
        self.model_name = "deficiency_risk_v1"
        self.model_version = "1.0.0"
    
    def predict(self, patient_data: Dict[str, Any]) -> List[RiskResult]:
        """
        Predict vitamin and mineral deficiency risks.
        
        Args:
            patient_data: Dict containing:
                - age: int
                - gender: str
                - labs: Dict[str, float] - lab test results
                - diet_type: str (optional) - vegetarian, vegan, etc.
                - medications: List[str] (optional)
        
        Returns:
            List of RiskResults for each analyzed deficiency
        """
        results = []
        labs = patient_data.get("labs", {})
        age = patient_data.get("age", 30)
        gender = patient_data.get("gender", "unknown")
        diet_type = patient_data.get("diet_type", "")
        
        # Normalize lab keys to lowercase
        labs = {k.lower(): v for k, v in labs.items()}
        
        for deficiency_key, info in self.DEFICIENCIES.items():
            factors = []
            probability = 0.05  # Base probability
            
            # Check lab values
            lab_value = None
            for marker in info.lab_markers:
                if marker in labs:
                    lab_value = labs[marker]
                    break
            
            if lab_value is not None:
                low, high = info.normal_range
                if lab_value < low:
                    # Deficient
                    severity = (low - lab_value) / low
                    probability = min(0.6 + severity * 0.3, 0.95)
                    factors.append({
                        "factor": "Lab Value",
                        "value": lab_value,
                        "impact": "critical" if severity > 0.5 else "high",
                        "description": f"Below normal range ({low}-{high})"
                    })
                elif lab_value < low * 1.2:
                    # Low-normal / borderline
                    probability = 0.25
                    factors.append({
                        "factor": "Lab Value",
                        "value": lab_value,
                        "impact": "moderate",
                        "description": "Low-normal range, may benefit from supplementation"
                    })
            else:
                # No lab data - assess risk factors
                # Age-related risks
                if age > 60 and deficiency_key in ["vitamin_d", "vitamin_b12", "calcium"]:
                    probability += 0.15
                    factors.append({
                        "factor": "Age",
                        "value": age,
                        "impact": "moderate",
                        "description": f"Age increases risk of {info.nutrient} deficiency"
                    })
                
                # Diet-related risks
                if diet_type.lower() in ["vegetarian", "vegan"]:
                    if deficiency_key in ["vitamin_b12", "iron", "zinc", "omega_3"]:
                        probability += 0.20
                        factors.append({
                            "factor": "Diet Type",
                            "value": diet_type,
                            "impact": "moderate",
                            "description": f"Plant-based diet may lack adequate {info.nutrient}"
                        })
                
                # Gender-specific risks
                if gender.lower() == "female" and deficiency_key == "iron":
                    probability += 0.10
                    factors.append({
                        "factor": "Gender",
                        "value": "Female",
                        "impact": "low",
                        "description": "Women have higher iron needs due to menstruation"
                    })
            
            # Determine risk level
            if probability < 0.15:
                risk_level = "low"
            elif probability < 0.35:
                risk_level = "moderate"
            elif probability < 0.60:
                risk_level = "high"
            else:
                risk_level = "critical"
            
            # Only include if there's meaningful risk
            if probability >= 0.10 or lab_value is not None:
                results.append(RiskResult(
                    risk_type=f"deficiency_{deficiency_key}",
                    risk_level=risk_level,
                    probability=round(probability, 4),
                    factors=factors,
                    recommendations=info.recommendations if probability > 0.20 else [info.recommendations[0]]
                ))
        
        # Sort by probability
        results.sort(key=lambda x: x.probability, reverse=True)
        return results
