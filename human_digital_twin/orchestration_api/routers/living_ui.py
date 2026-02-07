"""
Living UI API Router - Dynamic, real-time UI endpoints.

All endpoints return standardized LivingUIResponse with:
- data, interpretation, trend_direction, confidence, explanation_id
"""
from datetime import datetime, timedelta
from typing import List, Optional
from uuid import UUID
import uuid
import logging

from fastapi import APIRouter, Depends, HTTPException, Query, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from human_digital_twin.shared.database import get_db
from human_digital_twin.orchestration_api.living_ui_schemas import (
    # Response types
    LivingUIResponse,
    TwinStateResponse, TwinStateSnapshot, VitalsSnapshot, ActiveMedication,
    TimelineResponse, TimelineSeries, TimelineDataPoint,
    RiskRadarResponse, RiskRadarItem,
    WhatIfResponse, WhatIfPreview, SimulationDelta, WhatIfWarning,
    ExplanationOverlayResponse, ExplanationOverlay,
    WebSocketMessage, WebSocketMessageType,
    # Request types
    TimelineRequest, WhatIfRequest, ExplanationRequest,
    # Enums
    TrendDirection, UpdateFrequency, DataGranularity, RiskSeverity,
)
from human_digital_twin.explanations.renderer import HumanReadableRenderer, MachineReadableRenderer

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/living-ui", tags=["Living UI"])


# =============================================================================
# Real-Time Twin State
# =============================================================================

