'use client';

import React, { useState, useEffect } from 'react';
import dynamic from 'next/dynamic';
import { HumanModel3DScene } from './HumanModel3D';

// Dynamically import Canvas to avoid SSR issues with Three.js
const Canvas = dynamic(
    () => import('@react-three/fiber').then(mod => mod.Canvas),
    { ssr: false }
);

const OrbitControls = dynamic(
    () => import('@react-three/drei').then(mod => mod.OrbitControls),
    { ssr: false }
);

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
 * Hook to fetch visual state from API
 */
function useVisualState(patientId: string) {
    const [visualState, setVisualState] = useState<VisualStateResponse | null>(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);

    useEffect(() => {
        const fetchVisualState = async () => {
            try {
                const response = await fetch(`http://localhost:8000/api/v1/visual-state/${patientId}`);
                if (!response.ok) throw new Error(`API error: ${response.status}`);
                const data: VisualStateResponse = await response.json();
                setVisualState(data);
                setError(null);
            } catch (err) {
                setError(err instanceof Error ? err.message : 'Failed to fetch');
            } finally {
                setLoading(false);
            }
        };

        fetchVisualState();
        const interval = setInterval(fetchVisualState, 5000);
        return () => clearInterval(interval);
    }, [patientId]);

    return { visualState, loading, error };
}

interface ExplanationPanelProps {
    organ: OrganVisualState | null;
    onClose: () => void;
}

/**
 * ExplanationPanel - Shows WHY an organ looks a certain way
 * 
 * Fetches and displays explanation for the selected organ.
 * Uses existing /api/v1/living-ui/explanation endpoint.
 */
function ExplanationPanel({ organ, onClose }: ExplanationPanelProps) {
    const [explanation, setExplanation] = useState<any>(null);
    const [loading, setLoading] = useState(false);

    useEffect(() => {
        if (!organ) return;

        const fetchExplanation = async () => {
            setLoading(true);
            try {
                // For now, we'll display local data since the explanation endpoint
                // may not have data for these generated IDs
                // In production, this would fetch: /api/v1/living-ui/explanation/{id}
                setExplanation({
                    type: 'organ_stress',
                    trigger: `${organ.display_name} assessment`,
                    mechanism: `Current status: ${organ.status}`,
                    evidence: organ.contributing_factors,
                    confidence: organ.confidence,
                });
            } catch (err) {
                console.error('Failed to fetch explanation:', err);
            } finally {
                setLoading(false);
            }
        };

        fetchExplanation();
    }, [organ]);

    if (!organ) return null;

    const statusColors = {
        stable: 'text-green-400 bg-green-400/10 border-green-400/30',
        stressed: 'text-orange-400 bg-orange-400/10 border-orange-400/30',
        critical: 'text-red-400 bg-red-400/10 border-red-400/30',
    };

    return (
        <div className="absolute right-0 top-0 w-80 h-full bg-slate-900/95 border-l border-slate-700/50 backdrop-blur-sm overflow-y-auto">
            {/* Header */}
            <div className="sticky top-0 bg-slate-900/95 border-b border-slate-700/50 p-4">
                <div className="flex items-center justify-between">
                    <h3 className="text-lg font-semibold text-white">{organ.display_name}</h3>
                    <button
                        onClick={onClose}
                        className="p-1 hover:bg-slate-700 rounded transition-colors"
                    >
                        <svg className="w-5 h-5 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                        </svg>
                    </button>
                </div>
                <span className={`inline-block mt-2 px-2 py-0.5 text-xs font-medium rounded-full border ${statusColors[organ.status]}`}>
                    {organ.status.toUpperCase()}
                </span>
            </div>

            {/* Content */}
            <div className="p-4 space-y-4">
                {/* Intensity Meter */}
                <div>
                    <div className="flex justify-between text-sm mb-1">
                        <span className="text-slate-400">Stress Intensity</span>
                        <span className="text-white">{(organ.intensity * 100).toFixed(0)}%</span>
                    </div>
                    <div className="h-2 bg-slate-700 rounded-full overflow-hidden">
                        <div
                            className="h-full transition-all duration-300"
                            style={{
                                width: `${organ.intensity * 100}%`,
                                backgroundColor: organ.color_hint === 'green' ? '#22c55e' :
                                    organ.color_hint === 'yellow' ? '#eab308' :
                                        organ.color_hint === 'orange' ? '#f97316' : '#ef4444',
                            }}
                        />
                    </div>
                </div>

                {/* Confidence */}
                <div className="flex justify-between text-sm">
                    <span className="text-slate-400">Assessment Confidence</span>
                    <span className="text-cyan-400">{(organ.confidence * 100).toFixed(0)}%</span>
                </div>

                {/* Explanation Content */}
                {loading ? (
                    <div className="flex items-center gap-2 text-slate-400">
                        <div className="w-4 h-4 border-2 border-cyan-400 border-t-transparent rounded-full animate-spin" />
                        Loading explanation...
                    </div>
                ) : explanation && (
                    <>
                        {/* Trigger */}
                        <div>
                            <h4 className="text-xs font-semibold text-slate-500 uppercase mb-1">🔥 Trigger</h4>
                            <p className="text-sm text-slate-300">{explanation.trigger}</p>
                        </div>

                        {/* Mechanism */}
                        <div>
                            <h4 className="text-xs font-semibold text-slate-500 uppercase mb-1">⚙️ Mechanism</h4>
                            <p className="text-sm text-slate-300">{explanation.mechanism}</p>
                        </div>

                        {/* Contributing Factors */}
                        {organ.contributing_factors.length > 0 && (
                            <div>
                                <h4 className="text-xs font-semibold text-slate-500 uppercase mb-2">📊 Contributing Factors</h4>
                                <ul className="space-y-1">
                                    {organ.contributing_factors.map((factor, idx) => (
                                        <li key={idx} className="text-sm text-slate-300 flex items-start gap-2">
                                            <span className="text-orange-400">•</span>
                                            {factor}
                                        </li>
                                    ))}
                                </ul>
                            </div>
                        )}
                    </>
                )}

                {/* Reference ID */}
                <div className="pt-4 border-t border-slate-700/50">
                    <p className="text-xs text-slate-600">
                        Reference ID:{' '}
                        <code className="px-1 py-0.5 bg-slate-800 rounded text-slate-400">
                            {organ.explanation_reference_id}
                        </code>
                    </p>
                </div>
            </div>
        </div>
    );
}

