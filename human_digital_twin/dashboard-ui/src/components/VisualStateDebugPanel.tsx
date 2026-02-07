'use client';

import React, { useState, useEffect } from 'react';
import { useVisualState } from '@/hooks/useVisualState';
import { ChevronDown, ChevronUp, RefreshCw, Activity, Zap } from 'lucide-react';

/**
 * VisualStateDebugPanel - Collapsible debug panel showing live organ state
 * 
 * Features:
 * - Minimize/expand toggle with localStorage persistence
 * - Collapsed: Shows twin status (LIVE/SIMULATION) + last updated
 * - Expanded: Organ states, confidence, explanation summaries
 * - Does NOT block main UI (positioned fixed bottom-right)
 */
export default function VisualStateDebugPanel({
    patientId = 'demo-patient-1',
    isSimulation = false  // Passed from parent to indicate simulation mode
}: {
    patientId?: string;
    isSimulation?: boolean;
}) {
    const { visualState, loading, error, lastUpdated, refetch } = useVisualState(patientId);

    // Minimized state with localStorage persistence
    const [isMinimized, setIsMinimized] = useState(() => {
        if (typeof window !== 'undefined') {
            return localStorage.getItem('debugPanelMinimized') === 'true';
        }
        return false;
    });

    // Persist minimize state to localStorage
    useEffect(() => {
        localStorage.setItem('debugPanelMinimized', String(isMinimized));
    }, [isMinimized]);

    // Color map for visual indicators
    const colorMap: Record<string, string> = {
        green: 'bg-green-500',
        yellow: 'bg-yellow-500',
        orange: 'bg-orange-500',
        red: 'bg-red-500',
    };

    // Twin status badge
    const TwinStatusBadge = () => (
        <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase flex items-center gap-1 ${isSimulation
                ? 'bg-purple-500/20 text-purple-400'
                : 'bg-yellow-500/20 text-yellow-400'
            }`}>
            {isSimulation ? (
                <>
                    <Zap className="w-3 h-3" />
                    SIMULATION
                </>
            ) : (
                <>
                    <Activity className="w-3 h-3 animate-pulse" />
                    LIVE
                </>
            )}
        </span>
    );

    // Minimized view - compact status bar
    if (isMinimized) {
        return (
            <button
                onClick={() => setIsMinimized(false)}
                className="fixed bottom-4 right-4 z-50 bg-slate-900/95 border border-cyan-500/50 rounded-xl px-4 py-2 backdrop-blur-sm shadow-lg shadow-cyan-500/10 flex items-center gap-3 hover:border-cyan-400 transition-colors group"
            >
                <span className="text-xs font-bold text-cyan-400 uppercase tracking-wider">🔬 Debug</span>
                <TwinStatusBadge />
                <span className="text-[10px] text-zinc-500">
                    {lastUpdated?.toLocaleTimeString() || 'Loading...'}
                </span>
                <ChevronUp className="w-4 h-4 text-cyan-400 group-hover:translate-y-[-2px] transition-transform" />
            </button>
        );
    }

    // Loading state
    if (loading && !visualState) {
        return (
            <div className="fixed bottom-4 right-4 z-50 bg-slate-900/95 border border-cyan-500/50 rounded-xl p-4 w-80 backdrop-blur-sm">
                <div className="flex items-center gap-2 text-cyan-400">
                    <div className="w-3 h-3 border-2 border-cyan-400 border-t-transparent rounded-full animate-spin" />
                    Loading visual state...
                </div>
            </div>
        );
    }

    // Error state
    if (error && !visualState) {
        return (
            <div className="fixed bottom-4 right-4 z-50 bg-red-900/95 border border-red-500/50 rounded-xl p-4 w-80 backdrop-blur-sm">
                <div className="text-red-400 text-sm font-semibold mb-1">⚠️ API Error</div>
                <div className="text-red-300/70 text-xs">{error}</div>
                <button
                    onClick={refetch}
                    className="mt-2 px-2 py-1 bg-red-500/20 text-red-400 rounded text-xs hover:bg-red-500/30"
                >
                    Retry
                </button>
            </div>
        );
    }

    if (!visualState) return null;

    return (
        <div className="fixed bottom-4 right-4 z-50 bg-slate-900/95 border border-cyan-500/50 rounded-xl p-4 w-96 max-h-[550px] overflow-y-auto backdrop-blur-sm shadow-lg shadow-cyan-500/10">
            {/* Header with minimize button */}
            <div className="flex items-center justify-between mb-3 pb-2 border-b border-slate-700/50">
                <div className="flex items-center gap-2">
                    <span className="text-xs font-bold text-cyan-400 uppercase tracking-wider">🔬 Debug Panel</span>
                    <TwinStatusBadge />
                </div>
                <div className="flex items-center gap-1">
                    <button
                        onClick={refetch}
                        className="p-1 bg-cyan-500/20 text-cyan-400 rounded hover:bg-cyan-500/30 transition-colors"
                        title="Refresh"
                    >
                        <RefreshCw className="w-3 h-3" />
                    </button>
                    <button
                        onClick={() => setIsMinimized(true)}
                        className="p-1 bg-slate-700/50 text-slate-400 rounded hover:bg-slate-600/50 transition-colors"
                        title="Minimize"
                    >
                        <ChevronDown className="w-3 h-3" />
                    </button>
                </div>
            </div>

            {/* State Info */}
            <div className="text-xs text-slate-400 mb-3 space-y-1 bg-slate-800/30 rounded-lg p-2">
                <div className="flex justify-between">
                    <span>Patient:</span>
                    <span className="text-white font-medium">{visualState.patient_id}</span>
                </div>
                <div className="flex justify-between">
                    <span>State ID:</span>
                    <span className="text-slate-300 font-mono">{visualState.state_id.slice(0, 12)}...</span>
                </div>
                <div className="flex justify-between">
                    <span>Last Updated:</span>
                    <span className="text-cyan-400 font-medium">{lastUpdated?.toLocaleTimeString() || 'N/A'}</span>
                </div>
                <div className="flex justify-between">
                    <span>Overall Confidence:</span>
                    <span className="text-lime-400 font-bold">{(visualState.overall_confidence * 100).toFixed(0)}%</span>
                </div>
            </div>

            {/* Organs - with explanation summaries */}
            <div className="space-y-2">
                <h4 className="text-[10px] font-bold text-zinc-500 uppercase tracking-wider">Organ States</h4>
                {visualState.organs.map((organ) => (
                    <div
                        key={organ.organ_id}
                        className="p-2 bg-slate-800/50 rounded-lg border border-slate-700/50 hover:border-slate-600/50 transition-colors"
                    >
                        {/* Organ Header */}
                        <div className="flex items-center justify-between mb-1">
                            <span className="text-white text-sm font-medium">{organ.display_name}</span>
                            <div className="flex items-center gap-2">
                                <div className={`w-2 h-2 rounded-full ${colorMap[organ.color_hint]}`} />
                                <span className={`text-xs font-semibold uppercase ${organ.status === 'stable' ? 'text-green-400' :
                                        organ.status === 'stressed' ? 'text-orange-400' : 'text-red-400'
                                    }`}>
                                    {organ.status}
                                </span>
                            </div>
                        </div>

                        {/* Metrics Row */}
                        <div className="flex items-center gap-3 text-xs text-slate-500 mb-1">
                            <span>Intensity: <span className="text-white">{(organ.intensity * 100).toFixed(0)}%</span></span>
                            <span>Conf: <span className="text-slate-300">{(organ.confidence * 100).toFixed(0)}%</span></span>
                        </div>

                        {/* Explanation Summary */}
                        {organ.contributing_factors.length > 0 && (
                            <div className="mt-1 p-1.5 bg-slate-900/50 rounded text-xs">
                                <span className="text-orange-400/80">Why: </span>
                                <span className="text-zinc-400">{organ.contributing_factors[0]}</span>
                                {organ.contributing_factors.length > 1 && (
                                    <span className="text-zinc-600 ml-1">+{organ.contributing_factors.length - 1} more</span>
                                )}
                            </div>
                        )}
                    </div>
                ))}
            </div>

            {/* Raw JSON Toggle */}
            <details className="mt-3">
                <summary className="text-xs text-slate-500 cursor-pointer hover:text-slate-400">
                    View Raw JSON
                </summary>
                <pre className="mt-2 p-2 bg-slate-950 rounded text-[10px] text-slate-400 overflow-x-auto max-h-40">
                    {JSON.stringify(visualState, null, 2)}
                </pre>
            </details>

            {/* Footer */}
            <div className="mt-3 pt-2 border-t border-slate-800/50 text-[10px] text-zinc-600 text-center">
                Debug Panel • Persisted to localStorage
            </div>
        </div>
    );
}
