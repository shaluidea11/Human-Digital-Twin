'use client';

import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Info, TrendingUp, TrendingDown, Pill, FileText, AlertTriangle, CheckCircle } from 'lucide-react';
import { OrganVisualState } from '@/hooks/useVisualState';

interface MedicationEffect {
    medicationId: string;
    name: string;
    effect: 'improvement' | 'side_effect' | 'neutral';
    percentage: number;
    description: string;
}

interface OrganExplanation {
    primary_reason: string;
    contributing_factors: string[];
    data_sources: string[];
    medication_effects: MedicationEffect[];
    recommendations: string[];
}

interface OrganExplanationPanelProps {
    organ: OrganVisualState | null;
    explanation?: OrganExplanation | null;
    onMedicationEffectToggle?: (medicationId: string, showEffect: boolean) => void;
    activeMedicationEffects?: string[];
}

/**
 * OrganExplanationPanel - Shows WHY an organ is in its current state
 * 
 * Displays:
 * - Primary reason for current status
 * - Contributing factors from backend
 * - Data sources (reports, user input, etc.)
 * - Medication effects with toggle for visualization
 */
export default function OrganExplanationPanel({
    organ,
    explanation,
    onMedicationEffectToggle,
    activeMedicationEffects = [],
}: OrganExplanationPanelProps) {

    if (!organ) {
        return (
            <div className="h-full flex items-center justify-center text-center p-6 bg-zinc-800/30 rounded-2xl border border-zinc-700/50">
                <div>
                    <div className="w-16 h-16 rounded-full bg-zinc-800 flex items-center justify-center mx-auto mb-4">
                        <Info className="w-8 h-8 text-zinc-600" />
                    </div>
                    <p className="text-zinc-400 font-medium">Select an organ</p>
                    <p className="text-zinc-600 text-sm mt-1">Click on the 3D model to see details</p>
                </div>
            </div>
        );
    }

    // Generate explanation from organ data if not provided
    const derivedExplanation: OrganExplanation = explanation || {
        primary_reason: organ.contributing_factors[0] || 'Based on your health profile',
        contributing_factors: organ.contributing_factors,
        data_sources: ['User Profile', 'Health Metrics'],
        medication_effects: [],
        recommendations: [],
    };

    const statusConfig = {
        stable: {
            color: 'text-green-400',
            bg: 'bg-green-500/10',
            border: 'border-green-500/30',
            icon: CheckCircle,
            label: 'Healthy'
        },
        stressed: {
            color: 'text-orange-400',
            bg: 'bg-orange-500/10',
            border: 'border-orange-500/30',
            icon: AlertTriangle,
            label: 'Stressed'
        },
        critical: {
            color: 'text-red-400',
            bg: 'bg-red-500/10',
            border: 'border-red-500/30',
            icon: AlertTriangle,
            label: 'Critical'
        },
    };

    const config = statusConfig[organ.status] || statusConfig.stable;
    const StatusIcon = config.icon;

    return (
        <AnimatePresence mode="wait">
            <motion.div
                key={organ.organ_id}
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="h-full bg-zinc-800/30 rounded-2xl border border-zinc-700/50 overflow-hidden flex flex-col"
            >
                {/* Header */}
                <div className={`p-4 ${config.bg} border-b ${config.border}`}>
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                            <StatusIcon className={`w-5 h-5 ${config.color}`} />
                            <div>
                                <h3 className="text-white font-semibold">{organ.display_name}</h3>
                                <p className={`text-xs ${config.color} font-medium uppercase`}>{config.label}</p>
                            </div>
                        </div>
                        <div className="text-right">
                            <div className="text-2xl font-bold text-white">{(organ.intensity * 100).toFixed(0)}%</div>
                            <div className="text-xs text-zinc-400">Stress Level</div>
                        </div>
                    </div>
                </div>

                {/* Content - Scrollable */}
                <div className="flex-1 overflow-y-auto p-4 space-y-4">
                    {/* Primary Reason - WHY */}
                    <div>
                        <h4 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-2 flex items-center gap-1">
                            <Info className="w-3 h-3" /> Why This Status
                        </h4>
                        <div className="p-3 bg-zinc-900/50 rounded-xl border border-zinc-700/50">
                            <p className="text-white text-sm">{derivedExplanation.primary_reason}</p>
                        </div>
                    </div>

                    {/* Contributing Factors */}
                    {derivedExplanation.contributing_factors.length > 0 && (
                        <div>
                            <h4 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-2">
                                Contributing Factors
                            </h4>
                            <div className="space-y-2">
                                {derivedExplanation.contributing_factors.map((factor, i) => (
                                    <div key={i} className="flex items-start gap-2 text-sm">
                                        <span className="text-orange-400 mt-0.5">→</span>
                                        <span className="text-zinc-300">{factor}</span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}

                    {/* Data Sources */}
                    <div>
                        <h4 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-2 flex items-center gap-1">
                            <FileText className="w-3 h-3" /> Data Sources
                        </h4>
                        <div className="flex flex-wrap gap-2">
                            {derivedExplanation.data_sources.map((source, i) => (
                                <span key={i} className="px-2 py-1 bg-zinc-800 text-zinc-400 text-xs rounded-lg border border-zinc-700/50">
                                    {source}
                                </span>
                            ))}
                        </div>
                    </div>

                    {/* Medication Effects */}
                    {derivedExplanation.medication_effects.length > 0 && (
                        <div>
                            <h4 className="text-xs font-semibold text-zinc-500 uppercase tracking-wider mb-2 flex items-center gap-1">
                                <Pill className="w-3 h-3" /> Medication Effects
                            </h4>
                            <div className="space-y-2">
                                {derivedExplanation.medication_effects.map((med) => {
                                    const isActive = activeMedicationEffects.includes(med.medicationId);
                                    return (
                                        <button
                                            key={med.medicationId}
                                            onClick={() => onMedicationEffectToggle?.(med.medicationId, !isActive)}
                                            className={`w-full p-3 rounded-xl border transition-all text-left ${isActive
                                                    ? 'bg-emerald-500/10 border-emerald-500/50'
                                                    : 'bg-zinc-900/50 border-zinc-700/50 hover:border-zinc-600/50'
                                                }`}
                                        >
                                            <div className="flex items-center justify-between">
                                                <span className="text-white text-sm font-medium">{med.name}</span>
                                                <div className="flex items-center gap-1">
                                                    {med.effect === 'improvement' ? (
                                                        <TrendingDown className="w-4 h-4 text-emerald-400" />
                                                    ) : (
                                                        <TrendingUp className="w-4 h-4 text-orange-400" />
                                                    )}
                                                    <span className={`text-sm font-bold ${med.effect === 'improvement' ? 'text-emerald-400' : 'text-orange-400'
                                                        }`}>
                                                        {med.effect === 'improvement' ? '-' : '+'}{med.percentage}%
                                                    </span>
                                                </div>
                                            </div>
                                            <p className="text-xs text-zinc-500 mt-1">{med.description}</p>
                                            {isActive && (
                                                <p className="text-xs text-emerald-400 mt-2">
                                                    ✓ Effect shown on 3D model
                                                </p>
                                            )}
                                        </button>
                                    );
                                })}
                            </div>
                        </div>
                    )}

                    {/* Confidence */}
                    <div className="pt-2 border-t border-zinc-700/50">
                        <div className="flex items-center justify-between text-xs">
                            <span className="text-zinc-500">Analysis Confidence</span>
                            <span className="text-white font-medium">{(organ.confidence * 100).toFixed(0)}%</span>
                        </div>
                        <div className="mt-1 h-1 bg-zinc-800 rounded-full overflow-hidden">
                            <div
                                className="h-full bg-gradient-to-r from-cyan-500 to-emerald-500"
                                style={{ width: `${organ.confidence * 100}%` }}
                            />
                        </div>
                    </div>
                </div>

                {/* Footer - Explanation ID for debugging */}
                <div className="p-2 bg-zinc-900/50 border-t border-zinc-800/50">
                    <p className="text-[10px] text-zinc-600 font-mono text-center truncate">
                        {organ.explanation_reference_id}
                    </p>
                </div>
            </motion.div>
        </AnimatePresence>
    );
}