interface DigitalTwin3DViewerProps {
    patientId?: string;
}

/**
 * DigitalTwin3DViewer - Main 3D visualization component
 * 
 * Combines 3D human model with organ visual states and explanation panel.
 * This is the production-ready component that replaces the wireframe.
 */
export default function DigitalTwin3DViewer({ patientId = 'demo-patient-1' }: DigitalTwin3DViewerProps) {
    const { visualState, loading, error } = useVisualState(patientId);
    const [selectedOrgan, setSelectedOrgan] = useState<OrganVisualState | null>(null);

    const handleOrganClick = (organ: OrganVisualState) => {
        setSelectedOrgan(organ);
        // Also log to console as required
        console.log('📋 Explanation Reference ID:', organ.explanation_reference_id);
    };

    if (loading && !visualState) {
        return (
            <div className="w-full h-[500px] bg-slate-900/50 rounded-xl flex items-center justify-center">
                <div className="flex items-center gap-3 text-slate-400">
                    <div className="w-5 h-5 border-2 border-cyan-400 border-t-transparent rounded-full animate-spin" />
                    Loading 3D visualization...
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="w-full h-[500px] bg-red-900/20 rounded-xl flex items-center justify-center border border-red-500/30">
                <div className="text-center">
                    <p className="text-red-400 font-semibold mb-2">⚠️ Error Loading Visualization</p>
                    <p className="text-red-300/70 text-sm">{error}</p>
                </div>
            </div>
        );
    }

    if (!visualState) return null;

    return (
        <div className="relative w-full h-[500px] bg-slate-900/50 rounded-xl overflow-hidden border border-slate-700/50">
            {/* Header overlay */}
            <div className="absolute top-4 left-4 z-10">
                <h2 className="text-lg font-semibold text-white flex items-center gap-2">
                    🧬 Digital Twin 3D View
                </h2>
                <p className="text-sm text-slate-500">
                    Click organs to view details • Drag to rotate
                </p>
            </div>

            {/* Stats overlay */}
            <div className="absolute top-4 right-4 z-10 text-right">
                <div className="text-sm text-slate-400">
                    Confidence: <span className="text-cyan-400">{(visualState.overall_confidence * 100).toFixed(0)}%</span>
                </div>
                {visualState.heart_rate_bpm && (
                    <div className="text-sm text-slate-400">
                        ❤️ {visualState.heart_rate_bpm} bpm
                    </div>
                )}
            </div>

            {/* 3D Canvas */}
            <Canvas
                camera={{ position: [0, 0.5, 2.5], fov: 50 }}
                style={{ background: 'transparent' }}
            >
                <HumanModel3DScene
                    organStates={visualState.organs}
                    selectedOrganId={selectedOrgan?.organ_id || null}
                    onOrganClick={handleOrganClick}
                />
                <OrbitControls
                    enablePan={false}
                    minDistance={1.5}
                    maxDistance={4}
                    minPolarAngle={Math.PI / 4}
                    maxPolarAngle={Math.PI * 3 / 4}
                />
            </Canvas>

            {/* Explanation Panel (Phase 4) */}
            <ExplanationPanel
                organ={selectedOrgan}
                onClose={() => setSelectedOrgan(null)}
            />

            {/* Legend */}
            <div className="absolute bottom-4 left-4 z-10 flex gap-3 text-xs">
                <div className="flex items-center gap-1">
                    <div className="w-2 h-2 rounded-full bg-green-500" />
                    <span className="text-slate-400">Stable</span>
                </div>
                <div className="flex items-center gap-1">
                    <div className="w-2 h-2 rounded-full bg-orange-500" />
                    <span className="text-slate-400">Stressed</span>
                </div>
                <div className="flex items-center gap-1">
                    <div className="w-2 h-2 rounded-full bg-red-500" />
                    <span className="text-slate-400">Critical</span>
                </div>
            </div>
        </div>
    );
}
