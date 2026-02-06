"""
LabInteractionPredictor - Drug → Lab Value Predictions.

Predicts how drugs and interventions will affect laboratory values
over time, enabling proactive monitoring and clinical decision support.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple

from human_digital_twin.iril.schemas import LabPrediction


class LabInteractionPredictor:
    """
    Predicts how interventions affect lab values.
    Uses clinical evidence + physiological modeling.
    
    Enables predictions like:
    - "If we start atorvastatin, LDL should drop 40% in 4-6 weeks"
    - "Metformin will lower HbA1c by ~1% over 3 months"
    - "NSAIDs may elevate creatinine in patients with renal impairment"
    """
    
    # Drug → Lab effects database
    # Format: drug -> lab -> {direction, magnitude, onset_days, max_effect, unit}
    DRUG_LAB_EFFECTS: Dict[str, Dict[str, Dict[str, Any]]] = {
        "metformin": {
            "HbA1c": {
                "direction": "decrease",
                "magnitude": 0.015,  # 1.5% per month
                "onset_days": 14,
                "max_effect": 0.15,  # 1.5% absolute reduction
                "unit": "%",
                "normal_range": (4.0, 5.6)
            },
            "fasting_glucose": {
                "direction": "decrease",
                "magnitude": 0.008,
                "onset_days": 3,
                "max_effect": 0.25,
                "unit": "mg/dL",
                "normal_range": (70, 100)
            },
            "vitamin_B12": {
                "direction": "decrease",
                "magnitude": 0.002,
                "onset_days": 180,
                "max_effect": 0.15,
                "unit": "pg/mL",
                "normal_range": (200, 900)
            },
            "lactate": {
                "direction": "increase",
                "magnitude": 0.001,
                "onset_days": 7,
                "max_effect": 0.10,
                "unit": "mmol/L",
                "normal_range": (0.5, 2.2)
            }
        },
        "atorvastatin": {
            "LDL": {
                "direction": "decrease",
                "magnitude": 0.015,
                "onset_days": 7,
                "max_effect": 0.50,
                "unit": "mg/dL",
                "normal_range": (0, 100)
            },
            "total_cholesterol": {
                "direction": "decrease",
                "magnitude": 0.010,
                "onset_days": 7,
                "max_effect": 0.35,
                "unit": "mg/dL",
                "normal_range": (0, 200)
            },
            "HDL": {
                "direction": "increase",
                "magnitude": 0.002,
                "onset_days": 14,
                "max_effect": 0.10,
                "unit": "mg/dL",
                "normal_range": (40, 60)
            },
            "ALT": {
                "direction": "increase",
                "magnitude": 0.003,
                "onset_days": 30,
                "max_effect": 0.20,
                "unit": "U/L",
                "normal_range": (7, 56)
            },
            "AST": {
                "direction": "increase",
                "magnitude": 0.002,
                "onset_days": 30,
                "max_effect": 0.15,
                "unit": "U/L",
                "normal_range": (10, 40)
            },
            "CK": {
                "direction": "increase",
                "magnitude": 0.001,
                "onset_days": 14,
                "max_effect": 0.10,
                "unit": "U/L",
                "normal_range": (30, 200)
            }
        },
        "warfarin": {
            "INR": {
                "direction": "increase",
                "magnitude": 0.20,
                "onset_days": 2,
                "max_effect": 2.0,
                "unit": "",
                "normal_range": (0.8, 1.2),
                "therapeutic_range": (2.0, 3.0)
            },
            "PT": {
                "direction": "increase",
                "magnitude": 0.15,
                "onset_days": 2,
                "max_effect": 1.5,
                "unit": "seconds",
                "normal_range": (11, 13.5)
            }
        },
        "lisinopril": {
            "potassium": {
                "direction": "increase",
                "magnitude": 0.005,
                "onset_days": 7,
                "max_effect": 0.15,
                "unit": "mEq/L",
                "normal_range": (3.5, 5.0)
            },
            "creatinine": {
                "direction": "increase",
                "magnitude": 0.003,
                "onset_days": 7,
                "max_effect": 0.20,
                "unit": "mg/dL",
                "normal_range": (0.7, 1.3)
            },
            "BUN": {
                "direction": "increase",
                "magnitude": 0.002,
                "onset_days": 14,
                "max_effect": 0.15,
                "unit": "mg/dL",
                "normal_range": (7, 20)
            }
        },
        "aspirin": {
            "INR": {
                "direction": "increase",
                "magnitude": 0.02,
                "onset_days": 1,
                "max_effect": 0.3,
                "unit": "",
                "normal_range": (0.8, 1.2)
            },
            "bleeding_time": {
                "direction": "increase",
                "magnitude": 0.05,
                "onset_days": 1,
                "max_effect": 0.5,
                "unit": "minutes",
                "normal_range": (2, 7)
            }
        },
        "ibuprofen": {
            "creatinine": {
                "direction": "increase",
                "magnitude": 0.004,
                "onset_days": 3,
                "max_effect": 0.25,
                "unit": "mg/dL",
                "normal_range": (0.7, 1.3)
            },
            "potassium": {
                "direction": "increase",
                "magnitude": 0.003,
                "onset_days": 7,
                "max_effect": 0.10,
                "unit": "mEq/L",
                "normal_range": (3.5, 5.0)
            }
        },
        "prednisone": {
            "glucose": {
                "direction": "increase",
                "magnitude": 0.01,
                "onset_days": 1,
                "max_effect": 0.40,
                "unit": "mg/dL",
                "normal_range": (70, 100)
            },
            "WBC": {
                "direction": "increase",
                "magnitude": 0.02,
                "onset_days": 1,
                "max_effect": 0.50,
                "unit": "cells/mcL",
                "normal_range": (4500, 11000)
            },
            "potassium": {
                "direction": "decrease",
                "magnitude": 0.003,
                "onset_days": 3,
                "max_effect": 0.15,
                "unit": "mEq/L",
                "normal_range": (3.5, 5.0)
            }
        }
    }
    
    # Lifestyle → Lab effects
    LIFESTYLE_LAB_EFFECTS: Dict[str, Dict[str, Dict[str, Any]]] = {
        "exercise_increase": {
            "HDL": {
                "direction": "increase",
                "magnitude": 0.003,
                "onset_days": 30,
                "max_effect": 0.20
            },
            "triglycerides": {
                "direction": "decrease",
                "magnitude": 0.005,
                "onset_days": 14,
                "max_effect": 0.25
            },
            "fasting_glucose": {
                "direction": "decrease",
                "magnitude": 0.002,
                "onset_days": 14,
                "max_effect": 0.15
            }
        },
        "weight_loss": {
            "LDL": {
                "direction": "decrease",
                "magnitude": 0.003,
                "onset_days": 30,
                "max_effect": 0.20
            },
            "ALT": {
                "direction": "decrease",
                "magnitude": 0.002,
                "onset_days": 30,
                "max_effect": 0.30
            },
            "HbA1c": {
                "direction": "decrease",
                "magnitude": 0.002,
                "onset_days": 60,
                "max_effect": 0.15
            }
        },
        "alcohol_reduction": {
            "ALT": {
                "direction": "decrease",
                "magnitude": 0.010,
                "onset_days": 14,
                "max_effect": 0.50
            },
            "AST": {
                "direction": "decrease",
                "magnitude": 0.008,
                "onset_days": 14,
                "max_effect": 0.40
            },
            "GGT": {
                "direction": "decrease",
                "magnitude": 0.015,
                "onset_days": 7,
                "max_effect": 0.60
            }
        }
    }
    
    def __init__(self):
        """Initialize the lab interaction predictor."""
        pass
    
    def predict_lab_changes(
        self,
        intervention_type: str,
        intervention_target: str,
        current_labs: Dict[str, float],
        duration_days: int
    ) -> List[LabPrediction]:
        """
        Predict lab value changes from an intervention.
        
        Args:
            intervention_type: Type of intervention (add_medication, lifestyle_change, etc.)
            intervention_target: Specific intervention (drug name, lifestyle type)
            current_labs: Current lab values {lab_name: value}
            duration_days: Days to project
            
        Returns:
            List of LabPrediction objects
        """
        predictions = []
        target_lower = intervention_target.lower().replace(" ", "_")
        
        # Check drug effects
        if target_lower in self.DRUG_LAB_EFFECTS:
            effects = self.DRUG_LAB_EFFECTS[target_lower]
            for lab_name, effect_data in effects.items():
                if lab_name in current_labs:
                    prediction = self._calculate_lab_prediction(
                        lab_name=lab_name,
                        current_value=current_labs[lab_name],
                        effect_data=effect_data,
                        duration_days=duration_days,
                        source=intervention_target
                    )
                    predictions.append(prediction)
        
        # Check lifestyle effects
        if target_lower in self.LIFESTYLE_LAB_EFFECTS:
            effects = self.LIFESTYLE_LAB_EFFECTS[target_lower]
            for lab_name, effect_data in effects.items():
                if lab_name in current_labs:
                    prediction = self._calculate_lab_prediction(
                        lab_name=lab_name,
                        current_value=current_labs[lab_name],
                        effect_data=effect_data,
                        duration_days=duration_days,
                        source=f"Lifestyle: {intervention_target}"
                    )
                    predictions.append(prediction)
        
        return predictions
    
    def predict_combined_effects(
        self,
        interventions: List[Dict[str, str]],
        current_labs: Dict[str, float],
        duration_days: int
    ) -> Dict[str, LabPrediction]:
        """
        Predict combined effect of multiple interventions on labs.
        
        Args:
            interventions: List of {type, target} dicts
            current_labs: Current lab values
            duration_days: Days to project
            
        Returns:
            Dict of lab_name -> final prediction
        """
        # Collect all effects by lab
        lab_effects: Dict[str, List[Tuple[float, str]]] = {}
        
        for intervention in interventions:
            target = intervention.get("target", "")
            predictions = self.predict_lab_changes(
                intervention_type=intervention.get("type", ""),
                intervention_target=target,
                current_labs=current_labs,
                duration_days=duration_days
            )
            
            for pred in predictions:
                if pred.lab_name not in lab_effects:
                    lab_effects[pred.lab_name] = []
                lab_effects[pred.lab_name].append((pred.change_percent, target))
        
        # Combine effects (additive model)
        combined_predictions = {}
        for lab_name, effects in lab_effects.items():
            if lab_name not in current_labs:
                continue
            
            current_value = current_labs[lab_name]
            total_change_pct = sum(e[0] for e in effects)
            predicted_value = current_value * (1 + total_change_pct / 100)
            
            # Get normal range from first available source
            normal_range = None
            for drug in self.DRUG_LAB_EFFECTS.values():
                if lab_name in drug:
                    normal_range = drug[lab_name].get("normal_range")
                    break
            
            # Check if will become abnormal
            will_become_abnormal = False
            if normal_range:
                is_currently_normal = normal_range[0] <= current_value <= normal_range[1]
                is_predicted_normal = normal_range[0] <= predicted_value <= normal_range[1]
                will_become_abnormal = is_currently_normal and not is_predicted_normal
            
            combined_predictions[lab_name] = LabPrediction(
                lab_name=lab_name,
                current_value=current_value,
                predicted_value=round(predicted_value, 2),
                unit="",  # Would need to be looked up
                change_direction="increase" if total_change_pct > 0 else "decrease" if total_change_pct < 0 else "stable",
                change_magnitude=abs(predicted_value - current_value),
                change_percent=round(total_change_pct, 1),
                onset_days=7,  # Approximate
                confidence=0.7,
                contributing_factors=[e[1] for e in effects],
                explanation=self._explain_combined_effect(lab_name, effects, total_change_pct),
                normal_range=normal_range,
                will_become_abnormal=will_become_abnormal
            )
        
        return combined_predictions
    
    def explain_lab_change(
        self,
        lab_name: str,
        before: float,
        after: float,
        contributing_factors: List[str]
    ) -> str:
        """
        Generate explanation for predicted lab change.
        
        Args:
            lab_name: Name of the lab test
            before: Current value
            after: Predicted value
            contributing_factors: What's causing the change
            
        Returns:
            Human-readable explanation
        """
        change = after - before
        change_pct = (change / before * 100) if before != 0 else 0
        direction = "increase" if change > 0 else "decrease"
        
        explanation = f"{lab_name} is predicted to {direction} from {before} to {after:.1f} "
        explanation += f"({abs(change_pct):.1f}% {direction}). "
        
        if contributing_factors:
            explanation += f"Contributing factors: {', '.join(contributing_factors)}. "
        
        return explanation
    
    def _calculate_lab_prediction(
        self,
        lab_name: str,
        current_value: float,
        effect_data: Dict[str, Any],
        duration_days: int,
        source: str
    ) -> LabPrediction:
        """Calculate a single lab prediction."""
        direction = effect_data["direction"]
        magnitude = effect_data["magnitude"]
        onset = effect_data["onset_days"]
        max_effect = effect_data["max_effect"]
        unit = effect_data.get("unit", "")
        normal_range = effect_data.get("normal_range")
        
        # Calculate effect based on duration
        if duration_days < onset:
            effective_days = 0
        else:
            effective_days = duration_days - onset
        
        # Calculate change (capped at max)
        raw_change = min(magnitude * effective_days, max_effect)
        
        # Apply direction
        if direction == "decrease":
            predicted_value = current_value * (1 - raw_change)
            change_pct = -raw_change * 100
        else:
            predicted_value = current_value * (1 + raw_change)
            change_pct = raw_change * 100
        
        # Check if will become abnormal
        will_become_abnormal = False
        if normal_range:
            is_currently_normal = normal_range[0] <= current_value <= normal_range[1]
            is_predicted_normal = normal_range[0] <= predicted_value <= normal_range[1]
            will_become_abnormal = is_currently_normal and not is_predicted_normal
        
        return LabPrediction(
            lab_name=lab_name,
            current_value=current_value,
            predicted_value=round(predicted_value, 2),
            unit=unit,
            change_direction=direction,
            change_magnitude=abs(predicted_value - current_value),
            change_percent=round(change_pct, 1),
            onset_days=onset,
            confidence=0.75,
            contributing_factors=[source],
            explanation=self._generate_explanation(lab_name, direction, source, change_pct),
            normal_range=normal_range,
            will_become_abnormal=will_become_abnormal
        )
    
    def _generate_explanation(
        self,
        lab_name: str,
        direction: str,
        source: str,
        change_pct: float
    ) -> str:
        """Generate explanation for a single lab change."""
        return f"{source} is expected to {direction} {lab_name} by approximately {abs(change_pct):.1f}%."
    
    def _explain_combined_effect(
        self,
        lab_name: str,
        effects: List[Tuple[float, str]],
        total_change: float
    ) -> str:
        """Generate explanation for combined effects on a lab."""
        direction = "increase" if total_change > 0 else "decrease"
        factors = [e[1] for e in effects]
        
        explanation = f"Combined effect on {lab_name}: {direction} of {abs(total_change):.1f}%. "
        explanation += f"Contributing factors: {', '.join(factors)}."
        
        return explanation
