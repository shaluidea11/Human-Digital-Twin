"""
Adherence Modeling.

Simulates real-world medication adherence:
- Missed doses
- Partial compliance
- Timing variations

HUGE real-world relevance - perfect adherence is rare.
"""
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Tuple
from enum import Enum
import math
import random
from datetime import datetime, timedelta


class AdherenceLevel(str, Enum):
    """Adherence level categories."""
    EXCELLENT = "excellent"  # 95%+ adherence
    GOOD = "good"            # 80-94% adherence
    MODERATE = "moderate"    # 50-79% adherence
    POOR = "poor"            # <50% adherence


@dataclass
class AdherenceProfile:
    """
    Patient adherence profile.
    
    Based on real-world adherence research.
    """
    overall_adherence_rate: float = 0.8  # 80% default
    
    # Timing variations (standard deviation in hours)
    dose_timing_variation: float = 2.0
    
    # Missed dose patterns
    weekend_penalty: float = 0.1  # 10% more likely to miss on weekends
    evening_penalty: float = 0.05  # 5% more likely to miss evening doses
    
    # Complexity factors
    multiple_medications_penalty: float = 0.05  # Per additional medication
    complex_schedule_penalty: float = 0.1  # For non-once-daily dosing
    
    # Improvement factors
    reminder_system_bonus: float = 0.1
    caregiver_support_bonus: float = 0.15
    
    @property
    def adherence_level(self) -> AdherenceLevel:
        """Categorize adherence level."""
        if self.overall_adherence_rate >= 0.95:
            return AdherenceLevel.EXCELLENT
        elif self.overall_adherence_rate >= 0.80:
            return AdherenceLevel.GOOD
        elif self.overall_adherence_rate >= 0.50:
            return AdherenceLevel.MODERATE
        else:
            return AdherenceLevel.POOR


@dataclass
class AdherenceEvent:
    """A single adherence event (dose taken or missed)."""
    scheduled_time: float  # Hours from simulation start
    drug_name: str
    dose_mg: float
    was_taken: bool
    actual_time: Optional[float] = None  # If taken, when
    dose_fraction: float = 1.0  # Partial dose (e.g., 0.5 for half dose)


@dataclass
class AdherenceSimulationResult:
    """Results of adherence simulation."""
    profile: AdherenceProfile
    total_scheduled_doses: int
    doses_taken: int
    doses_missed: int
    partial_doses: int
    effective_adherence_rate: float
    events: List[AdherenceEvent]
    
    # Impact metrics
    peak_concentration_reduction: float
    trough_concentration_increase: float
    therapeutic_coverage_percent: float
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "adherence_rate": round(self.effective_adherence_rate * 100, 1),
            "total_doses": self.total_scheduled_doses,
            "taken": self.doses_taken,
            "missed": self.doses_missed,
            "partial": self.partial_doses,
            "impact": {
                "peak_reduction_percent": round(self.peak_concentration_reduction * 100, 1),
                "trough_increase_percent": round(self.trough_concentration_increase * 100, 1),
                "therapeutic_coverage_percent": round(self.therapeutic_coverage_percent, 1)
            }
        }


