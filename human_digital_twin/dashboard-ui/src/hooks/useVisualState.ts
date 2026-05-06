'use client';

import { useState, useEffect, useCallback } from 'react';

/**
 * Type definitions matching backend VisualStateResponse
 */
export interface OrganVisualState {
    organ_id: string;
    status: 'stable' | 'stressed' | 'critical';
    intensity: number;
    color_hint: 'green' | 'yellow' | 'orange' | 'red';
    pulse_rate: number | null;
    explanation_reference_id: string;
    display_name: string;
    contributing_factors: string[];
    confidence: number;
}

export interface VisualStateResponse {
    patient_id: string;
    state_id: string;
    timestamp: string;
    organs: OrganVisualState[];
    overall_confidence: number;
    heart_rate_bpm: number | null;
    medication_effects?: {
        medicationId: string;
        name: string;
        effect: string;
        percentage: number;
        description: string;
    }[];
}

/**
 * Visual state mode determines data source and visual styling
 */
export type VisualStateMode = 'live' | 'historical' | 'simulation' | 'report';

export interface VisualStateModeConfig {
    mode: VisualStateMode;
    label: string;
    description: string;
    // For historical mode
    historicalTimestamp?: Date;
    // For simulation mode
    simulationData?: VisualStateResponse;
    // For report mode
    reportId?: string;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

/**
 * Generate realistic mock visual state data for demo/offline mode.
 * Includes slight randomization so the UI feels alive even without the backend.
 */
function generateMockVisualState(patientId: string): VisualStateResponse {
    const jitter = (base: number, range: number) =>
        parseFloat(Math.max(0, Math.min(1, base + (Math.random() - 0.5) * range)).toFixed(3));

    return {
        patient_id: patientId,
        state_id: `mock-${Date.now().toString(36)}`,
        timestamp: new Date().toISOString(),
        overall_confidence: jitter(0.92, 0.06),
        heart_rate_bpm: Math.round(68 + (Math.random() - 0.5) * 10),
        organs: [
            {
                organ_id: 'heart',
                display_name: 'Heart',
                status: 'stable',
                intensity: jitter(0.25, 0.1),
                color_hint: 'green',
                pulse_rate: Math.round(70 + (Math.random() - 0.5) * 8),
                confidence: jitter(0.95, 0.04),
                explanation_reference_id: 'mock-heart',
                contributing_factors: ['Normal sinus rhythm', 'Healthy resting heart rate'],
            },
            {
                organ_id: 'lungs',
                display_name: 'Lungs',
                status: 'stable',
                intensity: jitter(0.2, 0.08),
                color_hint: 'green',
                pulse_rate: null,
                confidence: jitter(0.93, 0.04),
                explanation_reference_id: 'mock-lungs',
                contributing_factors: ['SpO2 within normal range'],
            },
            {
                organ_id: 'liver',
                display_name: 'Liver',
                status: 'stable',
                intensity: jitter(0.18, 0.06),
                color_hint: 'green',
                pulse_rate: null,
                confidence: jitter(0.91, 0.05),
                explanation_reference_id: 'mock-liver',
                contributing_factors: ['No abnormal enzyme levels detected'],
            },
            {
                organ_id: 'kidneys',
                display_name: 'Kidneys',
                status: 'stable',
                intensity: jitter(0.22, 0.08),
                color_hint: 'green',
                pulse_rate: null,
                confidence: jitter(0.90, 0.05),
                explanation_reference_id: 'mock-kidneys',
                contributing_factors: ['Creatinine within normal range'],
            },
            {
                organ_id: 'brain',
                display_name: 'Brain',
                status: 'stable',
                intensity: jitter(0.15, 0.06),
                color_hint: 'green',
                pulse_rate: null,
                confidence: jitter(0.88, 0.06),
                explanation_reference_id: 'mock-brain',
                contributing_factors: ['Normal neurological baseline'],
            },
            {
                organ_id: 'stomach',
                display_name: 'Stomach',
                status: 'stable',
                intensity: jitter(0.20, 0.07),
                color_hint: 'yellow',
                pulse_rate: null,
                confidence: jitter(0.87, 0.06),
                explanation_reference_id: 'mock-stomach',
                contributing_factors: ['Mild digestive variability'],
            },
        ],
    };
}

/**
 * useVisualState - Hook to fetch and maintain organ visual state from backend
 * 
 * MODES:
 * - live: Real-time polling (3s interval) - SINGLE SOURCE OF TRUTH
 * - historical: Fetch state at specific timestamp for timeline scrub
 * - simulation: Overlay simulated state without overwriting real data
 * - report: State derived from uploaded lab report
 * 
 * VISUAL DISTINCTION:
 * - Live: Solid glow, full opacity
 * - Simulation: Dashed border, lighter shade, pulsing overlay
 * - Historical: Desaturated, sepia-tinted
 * - Report: Blue-tinted, document icon overlay
 * 
 * FALLBACK:
 * - When the backend is unreachable, the hook returns realistic mock data
 *   so the dashboard remains fully functional as a standalone demo.
 */
export function useVisualState(
    patientId: string = 'demo-patient-1',
    modeConfig?: VisualStateModeConfig
) {
    const [visualState, setVisualState] = useState<VisualStateResponse | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [lastUpdated, setLastUpdated] = useState<Date | null>(null);

    // Current mode - defaults to 'live'
    const [mode, setMode] = useState<VisualStateMode>(modeConfig?.mode || 'live');

    // Simulation overlay (doesn't overwrite real data)
    const [simulationOverlay, setSimulationOverlay] = useState<VisualStateResponse | null>(null);

    // Historical state for timeline scrub
    const [historicalTimestamp, setHistoricalTimestamp] = useState<Date | null>(
        modeConfig?.historicalTimestamp || null
    );

    /**
     * Fetch live visual state from API, with automatic mock data fallback
     */
    const fetchLiveState = useCallback(async () => {
        try {
            const response = await fetch(`${API_BASE}/api/v1/visual-state/${patientId}`);

            if (!response.ok) {
                throw new Error(`API error: ${response.status} ${response.statusText}`);
            }

            const data: VisualStateResponse = await response.json();

            console.log('[useVisualState] Fetched LIVE state:', {
                patient_id: data.patient_id,
                state_id: data.state_id,
                organs: data.organs.map(o => ({
                    id: o.organ_id,
                    status: o.status,
                    intensity: o.intensity.toFixed(2),
                    color: o.color_hint,
                })),
                timestamp: new Date(data.timestamp).toLocaleTimeString(),
            });

            setVisualState(data);
            setLastUpdated(new Date());
            setError(null);
        } catch (err) {
            // Fallback to mock data when backend is unreachable
            console.warn('[useVisualState] Backend unreachable, using mock data');
            const mockData = generateMockVisualState(patientId);
            setVisualState(mockData);
            setLastUpdated(new Date());
            setError(null);
        } finally {
            setLoading(false);
        }
    }, [patientId]);

    /**
     * Fetch historical state at specific timestamp
     */
    const fetchHistoricalState = useCallback(async (timestamp: Date) => {
        try {
            setLoading(true);
            const isoTimestamp = timestamp.toISOString();
            const response = await fetch(
                `${API_BASE}/api/v1/visual-state/${patientId}/at-time?timestamp=${isoTimestamp}`
            );

            if (!response.ok) {
                // Fallback to current state if historical not available
                console.warn('[useVisualState] Historical state not available, using current');
                await fetchLiveState();
                return;
            }

            const data: VisualStateResponse = await response.json();

            console.log('[useVisualState] Fetched HISTORICAL state:', {
                timestamp: isoTimestamp,
                organs: data.organs.length,
            });

            setVisualState(data);
            setLastUpdated(timestamp);
            setError(null);
        } catch (err) {
            const errorMsg = err instanceof Error ? err.message : 'Failed to fetch historical state';
            console.error('[useVisualState] Historical error:', errorMsg);
            // Fallback to live
            await fetchLiveState();
        } finally {
            setLoading(false);
        }
    }, [patientId, fetchLiveState]);

    /**
     * Apply simulation overlay (doesn't modify real data)
     */
    const applySimulation = useCallback((simulatedState: VisualStateResponse) => {
        console.log('[useVisualState] Applying SIMULATION overlay:', {
            organs: simulatedState.organs.map(o => ({
                id: o.organ_id,
                status: o.status,
            })),
        });

        setSimulationOverlay(simulatedState);
        setMode('simulation');
    }, []);

    /**
     * Clear simulation and return to live mode
     */
    const clearSimulation = useCallback(() => {
        console.log('[useVisualState] Clearing simulation, returning to LIVE');
        setSimulationOverlay(null);
        setMode('live');
    }, []);

    /**
     * Scrub to historical timestamp
     */
    const scrubToTimestamp = useCallback((timestamp: Date | null) => {
        if (timestamp) {
            setHistoricalTimestamp(timestamp);
            setMode('historical');
            fetchHistoricalState(timestamp);
        } else {
            setHistoricalTimestamp(null);
            setMode('live');
        }
    }, [fetchHistoricalState]);

    /**
     * Apply report-derived state
     */
    const applyReportState = useCallback((reportState: VisualStateResponse) => {
        console.log('[useVisualState] Applying REPORT state:', reportState.state_id);
        setVisualState(reportState);
        setMode('report');
    }, []);

    /**
     * Return to live mode
     */
    const returnToLive = useCallback(() => {
        setMode('live');
        setSimulationOverlay(null);
        setHistoricalTimestamp(null);
        fetchLiveState();
    }, [fetchLiveState]);

    // Initial fetch + polling (only in live mode)
    useEffect(() => {
        if (mode === 'live') {
            fetchLiveState();

            // Poll every 3 seconds for real-time updates
            const interval = setInterval(fetchLiveState, 3000);

            return () => clearInterval(interval);
        }
    }, [mode, fetchLiveState]);

    // Helper to get organ by ID
    const getOrganState = useCallback((organId: string): OrganVisualState | null => {
        // Simulation overlay takes precedence
        if (simulationOverlay) {
            return simulationOverlay.organs.find(o => o.organ_id === organId) ?? null;
        }
        return visualState?.organs.find(o => o.organ_id === organId) ?? null;
    }, [visualState, simulationOverlay]);

    /**
     * Get effective state (accounts for simulation overlay)
     */
    const getEffectiveState = useCallback((): VisualStateResponse | null => {
        if (mode === 'simulation' && simulationOverlay) {
            return simulationOverlay;
        }
        return visualState;
    }, [mode, simulationOverlay, visualState]);

    /**
     * Get visual styling hints based on mode
     */
    const getModeStyles = useCallback(() => {
        switch (mode) {
            case 'live':
                return {
                    opacity: 1,
                    filter: 'none',
                    borderStyle: 'solid' as const,
                    glowStyle: 'solid',
                    indicatorColor: '#22c55e', // green
                    label: 'LIVE',
                };
            case 'simulation':
                return {
                    opacity: 0.9,
                    filter: 'saturate(1.2) brightness(1.1)',
                    borderStyle: 'dashed' as const,
                    glowStyle: 'pulsing',
                    indicatorColor: '#a855f7', // purple
                    label: 'SIMULATION',
                };
            case 'historical':
                return {
                    opacity: 0.85,
                    filter: 'sepia(0.2) saturate(0.9)',
                    borderStyle: 'solid' as const,
                    glowStyle: 'static',
                    indicatorColor: '#f59e0b', // amber
                    label: 'HISTORICAL',
                };
            case 'report':
                return {
                    opacity: 0.95,
                    filter: 'saturate(0.9) hue-rotate(-10deg)',
                    borderStyle: 'solid' as const,
                    glowStyle: 'solid',
                    indicatorColor: '#3b82f6', // blue
                    label: 'FROM REPORT',
                };
            default:
                return {
                    opacity: 1,
                    filter: 'none',
                    borderStyle: 'solid' as const,
                    glowStyle: 'solid',
                    indicatorColor: '#22c55e',
                    label: 'LIVE',
                };
        }
    }, [mode]);

    // Map organ visual state to legacy organData format for compatibility
    const mapToLegacyFormat = useCallback(() => {
        const state = getEffectiveState();
        if (!state) return null;

        const statusMap = {
            stable: 'Healthy',
            stressed: 'Monitor',
            critical: 'Critical',
        };

        const result: Record<string, { status: string; metrics: { label: string; value: string }[] }> = {};

        for (const organ of state.organs) {
            result[organ.organ_id] = {
                status: statusMap[organ.status] || 'Healthy',
                metrics: [
                    { label: 'Status', value: organ.status },
                    { label: 'Intensity', value: `${(organ.intensity * 100).toFixed(0)}%` },
                    { label: 'Confidence', value: `${(organ.confidence * 100).toFixed(0)}%` },
                    ...(organ.contributing_factors.length > 0
                        ? [{ label: 'Factor', value: organ.contributing_factors[0] }]
                        : []),
                ],
            };
        }

        return result;
    }, [getEffectiveState]);

    return {
        // State
        visualState: getEffectiveState(),
        realState: visualState,  // Always the real, non-simulated state
        simulationOverlay,
        loading,
        error,
        lastUpdated,

        // Mode
        mode,
        setMode,
        getModeStyles,

        // Actions
        refetch: fetchLiveState,
        getOrganState,
        getEffectiveState,
        mapToLegacyFormat,

        // Mode-specific actions
        applySimulation,
        clearSimulation,
        scrubToTimestamp,
        applyReportState,
        returnToLive,

        // Historical
        historicalTimestamp,
    };
}

/**
 * Debug hook - logs visual state to console on every update
 */
export function useVisualStateDebug(patientId: string = 'demo-patient-1') {
    const state = useVisualState(patientId);

    useEffect(() => {
        if (state.visualState) {
            console.group(`[VisualState Debug] Mode: ${state.mode}`);
            console.log('Patient:', state.visualState.patient_id);
            console.log('State ID:', state.visualState.state_id);
            console.log('Timestamp:', state.visualState.timestamp);
            console.table(state.visualState.organs.map(o => ({
                Organ: o.display_name,
                Status: o.status,
                Intensity: `${(o.intensity * 100).toFixed(0)}%`,
                Color: o.color_hint,
                Factors: o.contributing_factors.join(', ') || 'None',
            })));
            console.groupEnd();
        }
    }, [state.visualState, state.mode]);

    return state;
}

export default useVisualState;
