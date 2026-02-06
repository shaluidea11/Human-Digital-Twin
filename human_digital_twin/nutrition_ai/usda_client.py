"""
USDA FoodData Central API Client.
Provides access to comprehensive food and nutrient data.
"""
from typing import Dict, List, Optional, Any
import httpx


class USDAClient:
    """
    Client for USDA FoodData Central API.
    
    API Documentation: https://fdc.nal.usda.gov/api-guide.html
    """
    
    BASE_URL = "https://api.nal.usda.gov/fdc/v1"
    
    def __init__(self, api_key: str = "DEMO_KEY"):
        """
        Initialize USDA client.
        
        Args:
            api_key: USDA API key (DEMO_KEY works for limited requests)
        """
        self.api_key = api_key
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def close(self):
        """Close the HTTP client."""
        await self.client.aclose()
    
    async def search_foods(
        self,
        query: str,
        page_size: int = 25,
        data_type: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Search for foods by name or description.
        
        Args:
            query: Search query (e.g., "apple", "chicken breast")
            page_size: Number of results to return (max 50)
            data_type: Filter by data type ["Branded", "Foundation", "SR Legacy"]
        
        Returns:
            Dict with search results including food items
        """
        params = {
            "api_key": self.api_key,
            "query": query,
            "pageSize": min(page_size, 50),
        }
        
        if data_type:
            params["dataType"] = data_type
        
        try:
            response = await self.client.get(
                f"{self.BASE_URL}/foods/search",
                params=params
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError as e:
            return {"error": str(e), "foods": []}
    
    async def get_food(self, fdc_id: int) -> Optional[Dict[str, Any]]:
        """
        Get detailed information for a specific food item.
        
        Args:
            fdc_id: FoodData Central ID
        
        Returns:
            Detailed food data including all nutrients
        """
        try:
            response = await self.client.get(
                f"{self.BASE_URL}/food/{fdc_id}",
                params={"api_key": self.api_key}
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError:
            return None
    
    async def get_foods(self, fdc_ids: List[int]) -> List[Dict[str, Any]]:
        """
        Get multiple foods by their FDC IDs.
        
        Args:
            fdc_ids: List of FoodData Central IDs
        
        Returns:
            List of food data dictionaries
        """
        try:
            response = await self.client.post(
                f"{self.BASE_URL}/foods",
                params={"api_key": self.api_key},
                json={"fdcIds": fdc_ids}
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPError:
            return []
    
    def extract_nutrients(self, food_data: Dict[str, Any]) -> Dict[str, float]:
        """
        Extract key nutrients from food data.
        
        Args:
            food_data: Raw food data from API
        
        Returns:
            Dict mapping nutrient names to values (per 100g)
        """
        nutrients = {}
        nutrient_mapping = {
            1003: "protein",        # Protein
            1004: "fat",            # Total lipid (fat)
            1005: "carbohydrates",  # Carbohydrate, by difference
            1008: "calories",       # Energy (kcal)
            1079: "fiber",          # Fiber, total dietary
            1087: "calcium",        # Calcium
            1089: "iron",           # Iron
            1090: "magnesium",      # Magnesium
            1092: "potassium",      # Potassium
            1093: "sodium",         # Sodium
            1095: "zinc",           # Zinc
            1104: "vitamin_a",      # Vitamin A
            1162: "vitamin_c",      # Vitamin C
            1165: "vitamin_b1",     # Thiamin
            1166: "vitamin_b2",     # Riboflavin
            1167: "vitamin_b3",     # Niacin
            1175: "vitamin_b6",     # Vitamin B-6
            1177: "folate",         # Folate
            1178: "vitamin_b12",    # Vitamin B-12
            1114: "vitamin_d",      # Vitamin D
            1109: "vitamin_e",      # Vitamin E
            1185: "vitamin_k",      # Vitamin K
            1253: "cholesterol",    # Cholesterol
            1258: "saturated_fat",  # Fatty acids, total saturated
            2000: "sugar",          # Total Sugar
        }
        
        food_nutrients = food_data.get("foodNutrients", [])
        
        for nutrient in food_nutrients:
            nutrient_id = nutrient.get("nutrient", {}).get("id") or nutrient.get("nutrientId")
            value = nutrient.get("amount") or nutrient.get("value", 0)
            
            if nutrient_id in nutrient_mapping:
                nutrients[nutrient_mapping[nutrient_id]] = value or 0
        
        return nutrients
    
    async def get_food_with_nutrients(self, query: str) -> Optional[Dict[str, Any]]:
        """
        Search for a food and return first result with nutrients.
        
        Args:
            query: Food name to search
        
        Returns:
            Food data with extracted nutrients
        """
        search_result = await self.search_foods(query, page_size=1)
        foods = search_result.get("foods", [])
        
        if not foods:
            return None
        
        food = foods[0]
        nutrients = self.extract_nutrients(food)
        
        return {
            "fdc_id": food.get("fdcId"),
            "name": food.get("description", query),
            "brand": food.get("brandOwner"),
            "category": food.get("foodCategory"),
            "serving_size": food.get("servingSize", 100),
            "serving_unit": food.get("servingSizeUnit", "g"),
            "nutrients_per_100g": nutrients
        }


# Common foods database for offline fallback
COMMON_FOODS_DB = {
    "apple": {
        "name": "Apple, raw, with skin",
        "serving_size": 182,
        "serving_unit": "g",
        "nutrients_per_100g": {
            "calories": 52, "protein": 0.3, "carbohydrates": 14,
            "fat": 0.2, "fiber": 2.4, "sugar": 10, "vitamin_c": 4.6
        }
    },
    "banana": {
        "name": "Banana, raw",
        "serving_size": 118,
        "serving_unit": "g",
        "nutrients_per_100g": {
            "calories": 89, "protein": 1.1, "carbohydrates": 23,
            "fat": 0.3, "fiber": 2.6, "sugar": 12, "potassium": 358
        }
    },
    "chicken breast": {
        "name": "Chicken, breast, meat only, cooked, grilled",
        "serving_size": 172,
        "serving_unit": "g",
        "nutrients_per_100g": {
            "calories": 165, "protein": 31, "carbohydrates": 0,
            "fat": 3.6, "cholesterol": 85, "sodium": 74
        }
    },
    "salmon": {
        "name": "Salmon, Atlantic, cooked",
        "serving_size": 154,
        "serving_unit": "g",
        "nutrients_per_100g": {
            "calories": 208, "protein": 20, "carbohydrates": 0,
            "fat": 13, "omega_3": 2.3, "vitamin_d": 11
        }
    },
    "egg": {
        "name": "Egg, whole, cooked, hard-boiled",
        "serving_size": 50,
        "serving_unit": "g",
        "nutrients_per_100g": {
            "calories": 155, "protein": 13, "carbohydrates": 1.1,
            "fat": 11, "cholesterol": 373, "vitamin_b12": 0.9
        }
    },
    "rice": {
        "name": "Rice, white, cooked",
        "serving_size": 158,
        "serving_unit": "g",
        "nutrients_per_100g": {
            "calories": 130, "protein": 2.7, "carbohydrates": 28,
            "fat": 0.3, "fiber": 0.4, "iron": 0.2
        }
    },
    "broccoli": {
        "name": "Broccoli, cooked, boiled",
        "serving_size": 156,
        "serving_unit": "g",
        "nutrients_per_100g": {
            "calories": 35, "protein": 2.4, "carbohydrates": 7,
            "fat": 0.4, "fiber": 3.3, "vitamin_c": 65, "vitamin_k": 141
        }
    },
    "spinach": {
        "name": "Spinach, cooked, boiled",
        "serving_size": 180,
        "serving_unit": "g",
        "nutrients_per_100g": {
            "calories": 23, "protein": 2.9, "carbohydrates": 3.6,
            "fat": 0.4, "fiber": 2.4, "iron": 3.6, "vitamin_a": 524
        }
    },
    "almonds": {
        "name": "Almonds, dry roasted",
        "serving_size": 28,
        "serving_unit": "g",
        "nutrients_per_100g": {
            "calories": 598, "protein": 21, "carbohydrates": 20,
            "fat": 53, "fiber": 11, "vitamin_e": 26, "magnesium": 275
        }
    },
    "oatmeal": {
        "name": "Oatmeal, cooked",
        "serving_size": 234,
        "serving_unit": "g",
        "nutrients_per_100g": {
            "calories": 68, "protein": 2.4, "carbohydrates": 12,
            "fat": 1.4, "fiber": 1.7, "iron": 0.9
        }
    },
}