class AdherenceSimulator:
    """
    Simulates realistic medication adherence patterns.
    
    Integrates with BiologicalSimulator to model real-world effects.
    """
    
    # Adherence rates by condition (from literature)
    CONDITION_ADHERENCE_RATES = {
        "hypertension": 0.65,
        "diabetes": 0.70,
        "depression": 0.55,
        "chronic_pain": 0.60,
        "heart_failure": 0.75,  # Higher due to symptom relief
        "asthma": 0.50,  # Often as-needed
    }
    
    # Medication complexity factors
    COMPLEXITY_FACTORS = {
        "once_daily": 1.0,
        "twice_daily": 0.9,
        "three_times_daily": 0.8,
        "four_times_daily": 0.7,
        "with_food": 0.95,
        "empty_stomach": 0.9,
        "refrigerated": 0.85,
    }
    
    def __init__(self, random_seed: Optional[int] = None):
        """
        Initialize simulator.
        
        Args:
            random_seed: Optional seed for reproducibility
        """
        if random_seed is not None:
            random.seed(random_seed)
    
    def estimate_adherence_profile(
        self,
        patient_age: float,
        conditions: List[str],
        num_medications: int,
        dosing_frequency: str = "once_daily",
        has_reminders: bool = False,
        has_caregiver: bool = False
    ) -> AdherenceProfile:
        """
        Estimate patient's likely adherence profile.
        
        Based on demographic and clinical factors.
        """
        # Start with base rate (population average is ~50% for chronic meds)
        base_rate = 0.65
        
        # Adjust for conditions
        condition_rates = [
            self.CONDITION_ADHERENCE_RATES.get(c.lower(), 0.65)
            for c in conditions
        ]
        if condition_rates:
            base_rate = sum(condition_rates) / len(condition_rates)
        
        # Adjust for complexity
        complexity_factor = self.COMPLEXITY_FACTORS.get(dosing_frequency, 0.9)
        base_rate *= complexity_factor
        
        # Adjust for number of medications
        if num_medications > 1:
            base_rate -= 0.03 * (num_medications - 1)  # 3% per additional med
        
        # Age factors (elderly may have more issues, but also more routine)
        if patient_age > 75:
            base_rate -= 0.05  # Slight decrease
        elif patient_age < 40:
            base_rate -= 0.10  # Younger patients often less adherent
        
        # Support factors
        if has_reminders:
            base_rate += 0.10
        if has_caregiver:
            base_rate += 0.15
        
        # Clamp
        base_rate = max(0.2, min(0.98, base_rate))
        
        return AdherenceProfile(
            overall_adherence_rate=base_rate,
            reminder_system_bonus=0.1 if has_reminders else 0,
            caregiver_support_bonus=0.15 if has_caregiver else 0
        )
    
    def simulate_adherence(
        self,
        profile: AdherenceProfile,
        drugs: List[Dict[str, Any]],
        duration_hours: float,
        deterministic: bool = False
    ) -> AdherenceSimulationResult:
        """
        Simulate adherence pattern over time.
        
        Args:
            profile: Patient's adherence profile
            drugs: List of drugs with name, dose_mg, frequency_hours
            duration_hours: Simulation duration
            deterministic: If True, use expected values instead of random
            
        Returns:
            AdherenceSimulationResult with detailed events
        """
        events = []
        total_scheduled = 0
        doses_taken = 0
        partial_doses = 0
        
        for drug in drugs:
            drug_name = drug.get("drug_name", "Unknown")
            dose_mg = drug.get("dose_mg", 0)
            frequency = drug.get("frequency_hours", 24)
            
            # Calculate number of doses
            num_doses = int(duration_hours / frequency) + 1
            
            for i in range(num_doses):
                scheduled_time = i * frequency
                total_scheduled += 1
                
                # Determine if dose is taken
                if deterministic:
                    # Use expected value
                    was_taken = profile.overall_adherence_rate >= 0.5
                    dose_fraction = profile.overall_adherence_rate
                else:
                    # Random with profile probability
                    effective_rate = profile.overall_adherence_rate
                    
                    # Weekend penalty (assuming 24h = 1 day)
                    day_of_sim = int(scheduled_time / 24) % 7
                    if day_of_sim in [5, 6]:  # Weekend
                        effective_rate -= profile.weekend_penalty
                    
                    # Evening penalty
                    hour_of_day = int(scheduled_time % 24)
                    if hour_of_day >= 18:  # Evening
                        effective_rate -= profile.evening_penalty
                    
                    was_taken = random.random() < effective_rate
                    
                    # Partial dose possibility
                    if was_taken and random.random() < 0.05:  # 5% chance of partial dose
                        dose_fraction = random.choice([0.5, 0.75])
                    else:
                        dose_fraction = 1.0
                
                # Timing variation
                if was_taken:
                    if deterministic:
                        actual_time = scheduled_time
                    else:
                        timing_offset = random.gauss(0, profile.dose_timing_variation)
                        actual_time = max(0, scheduled_time + timing_offset)
                    
                    doses_taken += 1
                    if dose_fraction < 1.0:
                        partial_doses += 1
                else:
                    actual_time = None
                    dose_fraction = 0
                
                events.append(AdherenceEvent(
                    scheduled_time=scheduled_time,
                    drug_name=drug_name,
                    dose_mg=dose_mg,
                    was_taken=was_taken,
                    actual_time=actual_time,
                    dose_fraction=dose_fraction
                ))
        
        # Calculate effective adherence
        if total_scheduled > 0:
            effective_rate = sum(e.dose_fraction for e in events) / total_scheduled
        else:
            effective_rate = 1.0
        
        # Calculate pharmacokinetic impact
        pk_impact = self._calculate_pk_impact(events, profile)
        
        return AdherenceSimulationResult(
            profile=profile,
            total_scheduled_doses=total_scheduled,
            doses_taken=doses_taken,
            doses_missed=total_scheduled - doses_taken,
            partial_doses=partial_doses,
            effective_adherence_rate=effective_rate,
            events=events,
            peak_concentration_reduction=pk_impact["peak_reduction"],
            trough_concentration_increase=pk_impact["trough_increase"],
            therapeutic_coverage_percent=pk_impact["coverage"]
        )
    
    def _calculate_pk_impact(
        self,
        events: List[AdherenceEvent],
        profile: AdherenceProfile
    ) -> Dict[str, float]:
        """
        Estimate pharmacokinetic impact of non-adherence.
        
        Simplified model based on adherence rate.
        """
        if not events:
            return {"peak_reduction": 0, "trough_increase": 0, "coverage": 100}
        
        effective_rate = sum(e.dose_fraction for e in events) / len(events)
        
        # Peak concentration reduction
        # Missed doses reduce steady-state peak
        peak_reduction = 1 - effective_rate
        
        # Trough concentration impact
        # Irregular dosing can cause both highs and lows
        # Simplified: assume troughs are worse with poor adherence
        trough_increase = peak_reduction * 1.5  # Troughs affected more
        
        # Therapeutic coverage (time above minimum effective concentration)
        # Perfect adherence = ~95% coverage, poor = much less
        coverage = max(20, 95 * effective_rate)
        
        return {
            "peak_reduction": peak_reduction,
            "trough_increase": min(1, trough_increase),
            "coverage": coverage
        }
    
    def compare_adherence_scenarios(
        self,
        drugs: List[Dict[str, Any]],
        duration_hours: float = 168,  # 1 week
        scenarios: Optional[Dict[str, AdherenceProfile]] = None
    ) -> Dict[str, AdherenceSimulationResult]:
        """
        Compare multiple adherence scenarios.
        
        Useful for demonstrating impact of interventions.
        """
        if scenarios is None:
            scenarios = {
                "perfect": AdherenceProfile(overall_adherence_rate=1.0),
                "excellent": AdherenceProfile(overall_adherence_rate=0.95),
                "good": AdherenceProfile(overall_adherence_rate=0.80),
                "typical": AdherenceProfile(overall_adherence_rate=0.65),
                "poor": AdherenceProfile(overall_adherence_rate=0.40),
            }
        
        results = {}
        for name, profile in scenarios.items():
            results[name] = self.simulate_adherence(
                profile=profile,
                drugs=drugs,
                duration_hours=duration_hours,
                deterministic=True  # For fair comparison
            )
        
        return results
