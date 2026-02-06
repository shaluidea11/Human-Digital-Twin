"""
AlertGenerator - Smart Clinical Alerts.

Generates prioritized, actionable clinical alerts based on
patient state, predictions, and safety validations.
"""
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Any, List, Optional
import uuid

from human_digital_twin.simulation_orchestrator import TwinState
from human_digital_twin.iril.schemas import (
    ClinicalAlert,
    AlertSeverity,
    SafetyValidation,
    RiskTrajectory,
    LabPrediction
)


class AlertGenerator:
    """
    Generates smart, prioritized clinical alerts.
    
    Key features:
    - Prioritization based on severity and actionability
    - Deduplication to avoid alert fatigue
    - Context-aware messaging
    - Actionable recommendations
    """
    
    # Maximum alerts per category to avoid fatigue
    MAX_ALERTS_PER_CATEGORY = 3
    
    def __init__(self):
        """Initialize the alert generator."""
        self._recent_alerts: List[str] = []  # Track recent alert hashes for dedup
    
    def generate_safety_alert(
        self,
        patient_id: str,
        validation: SafetyValidation,
        intervention_name: str
    ) -> Optional[ClinicalAlert]:
        """
        Generate alert from safety validation result.
        
        Args:
            patient_id: Patient identifier
            validation: SafetyValidation result
            intervention_name: Name of the intervention
            
        Returns:
            ClinicalAlert or None if not warranted
        """
        # Only generate alerts for significant concerns
        if validation.is_safe and validation.severity == AlertSeverity.INFO:
            return None
        
        # Determine category and title
        if validation.interactions_found:
            category = "interaction"
            title = f"Interaction Alert: {intervention_name}"
        elif validation.contraindications_found:
            category = "contraindication"
            title = f"Contraindication Alert: {intervention_name}"
        elif validation.requires_doctor_approval:
            category = "approval_required"
            title = f"Doctor Approval Required: {intervention_name}"
        else:
            category = "safety_concern"
            title = f"Safety Concern: {intervention_name}"
        
        # Build message
        message_parts = []
        if validation.reasons:
            message_parts.append("Concerns: " + "; ".join(validation.reasons[:3]))
        
        message = " | ".join(message_parts) if message_parts else "Safety concern identified"
        
        # Check for duplicate
        alert_hash = f"{patient_id}:{category}:{intervention_name}"
        if alert_hash in self._recent_alerts:
            return None
        self._recent_alerts.append(alert_hash)
        self._recent_alerts = self._recent_alerts[-100:]  # Keep last 100
        
        return ClinicalAlert(
            alert_id=str(uuid.uuid4()),
            patient_id=patient_id,
            timestamp=datetime.utcnow(),
            severity=validation.severity,
            category=category,
            title=title,
            message=message,
            recommended_actions=validation.recommendations[:3],
            related_items=[intervention_name] + validation.contraindications_found[:2]
        )
    
    def generate_risk_alert(
        self,
        patient_id: str,
        trajectory: RiskTrajectory
    ) -> Optional[ClinicalAlert]:
        """
        Generate alert if risk trajectory is concerning.
        
        Args:
            patient_id: Patient identifier
            trajectory: RiskTrajectory prediction
            
        Returns:
            ClinicalAlert or None if not concerning
        """
        # Only alert on worsening trajectories with high risk
        if trajectory.trend != "worsening":
            return None
        
        if trajectory.current_risk < 0.3:  # Not high enough to alert
            return None
        
        # Calculate how much risk increased
        if trajectory.trajectory:
            final_risk = trajectory.trajectory[-1].risk_score
            risk_increase = final_risk - trajectory.current_risk
        else:
            risk_increase = 0
        
        if risk_increase < 0.05:  # Less than 5% increase
            return None
        
        severity = AlertSeverity.WARNING if risk_increase > 0.1 else AlertSeverity.CAUTION
        
        return ClinicalAlert(
            alert_id=str(uuid.uuid4()),
            patient_id=patient_id,
            timestamp=datetime.utcnow(),
            severity=severity,
            category="risk_trajectory",
            title=f"Rising {trajectory.risk_type.title()} Risk",
            message=f"Based on current trajectory, {trajectory.risk_type} risk is projected to increase from {trajectory.current_risk*100:.0f}% to {final_risk*100:.0f}%.",
            recommended_actions=[
                f"Review {trajectory.risk_type} risk factors",
                "Consider preventive interventions",
                "Schedule follow-up assessment"
            ],
            related_items=trajectory.key_drivers[:3]
        )
    
    def generate_lab_alert(
        self,
        patient_id: str,
        prediction: LabPrediction
    ) -> Optional[ClinicalAlert]:
        """
        Generate alert if lab prediction is concerning.
        
        Args:
            patient_id: Patient identifier
            prediction: LabPrediction
            
        Returns:
            ClinicalAlert or None if not concerning
        """
        if not prediction.will_become_abnormal:
            return None
        
        # Determine severity based on lab type
        critical_labs = ["potassium", "sodium", "INR", "glucose"]
        severity = (
            AlertSeverity.WARNING 
            if prediction.lab_name.lower() in critical_labs 
            else AlertSeverity.CAUTION
        )
        
        return ClinicalAlert(
            alert_id=str(uuid.uuid4()),
            patient_id=patient_id,
            timestamp=datetime.utcnow(),
            severity=severity,
            category="lab_prediction",
            title=f"Predicted Abnormal {prediction.lab_name}",
            message=f"{prediction.lab_name} is predicted to change from {prediction.current_value} to {prediction.predicted_value} {prediction.unit}, which would be outside normal range.",
            recommended_actions=[
                f"Monitor {prediction.lab_name} closely",
                "Consider adjusting contributing factors",
                "Schedule lab recheck"
            ],
            related_items=prediction.contributing_factors[:3]
        )
    
    def generate_vital_alert(
        self,
        patient_id: str,
        vital_name: str,
        value: float,
        threshold_type: str,  # "low", "high", "critical_low", "critical_high"
        unit: str = ""
    ) -> ClinicalAlert:
        """
        Generate alert for abnormal vital sign.
        
        Args:
            patient_id: Patient identifier
            vital_name: Name of the vital sign
            value: Current value
            threshold_type: Type of threshold violation
            unit: Unit of measurement
            
        Returns:
            ClinicalAlert
        """
        is_critical = "critical" in threshold_type
        severity = AlertSeverity.CRITICAL if is_critical else AlertSeverity.WARNING
        
        direction = "high" if "high" in threshold_type else "low"
        
        if is_critical:
            recommendations = [
                "Immediate clinical assessment required",
                "Consider emergency intervention",
                "Contact on-call physician"
            ]
        else:
            recommendations = [
                "Monitor closely",
                "Review recent changes",
                "Consider follow-up measurement"
            ]
        
        return ClinicalAlert(
            alert_id=str(uuid.uuid4()),
            patient_id=patient_id,
            timestamp=datetime.utcnow(),
            severity=severity,
            category="vital_sign",
            title=f"{'CRITICAL: ' if is_critical else ''}{vital_name.replace('_', ' ').title()} {direction.title()}",
            message=f"Current {vital_name.replace('_', ' ')}: {value} {unit} is {threshold_type.replace('_', ' ')}.",
            recommended_actions=recommendations,
            related_items=[vital_name]
        )
    
    def prioritize_alerts(
        self,
        alerts: List[ClinicalAlert]
    ) -> List[ClinicalAlert]:
        """
        Prioritize and filter alerts to reduce alert fatigue.
        
        Args:
            alerts: List of alerts to prioritize
            
        Returns:
            Prioritized list of alerts
        """
        # Sort by severity (critical first)
        severity_order = {
            AlertSeverity.CRITICAL: 0,
            AlertSeverity.WARNING: 1,
            AlertSeverity.CAUTION: 2,
            AlertSeverity.INFO: 3,
            AlertSeverity.CONTRAINDICATED: 0
        }
        
        sorted_alerts = sorted(
            alerts,
            key=lambda a: (severity_order.get(a.severity, 4), a.timestamp)
        )
        
        # Limit per category
        category_counts: Dict[str, int] = {}
        result = []
        
        for alert in sorted_alerts:
            category = alert.category
            count = category_counts.get(category, 0)
            
            if count < self.MAX_ALERTS_PER_CATEGORY:
                result.append(alert)
                category_counts[category] = count + 1
        
        return result
    
    def summarize_alerts(
        self,
        alerts: List[ClinicalAlert]
    ) -> str:
        """
        Generate a summary of alerts for quick review.
        
        Args:
            alerts: List of alerts
            
        Returns:
            Summary string
        """
        if not alerts:
            return "No alerts at this time."
        
        critical_count = sum(1 for a in alerts if a.severity == AlertSeverity.CRITICAL)
        warning_count = sum(1 for a in alerts if a.severity == AlertSeverity.WARNING)
        caution_count = sum(1 for a in alerts if a.severity == AlertSeverity.CAUTION)
        
        summary = f"Alert Summary: {len(alerts)} total | "
        
        if critical_count:
            summary += f"🔴 {critical_count} Critical | "
        if warning_count:
            summary += f"🟠 {warning_count} Warning | "
        if caution_count:
            summary += f"🟡 {caution_count} Caution | "
        
        # Top alert
        if alerts:
            top = alerts[0]
            summary += f"\nMost urgent: {top.title}"
        
        return summary
