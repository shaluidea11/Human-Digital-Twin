"""
LifestyleImpactModel - Diet/Exercise/Sleep Modeling.

Models how lifestyle changes affect health outcomes,
integrating with wearable data for personalization.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import math

from human_digital_twin.simulation_orchestrator import TwinState
from human_digital_twin.iril.schemas import LifestyleProjection


@dataclass
class DietChange:
    """Represents a dietary modification."""
    calorie_delta: int = 0  # Daily calorie change (positive = increase)
    protein_pct: Optional[float] = None  # Protein as % of calories
    carb_pct: Optional[float] = None
    fat_pct: Optional[float] = None
    sodium_reduction: bool = False
    sugar_reduction: bool = False
    increase_fiber: bool = False
    increase_vegetables: bool = False
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "calorie_delta": self.calorie_delta,
            "protein_pct": self.protein_pct,
            "carb_pct": self.carb_pct,
            "fat_pct": self.fat_pct,
            "sodium_reduction": self.sodium_reduction,
            "sugar_reduction": self.sugar_reduction,
            "increase_fiber": self.increase_fiber,
            "increase_vegetables": self.increase_vegetables
        }


class LifestyleImpactModel:
    """
    Models impact of diet, exercise, sleep, stress on health.
    Integrates with wearable data for personalization.
    
    Evidence-based projections for:
    - Weight changes from diet/exercise
    - Cardiovascular improvements from activity
    - Metabolic benefits of lifestyle modification
    - Sleep quality impact on overall health
    """
    
    # Calorie balance constants
    CALORIES_PER_KG_FAT = 7700  # ~7700 calories = 1kg of body fat
    
    # Exercise metabolic equivalents (METs)
    EXERCISE_METS = {
        "walking_slow": 2.5,
        "walking_moderate": 3.5,
        "walking_brisk": 4.5,
        "jogging": 7.0,
        "running": 10.0,
        "cycling_light": 4.0,
        "cycling_moderate": 6.0,
        "swimming": 7.0,
        "strength_training": 5.0,
        "yoga": 2.5,
        "hiit": 9.0
    }
    
    # Health benefits per week of consistent exercise
    # Based on meta-analyses of exercise interventions
    EXERCISE_BENEFITS = {
        "diabetes_risk_reduction_per_week": 0.003,  # 0.3% per week
        "cvd_risk_reduction_per_week": 0.002,
        "bp_systolic_reduction_per_week": 0.2,  # mmHg
        "bp_diastolic_reduction_per_week": 0.15,
        "resting_hr_reduction_per_week": 0.1,  # bpm
        "hdl_increase_per_week": 0.3,  # mg/dL
    }
    
    # Diet impact factors
    DIET_BENEFITS = {
        "sodium_reduction": {
            "bp_systolic": -5,  # mmHg over 8 weeks
            "bp_diastolic": -2.5
        },
        "sugar_reduction": {
            "triglycerides_pct": -0.15,  # 15% reduction
            "weight_weekly_kg": -0.1
        },
        "increase_fiber": {
            "ldl_pct": -0.05,
            "glucose_pct": -0.05
        },
        "calorie_deficit_500": {
            "weight_weekly_kg": -0.45  # ~0.45 kg/week from 500 cal deficit
        }
    }
    
    # Sleep impact on health
    SLEEP_IMPACT = {
        "hours_below_6": {
            "diabetes_risk_increase": 0.25,
            "cvd_risk_increase": 0.15,
            "cognitive_impairment": True
        },
        "hours_7_to_8": {
            "diabetes_risk_modifier": 1.0,  # Baseline
            "cvd_risk_modifier": 1.0,
            "recovery_optimal": True
        },
        "hours_above_9": {
            "mortality_risk_increase": 0.10,
            "possible_underlying_condition": True
        }
    }
    
    def __init__(self):
        """Initialize the lifestyle impact model."""
        pass
    
    async def predict_exercise_impact(
        self,
        current_state: TwinState,
        exercise_type: str,
        frequency_per_week: int,
        duration_minutes: int,
        projection_weeks: int
    ) -> LifestyleProjection:
        """
        Project health changes from exercise regimen.
        
        Args:
            current_state: Patient's current state
            exercise_type: Type of exercise
            frequency_per_week: Sessions per week
            duration_minutes: Minutes per session
            projection_weeks: Weeks to project
            
        Returns:
            LifestyleProjection with expected changes
        """
        # Get METs for exercise type
        mets = self.EXERCISE_METS.get(exercise_type.lower(), 4.0)
        
        # Calculate weekly calorie burn
        weight_kg = getattr(current_state, 'weight_kg', 70) or 70
        calories_per_session = mets * weight_kg * (duration_minutes / 60)
        weekly_calories = calories_per_session * frequency_per_week
        
        # Calculate cumulative benefits
        total_weeks = min(projection_weeks, 52)  # Cap at 1 year
        
        # Weight change from exercise (if no diet change)
        weight_change = -(weekly_calories * total_weeks) / self.CALORIES_PER_KG_FAT
        weight_change = max(weight_change, -10)  # Cap at 10kg loss
        
        # BMI change
        height_m = (getattr(current_state, 'height_cm', 170) or 170) / 100
        new_weight = weight_kg + weight_change
        current_bmi = weight_kg / (height_m ** 2)
        new_bmi = new_weight / (height_m ** 2)
        bmi_change = new_bmi - current_bmi
        
        # Cardiovascular improvements
        benefit_multiplier = min(frequency_per_week / 3, 1.5)  # Diminishing returns
        
        bp_systolic_change = int(
            -self.EXERCISE_BENEFITS["bp_systolic_reduction_per_week"] * 
            total_weeks * benefit_multiplier
        )
        bp_diastolic_change = int(
            -self.EXERCISE_BENEFITS["bp_diastolic_reduction_per_week"] * 
            total_weeks * benefit_multiplier
        )
        resting_hr_change = int(
            -self.EXERCISE_BENEFITS["resting_hr_reduction_per_week"] * 
            total_weeks * benefit_multiplier
        )
        
        # Risk reductions
        diabetes_delta = -(
            self.EXERCISE_BENEFITS["diabetes_risk_reduction_per_week"] * 
            total_weeks * benefit_multiplier
        )
        cvd_delta = -(
            self.EXERCISE_BENEFITS["cvd_risk_reduction_per_week"] * 
            total_weeks * benefit_multiplier
        )
        
        # Generate explanation
        explanation = self._generate_exercise_explanation(
            exercise_type=exercise_type,
            frequency=frequency_per_week,
            duration=duration_minutes,
            weeks=projection_weeks,
            weight_change=weight_change,
            bp_change=bp_systolic_change
        )
        
        return LifestyleProjection(
            intervention_type="exercise",
            intervention_details={
                "exercise_type": exercise_type,
                "frequency_per_week": frequency_per_week,
                "duration_minutes": duration_minutes,
                "mets": mets,
                "weekly_calories_burned": round(weekly_calories)
            },
            projection_weeks=projection_weeks,
            weight_change_kg=round(weight_change, 2),
            bmi_change=round(bmi_change, 2),
            resting_hr_change=resting_hr_change,
            bp_systolic_change=bp_systolic_change,
            bp_diastolic_change=bp_diastolic_change,
            diabetes_risk_delta=round(diabetes_delta, 4),
            cvd_risk_delta=round(cvd_delta, 4),
            overall_health_delta=round((diabetes_delta + cvd_delta) / 2, 4),
            confidence=0.7,
            explanation=explanation
        )
    
    async def predict_diet_impact(
        self,
        current_state: TwinState,
        diet_change: DietChange,
        projection_weeks: int
    ) -> LifestyleProjection:
        """
        Project health changes from diet modification.
        
        Args:
            current_state: Patient's current state
            diet_change: Dietary modification details
            projection_weeks: Weeks to project
            
        Returns:
            LifestyleProjection with expected changes
        """
        weight_kg = getattr(current_state, 'weight_kg', 70) or 70
        height_m = (getattr(current_state, 'height_cm', 170) or 170) / 100
        
        # Calculate weight change from calorie delta
        weekly_weight_change = 0
        if diet_change.calorie_delta != 0:
            weekly_weight_change = (diet_change.calorie_delta * 7) / self.CALORIES_PER_KG_FAT
        
        total_weight_change = weekly_weight_change * projection_weeks
        total_weight_change = max(-15, min(15, total_weight_change))  # Cap at ±15kg
        
        # BMI change
        new_weight = weight_kg + total_weight_change
        current_bmi = weight_kg / (height_m ** 2)
        new_bmi = new_weight / (height_m ** 2)
        bmi_change = new_bmi - current_bmi
        
        # Blood pressure changes
        bp_systolic_change = 0
        bp_diastolic_change = 0
        
        if diet_change.sodium_reduction:
            bp_systolic_change += self.DIET_BENEFITS["sodium_reduction"]["bp_systolic"]
            bp_diastolic_change += self.DIET_BENEFITS["sodium_reduction"]["bp_diastolic"]
        
        # Weight loss also reduces BP
        if total_weight_change < -2:
            bp_systolic_change += int(total_weight_change * 1)  # ~1 mmHg per kg lost
            bp_diastolic_change += int(total_weight_change * 0.5)
        
        # Risk changes
        diabetes_delta = 0
        cvd_delta = 0
        
        # Weight loss reduces diabetes risk
        if total_weight_change < 0:
            diabetes_delta = total_weight_change * 0.01  # 1% reduction per kg lost
        
        if diet_change.increase_fiber or diet_change.increase_vegetables:
            diabetes_delta -= 0.03  # 3% reduction from fiber/vegetables
            cvd_delta -= 0.02
        
        if diet_change.sugar_reduction:
            diabetes_delta -= 0.02
        
        explanation = self._generate_diet_explanation(
            diet_change=diet_change,
            weeks=projection_weeks,
            weight_change=total_weight_change
        )
        
        return LifestyleProjection(
            intervention_type="diet",
            intervention_details=diet_change.to_dict(),
            projection_weeks=projection_weeks,
            weight_change_kg=round(total_weight_change, 2),
            bmi_change=round(bmi_change, 2),
            bp_systolic_change=int(bp_systolic_change),
            bp_diastolic_change=int(bp_diastolic_change),
            diabetes_risk_delta=round(diabetes_delta, 4),
            cvd_risk_delta=round(cvd_delta, 4),
            overall_health_delta=round((diabetes_delta + cvd_delta) / 2, 4),
            confidence=0.65,
            explanation=explanation
        )
    
    async def predict_sleep_impact(
        self,
        current_state: TwinState,
        sleep_hours: float,
        sleep_quality: float,
        projection_weeks: int
    ) -> LifestyleProjection:
        """
        Project health impact of sleep patterns.
        
        Args:
            current_state: Patient's current state
            sleep_hours: Average sleep hours per night
            sleep_quality: Quality score 0-1 (1 = optimal)
            projection_weeks: Weeks to project
            
        Returns:
            LifestyleProjection with expected changes
        """
        # Determine sleep category
        if sleep_hours < 6:
            sleep_category = "hours_below_6"
        elif sleep_hours > 9:
            sleep_category = "hours_above_9"
        else:
            sleep_category = "hours_7_to_8"
        
        impact = self.SLEEP_IMPACT.get(sleep_category, {})
        
        # Calculate risk deltas
        diabetes_delta = 0
        cvd_delta = 0
        
        if sleep_category == "hours_below_6":
            # Poor sleep increases risk over time
            diabetes_delta = impact.get("diabetes_risk_increase", 0) * (projection_weeks / 52)
            cvd_delta = impact.get("cvd_risk_increase", 0) * (projection_weeks / 52)
        elif sleep_category == "hours_7_to_8":
            # Optimal sleep may slightly improve risks
            diabetes_delta = -0.01 * (projection_weeks / 52)
            cvd_delta = -0.005 * (projection_weeks / 52)
        
        # Quality modifier
        quality_multiplier = 0.5 + (sleep_quality * 0.5)  # 0.5 to 1.0
        diabetes_delta *= quality_multiplier
        cvd_delta *= quality_multiplier
        
        explanation = self._generate_sleep_explanation(
            sleep_hours=sleep_hours,
            sleep_quality=sleep_quality,
            category=sleep_category
        )
        
        return LifestyleProjection(
            intervention_type="sleep",
            intervention_details={
                "sleep_hours": sleep_hours,
                "sleep_quality": sleep_quality,
                "category": sleep_category
            },
            projection_weeks=projection_weeks,
            diabetes_risk_delta=round(diabetes_delta, 4),
            cvd_risk_delta=round(cvd_delta, 4),
            overall_health_delta=round((diabetes_delta + cvd_delta) / 2, 4),
            confidence=0.6,
            explanation=explanation
        )
    
    def _generate_exercise_explanation(
        self,
        exercise_type: str,
        frequency: int,
        duration: int,
        weeks: int,
        weight_change: float,
        bp_change: int
    ) -> str:
        """Generate exercise impact explanation."""
        explanation = f"Based on {frequency}x weekly {exercise_type} sessions of {duration} minutes, "
        explanation += f"projected over {weeks} weeks: "
        
        benefits = []
        if weight_change < -0.5:
            benefits.append(f"weight loss of approximately {abs(weight_change):.1f} kg")
        if bp_change < 0:
            benefits.append(f"blood pressure reduction of ~{abs(bp_change)} mmHg")
        
        if benefits:
            explanation += ", ".join(benefits) + ". "
        
        explanation += "Regular aerobic exercise improves cardiovascular health and insulin sensitivity."
        
        return explanation
    
    def _generate_diet_explanation(
        self,
        diet_change: DietChange,
        weeks: int,
        weight_change: float
    ) -> str:
        """Generate diet impact explanation."""
        changes = []
        
        if diet_change.calorie_delta < 0:
            changes.append(f"{abs(diet_change.calorie_delta)} calorie daily deficit")
        elif diet_change.calorie_delta > 0:
            changes.append(f"{diet_change.calorie_delta} calorie daily increase")
        
        if diet_change.sodium_reduction:
            changes.append("sodium reduction")
        if diet_change.sugar_reduction:
            changes.append("sugar reduction")
        if diet_change.increase_fiber:
            changes.append("increased fiber")
        
        explanation = f"Dietary modifications ({', '.join(changes)}) over {weeks} weeks: "
        
        if abs(weight_change) > 0.5:
            direction = "loss" if weight_change < 0 else "gain"
            explanation += f"projected weight {direction} of {abs(weight_change):.1f} kg. "
        
        return explanation
    
    def _generate_sleep_explanation(
        self,
        sleep_hours: float,
        sleep_quality: float,
        category: str
    ) -> str:
        """Generate sleep impact explanation."""
        quality_desc = "poor" if sleep_quality < 0.5 else "moderate" if sleep_quality < 0.8 else "good"
        
        if category == "hours_below_6":
            return (
                f"Averaging {sleep_hours} hours of {quality_desc} quality sleep is associated with "
                f"increased metabolic and cardiovascular risk. Aim for 7-8 hours for optimal health."
            )
        elif category == "hours_7_to_8":
            return (
                f"Averaging {sleep_hours} hours of {quality_desc} quality sleep is optimal. "
                f"Maintaining this pattern supports metabolic health and cognitive function."
            )
        else:
            return (
                f"Averaging {sleep_hours} hours may indicate excessive sleep or underlying conditions. "
                f"Consider discussing with a healthcare provider if consistently sleeping >9 hours."
            )
