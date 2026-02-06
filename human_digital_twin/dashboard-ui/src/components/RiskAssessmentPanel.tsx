'use client';

import { motion } from 'framer-motion';
import { Shield, TrendingUp, TrendingDown, Minus, AlertTriangle, CheckCircle, Sparkles } from 'lucide-react';

interface Risk {
    type: string;
    level: 'low' | 'moderate' | 'high' | 'critical';
    probability: number;
    trend: 'improving' | 'stable' | 'worsening';
}

interface RiskAssessmentPanelProps {
    risks: Risk[];
}

export default function RiskAssessmentPanel({ risks }: RiskAssessmentPanelProps) {
    const getLevelStyles = (level: string) => {
        switch (level) {
            case 'low':
                return { bg: 'bg-emerald-500/10', text: 'text-emerald-400', border: 'border-emerald-500/20', bar: 'bg-emerald-500' };
            case 'moderate':
                return { bg: 'bg-amber-500/10', text: 'text-amber-400', border: 'border-amber-500/20', bar: 'bg-amber-500' };
            case 'high':
                return { bg: 'bg-orange-500/10', text: 'text-orange-400', border: 'border-orange-500/20', bar: 'bg-orange-500' };
            case 'critical':
                return { bg: 'bg-rose-500/10', text: 'text-rose-400', border: 'border-rose-500/20', bar: 'bg-rose-500' };
            default:
                return { bg: 'bg-zinc-800', text: 'text-zinc-400', border: 'border-zinc-700', bar: 'bg-zinc-600' };
        }
    };

    const getTrendIcon = (trend: string) => {
        switch (trend) {
            case 'improving':
                return <TrendingDown className="w-4 h-4 text-emerald-400" />;
            case 'worsening':
                return <TrendingUp className="w-4 h-4 text-rose-400" />;
            default:
                return <Minus className="w-4 h-4 text-zinc-500" />;
        }
    };

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-zinc-900/80 backdrop-blur-xl border border-zinc-800 rounded-3xl p-6 h-full"
        >
            <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/20">
                        <Shield className="w-5 h-5 text-white" />
                    </div>
                    <div>
                        <h3 className="text-lg font-semibold text-white">Risk Assessment</h3>
                        <p className="text-sm text-zinc-500">AI-Powered Analysis</p>
                    </div>
                </div>
                <button className="text-sm text-indigo-400 hover:text-indigo-300 font-medium transition-colors">
                    View All →
                </button>
            </div>

            <div className="space-y-4">
                {risks.map((risk, index) => {
                    const styles = getLevelStyles(risk.level);

                    return (
                        <motion.div
                            key={risk.type}
                            initial={{ opacity: 0, x: -20 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: index * 0.1 }}
                            className={`p-4 rounded-xl border ${styles.border} ${styles.bg}`}
                        >
                            <div className="flex items-center justify-between mb-2">
                                <div className="flex items-center gap-2">
                                    {risk.level === 'low' ? (
                                        <CheckCircle className="w-5 h-5 text-emerald-500" />
                                    ) : (
                                        <AlertTriangle className={`w-5 h-5 ${styles.text}`} />
                                    )}
                                    <span className="font-semibold text-zinc-200">{risk.type}</span>
                                </div>
                                <span className={`px-3 py-1 rounded-full text-xs font-bold uppercase tracking-wide ${styles.bg} ${styles.text}`}>
                                    {risk.level}
                                </span>
                            </div>

                            <div className="flex items-center justify-between">
                                <div className="flex-1 mr-4">
                                    <div className="h-2 bg-black/20 rounded-full overflow-hidden">
                                        <motion.div
                                            className={`h-full ${styles.bar}`}
                                            initial={{ width: 0 }}
                                            animate={{ width: `${(risk.probability ?? 0) * 100}%` }}
                                            transition={{ duration: 1, delay: index * 0.1 }}
                                        />
                                    </div>
                                </div>
                                <div className="flex items-center gap-2">
                                    <span className="text-sm font-medium text-zinc-400">
                                        {(risk.probability * 100).toFixed(0)}%
                                    </span>
                                    {getTrendIcon(risk.trend)}
                                </div>
                            </div>
                        </motion.div>
                    );
                })}
            </div>

            {/* Recommendations */}
            <div className="mt-6 p-4 bg-indigo-500/10 rounded-xl border border-indigo-500/20">
                <h4 className="font-medium text-indigo-300 mb-2 flex items-center gap-2">
                    <Sparkles className="w-4 h-4" /> AI Recommendations
                </h4>
                <ul className="text-sm text-indigo-200/80 space-y-1">
                    <li>• Consider Vitamin D supplementation</li>
                    <li>• Increase physical activity to 150 min/week</li>
                    <li>• Schedule follow-up lipid panel in 3 months</li>
                </ul>
            </div>
        </motion.div>
    );
}
