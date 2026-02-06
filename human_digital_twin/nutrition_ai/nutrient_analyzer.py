"""
Nutrient Analyzer - Calculates daily nutrient intake and compares to RDA.
"""
from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from enum import Enum


class ActivityLevel(str, Enum):
    SEDENTARY = "sedentary"
    LIGHT = "light"
    MODERATE = "moderate"
    ACTIVE = "active"
    VERY_ACTIVE = "very_active"


@dataclass
class DailyRequirements:
    """Daily Recommended Allowances based on age, gender, and activity."""
    calories: int
    protein: float  # grams
    carbohydrates: float  # grams
    fat: float  # grams
    fiber: float  # grams
    vitamin_a: float  # mcg
    vitamin_c: float  # mg
    vitamin_d: float  # mcg
    vitamin_e: float  # mg
    vitamin_b12: float  # mcg
    calcium: float  # mg
    iron: float  # mg
    magnesium: float  # mg
    potassium: float  # mg
    zinc: float  # mg
    folate: float  # mcg


class NutrientAnalyzer:
    """
    Analyzes nutrient intake and compares to recommended daily allowances.
    Based on NIH Dietary Reference Intakes (DRIs).
    """
    
    # RDA values by age group and gender
    RDA_TABLES = {
        "adult_male": DailyRequirements(
            calories=2500, protein=56, carbohydrates=325, fat=83, fiber=38,
            vitamin_a=900, vitamin_c=90, vitamin_d=15, vitamin_e=15, vitamin_b12=2.4,
            calcium=1000, iron=8, magnesium=420, potassium=3400, zinc=11, folate=400
        ),
        "adult_female": DailyRequirements(
            calories=2000, protein=46, carbohydrates=260, fat=67, fiber=25,
            vitamin_a=700, vitamin_c=75, vitamin_d=15, vitamin_e=15, vitamin_b12=2.4,
            calcium=1000, iron=18, magnesium=320, potassium=2600, zinc=8, folate=400
        ),
        "elderly_male": DailyRequirements(
            calories=2200, protein=56, carbohydrates=286, fat=73, fiber=30,
            vitamin_a=900, vitamin_c=90, vitamin_d=20, vitamin_e=15, vitamin_b12=2.4,
            calcium=1200, iron=8, magnesium=420, potassium=3400, zinc=11, folate=400
        ),
        "elderly_female": DailyRequirements(
            calories=1800, protein=46, carbohydrates=234, fat=60, fiber=21,
            vitamin_a=700, vitamin_c=75, vitamin_d=20, vitamin_e=15, vitamin_b12=2.4,
            calcium=1200, iron=8, magnesium=320, potassium=2600, zinc=8, folate=400
        ),
        "pregnant": DailyRequirements(
            calories=2400, protein=71, carbohydrates=312, fat=80, fiber=28,
            vitamin_a=770, vitamin_c=85, vitamin_d=15, vitamin_e=15, vitamin_b12=2.6,
            calcium=1000, iron=27, magnesium=360, potassium=2900, zinc=11, folate=600
        ),
    }
    
    # Activity level multipliers for calorie adjustment
    ACTIVITY_MULTIPLIERS = {
        ActivityLevel.SEDENTARY: 1.0,
        ActivityLevel.LIGHT: 1.12,
        ActivityLevel.MODERATE: 1.27,
        ActivityLevel.ACTIVE: 1.45,
        ActivityLevel.VERY_ACTIVE: 1.725,
    }
    
    def __init__(self):
        self.rda_tables = self.RDA_TABLES
    
    def get_daily_requirements(
        self,
        age: int,
        gender: str,
        weight_kg: Optional[float] = None,
        height_cm: Optional[float] = None,
        activity_level: ActivityLevel = ActivityLevel.MODERATE,
        is_pregnant: bool = False
    ) -> DailyRequirements:
        """
        Get personalized daily nutrient requirements.
        
        Args:
            age: Patient age in years
            gender: 'male' or 'female'
            weight_kg: Body weight in kg (for calorie calculation)
            height_cm: Height in cm (for calorie calculation)
            activity_level: Physical activity level
            is_pregnant: Whether patient is pregnant
        
        Returns:
            DailyRequirements with personalized values
        """
        # Select base requirements
        if is_pregnant:
            base = self.rda_tables["pregnant"]
        elif age >= 65:
            base = self.rda_tables[f"elderly_{gender.lower()}"]
        else:
            gender_key = gender.lower() if gender.lower() in ["male", "female"] else "male"
            base = self.rda_tables[f"adult_{gender_key}"]
        
        # Calculate personalized calories using Mifflin-St Jeor if weight/height available
        if weight_kg and height_cm:
            if gender.lower() == "male":
                bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age + 5
            else:
                bmr = 10 * weight_kg + 6.25 * height_cm - 5 * age - 161
            
            calories = int(bmr * self.ACTIVITY_MULTIPLIERS[activity_level])
        else:
            calories = int(base.calories * self.ACTIVITY_MULTIPLIERS[activity_level])
        
        # Adjust macros based on calorie target
        calorie_ratio = calories / base.calories
        
        return DailyRequirements(
            calories=calories,
            protein=round(base.protein * calorie_ratio, 1),
            carbohydrates=round(base.carbohydrates * calorie_ratio, 1),
            fat=round(base.fat * calorie_ratio, 1),
            fiber=base.fiber,  # Fiber doesn't scale with calories
            vitamin_a=base.vitamin_a,
            vitamin_c=base.vitamin_c,
            vitamin_d=base.vitamin_d,
            vitamin_e=base.vitamin_e,
            vitamin_b12=base.vitamin_b12,
            calcium=base.calcium,
            iron=base.iron,
            magnesium=base.magnesium,
            potassium=base.potassium,
            zinc=base.zinc,
            folate=base.folate
        )
    
    def analyze_intake(
        self,
        consumed_nutrients: Dict[str, float],
        requirements: DailyRequirements
    ) -> Dict[str, Any]:
        """
        Analyze nutrient intake against daily requirements.
        
        Args:
            consumed_nutrients: Dict of nutrient name to amount consumed
            requirements: Daily requirements to compare against
        
        Returns:
            Analysis with percentages, deficiencies, and recommendations
        """
        analysis = {
            "summary": {},
            "deficiencies": [],
            "excesses": [],
            "recommendations": []
        }
        
        req_dict = {
            "calories": requirements.calories,
            "protein": requirements.protein,
            "carbohydrates": requirements.carbohydrates,
            "fat": requirements.fat,
            "fiber": requirements.fiber,
            "vitamin_a": requirements.vitamin_a,
            "vitamin_c": requirements.vitamin_c,
            "vitamin_d": requirements.vitamin_d,
            "vitamin_e": requirements.vitamin_e,
            "vitamin_b12": requirements.vitamin_b12,
            "calcium": requirements.calcium,
            "iron": requirements.iron,
            "magnesium": requirements.magnesium,
            "potassium": requirements.potassium,
            "zinc": requirements.zinc,
            "folate": requirements.folate,
        }
        
        # Calculate percentage of RDA for each nutrient
        for nutrient, required in req_dict.items():
            consumed = consumed_nutrients.get(nutrient, 0)
            percentage = (consumed / required * 100) if required > 0 else 0
            
            status = "adequate"
            if percentage < 50:
                status = "severely_deficient"
            elif percentage < 75:
                status = "deficient"
            elif percentage < 90:
                status = "low"
            elif percentage > 200:
                status = "excess"
            elif percentage > 150:
                status = "high"
            
            analysis["summary"][nutrient] = {
                "consumed": round(consumed, 2),
                "required": required,
                "percentage": round(percentage, 1),
                "status": status
            }
            
            # Track deficiencies and excesses
            if status in ["severely_deficient", "deficient"]:
                analysis["deficiencies"].append({
                    "nutrient": nutrient.replace("_", " ").title(),
                    "percentage": round(percentage, 1),
                    "severity": status
                })
            elif status == "excess":
                analysis["excesses"].append({
                    "nutrient": nutrient.replace("_", " ").title(),
                    "percentage": round(percentage, 1)
                })
        
        # Generate recommendations
        if analysis["deficiencies"]:
            for deficiency in analysis["deficiencies"][:3]:
                nutrient = deficiency["nutrient"]
                analysis["recommendations"].append(
                    f"Increase {nutrient} intake - currently at {deficiency['percentage']}% of daily requirement"
                )
        
        # Add overall assessment
        total_nutrients = len(req_dict)
        adequate_count = sum(
            1 for n in analysis["summary"].values()
            if n["status"] == "adequate"
        )
        
        analysis["overall_score"] = round(adequate_count / total_nutrients * 100, 1)
        analysis["assessment"] = self._get_overall_assessment(analysis["overall_score"])
        
        return analysis
    
    def _get_overall_assessment(self, score: float) -> str:
        """Get overall diet assessment based on score."""
        if score >= 90:
            return "Excellent: Your diet meets most nutritional requirements"
        elif score >= 75:
            return "Good: Your diet is balanced with minor gaps"
        elif score >= 50:
            return "Fair: Several nutritional gaps that need attention"
        else:
            return "Poor: Significant nutritional deficiencies detected"