@router.get(
    "/twin/{patient_id}/state",
    response_model=TwinStateResponse,
    summary="Get real-time twin state snapshot"
)
async def get_twin_state(
    patient_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Get current twin state optimized for living UI display.
    
    Includes vitals with trends, active medications, health score,
    active alerts, and top risks.
    """
    # TODO: Fetch actual patient data from database
    # For now, return sample structure demonstrating the response format
    
    snapshot = TwinStateSnapshot(
        patient_id=str(patient_id),
        vitals=VitalsSnapshot(
            heart_rate=72,
            heart_rate_trend=TrendDirection.STABLE,
            systolic_bp=118,
            diastolic_bp=78,
            bp_trend=TrendDirection.IMPROVING,
            spo2=98,
            spo2_trend=TrendDirection.STABLE,
            temperature_c=36.6,
            respiratory_rate=14,
            vitals_status="normal"
        ),
        active_medications=[
            ActiveMedication(
                drug_name="Metformin",
                dose="500mg",
                frequency="twice daily",
                adherence_percent=0.95,
                days_until_refill=12
            ),
            ActiveMedication(
                drug_name="Lisinopril",
                dose="10mg",
                frequency="once daily",
                adherence_percent=1.0,
                days_until_refill=20
            ),
        ],
        medication_count=2,
        health_score=78,
        health_score_trend=TrendDirection.IMPROVING,
        active_alerts=1,
        critical_alerts=0,
        top_risks=[
            RiskRadarItem(
                risk_type="diabetes",
                display_name="Type 2 Diabetes",
                current_value=0.35,
                severity=RiskSeverity.MODERATE,
                trend_direction=TrendDirection.IMPROVING,
                previous_value=0.42,
                change_percent=-16.7,
                confidence=0.85
            )
        ],
        last_wearable_sync=datetime.utcnow() - timedelta(minutes=5),
        last_lab_update=datetime.utcnow() - timedelta(days=3),
        last_ehr_sync=datetime.utcnow() - timedelta(hours=2)
    )
    
    # Generate explanation ID for this state
    explanation_id = f"state-{patient_id}-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    
    return TwinStateResponse(
        data=snapshot,
        interpretation=f"Patient shows stable health with a score of {snapshot.health_score}/100. Blood pressure trending positive. 1 active alert requires attention.",
        trend_direction=TrendDirection.IMPROVING,
        confidence=0.88,
        explanation_id=explanation_id,
        next_update=datetime.utcnow() + timedelta(minutes=5),
        update_frequency=UpdateFrequency.FREQUENT
    )


# =============================================================================
# Timeline Visualization
# =============================================================================

@router.get(
    "/twin/{patient_id}/timeline",
    response_model=TimelineResponse,
    summary="Get timeline data for visualization"
)
async def get_timeline(
    patient_id: UUID,
    metrics: str = Query(default="heart_rate,blood_pressure", description="Comma-separated metrics"),
    days: int = Query(default=30, ge=1, le=365),
    granularity: DataGranularity = Query(default=DataGranularity.DAILY),
    include_predictions: bool = Query(default=True),
    db: AsyncSession = Depends(get_db)
):
    """
    Get timeline data optimized for chart visualization.
    
    Returns time-series data with trends, confidence intervals,
    and predictions for each requested metric.
    """
    metric_list = [m.strip() for m in metrics.split(",")]
    end_date = datetime.utcnow()
    start_date = end_date - timedelta(days=days)
    
    series_list = []
    
    for metric in metric_list:
        # Generate sample timeline data
        points = []
        for day_offset in range(days):
            point_time = start_date + timedelta(days=day_offset)
            
            # Sample heart rate data
            if metric == "heart_rate":
                base_value = 72 + (day_offset % 7) - 3
                points.append(TimelineDataPoint(
                    timestamp=point_time,
                    value=base_value,
                    unit="bpm",
                    confidence_low=base_value - 5,
                    confidence_high=base_value + 5,
                    trend=TrendDirection.STABLE,
                    is_predicted=day_offset > days - 7 if include_predictions else False
                ))
            elif metric == "blood_pressure":
                base_value = 118 - (day_offset // 10)  # Slight improvement
                points.append(TimelineDataPoint(
                    timestamp=point_time,
                    value=base_value,
                    unit="mmHg",
                    trend=TrendDirection.IMPROVING if day_offset > 10 else TrendDirection.STABLE,
                    is_predicted=day_offset > days - 7 if include_predictions else False
                ))
            elif metric == "glucose":
                base_value = 95 + (day_offset % 10) - 5
                points.append(TimelineDataPoint(
                    timestamp=point_time,
                    value=base_value,
                    unit="mg/dL",
                    confidence_low=base_value - 8,
                    confidence_high=base_value + 8,
                    trend=TrendDirection.STABLE,
                    is_anomaly=base_value > 105,
                    is_predicted=day_offset > days - 7 if include_predictions else False
                ))
        
        display_names = {
            "heart_rate": "Heart Rate",
            "blood_pressure": "Systolic Blood Pressure",
            "glucose": "Fasting Glucose"
        }
        
        units = {
            "heart_rate": "bpm",
            "blood_pressure": "mmHg",
            "glucose": "mg/dL"
        }
        
        reference_ranges = {
            "heart_rate": (60, 100, 70),
            "blood_pressure": (90, 120, 110),
            "glucose": (70, 100, 90)
        }
        
        ref = reference_ranges.get(metric, (None, None, None))
        
        series_list.append(TimelineSeries(
            metric_name=metric,
            display_name=display_names.get(metric, metric.replace("_", " ").title()),
            unit=units.get(metric, ""),
            reference_low=ref[0],
            reference_high=ref[1],
            optimal_value=ref[2],
            points=points,
            current_value=points[-1].value if points else None,
            min_value=min(p.value for p in points) if points else None,
            max_value=max(p.value for p in points) if points else None,
            average_value=sum(p.value for p in points) / len(points) if points else None,
            overall_trend=TrendDirection.IMPROVING if metric == "blood_pressure" else TrendDirection.STABLE,
            trend_confidence=0.82
        ))
    
    return TimelineResponse(
        data=series_list,
        start_date=start_date,
        end_date=end_date,
        granularity=granularity,
        interpretation=f"Timeline shows {len(metric_list)} metrics over {days} days. Blood pressure showing positive trend.",
        trend_direction=TrendDirection.IMPROVING,
        confidence=0.85,
        explanation_id=f"timeline-{patient_id}-{datetime.utcnow().strftime('%Y%m%d')}",
        update_frequency=UpdateFrequency.PERIODIC
    )


# =============================================================================
# Risk Radar
# =============================================================================

@router.get(
    "/twin/{patient_id}/risk-radar",
    response_model=RiskRadarResponse,
    summary="Get risk data for radar visualization"
)
async def get_risk_radar(
    patient_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Get all risk categories formatted for radar chart visualization.
    
    Returns risk values (0-1), severity levels, trends, and recommendations.
    """
    # Sample risk radar data
    risks = [
        RiskRadarItem(
            risk_type="diabetes",
            display_name="Type 2 Diabetes",
            current_value=0.35,
            severity=RiskSeverity.MODERATE,
            trend_direction=TrendDirection.IMPROVING,
            previous_value=0.42,
            change_percent=-16.7,
            contributing_factors=["BMI > 25", "Family history"],
            recommendations=["Increase physical activity", "Monitor HbA1c quarterly"],
            confidence=0.88,
            explanation_id=f"risk-diabetes-{patient_id}",
            requires_attention=False
        ),
        RiskRadarItem(
            risk_type="cardiovascular",
            display_name="Cardiovascular",
            current_value=0.22,
            severity=RiskSeverity.LOW,
            trend_direction=TrendDirection.STABLE,
            previous_value=0.24,
            change_percent=-8.3,
            contributing_factors=["Age", "Mild hypertension history"],
            recommendations=["Continue current BP medication", "Annual lipid panel"],
            confidence=0.85,
            explanation_id=f"risk-cvd-{patient_id}"
        ),
        RiskRadarItem(
            risk_type="kidney",
            display_name="Kidney Function",
            current_value=0.15,
            severity=RiskSeverity.LOW,
            trend_direction=TrendDirection.STABLE,
            confidence=0.82,
            explanation_id=f"risk-kidney-{patient_id}"
        ),
        RiskRadarItem(
            risk_type="liver",
            display_name="Liver Function",
            current_value=0.18,
            severity=RiskSeverity.LOW,
            trend_direction=TrendDirection.STABLE,
            confidence=0.80,
            explanation_id=f"risk-liver-{patient_id}"
        ),
        RiskRadarItem(
            risk_type="vitamin_d_deficiency",
            display_name="Vitamin D Deficiency",
            current_value=0.45,
            severity=RiskSeverity.MODERATE,
            trend_direction=TrendDirection.WORSENING,
            previous_value=0.38,
            change_percent=18.4,
            contributing_factors=["Low sun exposure", "Indoor work"],
            recommendations=["Consider vitamin D supplementation", "25-OH vitamin D test"],
            confidence=0.75,
            explanation_id=f"risk-vitd-{patient_id}",
            alert_active=True,
            requires_attention=True
        ),
    ]
    
    # Calculate aggregate metrics
    overall_risk = sum(r.current_value * r.confidence for r in risks) / sum(r.confidence for r in risks)
    highest_risk = max(risks, key=lambda r: r.current_value)
    improving = [r.risk_type for r in risks if r.trend_direction == TrendDirection.IMPROVING]
    worsening = [r.risk_type for r in risks if r.trend_direction == TrendDirection.WORSENING]
    
    return RiskRadarResponse(
        data=risks,
        overall_risk_score=overall_risk,
        highest_risk=highest_risk,
        improving_risks=improving,
        worsening_risks=worsening,
        interpretation=f"Overall risk profile is moderate ({overall_risk:.0%}). {len(improving)} risks improving, {len(worsening)} requires attention.",
        trend_direction=TrendDirection.IMPROVING if len(improving) > len(worsening) else TrendDirection.STABLE,
        confidence=0.84,
        explanation_id=f"radar-{patient_id}-{datetime.utcnow().strftime('%Y%m%d')}",
        update_frequency=UpdateFrequency.PERIODIC
    )


# =============================================================================
# What-If Simulation Preview
# =============================================================================

@router.post(
    "/twin/{patient_id}/what-if",
    response_model=WhatIfResponse,
    summary="Preview what-if simulation outcomes"
)
async def preview_what_if(
    patient_id: UUID,
    request: WhatIfRequest,
    db: AsyncSession = Depends(get_db)
):
    """
    Run a quick what-if simulation and return preview of outcomes.
    
    Returns predicted changes in risks, vitals, and labs,
    along with any safety warnings.
    """
    # Count and summarize actions
    actions_count = len(request.actions)
    action_types = [a.get("action_type", "unknown") for a in request.actions]
    action_summary = f"{actions_count} actions: " + ", ".join(set(action_types))
    
    # Sample simulation results
    risk_deltas = [
        SimulationDelta(
            metric_name="diabetes_risk",
            display_name="Type 2 Diabetes Risk",
            baseline_value=0.35,
            simulated_value=0.28,
            absolute_change=-0.07,
            percent_change=-20.0,
            trend_direction=TrendDirection.IMPROVING,
            is_improvement=True,
            onset_days=14,
            peak_effect_days=60,
            confidence=0.78,
            explanation_id=f"sim-diabetes-{uuid.uuid4().hex[:8]}"
        ),
    ]
    
    vitals_deltas = [
        SimulationDelta(
            metric_name="blood_pressure",
            display_name="Systolic Blood Pressure",
            unit="mmHg",
            baseline_value=118,
            simulated_value=112,
            absolute_change=-6,
            percent_change=-5.1,
            trend_direction=TrendDirection.IMPROVING,
            is_improvement=True,
            onset_days=7,
            peak_effect_days=30,
            confidence=0.82
        ),
    ]
    
    lab_deltas = [
        SimulationDelta(
            metric_name="hba1c",
            display_name="HbA1c",
            unit="%",
            baseline_value=6.2,
            simulated_value=5.9,
            absolute_change=-0.3,
            percent_change=-4.8,
            trend_direction=TrendDirection.IMPROVING,
            is_improvement=True,
            onset_days=30,
            peak_effect_days=90,
            confidence=0.72
        ),
    ]
    
    # Check for warnings
    warnings = []
    has_blocking = False
    
    # Example: Check if any action involves drug interaction
    for action in request.actions:
        if action.get("action_type") == "add_drug":
            drug_name = action.get("target", "Unknown")
            # Placeholder warning logic
            warnings.append(WhatIfWarning(
                severity="caution",
                title=f"Monitor when starting {drug_name}",
                description=f"Adding {drug_name} may require monitoring of renal function",
                recommendation="Check creatinine levels after 2 weeks",
                is_blocking=False,
                explanation_id=f"warn-{uuid.uuid4().hex[:8]}"
            ))
    
    # Calculate net benefit
    improvements = sum(1 for d in risk_deltas + vitals_deltas + lab_deltas if d.is_improvement)
    total = len(risk_deltas) + len(vitals_deltas) + len(lab_deltas)
    net_benefit = (improvements / total) * 2 - 1 if total > 0 else 0
    
    # Determine overall outcome
    if net_benefit > 0.3:
        overall_outcome = "positive"
        outcome_desc = "Simulation suggests overall positive outcomes with improvements in key health metrics."
    elif net_benefit < -0.3:
        overall_outcome = "negative"
        outcome_desc = "Simulation suggests potential negative outcomes. Review warnings carefully."
    else:
        overall_outcome = "mixed"
        outcome_desc = "Simulation shows mixed outcomes. Some improvements balanced by potential concerns."
    
    preview = WhatIfPreview(
        actions_count=actions_count,
        action_summary=action_summary,
        overall_outcome=overall_outcome,
        outcome_description=outcome_desc,
        risk_deltas=risk_deltas,
        vitals_deltas=vitals_deltas,
        lab_deltas=lab_deltas,
        warnings=warnings,
        has_blocking_warnings=has_blocking,
        simulation_horizon_days=request.horizon_days,
        net_benefit_score=net_benefit,
        confidence=0.75
    )
    
    return WhatIfResponse(
        data=preview,
        interpretation=f"Simulating {actions_count} actions over {request.horizon_days} days: {outcome_desc}",
        trend_direction=TrendDirection.IMPROVING if net_benefit > 0 else TrendDirection.WORSENING if net_benefit < 0 else TrendDirection.STABLE,
        confidence=0.75,
        explanation_id=f"whatif-{patient_id}-{uuid.uuid4().hex[:8]}",
        update_frequency=UpdateFrequency.STANDARD
    )


# =============================================================================
# Explanation Overlay
# =============================================================================

@router.get(
    "/explanation/{explanation_id}",
    response_model=ExplanationOverlayResponse,
    summary="Get explanation overlay for UI display"
)
async def get_explanation_overlay(
    explanation_id: str,
    format: str = Query(default="compact", description="Format: compact, full, tooltip"),
    db: AsyncSession = Depends(get_db)
):
    """
    Get explanation by ID for UI overlay display.
    
    Returns condensed explanation optimized for the requested format.
    """
    # Parse explanation type from ID
    parts = explanation_id.split("-")
    target_type = parts[0] if parts else "unknown"
    
    # Sample explanation overlay
    overlay = ExplanationOverlay(
        explanation_id=explanation_id,
        target_type=target_type,
        trigger_summary="Risk assessment performed based on updated patient data",
        mechanism_summary="Multiple metabolic factors contribute to elevated risk including BMI, fasting glucose trends, and family history of diabetes.",
        key_evidence=[
            "BMI: 27.3 (overweight range)",
            "Fasting glucose trending upward (+8% over 3 months)",
            "HbA1c: 6.2% (prediabetes range)",
            "Family history: Parent with T2D",
            "Sedentary lifestyle reported"
        ],
        confidence=0.85,
        confidence_label="High",
        models_used=["DiabetesRiskModel v1.2", "MetabolicPredictor v2.0"],
        primary_recommendation="Increase physical activity to 150 min/week and monitor HbA1c quarterly",
        full_explanation_available=True
    )
    
    return ExplanationOverlayResponse(
        data=overlay,
        interpretation=f"Explanation for {target_type} assessment with high confidence",
        trend_direction=TrendDirection.UNKNOWN,
        confidence=0.85,
        explanation_id=explanation_id,
        update_frequency=UpdateFrequency.DAILY
    )


# =============================================================================
# WebSocket for Real-Time Updates
# =============================================================================

class ConnectionManager:
    """Manages WebSocket connections for real-time updates."""
    
    def __init__(self):
        self.active_connections: dict[str, list[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, patient_id: str):
        await websocket.accept()
        if patient_id not in self.active_connections:
            self.active_connections[patient_id] = []
        self.active_connections[patient_id].append(websocket)
        logger.info(f"WebSocket connected for patient {patient_id}")
    
    def disconnect(self, websocket: WebSocket, patient_id: str):
        if patient_id in self.active_connections:
            self.active_connections[patient_id].remove(websocket)
            if not self.active_connections[patient_id]:
                del self.active_connections[patient_id]
        logger.info(f"WebSocket disconnected for patient {patient_id}")
    
    async def send_message(self, patient_id: str, message: WebSocketMessage):
        if patient_id in self.active_connections:
            for connection in self.active_connections[patient_id]:
                await connection.send_json(message.dict())
    
    async def broadcast(self, message: WebSocketMessage):
        for patient_id, connections in self.active_connections.items():
            for connection in connections:
                await connection.send_json(message.dict())


manager = ConnectionManager()


@router.websocket("/twin/{patient_id}/stream")
async def websocket_endpoint(websocket: WebSocket, patient_id: str):
    """
    WebSocket endpoint for real-time twin updates.
    
    Streams state updates, vitals changes, alerts, and simulation results.
    """
    await manager.connect(websocket, patient_id)
    try:
        # Send initial heartbeat
        await websocket.send_json(WebSocketMessage(
            type=WebSocketMessageType.HEARTBEAT,
            patient_id=patient_id,
            payload={"status": "connected"}
        ).dict())
        
        while True:
            # Wait for client messages
            data = await websocket.receive_text()
            
            # Echo back as acknowledgment
            await websocket.send_json(WebSocketMessage(
                type=WebSocketMessageType.HEARTBEAT,
                patient_id=patient_id,
                payload={"received": data}
            ).dict())
            
    except WebSocketDisconnect:
        manager.disconnect(websocket, patient_id)
