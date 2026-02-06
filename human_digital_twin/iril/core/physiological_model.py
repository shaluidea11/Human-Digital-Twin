"""
PhysiologicalModel - ADME Simulation and Pharmacokinetics.

Simulates how drugs interact with the body over time using
clinical pharmacokinetics principles (Absorption, Distribution,
Metabolism, Excretion).
"""
import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple

from human_digital_twin.iril.schemas import (
    DrugKinetics,
    DrugEffect,
    PlasmaConcentration,
    AccumulationWarning,
    AlertSeverity
)


class PhysiologicalModel:
    """
    ADME (Absorption, Distribution, Metabolism, Excretion) simulation.
    Based on clinical pharmacokinetics data.
    
    This model provides:
    - Plasma concentration calculations at any time point
    - Drug effect predictions on biomarkers
    - Accumulation risk assessment
    - Drug-body interaction modeling
    """
    
    # Drug kinetics database
    # Data based on clinical pharmacology references
    DRUG_KINETICS: Dict[str, DrugKinetics] = {
        # Diabetes medications
        "metformin": DrugKinetics(
            drug_name="metformin",
            half_life_hours=6.2,
            peak_time_hours=2.5,
            bioavailability=0.55,
            volume_of_distribution_l_kg=0.5,
            protein_binding=0.0,
            renal_clearance_fraction=1.0,  # 100% renal
            hepatic_clearance_fraction=0.0,
            therapeutic_range_min=1.0,
            therapeutic_range_max=2.0
        ),
        "glipizide": DrugKinetics(
            drug_name="glipizide",
            half_life_hours=4.0,
            peak_time_hours=2.0,
            bioavailability=0.95,
            volume_of_distribution_l_kg=0.2,
            protein_binding=0.99,
            renal_clearance_fraction=0.1,
            hepatic_clearance_fraction=0.9
        ),
        
        # Cardiovascular medications
        "warfarin": DrugKinetics(
            drug_name="warfarin",
            half_life_hours=40.0,
            peak_time_hours=4.0,
            bioavailability=0.95,
            volume_of_distribution_l_kg=0.14,
            protein_binding=0.99,
            renal_clearance_fraction=0.0,
            hepatic_clearance_fraction=1.0,
            therapeutic_range_min=1.0,
            therapeutic_range_max=4.0
        ),
        "aspirin": DrugKinetics(
            drug_name="aspirin",
            half_life_hours=0.25,  # 15 minutes for aspirin, longer for salicylate
            peak_time_hours=0.5,
            bioavailability=0.70,
            volume_of_distribution_l_kg=0.15,
            protein_binding=0.90,
            renal_clearance_fraction=0.1,
            hepatic_clearance_fraction=0.9
        ),
        "atorvastatin": DrugKinetics(
            drug_name="atorvastatin",
            half_life_hours=14.0,
            peak_time_hours=2.0,
            bioavailability=0.14,
            volume_of_distribution_l_kg=5.5,
            protein_binding=0.98,
            renal_clearance_fraction=0.02,
            hepatic_clearance_fraction=0.98
        ),
        "lisinopril": DrugKinetics(
            drug_name="lisinopril",
            half_life_hours=12.0,
            peak_time_hours=7.0,
            bioavailability=0.25,
            volume_of_distribution_l_kg=1.7,
            protein_binding=0.0,
            renal_clearance_fraction=1.0,
            hepatic_clearance_fraction=0.0
        ),
        "amlodipine": DrugKinetics(
            drug_name="amlodipine",
            half_life_hours=40.0,
            peak_time_hours=8.0,
            bioavailability=0.65,
            volume_of_distribution_l_kg=21.0,
            protein_binding=0.93,
            renal_clearance_fraction=0.1,
            hepatic_clearance_fraction=0.9
        ),
        "metoprolol": DrugKinetics(
            drug_name="metoprolol",
            half_life_hours=4.0,
            peak_time_hours=1.5,
            bioavailability=0.50,
            volume_of_distribution_l_kg=5.6,
            protein_binding=0.12,
            renal_clearance_fraction=0.05,
            hepatic_clearance_fraction=0.95
        ),
        
        # Pain medications
        "acetaminophen": DrugKinetics(
            drug_name="acetaminophen",
            half_life_hours=2.5,
            peak_time_hours=1.0,
            bioavailability=0.85,
            volume_of_distribution_l_kg=1.0,
            protein_binding=0.25,
            renal_clearance_fraction=0.05,
            hepatic_clearance_fraction=0.95
        ),
        "ibuprofen": DrugKinetics(
            drug_name="ibuprofen",
            half_life_hours=2.0,
            peak_time_hours=1.5,
            bioavailability=0.80,
            volume_of_distribution_l_kg=0.15,
            protein_binding=0.99,
            renal_clearance_fraction=0.01,
            hepatic_clearance_fraction=0.99
        ),
        
        # Supplements
        "vitamin_d": DrugKinetics(
            drug_name="vitamin_d",
            half_life_hours=336.0,  # ~2 weeks
            peak_time_hours=12.0,
            bioavailability=0.80,
            volume_of_distribution_l_kg=0.7,
            protein_binding=0.85,
            renal_clearance_fraction=0.0,
            hepatic_clearance_fraction=1.0
        ),
        "omega_3": DrugKinetics(
            drug_name="omega_3",
            half_life_hours=48.0,
            peak_time_hours=6.0,
            bioavailability=0.75,
            volume_of_distribution_l_kg=0.5,
            protein_binding=0.99,
            renal_clearance_fraction=0.0,
            hepatic_clearance_fraction=1.0
        ),
        "magnesium": DrugKinetics(
            drug_name="magnesium",
            half_life_hours=12.0,
            peak_time_hours=4.0,
            bioavailability=0.40,
            volume_of_distribution_l_kg=0.5,
            protein_binding=0.30,
            renal_clearance_fraction=0.95,
            hepatic_clearance_fraction=0.05
        )
    }
    
    # Drug effects on biomarkers
    # Format: drug -> target -> {direction, magnitude_per_day, onset_days, max_effect}
    DRUG_EFFECTS: Dict[str, Dict[str, Dict[str, Any]]] = {
        "metformin": {
            "blood_glucose": {
                "direction": "decrease",
                "magnitude_per_day": 0.005,  # 0.5% per day
                "onset_days": 3,
                "max_effect": 0.25  # 25% max reduction
            },
            "HbA1c": {
                "direction": "decrease",
                "magnitude_per_day": 0.001,
                "onset_days": 14,
                "max_effect": 0.15
            },
            "weight": {
                "direction": "decrease",
                "magnitude_per_day": 0.0005,
                "onset_days": 30,
                "max_effect": 0.05
            }
        },
        "atorvastatin": {
            "LDL": {
                "direction": "decrease",
                "magnitude_per_day": 0.015,
                "onset_days": 7,
                "max_effect": 0.50  # 50% reduction
            },
            "total_cholesterol": {
                "direction": "decrease",
                "magnitude_per_day": 0.010,
                "onset_days": 7,
                "max_effect": 0.35
            },
            "HDL": {
                "direction": "increase",
                "magnitude_per_day": 0.002,
                "onset_days": 14,
                "max_effect": 0.10
            }
        },
        "lisinopril": {
            "systolic_bp": {
                "direction": "decrease",
                "magnitude_per_day": 0.01,
                "onset_days": 3,
                "max_effect": 0.15
            },
            "diastolic_bp": {
                "direction": "decrease",
                "magnitude_per_day": 0.008,
                "onset_days": 3,
                "max_effect": 0.12
            }
        },
        "amlodipine": {
            "systolic_bp": {
                "direction": "decrease",
                "magnitude_per_day": 0.008,
                "onset_days": 7,
                "max_effect": 0.12
            },
            "diastolic_bp": {
                "direction": "decrease",
                "magnitude_per_day": 0.006,
                "onset_days": 7,
                "max_effect": 0.10
            }
        },
        "metoprolol": {
            "heart_rate": {
                "direction": "decrease",
                "magnitude_per_day": 0.01,
                "onset_days": 1,
                "max_effect": 0.20
            },
            "systolic_bp": {
                "direction": "decrease",
                "magnitude_per_day": 0.005,
                "onset_days": 7,
                "max_effect": 0.10
            }
        },
        "warfarin": {
            "INR": {
                "direction": "increase",
                "magnitude_per_day": 0.10,
                "onset_days": 2,
                "max_effect": 2.0  # Target INR 2-3
            }
        },
        "aspirin": {
            "INR": {
                "direction": "increase",
                "magnitude_per_day": 0.02,
                "onset_days": 1,
                "max_effect": 0.3
            }
        }
    }
    
    def __init__(self):
        """Initialize the physiological model."""
        pass
    
    def get_drug_kinetics(self, drug_name: str) -> Optional[DrugKinetics]:
        """
        Get pharmacokinetic parameters for a drug.
        
        Args:
            drug_name: Name of the drug (case-insensitive)
            
        Returns:
            DrugKinetics or None if not found
        """
        return self.DRUG_KINETICS.get(drug_name.lower().replace(" ", "_"))
    
    def calculate_plasma_concentration(
        self,
        drug: str,
        dose_mg: float,
        hours_since_dose: float,
        patient_weight_kg: float,
        renal_function: float = 1.0,
        hepatic_function: float = 1.0
    ) -> Optional[PlasmaConcentration]:
        """
        Calculate estimated plasma concentration at time t.
        
        Uses first-order kinetics with one-compartment model.
        
        Args:
            drug: Drug name
            dose_mg: Dose in milligrams
            hours_since_dose: Time since last dose
            patient_weight_kg: Patient weight in kg
            renal_function: eGFR modifier (0-1, 1=normal)
            hepatic_function: Liver function modifier (0-1, 1=normal)
            
        Returns:
            PlasmaConcentration or None if drug not in database
        """
        kinetics = self.get_drug_kinetics(drug)
        if kinetics is None:
            return None
        
        # Adjust clearance based on organ function
        effective_clearance = (
            kinetics.renal_clearance_fraction * renal_function +
            kinetics.hepatic_clearance_fraction * hepatic_function
        )
        
        # Adjust half-life based on clearance
        adjusted_half_life = kinetics.half_life_hours / max(effective_clearance, 0.1)
        
        # Calculate elimination rate constant
        k_elim = 0.693 / adjusted_half_life
        
        # Calculate volume of distribution
        vd = kinetics.volume_of_distribution_l_kg * patient_weight_kg
        
        # Calculate peak concentration (Cmax)
        # Simplified: assumes complete absorption at peak time
        cmax = (dose_mg * 1000 * kinetics.bioavailability) / vd  # ng/mL
        
        # Calculate concentration at time t
        if hours_since_dose < kinetics.peak_time_hours:
            # Absorption phase - linear rise to peak
            concentration = cmax * (hours_since_dose / kinetics.peak_time_hours)
        else:
            # Elimination phase - exponential decay from peak
            time_after_peak = hours_since_dose - kinetics.peak_time_hours
            concentration = cmax * math.exp(-k_elim * time_after_peak)
        
        # Determine therapeutic status
        is_therapeutic = True
        is_toxic = False
        therapeutic_ratio = 1.0
        
        if kinetics.therapeutic_range_min is not None:
            if concentration < kinetics.therapeutic_range_min:
                is_therapeutic = False
                therapeutic_ratio = concentration / kinetics.therapeutic_range_min
        
        if kinetics.therapeutic_range_max is not None:
            if concentration > kinetics.therapeutic_range_max:
                is_therapeutic = False
                is_toxic = True
                therapeutic_ratio = concentration / kinetics.therapeutic_range_max
        
        return PlasmaConcentration(
            drug_name=drug,
            concentration_ng_ml=round(concentration, 2),
            hours_since_dose=hours_since_dose,
            is_therapeutic=is_therapeutic,
            is_toxic=is_toxic,
            therapeutic_ratio=round(therapeutic_ratio, 2)
        )
    
    def predict_drug_effect(
        self,
        drug: str,
        target: str,
        current_level: float,
        dose_mg: float,
        treatment_days: int
    ) -> Optional[DrugEffect]:
        """
        Predict effect on target biomarker over time.
        
        Args:
            drug: Drug name
            target: Target biomarker (e.g., "blood_glucose", "LDL")
            current_level: Current value of the biomarker
            dose_mg: Daily dose in mg
            treatment_days: Days of treatment
            
        Returns:
            DrugEffect or None if no known effect
        """
        drug_lower = drug.lower().replace(" ", "_")
        
        if drug_lower not in self.DRUG_EFFECTS:
            return None
        
        if target not in self.DRUG_EFFECTS[drug_lower]:
            return None
        
        effect_data = self.DRUG_EFFECTS[drug_lower][target]
        
        # Calculate effect magnitude based on treatment duration
        onset = effect_data["onset_days"]
        max_effect = effect_data["max_effect"]
        rate = effect_data["magnitude_per_day"]
        direction = effect_data["direction"]
        
        # No effect before onset
        if treatment_days < onset:
            effective_days = 0
        else:
            effective_days = treatment_days - onset
        
        # Calculate cumulative effect (capped at max)
        raw_effect = min(rate * effective_days, max_effect)
        
        # Calculate predicted value
        if direction == "decrease":
            predicted_value = current_level * (1 - raw_effect)
            change_percent = -raw_effect * 100
        else:
            predicted_value = current_level * (1 + raw_effect)
            change_percent = raw_effect * 100
        
        # Generate mechanism explanation
        mechanism = self._get_mechanism_explanation(drug, target, direction)
        
        return DrugEffect(
            drug_name=drug,
            target_biomarker=target,
            current_value=current_level,
            predicted_value=round(predicted_value, 2),
            change_percent=round(change_percent, 1),
            onset_days=onset,
            peak_effect_days=int(max_effect / rate) + onset if rate > 0 else 365,
            confidence=0.75,  # Base confidence
            mechanism=mechanism
        )
    
    def check_accumulation_risk(
        self,
        drugs: List[str],
        doses: List[float],
        renal_function: float,
        hepatic_function: float
    ) -> List[AccumulationWarning]:
        """
        Check for dangerous drug accumulation.
        
        Args:
            drugs: List of drug names
            doses: Corresponding doses
            renal_function: eGFR modifier (0-1)
            hepatic_function: Liver function modifier (0-1)
            
        Returns:
            List of accumulation warnings
        """
        warnings = []
        
        for drug, dose in zip(drugs, doses):
            kinetics = self.get_drug_kinetics(drug)
            if kinetics is None:
                continue
            
            # Calculate effective clearance
            effective_clearance = (
                kinetics.renal_clearance_fraction * renal_function +
                kinetics.hepatic_clearance_fraction * hepatic_function
            )
            
            # Accumulation factor = 1 / clearance
            if effective_clearance < 0.5:
                accumulation_factor = 1 / max(effective_clearance, 0.1)
                
                # Determine severity based on accumulation
                if accumulation_factor > 5:
                    severity = AlertSeverity.CRITICAL
                elif accumulation_factor > 3:
                    severity = AlertSeverity.WARNING
                else:
                    severity = AlertSeverity.CAUTION
                
                # Identify reason
                if kinetics.renal_clearance_fraction > 0.5 and renal_function < 0.5:
                    reason = f"Reduced renal clearance (eGFR modifier: {renal_function})"
                    recommendation = "Consider dose reduction or alternative medication"
                elif kinetics.hepatic_clearance_fraction > 0.5 and hepatic_function < 0.5:
                    reason = f"Reduced hepatic clearance (liver function: {hepatic_function})"
                    recommendation = "Consider dose reduction; monitor for toxicity"
                else:
                    reason = "Combined organ dysfunction affecting clearance"
                    recommendation = "Close monitoring and potential dose adjustment needed"
                
                warnings.append(AccumulationWarning(
                    drug_name=drug,
                    severity=severity,
                    estimated_accumulation_factor=round(accumulation_factor, 1),
                    reason=reason,
                    recommendation=recommendation
                ))
        
        return warnings
    
    def calculate_steady_state_time(self, drug: str) -> Optional[float]:
        """
        Calculate time to reach steady state concentration.
        
        Steady state is typically reached after 4-5 half-lives.
        
        Args:
            drug: Drug name
            
        Returns:
            Hours to steady state, or None if drug not found
        """
        kinetics = self.get_drug_kinetics(drug)
        if kinetics is None:
            return None
        
        return kinetics.half_life_hours * 5
    
    def _get_mechanism_explanation(
        self,
        drug: str,
        target: str,
        direction: str
    ) -> str:
        """Generate mechanism of action explanation."""
        mechanisms = {
            ("metformin", "blood_glucose"): "Metformin reduces blood glucose by decreasing hepatic glucose production and improving insulin sensitivity in muscle tissue.",
            ("metformin", "HbA1c"): "By improving glycemic control, metformin reduces the glycation of hemoglobin over time.",
            ("atorvastatin", "LDL"): "Atorvastatin inhibits HMG-CoA reductase, reducing cholesterol synthesis in the liver and upregulating LDL receptor expression.",
            ("atorvastatin", "total_cholesterol"): "By reducing hepatic cholesterol synthesis, atorvastatin lowers total circulating cholesterol.",
            ("lisinopril", "systolic_bp"): "Lisinopril inhibits ACE, reducing angiotensin II formation, leading to vasodilation and reduced blood pressure.",
            ("warfarin", "INR"): "Warfarin inhibits vitamin K-dependent clotting factors (II, VII, IX, X), prolonging prothrombin time.",
            ("aspirin", "INR"): "Aspirin irreversibly inhibits platelet cyclooxygenase, affecting platelet function and mildly prolonging bleeding time."
        }
        
        key = (drug.lower().replace(" ", "_"), target)
        if key in mechanisms:
            return mechanisms[key]
        
        return f"{drug} affects {target} through its pharmacological mechanism, causing a {direction} in levels."
