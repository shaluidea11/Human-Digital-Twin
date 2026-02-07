'use client';

import React, { useState, useEffect } from 'react';

/**
 * Type definitions for Visual State API response
 */
interface OrganVisualState {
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

interface VisualStateResponse {
    patient_id: string;
    state_id: string;
    timestamp: string;
    organs: OrganVisualState[];
    overall_confidence: number;
    heart_rate_bpm: number | null;
}

/**
 * Color mapping from color_hint to CSS colors
 */
const COLOR_MAP: Record<string, string> = {
    green: '#22c55e',
    yellow: '#eab308',
    orange: '#f97316',
    red: '#ef4444',
};

/**
 * Status badge styles
 */
const STATUS_STYLES: Record<string, string> = {
    stable: 'bg-green-500/20 text-green-400 border-green-500/30',
    stressed: 'bg-orange-500/20 text-orange-400 border-orange-500/30',
    critical: 'bg-red-500/20 text-red-400 border-red-500/30',
};

/**
 * VisualDebuggerWireframe - Debug UI for organ visual states
 * 
 * This is a TEMPORARY DEBUG component that displays organ states
 * in a simple list format. Will be replaced by 3D visualization.
 */
export default function VisualDebuggerWireframe({ patientId = 'demo-patient-1' }: { patientId?: string }) {
    const [visualState, setVisualState] = useState<VisualStateResponse | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [selectedOrgan, setSelectedOrgan] = useState<string | null>(null);

    useEffect(() => {
        const fetchVisualState = async () => {
            try {
                setLoading(true);
                const response = await fetch(`http://localhost:8000/api/v1/visual-state/${patientId}`);

                if (!response.ok) {
                    throw new Error(`API error: ${response.status}`);
                }

                const data: VisualStateResponse = await response.json();
                setVisualState(data);
                setError(null);
            } catch (err) {
                setError(err instanceof Error ? err.message : 'Failed to fetch visual state');
                console.error('Visual state fetch error:', err);
            } finally {
                setLoading(false);
            }
        };

        fetchVisualState();

        // Polling for updates (every 5 seconds for demo)
        const interval = setInterval(fetchVisualState, 5000);
        return () => clearInterval(interval);
    }, [patientId]);

    const handleOrganClick = (organ: OrganVisualState) => {
        setSelectedOrgan(organ.organ_id);
        // Log explanation reference ID as specified in requirements
        console.log('📋 Explanation Reference ID:', organ.explanation_reference_id);
        console.log('🔍 Organ Details:', {
            organ_id: organ.organ_id,
            status: organ.status,
            intensity: organ.intensity,
            contributing_factors: organ.contributing_factors,
        });
    };

    if (loading && !visualState) {
        return (
            <div className="bg-slate-900/50 rounded-xl p-6 border border-slate-700/50">
                <div className="flex items-center gap-3">
                    <div className="w-5 h-5 border-2 border-cyan-400 border-t-transparent rounded-full animate-spin" />
                    <span className="text-slate-400">Loading visual state...</span>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="bg-red-900/20 rounded-xl p-6 border border-red-500/30">
                <h3 className="text-red-400 font-semibold mb-2">⚠️ Error Loading Visual State</h3>
                <p className="text-red-300/70">{error}</p>
                <p className="text-slate-500 text-sm mt-2">
                    Ensure backend is running at http://localhost:8000
                </p>
            </div>
        );
    }

    if (!visualState) return null;

    return (
        <div className="bg-slate-900/50 rounded-xl p-6 border border-slate-700/50 backdrop-blur-sm">
            {/* Header */}
            <div className="flex items-center justify-between mb-6">
                <div>
                    <h2 className="text-xl font-semibold text-white flex items-center gap-2">
                        🔬 Visual State Debugger
                        <span className="text-xs px-2 py-0.5 bg-yellow-500/20 text-yellow-400 rounded-full">
                            DEBUG
                        </span>
                    </h2>
                    <p className="text-sm text-slate-500 mt-1">
                        Patient: {visualState.patient_id} | State: {visualState.state_id.slice(0, 8)}...
                    </p>
                </div>
                <div className="text-right">
                    <div className="text-sm text-slate-400">
                        Confidence: <span className="text-cyan-400">{(visualState.overall_confidence * 100).toFixed(0)}%</span>
                    </div>
                    {visualState.heart_rate_bpm && (
                        <div className="text-sm text-slate-400">
                            ❤️ {visualState.heart_rate_bpm} bpm
                        </div>
                    )}
                </div>
            </div>

            {/* Organ Grid */}
            <div className="grid grid-cols-2 md:grid-cols-3 gap-4">
                {visualState.organs.map((organ) => (
                    <button
                        key={organ.organ_id}
                        onClick={() => handleOrganClick(organ)}
                        className={`
              p-4 rounded-lg border transition-all duration-200
              ${selectedOrgan === organ.organ_id
                                ? 'ring-2 ring-cyan-400 border-cyan-400/50 bg-slate-800/80'
                                : 'border-slate-700/50 bg-slate-800/40 hover:bg-slate-800/60 hover:border-slate-600'
                            }
            `}
                    >
                        {/* Color indicator bar */}
                        <div
                            className="h-2 rounded-full mb-3"
                            style={{
                                backgroundColor: COLOR_MAP[organ.color_hint],
                                opacity: 0.3 + (organ.intensity * 0.7),
                            }}
                        />

                        {/* Organ name */}
                        <div className="text-lg font-medium text-white mb-2">
                            {organ.display_name}
                        </div>

                        {/* Status badge */}
                        <span className={`
              inline-block px-2 py-0.5 text-xs font-medium rounded-full border
              ${STATUS_STYLES[organ.status]}
            `}>
                            {organ.status.toUpperCase()}
                        </span>

                        {/* Intensity meter */}
                        <div className="mt-3">
                            <div className="flex justify-between text-xs text-slate-500 mb-1">
                                <span>Intensity</span>
                                <span>{(organ.intensity * 100).toFixed(0)}%</span>
                            </div>
                            <div className="h-1.5 bg-slate-700 rounded-full overflow-hidden">
                                <div
                                    className="h-full rounded-full transition-all duration-300"
                                    style={{
                                        width: `${organ.intensity * 100}%`,
                                        backgroundColor: COLOR_MAP[organ.color_hint],
                                    }}
                                />
                            </div>
                        </div>

                        {/* Confidence */}
                        <div className="mt-2 text-xs text-slate-500">
                            Confidence: {(organ.confidence * 100).toFixed(0)}%
                        </div>

                        {/* Pulse rate for heart */}
                        {organ.pulse_rate && (
                            <div className="mt-1 text-xs text-cyan-400">
                                💓 {organ.pulse_rate.toFixed(1)} beats/sec
                            </div>
                        )}
                    </button>
                ))}
            </div>

            {/* Selected Organ Details */}
            {selectedOrgan && (
                <div className="mt-6 p-4 bg-slate-800/50 rounded-lg border border-slate-700/50">
                    <h3 className="text-sm font-semibold text-slate-300 mb-2">
                        Selected: {visualState.organs.find(o => o.organ_id === selectedOrgan)?.display_name}
                    </h3>
                    {(() => {
                        const organ = visualState.organs.find(o => o.organ_id === selectedOrgan);
                        if (!organ) return null;
                        return (
                            <div className="space-y-2 text-sm">
                                <div className="text-slate-400">
                                    <span className="text-slate-500">Explanation ID:</span>{' '}
                                    <code className="px-1.5 py-0.5 bg-slate-700 rounded text-cyan-400 text-xs">
                                        {organ.explanation_reference_id}
                                    </code>
                                </div>
                                {organ.contributing_factors.length > 0 && (
                                    <div className="text-slate-400">
                                        <span className="text-slate-500">Factors:</span>{' '}
                                        {organ.contributing_factors.join(', ')}
                                    </div>
                                )}
                            </div>
                        );
                    })()}
                    <p className="text-xs text-slate-600 mt-2">
                        Click "View Explanation" in Phase 4 to see full details
                    </p>
                </div>
            )}

            {/* Debug info */}
            <div className="mt-4 pt-4 border-t border-slate-700/30 text-xs text-slate-600">
                Last updated: {new Date(visualState.timestamp).toLocaleTimeString()} |{' '}
                <span className="text-yellow-600">Check browser console for explanation IDs on click</span>
            </div>
        </div>
    );
}
