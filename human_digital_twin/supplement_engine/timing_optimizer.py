"""
Supplement Timing Optimizer.
Generates optimal schedules to maximize absorption and minimize interactions.
"""
from dataclasses import dataclass
from typing import Dict, List, Optional, Any
from datetime import time

from .supplement_db import SupplementDatabase, SupplementInfo, TimingRecommendation


@dataclass
class ScheduledSupplement:
    """A supplement with scheduled time."""
    name: str
    time: str
    timing_rationale: str
    with_food: bool
    notes: List[str]


@dataclass
class DailySchedule:
    """Complete daily supplement schedule."""
    morning_empty: List[ScheduledSupplement]
    morning_with_breakfast: List[ScheduledSupplement]
    afternoon: List[ScheduledSupplement]
    evening_with_dinner: List[ScheduledSupplement]
    bedtime: List[ScheduledSupplement]
    warnings: List[str]


class TimingOptimizer:
    """
    Optimizes supplement timing for maximum absorption and minimal interactions.
    """
    
    # Supplements that should be separated
    SEPARATION_RULES = {
        ("iron", "calcium"): "Take 2+ hours apart - compete for absorption",
        ("iron", "zinc"): "Take 2+ hours apart - compete for absorption",
        ("calcium", "zinc"): "Take 2+ hours apart - compete for absorption",
        ("calcium", "magnesium"): "Take separately in split doses",
        ("iron", "vitamin_e"): "Iron may oxidize vitamin E",
    }
    
    # Synergistic combinations
    SYNERGY_RULES = {
        ("vitamin_d", "calcium"): "Vitamin D enhances calcium absorption",
        ("vitamin_d", "magnesium"): "Magnesium activates vitamin D",
        ("iron", "vitamin_c"): "Vitamin C greatly enhances iron absorption",
        ("vitamin_d", "vitamin_k"): "Work together for bone and cardiovascular health",
    }
    
    def __init__(self):
        self.supplement_db = SupplementDatabase()
    
    def optimize_schedule(
        self,
        supplements: List[str],
        medications: Optional[List[str]] = None,
        wake_time: str = "07:00",
        bed_time: str = "22:00",
        meal_times: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Generate optimized supplement schedule.
        
        Args:
            supplements: List of supplement names
            medications: List of current medications
            wake_time: Wake up time (HH:MM)
            bed_time: Bedtime (HH:MM)
            meal_times: Dict with breakfast, lunch, dinner times
        
        Returns:
            Optimized schedule with timing and rationale
        """
        medications = medications or []
        meal_times = meal_times or {
            "breakfast": "08:00",
            "lunch": "12:30",
            "dinner": "18:30"
        }
        
        # Get supplement info
        supp_info = {}
        for supp in supplements:
            info = self.supplement_db.get_supplement(supp)
            if info:
                supp_info[supp] = info
        
        # Categorize by timing preference
        morning_empty = []
        morning_food = []
        evening_food = []
        bedtime = []
        anytime = []
        
        for supp_name, info in supp_info.items():
            primary_timing = info.timing[0] if info.timing else TimingRecommendation.ANY_TIME
            
            if primary_timing == TimingRecommendation.EMPTY_STOMACH:
                morning_empty.append(supp_name)
            elif primary_timing == TimingRecommendation.MORNING:
                if TimingRecommendation.WITH_FOOD in info.timing:
                    morning_food.append(supp_name)
                else:
                    morning_empty.append(supp_name)
            elif primary_timing == TimingRecommendation.EVENING:
                evening_food.append(supp_name)
            elif primary_timing == TimingRecommendation.BEFORE_BED:
                bedtime.append(supp_name)
            elif primary_timing == TimingRecommendation.WITH_FOOD:
                morning_food.append(supp_name)  # Default to morning
            else:
                anytime.append(supp_name)
        
        # Check for conflicts and generate warnings
        warnings = []
        schedule_notes = []
        
        # Check separation rules
        all_supps = set(supplements)
        for (supp1, supp2), reason in self.SEPARATION_RULES.items():
            if supp1 in all_supps and supp2 in all_supps:
                warnings.append(f"⚠️ {supp1.title()} and {supp2.title()}: {reason}")
                # Move one to different time
                if supp1 in morning_food and supp2 in morning_food:
                    morning_food.remove(supp2)
                    evening_food.append(supp2)
        
        # Check synergies
        synergies = []
        for (supp1, supp2), reason in self.SYNERGY_RULES.items():
            if supp1 in all_supps and supp2 in all_supps:
                synergies.append(f"✓ {supp1.title()} + {supp2.title()}: {reason}")
        
        # Check medication interactions
        med_warnings = []
        for supp_name, info in supp_info.items():
            for med in medications:
                interaction = self.supplement_db.check_interaction(supp_name, med)
                if interaction:
                    med_warnings.append(f"⚠️ {interaction}")
        
        # Build schedule
        schedule = {
            "wake_time": wake_time,
            "bed_time": bed_time,
            "meal_times": meal_times,
            "schedule": {
                "morning_pre_breakfast": {
                    "time": wake_time,
                    "instruction": "Take on empty stomach with water",
                    "supplements": self._build_scheduled_list(morning_empty, supp_info)
                },
                "with_breakfast": {
                    "time": meal_times["breakfast"],
                    "instruction": "Take with breakfast",
                    "supplements": self._build_scheduled_list(morning_food, supp_info)
                },
                "with_dinner": {
                    "time": meal_times["dinner"],
                    "instruction": "Take with dinner",
                    "supplements": self._build_scheduled_list(evening_food, supp_info)
                },
                "before_bed": {
                    "time": bed_time,
                    "instruction": "Take 30 minutes before bed",
                    "supplements": self._build_scheduled_list(bedtime, supp_info)
                }
            },
            "synergies": synergies,
            "warnings": warnings,
            "medication_interactions": med_warnings,
            "general_tips": [
                "Take supplements consistently at the same time daily",
                "Drink plenty of water with supplements",
                "Fat-soluble vitamins (A, D, E, K) absorb better with fatty meals",
                "Space iron and calcium at least 2 hours apart",
                "If GI upset occurs, try taking with food"
            ]
        }
        
        return schedule
    
    def _build_scheduled_list(
        self,
        supplements: List[str],
        supp_info: Dict[str, SupplementInfo]
    ) -> List[Dict[str, Any]]:
        """Build list of scheduled supplements with details."""
        result = []
        for supp in supplements:
            info = supp_info.get(supp)
            if info:
                result.append({
                    "name": info.name,
                    "dosage": info.common_dosage,
                    "key_benefit": info.benefits[0] if info.benefits else "",
                    "take_with": info.absorption_enhancers[:2] if info.absorption_enhancers else [],
                    "avoid_with": info.absorption_inhibitors[:2] if info.absorption_inhibitors else []
                })
        return result
    
    def check_safety(
        self,
        supplements: List[str],
        medications: List[str]
    ) -> Dict[str, Any]:
        """
        Check supplement-medication and supplement-supplement safety.
        
        Returns:
            Safety report with interactions and warnings
        """
        warnings = []
        critical = []
        safe_combinations = []
        
        # Check supplement-medication interactions
        for supp_name in supplements:
            info = self.supplement_db.get_supplement(supp_name)
            if not info:
                continue
            
            for med in medications:
                interaction = self.supplement_db.check_interaction(supp_name, med)
                if interaction:
                    # Check severity
                    if any(word in interaction.lower() for word in ["blood thinner", "warfarin", "avoid"]):
                        critical.append(interaction)
                    else:
                        warnings.append(interaction)
        
        # Check supplement-supplement interactions
        for i, supp1 in enumerate(supplements):
            for supp2 in supplements[i+1:]:
                key = tuple(sorted([supp1.lower(), supp2.lower()]))
                if key in self.SEPARATION_RULES:
                    warnings.append(
                        f"{supp1.title()} + {supp2.title()}: {self.SEPARATION_RULES[key]}"
                    )
        
        # Check for safe limit exceedance
        for supp_name in supplements:
            info = self.supplement_db.get_supplement(supp_name)
            if info and info.upper_limit:
                warnings.append(
                    f"Note: {info.name} upper limit is {info.upper_limit}/day"
                )
        
        return {
            "is_safe": len(critical) == 0,
            "critical_interactions": critical,
            "warnings": warnings,
            "recommendation": "Consult healthcare provider" if critical else "Generally safe with precautions"
        }
