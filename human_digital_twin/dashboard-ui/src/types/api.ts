/**
 * Human Digital Twin - TypeScript API Types
 * 
 * Frontend type definitions for all API responses.
 * Designed for use with React Query hooks.
 * 
 * @module api-types
 */

// =============================================================================
// Living UI Response Base
// =============================================================================

/**
 * Trend direction for UI indicators
 */
export type TrendDirection = 'improving' | 'stable' | 'worsening' | 'unknown';

/**
 * Update frequency for real-time data
 */
export type UpdateFrequency = 'realtime' | 'frequent' | 'periodic' | 'static';

/**
 * Base response format for all Living UI endpoints
 */
export interface LivingUIResponse<T = unknown> {
    /** Core response payload */
    data: T;
    /** Human-readable interpretation */
    interpretation: string;
    /** Direction of trend */
    trend_direction: TrendDirection;
    /** Confidence score (0-1) */
    confidence: number;
    /** Reference to explanation */
    explanation_id: string;
    /** Response timestamp */
    timestamp: string;
    /** Next expected update */
    next_update?: string;
    /** Update frequency hint */
    update_frequency: UpdateFrequency;
    /** Medical disclaimers */
    disclaimers?: string[];
    /** Safety metadata */
    safety_metadata?: SafetyMetadata;
}

// =============================================================================
// Safety Metadata
// =============================================================================

/**
 * Self-prescription detection flags
 */
export type SelfPrescriptionFlag =
    | 'none'
    | 'self_initiated'
    | 'self_modified'
    | 'otc_consideration'
    | 'supplement_self'
    | 'high_risk_self';

/**
 * Data completeness indicator
 */
export type DataCompleteness =
    | 'complete'
    | 'mostly'
    | 'partial'
    | 'limited'
    | 'insufficient';

/**
 * Safety metadata included in responses
 */
export interface SafetyMetadata {
    self_prescription_flag: SelfPrescriptionFlag;
    self_prescription_warning?: string;
    data_completeness: DataCompleteness;
    uncertainty_message: string;
    confidence_adjustment: number;
}

// =============================================================================
// Twin State
// =============================================================================

/**
 * Vital signs data
 */
export interface Vitals {
    heart_rate?: number;
    systolic_bp?: number;
    diastolic_bp?: number;
    spo2?: number;
    temperature?: number;
    respiratory_rate?: number;
}

/**
 * Medication entry
 */
export interface Medication {
    name: string;
    dose?: string;
    frequency?: string;
    source?: 'doctor' | 'self' | 'otc';
    started_at?: string;
}

/**
 * Risk profile data
 */
export interface RiskProfile {
    overall_risk: number;
    cardiovascular?: number;
    diabetes?: number;
    kidney?: number;
    liver?: number;
    [key: string]: number | undefined;
}

/**
 * Complete twin state
 */
export interface TwinState {
    patient_id: string;
    vitals: Vitals;
    medications: Medication[];
    conditions: string[];
    allergies: string[];
    risk_profile: RiskProfile;
    lifestyle?: {
        exercise_level?: string;
        diet_quality?: string;
        sleep_hours?: number;
        stress_level?: string;
    };
    metadata?: {
        last_updated: string;
        data_sources: string[];
    };
}

/**
 * Twin state response
 */
export type TwinStateResponse = LivingUIResponse<TwinState>;

// =============================================================================
// Timeline
// =============================================================================

/**
 * Single data point in timeline
 */
export interface TimelineDataPoint {
    timestamp: string;
    value: number;
    metric: string;
    confidence?: number;
    annotation?: string;
}

/**
 * Timeline data for visualization
 */
export interface TimelineData {
    data_points: TimelineDataPoint[];
    metric_type: string;
    unit?: string;
    start_date: string;
    end_date: string;
}

/**
 * Timeline response
 */
export type TimelineResponse = LivingUIResponse<TimelineData>;

// =============================================================================
// Risk Radar
// =============================================================================

/**
 * Risk severity level
 */
export type RiskSeverity = 'low' | 'moderate' | 'high' | 'critical';

/**
 * Single risk item for radar chart
 */
export interface RiskRadarItem {
    risk_type: string;
    label: string;
    current_value: number;
    baseline_value?: number;
    severity: RiskSeverity;
    trend: TrendDirection;
}

/**
 * Risk radar data for visualization
 */
export interface RiskRadarData {
    risks: RiskRadarItem[];
    overall_risk: number;
    overall_severity: RiskSeverity;
}

/**
 * Risk radar response
 */
export type RiskRadarResponse = LivingUIResponse<RiskRadarData>;

// =============================================================================
// Simulation
// =============================================================================

/**
 * Simulation action types
 */
export type ActionType =
    | 'add_medication'
    | 'remove_medication'
    | 'change_dose'
    | 'change_timing'
    | 'set_adherence'
    | 'modify_lifestyle'
    | 'add_condition'
    | 'remove_condition';

/**
 * Simulation action definition
 */
export interface SimulationAction {
    action_id?: string;
    action_type: ActionType;
    parameters: Record<string, unknown>;
    apply_at?: string;
    duration_days?: number;
    description?: string;
}

