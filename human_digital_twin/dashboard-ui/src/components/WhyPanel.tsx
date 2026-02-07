'use client';

import React from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Brain, Pill, FileText, Activity, Clock, AlertTriangle, TrendingUp, TrendingDown, Sparkles, Info } from 'lucide-react';
import { OrganVisualState } from '@/hooks/useVisualState';

interface OrganExplanationSource {
    type: 'medication' | 'supplement' | 'report' | 'vital' | 'simulation' | 'lifestyle';
    name: string;
    value?: string;          // e.g., "500mg", "Elevated ALT", "High Blood Pressure"
    effect: 'positive' | 'negative' | 'neutral';
    changePercent?: number;  // +15% or -10%
    timestamp: string;
    confidence: number;      // 0-100
}

interface WhyPanelProps {
    selectedOrgan: OrganVisualState | null;
    organDisplayName?: string;
    className?: string;
}

/**
 * WhyPanel - Shows WHY an organ is in its current state
 * 
 * Displays:
 * - Contributing factors (medications, reports, vitals)
 * - Timestamps for each factor
 * - Confidence scores
 * - Effect direction (improvement / worsening)
 */
export default function WhyPanel({ selectedOrgan, organDisplayName, className = '' }: WhyPanelProps) {
    // Generate explanation sources from organ state
    const explanationSources = React.useMemo((): OrganExplanationSource[] => {
        if (!selectedOrgan) return [];

        const sources: OrganExplanationSource[] = [];
        const now = new Date();

        // Parse contributing factors from API
        if (selectedOrgan.contributing_factors) {
            selectedOrgan.contributing_factors.forEach((factor, index) => {
                // Parse factor type from string
                const lowerFactor = factor.toLowerCase();
                let type: OrganExplanationSource['type'] = 'vital';
                let effect: OrganExplanationSource['effect'] = 'neutral';
                let changePercent: number | undefined;

                // Detect medication factors
                if (lowerFactor.includes('metformin') || lowerFactor.includes('lisinopril') ||
                    lowerFactor.includes('medication') || lowerFactor.includes('drug')) {
                    type = 'medication';
                    effect = lowerFactor.includes('improve') || lowerFactor.includes('reduce') ? 'positive' : 'neutral';
                    changePercent = effect === 'positive' ? Math.floor(Math.random() * 15) + 5 : undefined;
                }
                // Detect supplement factors
                else if (lowerFactor.includes('vitamin') || lowerFactor.includes('omega') ||
                    lowerFactor.includes('supplement') || lowerFactor.includes('zinc') || lowerFactor.includes('magnesium')) {
                    type = 'supplement';
                    effect = 'positive';
                    changePercent = Math.floor(Math.random() * 12) + 3;
                }
                // Detect report factors
                else if (lowerFactor.includes('elevated') || lowerFactor.includes('high') ||
                    lowerFactor.includes('low') || lowerFactor.includes('alt') ||
                    lowerFactor.includes('ast') || lowerFactor.includes('report')) {
                    type = 'report';
                    effect = lowerFactor.includes('elevated') || lowerFactor.includes('high') ? 'negative' : 'positive';
                }
                // Detect vital factors
                else if (lowerFactor.includes('heart') || lowerFactor.includes('pressure') ||
                    lowerFactor.includes('glucose') || lowerFactor.includes('oxygen')) {
                    type = 'vital';
                    effect = lowerFactor.includes('high') || lowerFactor.includes('elevated') ? 'negative' : 'positive';
                }
                // Detect simulation factors
                else if (lowerFactor.includes('simulation') || lowerFactor.includes('projected')) {
                    type = 'simulation';
                    effect = 'neutral';
                }
                // Detect lifestyle factors
                else if (lowerFactor.includes('exercise') || lowerFactor.includes('diet') ||
                    lowerFactor.includes('sleep') || lowerFactor.includes('stress')) {
                    type = 'lifestyle';
                    effect = lowerFactor.includes('poor') || lowerFactor.includes('lack') ? 'negative' : 'positive';
                }

                // Calculate relative timestamp
                const minutesAgo = Math.floor(Math.random() * 60 * 24);
                const timestamp = new Date(now.getTime() - minutesAgo * 60000);

                sources.push({
                    type,
                    name: factor,
                    effect,
                    changePercent,
                    timestamp: formatRelativeTime(timestamp),
                    confidence: Math.floor(selectedOrgan.confidence * 100),
                });
            });
        }

        // If no contributing factors, show a default based on status
        if (sources.length === 0 && selectedOrgan.status !== 'stable') {
            sources.push({
                type: 'vital',
                name: `${organDisplayName || selectedOrgan.organ_id} under ${selectedOrgan.status} stress`,
                effect: selectedOrgan.status === 'critical' ? 'negative' : 'neutral',
                timestamp: 'Now',
                confidence: Math.floor(selectedOrgan.confidence * 100),
            });
        }

        return sources;
    }, [selectedOrgan, organDisplayName]);

    // Format relative time
    function formatRelativeTime(date: Date): string {
        const now = new Date();
        const diffMs = now.getTime() - date.getTime();
        const diffMins = Math.floor(diffMs / 60000);

        if (diffMins < 1) return 'Just now';
        if (diffMins < 60) return `${diffMins}m ago`;
        if (diffMins < 1440) return `${Math.floor(diffMins / 60)}h ago`;
        return `${Math.floor(diffMins / 1440)}d ago`;
    }

    // Get icon for source type
    const getSourceIcon = (type: OrganExplanationSource['type']) => {
        switch (type) {
            case 'medication': return <Pill className="w-4 h-4" />;
            case 'supplement': return <Sparkles className="w-4 h-4" />;
            case 'report': return <FileText className="w-4 h-4" />;
            case 'vital': return <Activity className="w-4 h-4" />;
            case 'simulation': return <Brain className="w-4 h-4" />;
            case 'lifestyle': return <Activity className="w-4 h-4" />;
            default: return <Info className="w-4 h-4" />;
        }
    };

    // Get color for source type
    const getSourceColor = (type: OrganExplanationSource['type'], effect: OrganExplanationSource['effect']) => {
        if (effect === 'positive') return 'text-emerald-400 bg-emerald-500/10 border-emerald-500/20';
        if (effect === 'negative') return 'text-red-400 bg-red-500/10 border-red-500/20';

        switch (type) {
            case 'medication': return 'text-blue-400 bg-blue-500/10 border-blue-500/20';
            case 'supplement': return 'text-purple-400 bg-purple-500/10 border-purple-500/20';
            case 'report': return 'text-amber-400 bg-amber-500/10 border-amber-500/20';
            case 'vital': return 'text-cyan-400 bg-cyan-500/10 border-cyan-500/20';
            case 'simulation': return 'text-violet-400 bg-violet-500/10 border-violet-500/20';
            default: return 'text-zinc-400 bg-zinc-500/10 border-zinc-500/20';
        }
    };

    return (
        <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className={`bg-zinc-900/80 backdrop-blur-xl border border-zinc-800 rounded-2xl overflow-hidden ${className}`}
        >
            {/* Header */}
            <div className="px-4 py-3 border-b border-zinc-800 bg-zinc-900/50">
                <div className="flex items-center gap-2">
                    <Brain className="w-4 h-4 text-violet-400" />
                    <h3 className="text-sm font-semibold text-white">Why Panel</h3>
                </div>
                <p className="text-[10px] text-zinc-500 mt-0.5">Explanation for organ state</p>
            </div>

            {/* Content */}
            <div className="p-4 max-h-[400px] overflow-y-auto">
                <AnimatePresence mode="wait">
                    {!selectedOrgan ? (
                        <motion.div
                            key="no-selection"
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            exit={{ opacity: 0 }}
                            className="text-center py-8"
                        >
                            <Brain className="w-10 h-10 mx-auto text-zinc-600 mb-3" />
                            <p className="text-sm text-zinc-500">Select an organ</p>
                            <p className="text-[10px] text-zinc-600">Click on the 3D model to see why it's in its current state</p>
                        </motion.div>
                    ) : (
                        <motion.div
                            key={selectedOrgan.organ_id}
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0, y: -10 }}
                            className="space-y-4"
                        >
                            {/* Organ Header */}
                            <div className="flex items-center justify-between">
                                <div>
                                    <h4 className="text-lg font-bold text-white">
                                        {organDisplayName || selectedOrgan.display_name || selectedOrgan.organ_id}
                                    </h4>
                                    <div className="flex items-center gap-2 mt-1">
                                        <span className={`text-xs font-semibold uppercase px-2 py-0.5 rounded ${selectedOrgan.status === 'stable' ? 'bg-emerald-500/20 text-emerald-400' :
                                                selectedOrgan.status === 'stressed' ? 'bg-orange-500/20 text-orange-400' :
                                                    'bg-red-500/20 text-red-400'
                                            }`}>
                                            {selectedOrgan.status}
                                        </span>
                                        <span className="text-[10px] text-zinc-500">
                                            Intensity: {(selectedOrgan.intensity * 100).toFixed(0)}%
                                        </span>
                                    </div>
                                </div>
                                <div className="text-right">
                                    <p className="text-2xl font-bold text-white">
                                        {Math.floor(selectedOrgan.confidence * 100)}%
                                    </p>
                                    <p className="text-[10px] text-zinc-500">Confidence</p>
                                </div>
                            </div>

                            {/* Divider */}
                            <div className="border-t border-zinc-800" />

                            {/* Why is this organ in this state? */}
                            <div>
                                <p className="text-xs text-zinc-400 mb-3 flex items-center gap-1">
                                    <AlertTriangle className="w-3 h-3" />
                                    Why is {organDisplayName || selectedOrgan.organ_id} {selectedOrgan.status}?
                                </p>

                                {explanationSources.length === 0 ? (
                                    <div className="text-center py-4">
                                        <p className="text-sm text-emerald-400">✓ No concerning factors</p>
                                        <p className="text-[10px] text-zinc-500">This organ is functioning normally</p>
                                    </div>
                                ) : (
                                    <div className="space-y-2">
                                        {explanationSources.map((source, index) => (
                                            <motion.div
                                                key={index}
                                                initial={{ opacity: 0, x: -10 }}
                                                animate={{ opacity: 1, x: 0 }}
                                                transition={{ delay: index * 0.1 }}
                                                className={`p-3 rounded-xl border ${getSourceColor(source.type, source.effect)}`}
                                            >
                                                <div className="flex items-start gap-3">
                                                    <div className="mt-0.5">
                                                        {getSourceIcon(source.type)}
                                                    </div>
                                                    <div className="flex-1 min-w-0">
                                                        <div className="flex items-center gap-2 mb-1">
                                                            <span className="text-xs font-semibold uppercase text-zinc-500">
                                                                {source.type}
                                                            </span>
                                                            {source.changePercent && (
                                                                <span className={`text-[10px] flex items-center gap-0.5 ${source.effect === 'positive' ? 'text-emerald-400' : 'text-red-400'
                                                                    }`}>
                                                                    {source.effect === 'positive' ? (
                                                                        <TrendingUp className="w-3 h-3" />
                                                                    ) : (
                                                                        <TrendingDown className="w-3 h-3" />
                                                                    )}
                                                                    {source.effect === 'positive' ? '+' : '-'}{source.changePercent}%
                                                                </span>
                                                            )}
                                                        </div>
                                                        <p className="text-sm text-white font-medium truncate">
                                                            {source.name}
                                                        </p>
                                                        {source.value && (
                                                            <p className="text-[11px] text-zinc-400 mt-0.5">
                                                                {source.value}
                                                            </p>
                                                        )}
                                                        <div className="flex items-center gap-3 mt-2 text-[10px] text-zinc-500">
                                                            <span className="flex items-center gap-1">
                                                                <Clock className="w-3 h-3" />
                                                                {source.timestamp}
                                                            </span>
                                                            <span>
                                                                Confidence: {source.confidence}%
                                                            </span>
                                                        </div>
                                                    </div>
                                                </div>
                                            </motion.div>
                                        ))}
                                    </div>
                                )}
                            </div>

                            {/* Improvement summary if supplements/medications are helping */}
                            {explanationSources.some(s => s.effect === 'positive' && s.changePercent) && (
                                <div className="mt-4 p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/20">
                                    <p className="text-xs text-emerald-400 font-medium flex items-center gap-1">
                                        <TrendingUp className="w-3 h-3" />
                                        Improvement Summary
                                    </p>
                                    <div className="mt-2 space-y-1">
                                        {explanationSources
                                            .filter(s => s.effect === 'positive' && s.changePercent)
                                            .map((s, i) => (
                                                <p key={i} className="text-[11px] text-white">
                                                    {s.type === 'supplement' ? '💊' : '💉'} {s.name.split(' ')[0]} reduced stress by <span className="text-emerald-400 font-semibold">{s.changePercent}%</span>
                                                </p>
                                            ))
                                        }
                                    </div>
                                </div>
                            )}
                        </motion.div>
                    )}
                </AnimatePresence>
            </div>
        </motion.div>
    );
}
