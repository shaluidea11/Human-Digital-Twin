"""
Living UI Schemas - Response models for dynamic, real-time UI.

All responses include: data, interpretation, trend, confidence, and explanation reference.
Designed for rendering in living dashboards with real-time updates.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union, Generic, TypeVar
from enum import Enum
import uuid

from pydantic import BaseModel, Field


# =============================================================================
# Enums
# =============================================================================

class TrendDirection(str, Enum):
    """Direction of a trend for UI display."""
    IMPROVING = "improving"
    STABLE = "stable"
    WORSENING = "worsening"
    UNKNOWN = "unknown"


class UpdateFrequency(str, Enum):
    """Suggested update frequency for UI polling."""
    REAL_TIME = "real_time"      # WebSocket recommended
    FREQUENT = "frequent"         # Every 1-5 minutes
    STANDARD = "standard"         # Every 15-30 minutes
    PERIODIC = "periodic"         # Every 1-4 hours
    DAILY = "daily"              # Once per day


class DataGranularity(str, Enum):
    """Granularity for timeline data."""
    MINUTE = "minute"
    HOURLY = "hourly"
    DAILY = "daily"
    WEEKLY = "weekly"
    MONTHLY = "monthly"


class RiskSeverity(str, Enum):
    """Severity level for risk radar."""
    LOW = "low"
    MODERATE = "moderate"
    ELEVATED = "elevated"
    HIGH = "high"
    CRITICAL = "critical"


# =============================================================================
# Base Living UI Response
# =============================================================================

class LivingUIResponse(BaseModel):
    """
    Base wrapper for all Living UI API responses.
    
    Every response includes interpretation, trend, confidence, and explanation.
    """
    # Core data payload - type varies per endpoint
    data: Any = Field(..., description="Core response payload")
    
    # Human-readable interpretation
    interpretation: str = Field(
        ..., 
        description="Plain language summary of the data for UI display"
    )
    
    # Trend indicator
    trend_direction: TrendDirection = Field(
        default=TrendDirection.UNKNOWN,
        description="Overall trend direction"
    )
    
    # Confidence score
    confidence: float = Field(
        default=0.8,
        ge=0.0, le=1.0,
        description="Confidence level 0.0-1.0"
    )
    
    # Explanation reference
    explanation_id: Optional[str] = Field(
        default=None,
        description="Reference ID to retrieve full CausalExplanationTree"
    )
    
    # Timestamps
    timestamp: datetime = Field(
        default_factory=datetime.utcnow,
        description="Response generation time"
    )
    next_update: Optional[datetime] = Field(
        default=None,
        description="Suggested time for next data refresh"
    )
    
    # Update hints for UI
    update_frequency: UpdateFrequency = Field(
        default=UpdateFrequency.STANDARD,
        description="Suggested update frequency for this data"
    )
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


# =============================================================================
# Timeline Visualization
# =============================================================================

class TimelineDataPoint(BaseModel):
    """Single data point for timeline visualization."""
    timestamp: datetime
    value: float
    unit: str = ""
    
    # Confidence interval
    confidence_low: Optional[float] = None
    confidence_high: Optional[float] = None
    
    # Trend from previous point
    trend: TrendDirection = TrendDirection.UNKNOWN
    change_percent: Optional[float] = None
    
    # Visual hints
    is_anomaly: bool = False
    is_predicted: bool = False  # True for future projections
    
    # Reference
    explanation_id: Optional[str] = None


class TimelineSeries(BaseModel):
    """A complete time series for a single metric."""
    metric_name: str
    display_name: str
    unit: str
    
    # Reference ranges for visual markers
    reference_low: Optional[float] = None
    reference_high: Optional[float] = None
    optimal_value: Optional[float] = None
    
    # Data points
    points: List[TimelineDataPoint] = Field(default_factory=list)
    
    # Summary statistics
    current_value: Optional[float] = None
    min_value: Optional[float] = None
    max_value: Optional[float] = None
    average_value: Optional[float] = None
    
    # Trend
    overall_trend: TrendDirection = TrendDirection.UNKNOWN
    trend_confidence: float = 0.8


class TimelineResponse(LivingUIResponse):
    """Timeline visualization response with multiple series."""
    data: List[TimelineSeries] = Field(default_factory=list)
    
    # Query parameters echoed back
    start_date: datetime
    end_date: datetime
    granularity: DataGranularity = DataGranularity.DAILY


# =============================================================================
# Risk Radar
# =============================================================================

class RiskRadarItem(BaseModel):
    """Single risk category for radar chart."""
    risk_type: str
    display_name: str
    
    # Current value (0-1)
    current_value: float = Field(ge=0.0, le=1.0)
    severity: RiskSeverity = RiskSeverity.LOW
    
    # Trend
    trend_direction: TrendDirection = TrendDirection.UNKNOWN
    previous_value: Optional[float] = None
    change_percent: Optional[float] = None
    
    # Context
    contributing_factors: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    
    # Confidence and explanation
    confidence: float = Field(default=0.8, ge=0.0, le=1.0)
    explanation_id: Optional[str] = None
    
    # Visual hints
    alert_active: bool = False
    requires_attention: bool = False


class RiskRadarResponse(LivingUIResponse):
    """Risk radar visualization response."""
    data: List[RiskRadarItem] = Field(default_factory=list)
    
    # Aggregate metrics
    overall_risk_score: float = Field(ge=0.0, le=1.0)
    highest_risk: Optional[RiskRadarItem] = None
    improving_risks: List[str] = Field(default_factory=list)
    worsening_risks: List[str] = Field(default_factory=list)


# =============================================================================
# What-If Simulation Preview
# =============================================================================

class SimulationDelta(BaseModel):
    """Change prediction from what-if simulation."""
    metric_name: str
    display_name: str
    unit: str = ""
    
    # Values
    baseline_value: float
    simulated_value: float
    
    # Change
    absolute_change: float
    percent_change: float
    trend_direction: TrendDirection
    
    # Is this an improvement?
    is_improvement: bool
    
    # Time to effect
    onset_days: Optional[int] = None
    peak_effect_days: Optional[int] = None
    
    # Confidence
    confidence: float = 0.75
    explanation_id: Optional[str] = None


class WhatIfWarning(BaseModel):
    """Safety warning from what-if simulation."""
    severity: str  # "info", "caution", "warning", "critical", "blocking"
    title: str
    description: str
    recommendation: str
    is_blocking: bool = False
    explanation_id: Optional[str] = None


class WhatIfPreview(BaseModel):
    """Quick preview of simulation outcomes."""
    simulation_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    
    # Actions simulated
    actions_count: int
    action_summary: str
    
    # Outcome summary
    overall_outcome: str  # "positive", "neutral", "negative", "mixed"
    outcome_description: str
    
    # Key deltas
    risk_deltas: List[SimulationDelta] = Field(default_factory=list)
    vitals_deltas: List[SimulationDelta] = Field(default_factory=list)
    lab_deltas: List[SimulationDelta] = Field(default_factory=list)
    
    # Warnings
    warnings: List[WhatIfWarning] = Field(default_factory=list)
    has_blocking_warnings: bool = False
    
    # Time horizon
    simulation_horizon_days: int = 90
    
    # Net benefit score (-1 to +1)
    net_benefit_score: float = Field(ge=-1.0, le=1.0)
    
    # Confidence
    confidence: float = 0.7


class WhatIfResponse(LivingUIResponse):
    """What-if simulation preview response."""
    data: WhatIfPreview


# =============================================================================
# Explanation Overlay
# =============================================================================

class ExplanationOverlay(BaseModel):
    """Condensed explanation for UI overlay/tooltip display."""
    explanation_id: str
    target_type: str  # "warning", "risk", "suggestion", etc.
    
    # Condensed content
    trigger_summary: str
    mechanism_summary: str
    
    # Key evidence points (max 3-5)
    key_evidence: List[str] = Field(default_factory=list)
    
    # Confidence indicator
    confidence: float
    confidence_label: str  # "High", "Moderate", "Low"
    
    # Models used
    models_used: List[str] = Field(default_factory=list)
    
    # Action hint
    primary_recommendation: Optional[str] = None
    
    # Link to full explanation
    full_explanation_available: bool = True


class ExplanationOverlayResponse(LivingUIResponse):
    """Explanation overlay response."""
    data: ExplanationOverlay


# =============================================================================
# Real-Time Twin State
# =============================================================================

class VitalsSnapshot(BaseModel):
    """Current vitals with trends."""
    heart_rate: Optional[int] = None
    heart_rate_trend: TrendDirection = TrendDirection.UNKNOWN
    
    systolic_bp: Optional[int] = None
    diastolic_bp: Optional[int] = None  
    bp_trend: TrendDirection = TrendDirection.UNKNOWN
    
    spo2: Optional[int] = None
    spo2_trend: TrendDirection = TrendDirection.UNKNOWN
    
    temperature_c: Optional[float] = None
    
    respiratory_rate: Optional[int] = None
    
    # Aggregate
    vitals_status: str = "normal"  # "normal", "attention", "concerning", "critical"


class ActiveMedication(BaseModel):
    """Active medication with adherence."""
    drug_name: str
    dose: str
    frequency: str
    adherence_percent: float = 1.0
    next_dose: Optional[datetime] = None
    days_until_refill: Optional[int] = None


class TwinStateSnapshot(BaseModel):
    """Complete twin state snapshot for real-time display."""
    patient_id: str
    snapshot_time: datetime = Field(default_factory=datetime.utcnow)
    
    # Vitals
    vitals: VitalsSnapshot
    
    # Active medications
    active_medications: List[ActiveMedication] = Field(default_factory=list)
    medication_count: int = 0
    
    # Overall health score (0-100)
    health_score: int = Field(ge=0, le=100)
    health_score_trend: TrendDirection = TrendDirection.UNKNOWN
    
    # Active alerts
    active_alerts: int = 0
    critical_alerts: int = 0
    
    # Top risks
    top_risks: List[RiskRadarItem] = Field(default_factory=list)
    
    # Last update sources
    last_wearable_sync: Optional[datetime] = None
    last_lab_update: Optional[datetime] = None
    last_ehr_sync: Optional[datetime] = None


class TwinStateResponse(LivingUIResponse):
    """Real-time twin state response."""
    data: TwinStateSnapshot


# =============================================================================
# WebSocket Messages
# =============================================================================

class WebSocketMessageType(str, Enum):
    """Types of WebSocket messages."""
    STATE_UPDATE = "state_update"
    VITALS_UPDATE = "vitals_update"
    ALERT = "alert"
    RISK_CHANGE = "risk_change"
    SIMULATION_COMPLETE = "simulation_complete"
    EXPLANATION_READY = "explanation_ready"
    HEARTBEAT = "heartbeat"


class WebSocketMessage(BaseModel):
    """WebSocket message structure."""
    type: WebSocketMessageType
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    patient_id: str
    
    # Payload varies by type
    payload: Dict[str, Any] = Field(default_factory=dict)
    
    # Optional explanation reference
    explanation_id: Optional[str] = None


# =============================================================================
# Request Schemas
# =============================================================================

class TimelineRequest(BaseModel):
    """Request for timeline data."""
    metrics: List[str] = Field(
        default=["heart_rate", "blood_pressure", "glucose"],
        description="Metrics to include in timeline"
    )
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    days: int = Field(default=30, ge=1, le=365)
    granularity: DataGranularity = DataGranularity.DAILY
    include_predictions: bool = True


class WhatIfRequest(BaseModel):
    """Request for what-if simulation preview."""
    actions: List[Dict[str, Any]] = Field(
        ...,
        description="List of simulation actions"
    )
    horizon_days: int = Field(default=90, ge=7, le=365)
    include_warnings: bool = True
    include_explanations: bool = True


class ExplanationRequest(BaseModel):
    """Request for explanation overlay."""
    format: str = Field(
        default="compact",
        description="Format: 'compact', 'full', or 'tooltip'"
    )
    include_evidence: bool = True
    max_evidence_points: int = Field(default=5, ge=1, le=10)
