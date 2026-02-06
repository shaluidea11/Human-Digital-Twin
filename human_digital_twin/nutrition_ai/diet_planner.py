"""
Diet Planner - Generates personalized diet plans.
"""
from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from enum import Enum

from .nutrient_analyzer import NutrientAnalyzer, DailyRequirements, ActivityLevel


class DietType(str, Enum):
    STANDARD = "standard"
    VEGETARIAN = "vegetarian"
    VEGAN = "vegan"
    KETO = "keto"
    LOW_CARB = "low_carb"
    MEDITERRANEAN = "mediterranean"
    DASH = "dash"
    DIABETIC_FRIENDLY = "diabetic_friendly"


@dataclass
class MealPlan:
    """A complete daily meal plan."""
    breakfast: List[Dict[str, Any]]
    morning_snack: Optional[List[Dict[str, Any]]]
    lunch: List[Dict[str, Any]]
    afternoon_snack: Optional[List[Dict[str, Any]]]
    dinner: List[Dict[str, Any]]
    total_nutrients: Dict[str, float]


class DietPlanner:
    """
    Generates personalized diet plans based on nutritional needs,
    preferences, and health conditions.
    """
    
    # Pre-defined meal components by diet type
    MEAL_DATABASE = {
        DietType.STANDARD: {
            "breakfast": [
                {"name": "Oatmeal with berries", "calories": 300, "protein": 8, "carbs": 50, "fat": 6},
                {"name": "Scrambled eggs with toast", "calories": 350, "protein": 18, "carbs": 25, "fat": 20},
                {"name": "Greek yogurt with granola", "calories": 280, "protein": 15, "carbs": 35, "fat": 8},
                {"name": "Whole grain cereal with milk", "calories": 250, "protein": 10, "carbs": 45, "fat": 5},
            ],
            "lunch": [
                {"name": "Grilled chicken salad", "calories": 400, "protein": 35, "carbs": 15, "fat": 22},
                {"name": "Turkey sandwich on whole wheat", "calories": 450, "protein": 28, "carbs": 45, "fat": 15},
                {"name": "Quinoa bowl with vegetables", "calories": 380, "protein": 12, "carbs": 55, "fat": 12},
                {"name": "Salmon with brown rice", "calories": 480, "protein": 32, "carbs": 40, "fat": 18},
            ],
            "dinner": [
                {"name": "Grilled salmon with asparagus", "calories": 450, "protein": 38, "carbs": 12, "fat": 25},
                {"name": "Chicken stir-fry with vegetables", "calories": 420, "protein": 32, "carbs": 35, "fat": 15},
                {"name": "Lean beef with roasted vegetables", "calories": 480, "protein": 35, "carbs": 25, "fat": 25},
                {"name": "Baked cod with quinoa", "calories": 380, "protein": 30, "carbs": 35, "fat": 10},
            ],
            "snacks": [
                {"name": "Apple with almond butter", "calories": 200, "protein": 5, "carbs": 25, "fat": 10},
                {"name": "Mixed nuts (1 oz)", "calories": 170, "protein": 6, "carbs": 6, "fat": 15},
                {"name": "Greek yogurt", "calories": 120, "protein": 12, "carbs": 8, "fat": 3},
                {"name": "Hummus with carrots", "calories": 150, "protein": 5, "carbs": 18, "fat": 7},
            ],
        },
        DietType.VEGETARIAN: {
            "breakfast": [
                {"name": "Avocado toast with eggs", "calories": 380, "protein": 15, "carbs": 30, "fat": 22},
                {"name": "Smoothie bowl", "calories": 320, "protein": 10, "carbs": 50, "fat": 8},
                {"name": "Cottage cheese with fruit", "calories": 250, "protein": 20, "carbs": 25, "fat": 6},
            ],
            "lunch": [
                {"name": "Caprese salad with bread", "calories": 420, "protein": 18, "carbs": 35, "fat": 22},
                {"name": "Vegetable curry with rice", "calories": 450, "protein": 12, "carbs": 65, "fat": 15},
                {"name": "Greek salad with feta", "calories": 380, "protein": 12, "carbs": 20, "fat": 28},
            ],
            "dinner": [
                {"name": "Eggplant parmesan", "calories": 420, "protein": 18, "carbs": 35, "fat": 22},
                {"name": "Mushroom risotto", "calories": 450, "protein": 12, "carbs": 60, "fat": 16},
                {"name": "Vegetable lasagna", "calories": 480, "protein": 22, "carbs": 45, "fat": 22},
            ],
            "snacks": [
                {"name": "Cheese and crackers", "calories": 180, "protein": 8, "carbs": 15, "fat": 10},
                {"name": "Trail mix", "calories": 200, "protein": 6, "carbs": 22, "fat": 12},
            ],
        },
        DietType.DIABETIC_FRIENDLY: {
            "breakfast": [
                {"name": "Eggs with spinach", "calories": 280, "protein": 20, "carbs": 8, "fat": 18},
                {"name": "Low-sugar oatmeal with nuts", "calories": 250, "protein": 10, "carbs": 30, "fat": 10},
                {"name": "Greek yogurt with walnuts", "calories": 220, "protein": 18, "carbs": 12, "fat": 12},
            ],
            "lunch": [
                {"name": "Grilled chicken with vegetables", "calories": 350, "protein": 35, "carbs": 15, "fat": 16},
                {"name": "Tuna salad lettuce wraps", "calories": 300, "protein": 28, "carbs": 8, "fat": 18},
                {"name": "Turkey and avocado bowl", "calories": 380, "protein": 30, "carbs": 18, "fat": 22},
            ],
            "dinner": [
                {"name": "Baked salmon with broccoli", "calories": 400, "protein": 38, "carbs": 10, "fat": 22},
                {"name": "Grilled steak with salad", "calories": 420, "protein": 40, "carbs": 8, "fat": 25},
                {"name": "Shrimp stir-fry (no rice)", "calories": 320, "protein": 32, "carbs": 12, "fat": 15},
            ],
            "snacks": [
                {"name": "Celery with peanut butter", "calories": 150, "protein": 6, "carbs": 8, "fat": 12},
                {"name": "Hard-boiled eggs", "calories": 140, "protein": 12, "carbs": 1, "fat": 10},
                {"name": "Cheese cubes", "calories": 110, "protein": 7, "carbs": 1, "fat": 9},
            ],
        },
    }
    
    def __init__(self):
        self.nutrient_analyzer = NutrientAnalyzer()
    
    def generate_meal_plan(
        self,
        requirements: DailyRequirements,
        diet_type: DietType = DietType.STANDARD,
        allergies: Optional[List[str]] = None,
        restrictions: Optional[List[str]] = None,
        preferences: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Generate a personalized daily meal plan.
        
        Args:
            requirements: Daily nutritional requirements
            diet_type: Type of diet to follow
            allergies: List of food allergies to avoid
            restrictions: Other dietary restrictions
            preferences: User preferences (e.g., cuisine type)
        
        Returns:
            Complete meal plan with nutritional breakdown
        """
        allergies = allergies or []
        restrictions = restrictions or []
        
        # Get meal database for diet type
        meals = self.MEAL_DATABASE.get(diet_type, self.MEAL_DATABASE[DietType.STANDARD])
        
        # Calculate calorie distribution
        breakfast_cals = int(requirements.calories * 0.25)
        lunch_cals = int(requirements.calories * 0.35)
        dinner_cals = int(requirements.calories * 0.30)
        snack_cals = int(requirements.calories * 0.10)
        
        # Select meals
        plan = {
            "diet_type": diet_type.value,
            "target_calories": requirements.calories,
            "meals": {
                "breakfast": self._select_meal(meals["breakfast"], breakfast_cals, allergies),
                "morning_snack": self._select_meal(meals.get("snacks", []), snack_cals // 2, allergies) if snack_cals > 0 else None,
                "lunch": self._select_meal(meals["lunch"], lunch_cals, allergies),
                "afternoon_snack": self._select_meal(meals.get("snacks", []), snack_cals // 2, allergies) if snack_cals > 0 else None,
                "dinner": self._select_meal(meals["dinner"], dinner_cals, allergies),
            },
            "nutritional_summary": {},
            "tips": []
        }
        
        # Calculate total nutrition
        total = {"calories": 0, "protein": 0, "carbs": 0, "fat": 0}
        for meal_name, meal_data in plan["meals"].items():
            if meal_data:
                total["calories"] += meal_data.get("calories", 0)
                total["protein"] += meal_data.get("protein", 0)
                total["carbs"] += meal_data.get("carbs", 0)
                total["fat"] += meal_data.get("fat", 0)
        
        plan["nutritional_summary"] = {
            "calories": total["calories"],
            "protein_g": total["protein"],
            "carbohydrates_g": total["carbs"],
            "fat_g": total["fat"],
            "vs_target": {
                "calories_percent": round(total["calories"] / requirements.calories * 100, 1),
                "protein_percent": round(total["protein"] / requirements.protein * 100, 1),
                "carbs_percent": round(total["carbs"] / requirements.carbohydrates * 100, 1),
                "fat_percent": round(total["fat"] / requirements.fat * 100, 1),
            }
        }
        
        # Add tips based on diet type
        plan["tips"] = self._get_diet_tips(diet_type)
        
        return plan
    
    def _select_meal(
        self,
        options: List[Dict[str, Any]],
        target_calories: int,
        allergies: List[str]
    ) -> Optional[Dict[str, Any]]:
        """Select a meal closest to target calories, avoiding allergens."""
        if not options:
            return None
        
        # Filter out allergens (simple name matching)
        filtered = [
            meal for meal in options
            if not any(allergen.lower() in meal["name"].lower() for allergen in allergies)
        ]
        
        if not filtered:
            filtered = options  # Fall back to all options
        
        # Find closest to target calories
        best_match = min(
            filtered,
            key=lambda m: abs(m["calories"] - target_calories)
        )
        
        return best_match.copy()
    
    def _get_diet_tips(self, diet_type: DietType) -> List[str]:
        """Get tips for following the diet type."""
        tips = {
            DietType.STANDARD: [
                "Aim for 5 servings of fruits and vegetables daily",
                "Choose whole grains over refined grains",
                "Stay hydrated with 8 glasses of water daily"
            ],
            DietType.VEGETARIAN: [
                "Combine legumes with grains for complete proteins",
                "Include B12-fortified foods or supplements",
                "Add nuts and seeds for healthy fats"
            ],
            DietType.DIABETIC_FRIENDLY: [
                "Space meals evenly throughout the day",
                "Monitor carbohydrate portions carefully",
                "Choose low-glycemic index foods",
                "Pair carbs with protein to slow glucose absorption"
            ],
            DietType.MEDITERRANEAN: [
                "Use olive oil as primary fat source",
                "Eat fish at least twice weekly",
                "Include legumes and whole grains regularly"
            ],
        }
        return tips.get(diet_type, tips[DietType.STANDARD])
    
    def generate_weekly_plan(
        self,
        requirements: DailyRequirements,
        diet_type: DietType = DietType.STANDARD,
        **kwargs
    ) -> Dict[str, Any]:
        """Generate a full week of meal plans."""
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        
        weekly_plan = {
            "diet_type": diet_type.value,
            "weekly_targets": {
                "calories": requirements.calories * 7,
                "protein_g": requirements.protein * 7,
            },
            "days": {}
        }
        
        for day in days:
            weekly_plan["days"][day] = self.generate_meal_plan(
                requirements, diet_type, **kwargs
            )
        
        # Calculate weekly totals
        total_calories = sum(
            day["nutritional_summary"]["calories"]
            for day in weekly_plan["days"].values()
        )
        weekly_plan["weekly_actual"] = {
            "calories": total_calories,
            "daily_average": round(total_calories / 7, 0)
        }
        
        return weekly_plan
