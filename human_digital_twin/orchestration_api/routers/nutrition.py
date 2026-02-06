"""
Nutrition API endpoints.
"""
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from human_digital_twin.shared.database import get_db
from human_digital_twin.data_ingestion import crud
from human_digital_twin.nutrition_ai import USDAClient, NutrientAnalyzer, DietPlanner
from human_digital_twin.nutrition_ai.nutrient_analyzer import ActivityLevel
from human_digital_twin.nutrition_ai.diet_planner import DietType


router = APIRouter()
usda_client = USDAClient()
nutrient_analyzer = NutrientAnalyzer()
diet_planner = DietPlanner()


class DietPlanRequest(BaseModel):
    diet_type: str = "standard"
    allergies: list[str] = []
    activity_level: str = "moderate"


@router.get("/search")
async def search_foods(
    query: str = Query(..., min_length=2),
    limit: int = Query(10, ge=1, le=50)
):
    """Search for foods in USDA database."""
    result = await usda_client.search_foods(query, page_size=limit)
    
    foods = []
    for food in result.get("foods", [])[:limit]:
        nutrients = usda_client.extract_nutrients(food)
        foods.append({
            "fdc_id": food.get("fdcId"),
            "name": food.get("description"),
            "brand": food.get("brandOwner"),
            "category": food.get("foodCategory"),
            "nutrients_per_100g": {
                "calories": nutrients.get("calories", 0),
                "protein": nutrients.get("protein", 0),
                "carbohydrates": nutrients.get("carbohydrates", 0),
                "fat": nutrients.get("fat", 0),
                "fiber": nutrients.get("fiber", 0),
            }
        })
    
    return {"query": query, "count": len(foods), "foods": foods}


@router.get("/food/{fdc_id}")
async def get_food_details(fdc_id: int):
    """Get detailed nutritional information for a food."""
    food = await usda_client.get_food(fdc_id)
    if not food:
        raise HTTPException(status_code=404, detail="Food not found")
    
    nutrients = usda_client.extract_nutrients(food)
    return {
        "fdc_id": fdc_id,
        "name": food.get("description"),
        "nutrients_per_100g": nutrients
    }


@router.get("/{patient_id}/requirements")
async def get_nutritional_requirements(
    patient_id: UUID,
    activity_level: str = "moderate",
    db: AsyncSession = Depends(get_db)
):
    """Get personalized daily nutritional requirements for a patient."""
    patient = await crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    # Convert activity level
    try:
        activity = ActivityLevel(activity_level)
    except ValueError:
        activity = ActivityLevel.MODERATE
    
    requirements = nutrient_analyzer.get_daily_requirements(
        age=patient.age,
        gender=patient.gender.value,
        weight_kg=float(patient.weight_kg) if patient.weight_kg else None,
        height_cm=float(patient.height_cm) if patient.height_cm else None,
        activity_level=activity
    )
    
    return {
        "patient_id": str(patient_id),
        "patient_name": patient.full_name,
        "age": patient.age,
        "activity_level": activity.value,
        "daily_requirements": {
            "calories": requirements.calories,
            "protein_g": requirements.protein,
            "carbohydrates_g": requirements.carbohydrates,
            "fat_g": requirements.fat,
            "fiber_g": requirements.fiber,
            "vitamins": {
                "vitamin_a_mcg": requirements.vitamin_a,
                "vitamin_c_mg": requirements.vitamin_c,
                "vitamin_d_mcg": requirements.vitamin_d,
                "vitamin_b12_mcg": requirements.vitamin_b12,
                "folate_mcg": requirements.folate,
            },
            "minerals": {
                "calcium_mg": requirements.calcium,
                "iron_mg": requirements.iron,
                "magnesium_mg": requirements.magnesium,
                "potassium_mg": requirements.potassium,
                "zinc_mg": requirements.zinc,
            }
        }
    }


@router.post("/{patient_id}/meal-plan")
async def generate_meal_plan(
    patient_id: UUID,
    request: DietPlanRequest,
    db: AsyncSession = Depends(get_db)
):
    """Generate a personalized daily meal plan."""
    patient = await crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    # Get activity level
    try:
        activity = ActivityLevel(request.activity_level)
    except ValueError:
        activity = ActivityLevel.MODERATE
    
    # Get diet type
    try:
        diet_type = DietType(request.diet_type)
    except ValueError:
        diet_type = DietType.STANDARD
    
    # Calculate requirements
    requirements = nutrient_analyzer.get_daily_requirements(
        age=patient.age,
        gender=patient.gender.value,
        weight_kg=float(patient.weight_kg) if patient.weight_kg else None,
        height_cm=float(patient.height_cm) if patient.height_cm else None,
        activity_level=activity
    )
    
    # Get allergies from patient record
    allergies = await crud.get_patient_allergies(db, patient_id)
    all_allergies = request.allergies + [a.allergen for a in allergies if a.allergy_type.value == "food"]
    
    # Generate meal plan
    plan = diet_planner.generate_meal_plan(
        requirements=requirements,
        diet_type=diet_type,
        allergies=all_allergies
    )
    
    plan["patient_id"] = str(patient_id)
    plan["patient_name"] = patient.full_name
    
    return plan


@router.post("/{patient_id}/weekly-plan")
async def generate_weekly_plan(
    patient_id: UUID,
    request: DietPlanRequest,
    db: AsyncSession = Depends(get_db)
):
    """Generate a personalized weekly meal plan."""
    patient = await crud.get_patient(db, patient_id)
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    
    try:
        activity = ActivityLevel(request.activity_level)
    except ValueError:
        activity = ActivityLevel.MODERATE
    
    try:
        diet_type = DietType(request.diet_type)
    except ValueError:
        diet_type = DietType.STANDARD
    
    requirements = nutrient_analyzer.get_daily_requirements(
        age=patient.age,
        gender=patient.gender.value,
        weight_kg=float(patient.weight_kg) if patient.weight_kg else None,
        height_cm=float(patient.height_cm) if patient.height_cm else None,
        activity_level=activity
    )
    
    allergies = await crud.get_patient_allergies(db, patient_id)
    all_allergies = request.allergies + [a.allergen for a in allergies if a.allergy_type.value == "food"]
    
    plan = diet_planner.generate_weekly_plan(
        requirements=requirements,
        diet_type=diet_type,
        allergies=all_allergies
    )
    
    plan["patient_id"] = str(patient_id)
    plan["patient_name"] = patient.full_name
    
    return plan
