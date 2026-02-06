"""
TemporalRiskPredictor - Multi-horizon risk forecasting.

Predicts risk evolution over multiple time horizons with
confidence intervals for clinical credibility.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
import math

from human_digital_twin.simulation_orchestrator import TwinState
from human_digital_twin.iril.schemas import (
    RiskTrajectory,
    RiskPoint,
    TimeHorizon
)


@dataclass
class ComprehensiveRiskForecast:
    """Complete risk forecast across all risk types."""
    patient_id: str
    generated_at: datetime
    horizon_days: int
    trajectories: List[RiskTrajectory]
    overall_trend: str  # "improving", "stable", "worsening"
    summary: str
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "patient_id": self.patient_id,
            "generated_at": self.generated_at.isoformat(),
            "horizon_days": self.horizon_days,
            "trajectories": [t.to_dict() for t in self.trajectories],
            "overall_trend": self.overall_trend,
            "summary": self.summary
        }


class TemporalRiskPredictor:
    """
    Predicts risk evolution over multiple time horizons.
    Provides uncertainty quantification for clinical credibility.
    
    Key features:
    - Multi-horizon forecasting (1 week to 5 years)
    - Confidence intervals based on data quality and intervention certainty
    - Trend analysis (improving/stable/worsening)
    - Intervention impact modeling
    """
    
    # Standard prediction horizons
    HORIZONS = {
        TimeHorizon.IMMEDIATE: 7,
        TimeHorizon.SHORT_TERM: 30,
        TimeHorizon.MEDIUM_TERM: 90,
        TimeHorizon.LONG_TERM: 365,
        TimeHorizon.EXTENDED: 1825
    }
    
    # Risk modification factors based on interventions
    # Format: intervention_type -> risk_type -> daily_impact
    INTERVENTION_IMPACTS: Dict[str, Dict[str, float]] = {
        "add_statin": {
            "cardiovascular": -0.001,  # 0.1% daily improvement
            "stroke": -0.0008
        },
        "add_metformin": {
            "diabetes": -0.0015,
            "cardiovascular": -0.0005
        },
        "quit_smoking": {
            "cardiovascular": -0.0012,
            "cancer": -0.0008,
            "respiratory": -0.002
        },
        "increase_exercise": {
            "diabetes": -0.0008,
            "cardiovascular": -0.001,
            "obesity": -0.0015
        },
        "improve_diet": {
            "diabetes": -0.0005,
            "cardiovascular": -0.0006,
            "obesity": -0.001
        },
        "add_aspirin": {
            "cardiovascular": -0.0003,
            "bleeding": 0.0005  # Risk increase
        }
    }
    
    # Base progression rates (daily risk increase without intervention)
    BASE_PROGRESSION: Dict[str, float] = {
        "diabetes": 0.0002,
        "cardiovascular": 0.00015,
        "renal": 0.0001,
        "stroke": 0.0001,
        "cancer": 0.00005,
        "respiratory": 0.00008,
        "obesity": 0.0001,
        "bleeding": 0.00002
    }
    
    def __init__(self):
        """Initialize the temporal risk predictor."""
        pass
    
    async def predict_risk_trajectory(
        self,
        current_state: TwinState,
        risk_type: str,
        interventions: Optional[List[Dict[str, Any]]] = None,
        horizon_days: int = 365
    ) -> RiskTrajectory:
        """
        Predict how a specific risk evolves over time.
        
        Args:
            current_state: Current patient TwinState
            risk_type: Type of risk ("diabetes", "cardiovascular", etc.)
            interventions: Optional list of interventions to model
            horizon_days: Days to project forward
            
        Returns:
            RiskTrajectory with confidence intervals
        """
        # Get current risk from state
        current_risk = self._extract_current_risk(current_state, risk_type)
        
        # Calculate trajectory points
        trajectory = self._calculate_trajectory(
            current_risk=current_risk,
            risk_type=risk_type,
            interventions=interventions or [],
            horizon_days=horizon_days,
            patient_age=current_state.age
        )
        
        # Determine trend
        trend = self._determine_trend(trajectory)
        
        # Identify key drivers
        drivers = self._identify_drivers(current_state, risk_type, interventions)
        
        # Generate explanation
        explanation = self._generate_trajectory_explanation(
            risk_type=risk_type,
            current_risk=current_risk,
            trajectory=trajectory,
            trend=trend,
            interventions=interventions or []
        )
        
        return RiskTrajectory(
            risk_type=risk_type,
            current_risk=current_risk,
            trajectory=trajectory,
            trend=trend,
            key_drivers=drivers,
            explanation=explanation,
            interventions_modeled=[i.get("type", "unknown") for i in (interventions or [])]
        )
    
    async def predict_all_risks(
        self,
        current_state: TwinState,
        interventions: Optional[List[Dict[str, Any]]] = None,
        horizon_days: int = 365
    ) -> ComprehensiveRiskForecast:
        """
        Generate comprehensive risk forecast for all risk types.
        
        Args:
            current_state: Current patient TwinState
            interventions: Optional list of interventions
            horizon_days: Days to project forward
            
        Returns:
            ComprehensiveRiskForecast with all trajectories
        """
        risk_types = ["diabetes", "cardiovascular", "renal", "obesity"]
        
        trajectories = []
        for risk_type in risk_types:
            trajectory = await self.predict_risk_trajectory(
                current_state=current_state,
                risk_type=risk_type,
                interventions=interventions,
                horizon_days=horizon_days
            )
            trajectories.append(trajectory)
        
        # Determine overall trend
        trends = [t.trend for t in trajectories]
        if trends.count("improving") > len(trends) // 2:
            overall_trend = "improving"
        elif trends.count("worsening") > len(trends) // 2:
            overall_trend = "worsening"
        else:
            overall_trend = "stable"
        
        # Generate summary
        summary = self._generate_comprehensive_summary(trajectories, overall_trend)
        
        return ComprehensiveRiskForecast(
            patient_id=current_state.patient_id,
            generated_at=datetime.utcnow(),
            horizon_days=horizon_days,
            trajectories=trajectories,
            overall_trend=overall_trend,
            summary=summary
        )
    
    def explain_trajectory(self, trajectory: RiskTrajectory) -> str:
        """Generate narrative explanation of risk evolution."""
        return trajectory.explanation
    
    def _extract_current_risk(
        self,
        state: TwinState,
        risk_type: str
    ) -> float:
        """Extract current risk score from TwinState."""
        if state.risk_profile is None:
            return 0.25  # Default moderate risk
        
        # Map risk type to profile field
        risk_mapping = {
            "diabetes": "diabetes_risk",
            "cardiovascular": "cardiovascular_risk",
            "renal": "renal_risk",
            "obesity": "obesity_risk",
            "stroke": "stroke_risk"
        }
        
        field = risk_mapping.get(risk_type, risk_type + "_risk")
        
        # Try to get from risk profile
        if hasattr(state.risk_profile, field):
            return getattr(state.risk_profile, field)
        
        # Try dict access
        if hasattr(state.risk_profile, 'to_dict'):
            profile_dict = state.risk_profile.to_dict()
            if field in profile_dict:
                return profile_dict[field]
        
        # Estimate from overall score
        if hasattr(state.risk_profile, 'overall_score'):
            return 1 - (state.risk_profile.overall_score / 100)
        
        return 0.25
    
    def _calculate_trajectory(
        self,
        current_risk: float,
        risk_type: str,
        interventions: List[Dict[str, Any]],
        horizon_days: int,
        patient_age: int
    ) -> List[RiskPoint]:
        """Calculate trajectory points with confidence intervals."""
        trajectory = []
        
        # Get base progression rate
        base_rate = self.BASE_PROGRESSION.get(risk_type, 0.0001)
        
        # Age adjustment (risk increases faster with age)
        age_factor = 1 + max(0, (patient_age - 40) * 0.005)
        adjusted_base = base_rate * age_factor
        
        # Calculate intervention impact
        intervention_rate = 0
        for intervention in interventions:
            intervention_type = intervention.get("type", "")
            if intervention_type in self.INTERVENTION_IMPACTS:
                if risk_type in self.INTERVENTION_IMPACTS[intervention_type]:
                    intervention_rate += self.INTERVENTION_IMPACTS[intervention_type][risk_type]
        
        # Net daily change
        net_rate = adjusted_base + intervention_rate
        
        # Calculate points at standard horizons
        check_points = [7, 30, 90, 180, 365]
        if horizon_days > 365:
            check_points.extend([730, 1095, 1825])
        
        for days in check_points:
            if days > horizon_days:
                break
            
            # Calculate projected risk
            # Using exponential model: risk_t = risk_0 * e^(rate * t)
            projected = current_risk * math.exp(net_rate * days)
            
            # Clamp to valid range
            projected = max(0.001, min(0.999, projected))
            
            # Calculate confidence interval (wider for longer projections)
            uncertainty = 0.05 + (days / horizon_days) * 0.15
            confidence_low = max(0.001, projected - uncertainty)
            confidence_high = min(0.999, projected + uncertainty)
            
            trajectory.append(RiskPoint(
                days_from_now=days,
                risk_score=round(projected, 4),
                confidence_low=round(confidence_low, 4),
                confidence_high=round(confidence_high, 4)
            ))
        
        return trajectory
    
    def _determine_trend(self, trajectory: List[RiskPoint]) -> str:
        """Determine overall trend from trajectory."""
        if len(trajectory) < 2:
            return "stable"
        
        start = trajectory[0].risk_score
        end = trajectory[-1].risk_score
        
        change = (end - start) / start if start > 0 else 0
        
        if change < -0.05:
            return "improving"
        elif change > 0.05:
            return "worsening"
        else:
            return "stable"
    
    def _identify_drivers(
        self,
        state: TwinState,
        risk_type: str,
        interventions: Optional[List[Dict[str, Any]]]
    ) -> List[str]:
        """Identify key drivers of risk trajectory."""
        drivers = []
        
        # Age-based drivers
        if state.age > 60:
            drivers.append("Age over 60")
        
        # Lifestyle drivers
        if hasattr(state, 'smoking_status') and state.smoking_status in ("current", "former"):
            drivers.append("Smoking history")
        
        if hasattr(state, 'activity_level') and state.activity_level == "sedentary":
            drivers.append("Sedentary lifestyle")
        
        # Condition-specific drivers
        if risk_type == "diabetes":
            if hasattr(state, 'bmi') and state.bmi and state.bmi > 30:
                drivers.append("BMI > 30")
        
        if risk_type == "cardiovascular":
            if hasattr(state, 'systolic_bp') and state.systolic_bp and state.systolic_bp > 140:
                drivers.append("Elevated blood pressure")
        
        # Intervention drivers
        if interventions:
            for i in interventions:
                drivers.append(f"Intervention: {i.get('type', 'unknown')}")
        
        return drivers[:5]  # Limit to top 5
    
    def _generate_trajectory_explanation(
        self,
        risk_type: str,
        current_risk: float,
        trajectory: List[RiskPoint],
        trend: str,
        interventions: List[Dict[str, Any]]
    ) -> str:
        """Generate natural language explanation of trajectory."""
        risk_pct = round(current_risk * 100, 1)
        
        if len(trajectory) > 0:
            final_risk = trajectory[-1].risk_score
            final_pct = round(final_risk * 100, 1)
            days = trajectory[-1].days_from_now
        else:
            final_pct = risk_pct
            days = 0
        
        # Base explanation
        explanation = f"Current {risk_type} risk is {risk_pct}%. "
        
        # Trend description
        if trend == "improving":
            explanation += f"With current management, risk is projected to decrease to {final_pct}% over {days} days. "
        elif trend == "worsening":
            explanation += f"Without intervention, risk may increase to {final_pct}% over {days} days. "
        else:
            explanation += f"Risk is expected to remain relatively stable around {final_pct}%. "
        
        # Intervention impact
        if interventions:
            intervention_names = [i.get("type", "").replace("_", " ") for i in interventions]
            explanation += f"This projection accounts for: {', '.join(intervention_names)}. "
        
        # Recommendations based on trend
        if trend == "worsening":
            explanation += "Consider discussing risk reduction strategies with your healthcare provider."
        elif trend == "improving":
            explanation += "Continue current management to maintain this positive trajectory."
        
        return explanation
    
    def _generate_comprehensive_summary(
        self,
        trajectories: List[RiskTrajectory],
        overall_trend: str
    ) -> str:
        """Generate summary across all risk types."""
        improving = [t.risk_type for t in trajectories if t.trend == "improving"]
        worsening = [t.risk_type for t in trajectories if t.trend == "worsening"]
        stable = [t.risk_type for t in trajectories if t.trend == "stable"]
        
        summary = f"Overall health trajectory is {overall_trend}. "
        
        if improving:
            summary += f"Improving: {', '.join(improving)}. "
        if worsening:
            summary += f"Needs attention: {', '.join(worsening)}. "
        if stable:
            summary += f"Stable: {', '.join(stable)}. "
        
        return summary
