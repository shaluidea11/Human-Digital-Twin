"""
Physiological Curves.

Replaces hard thresholds with continuous mathematical functions.
All functions are deterministic (same input = same output).

Key curves:
- eGFR → drug clearance (sigmoid decay)
- Age → organ reserve (linear decline)
- Dose → effect (Emax model)
- Time → drug concentration (pharmacokinetic curves)
"""
import math
from dataclasses import dataclass
from typing import Dict, Any, Callable, Optional
from enum import Enum


class CurveType(str, Enum):
    """Types of physiological curves."""
    SIGMOID = "sigmoid"
    EXPONENTIAL_DECAY = "exponential_decay"
    LINEAR = "linear"
    EMAX = "emax"  # Hill equation for dose-response
    HILL = "hill"  # Generalized Hill equation


@dataclass
class CurveParameters:
    """Parameters for a physiological curve."""
    curve_type: CurveType
    params: Dict[str, float]
    description: str
    source: str = "Clinical Pharmacology"


class PhysiologicalCurves:
    """
    Library of continuous physiological curves.
    
    Replaces discrete thresholds with smooth mathematical functions.
    All functions are pure (no side effects, deterministic).
    """
    
    # =========================================================================
    # Core Mathematical Functions
    # =========================================================================
    
    @staticmethod
    def sigmoid(x: float, x50: float, slope: float = 1.0, ymin: float = 0.0, ymax: float = 1.0) -> float:
        """
        Sigmoidal curve (S-shaped).
        
        Args:
            x: Input value
            x50: Value at which output is 50% of max
            slope: Steepness of the curve
            ymin: Minimum output value
            ymax: Maximum output value
            
        Returns:
            Output value between ymin and ymax
        """
        # Avoid overflow
        exponent = -slope * (x - x50)
        if exponent > 700:
            return ymin
        elif exponent < -700:
            return ymax
        
        return ymin + (ymax - ymin) / (1 + math.exp(exponent))
    
    @staticmethod
    def exponential_decay(t: float, initial: float, half_life: float) -> float:
        """
        Exponential decay curve (drug elimination).
        
        Args:
            t: Time since start
            initial: Initial value (e.g., peak concentration)
            half_life: Time for value to decrease by 50%
            
        Returns:
            Value at time t
        """
        if half_life <= 0:
            return 0.0
        k = math.log(2) / half_life
        return initial * math.exp(-k * t)
    
    @staticmethod
    def linear_decline(x: float, start_value: float, end_value: float, start_x: float, end_x: float) -> float:
        """
        Linear decline curve (e.g., organ reserve with age).
        
        Args:
            x: Input value (e.g., age)
            start_value: Value at start_x
            end_value: Value at end_x
            start_x: X value where decline starts
            end_x: X value where decline ends
            
        Returns:
            Interpolated value (clamped to [end_value, start_value])
        """
        if x <= start_x:
            return start_value
        if x >= end_x:
            return end_value
        
        slope = (end_value - start_value) / (end_x - start_x)
        return start_value + slope * (x - start_x)
    
    @staticmethod
    def emax(concentration: float, emax: float, ec50: float, baseline: float = 0.0) -> float:
        """
        Emax model (dose-response curve).
        
        Used for drug effect vs concentration.
        
        Args:
            concentration: Drug concentration
            emax: Maximum effect
            ec50: Concentration at 50% of max effect
            baseline: Baseline effect without drug
            
        Returns:
            Effect at given concentration
        """
        if ec50 <= 0 or concentration < 0:
            return baseline
        
        effect = (emax * concentration) / (ec50 + concentration)
        return baseline + effect
    
    @staticmethod
    def hill(concentration: float, emax: float, ec50: float, n: float = 1.0, baseline: float = 0.0) -> float:
        """
        Hill equation (generalized dose-response with cooperativity).
        
        Args:
            concentration: Drug concentration
            emax: Maximum effect
            ec50: Concentration at 50% of max effect
            n: Hill coefficient (cooperativity)
            baseline: Baseline effect without drug
            
        Returns:
            Effect at given concentration
        """
        if ec50 <= 0 or concentration < 0:
            return baseline
        
        c_n = concentration ** n
        ec50_n = ec50 ** n
        effect = (emax * c_n) / (ec50_n + c_n)
        return baseline + effect
    
    # =========================================================================
    # Physiological Relationships
    # =========================================================================
    
    @staticmethod
    def egfr_drug_clearance_factor(egfr: float) -> float:
        """
        Calculate drug clearance factor based on eGFR.
        
        Normal eGFR ~90-120 mL/min/1.73m² → factor = 1.0
        Low eGFR (kidney impairment) → factor < 1.0
        
        Clinical Reference: Cockcroft-Gault and CKD-EPI adjustments
        
        Args:
            egfr: Estimated glomerular filtration rate (mL/min/1.73m²)
            
        Returns:
            Clearance factor (0.2 - 1.0)
        """
        # Sigmoid curve: full clearance at eGFR > 90, reduced at lower values
        # Minimum clearance factor of 0.2 (hepatic backup)
        return PhysiologicalCurves.sigmoid(
            x=egfr,
            x50=45.0,  # 50% reduction at eGFR 45 (Stage 3b CKD)
            slope=0.05,
            ymin=0.2,  # Minimum clearance even with severe kidney failure
            ymax=1.0
        )
    
    @staticmethod
    def age_organ_reserve(age: float, organ: str) -> float:
        """
        Calculate organ functional reserve based on age.
        
        Organs lose reserve capacity with age, affecting drug tolerance.
        
        Args:
            age: Patient age in years
            organ: Organ name (kidney, liver, heart)
            
        Returns:
            Reserve factor (0.5 - 1.0)
        """
        # Organ-specific decline rates
        decline_rates = {
            "kidney": {"start_age": 30, "end_age": 90, "min_reserve": 0.5},
            "liver": {"start_age": 40, "end_age": 90, "min_reserve": 0.6},
            "heart": {"start_age": 35, "end_age": 90, "min_reserve": 0.55},
            "lung": {"start_age": 25, "end_age": 85, "min_reserve": 0.5},
            "brain": {"start_age": 45, "end_age": 90, "min_reserve": 0.65}
        }
        
        params = decline_rates.get(organ.lower(), {"start_age": 40, "end_age": 90, "min_reserve": 0.6})
        
        return PhysiologicalCurves.linear_decline(
            x=age,
            start_value=1.0,
            end_value=params["min_reserve"],
            start_x=params["start_age"],
            end_x=params["end_age"]
        )
    
    @staticmethod
    def drug_concentration(
        time_hours: float,
        dose_mg: float,
        bioavailability: float,
        volume_of_distribution: float,
        half_life_hours: float,
        absorption_rate: float = 1.0
    ) -> float:
        """
        Calculate plasma drug concentration over time (one-compartment model).
        
        Simplified PK model for oral administration.
        
        Args:
            time_hours: Time since dose (hours)
            dose_mg: Dose administered (mg)
            bioavailability: Fraction absorbed (0-1)
            volume_of_distribution: Vd in liters
            half_life_hours: Elimination half-life (hours)
            absorption_rate: Ka absorption rate constant (hr⁻¹)
            
        Returns:
            Plasma concentration (mg/L)
        """
        if volume_of_distribution <= 0 or half_life_hours <= 0:
            return 0.0
        
        # Elimination rate constant
        ke = math.log(2) / half_life_hours
        
        # Absorbed dose
        absorbed_dose = dose_mg * bioavailability
        
        # One-compartment model with first-order absorption
        if abs(absorption_rate - ke) < 0.001:
            # Special case: ka ≈ ke (flip-flop kinetics)
            concentration = (absorbed_dose / volume_of_distribution) * ke * time_hours * math.exp(-ke * time_hours)
        else:
            # General case
            concentration = (absorbed_dose * absorption_rate / (volume_of_distribution * (absorption_rate - ke))) * \
                           (math.exp(-ke * time_hours) - math.exp(-absorption_rate * time_hours))
        
        return max(0.0, concentration)
    
    @staticmethod
    def drug_effect(
        concentration: float,
        ec50: float,
        emax: float,
        hill_coefficient: float = 1.0,
        baseline: float = 0.0
    ) -> float:
        """
        Calculate drug effect from concentration (PD model).
        
        Uses Hill equation for dose-response.
        
        Args:
            concentration: Plasma concentration
            ec50: Concentration at 50% effect
            emax: Maximum effect
            hill_coefficient: Steepness (n)
            baseline: Effect at zero concentration
            
        Returns:
            Effect magnitude
        """
        return PhysiologicalCurves.hill(
            concentration=concentration,
            emax=emax,
            ec50=ec50,
            n=hill_coefficient,
            baseline=baseline
        )
    
    @staticmethod
    def stress_recovery_rate(current_stress: float, max_recovery_rate: float = 0.1) -> float:
        """
        Calculate organ stress recovery rate.
        
        Recovery is faster at high stress, slower at low stress.
        (Homeostatic regulation)
        
        Args:
            current_stress: Current stress level (0-1)
            max_recovery_rate: Maximum recovery per time unit
            
        Returns:
            Recovery rate (stress units per time unit)
        """
        # Faster recovery when more stressed, slower as approaching baseline
        return max_recovery_rate * current_stress
    
    @staticmethod
    def hypotension_risk(systolic_bp: float) -> float:
        """
        Calculate hypotension risk from blood pressure.
        
        Risk increases sigmoidally as BP drops below 90 mmHg.
        
        Args:
            systolic_bp: Systolic blood pressure (mmHg)
            
        Returns:
            Risk score (0-1)
        """
        # Risk increases as BP drops below 90
        return 1.0 - PhysiologicalCurves.sigmoid(
            x=systolic_bp,
            x50=85.0,  # 50% risk at 85 mmHg
            slope=0.15,
            ymin=0.0,
            ymax=1.0
        )
    
    @staticmethod
    def bradycardia_risk(heart_rate: float) -> float:
        """
        Calculate bradycardia risk from heart rate.
        
        Risk increases as HR drops below 60 bpm.
        
        Args:
            heart_rate: Heart rate (bpm)
            
        Returns:
            Risk score (0-1)
        """
        return 1.0 - PhysiologicalCurves.sigmoid(
            x=heart_rate,
            x50=50.0,  # 50% risk at 50 bpm
            slope=0.2,
            ymin=0.0,
            ymax=1.0
        )
    
    @staticmethod
    def hyperkalemia_risk(potassium: float) -> float:
        """
        Calculate hyperkalemia risk from serum potassium.
        
        Risk increases as K+ rises above 5.0 mEq/L.
        
        Args:
            potassium: Serum potassium (mEq/L)
            
        Returns:
            Risk score (0-1)
        """
        return PhysiologicalCurves.sigmoid(
            x=potassium,
            x50=5.8,  # 50% risk at 5.8 mEq/L
            slope=1.5,
            ymin=0.0,
            ymax=1.0
        )