/**
 * Time point in simulation trajectory
 */
export interface SimulationTimePoint {
    timestamp: string;
    day_offset: number;
    vitals: Record<string, number>;
    labs: Record<string, number>;
    risks: Record<string, number>;
    confidence: number;
}

/**
 * Simulation trajectory for timeline visualization
 */
export interface SimulationTrajectory {
    trajectory_id: string;
    time_points: SimulationTimePoint[];
    start_date: string;
    end_date: string;
    horizon_days: number;
}

/**
 * Simulation outcome assessment
 */
export type SimulationOutcome = 'beneficial' | 'neutral' | 'concerning';

/**
 * Complete simulation result
 */
export interface SimulationResult {
    simulation_id: string;
    patient_id: string;
    actions: SimulationAction[];
    horizon_days: number;
    baseline_state: TwinState;
    predicted_state: TwinState;
    trajectory?: SimulationTrajectory;
    risk_deltas: Record<string, number>;
    vital_deltas: Record<string, number>;
    lab_deltas: Record<string, number>;
    overall_outcome: SimulationOutcome;
    confidence: number;
    warnings: string[];
    recommendations: string[];
    execution_time_ms: number;
    explanation_id?: string;
}

/**
 * Simulation response
 */
export type SimulationResponse = LivingUIResponse<SimulationResult>;

/**
 * What-if request body
 */
export interface WhatIfRequest {
    actions: SimulationAction[];
    horizon_days?: number;
    include_trajectory?: boolean;
}

// =============================================================================
// Interactions
// =============================================================================

/**
 * Interaction type
 */
export type InteractionType =
    | 'drug_drug'
    | 'drug_food'
    | 'drug_supplement'
    | 'supplement_supplement'
    | 'food_supplement';

/**
 * Interaction severity
 */
export type InteractionSeverity = 'minor' | 'moderate' | 'major' | 'contraindicated';

/**
 * Single interaction
 */
export interface Interaction {
    type: InteractionType;
    severity: InteractionSeverity;
    item1: string;
    item2: string;
    description: string;
    mechanism?: string;
    recommendation?: string;
}

/**
 * Interaction check result
 */
export interface InteractionReport {
    report_id: string;
    medications: string[];
    foods: string[];
    supplements: string[];
    conditions: string[];
    interactions: Interaction[];
    checks_performed: number;
    risk_score: number;
    max_severity?: InteractionSeverity;
    by_category: {
        drug_drug: number;
        drug_food: number;
        drug_supplement: number;
        contraindications: number;
    };
}

/**
 * Interaction response
 */
export type InteractionResponse = LivingUIResponse<InteractionReport>;

/**
 * Interaction check request
 */
export interface InteractionCheckRequest {
    medications?: string[];
    foods?: string[];
    supplements?: string[];
    conditions?: string[];
}

// =============================================================================
// Explanations
// =============================================================================

/**
 * Explanation format
 */
export type ExplanationFormat = 'compact' | 'full' | 'tooltip' | 'markdown' | 'json_ld';

/**
 * Explanation context
 */
export type ExplanationContext =
    | 'risk'
    | 'interaction'
    | 'simulation'
    | 'warning'
    | 'recommendation'
    | 'prediction';

/**
 * Contributing factor
 */
export interface ExplanationFactor {
    name: string;
    value?: string | number;
    contribution?: number;
    change?: number;
}

/**
 * Explanation output
 */
export interface Explanation {
    explanation_id: string;
    summary: string;
    details: string;
    factors: ExplanationFactor[];
    evidence: string[];
    context: ExplanationContext;
    format: ExplanationFormat;
    confidence: number;
    source_type: string;
    source_id?: string;
    generated_at: string;
}

// =============================================================================
// Error Response
// =============================================================================

/**
 * API error response
 */
export interface ApiError {
    error: string;
    message: string;
    code?: string;
    details?: Record<string, unknown>;
}

// =============================================================================
// WebSocket Messages
// =============================================================================

/**
 * WebSocket update types
 */
export type WebSocketUpdateType =
    | 'state_update'
    | 'vitals_update'
    | 'risk_alert'
    | 'medication_reminder'
    | 'simulation_complete';

/**
 * WebSocket message
 */
export interface WebSocketMessage<T = unknown> {
    type: WebSocketUpdateType;
    data: T;
    timestamp: string;
    patient_id: string;
}

// =============================================================================
// Type Guards
// =============================================================================

/**
 * Check if response is a Living UI response
 */
export function isLivingUIResponse<T>(obj: unknown): obj is LivingUIResponse<T> {
    return (
        typeof obj === 'object' &&
        obj !== null &&
        'data' in obj &&
        'interpretation' in obj &&
        'confidence' in obj
    );
}

/**
 * Check if severity is critical or major
 */
export function isHighSeverity(severity: InteractionSeverity | RiskSeverity): boolean {
    return severity === 'major' || severity === 'contraindicated' ||
        severity === 'high' || severity === 'critical';
}

/**
 * Check if trend is negative
 */
export function isNegativeTrend(trend: TrendDirection): boolean {
    return trend === 'worsening';
}
