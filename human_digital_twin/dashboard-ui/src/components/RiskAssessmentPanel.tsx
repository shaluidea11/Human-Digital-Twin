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
            className="glass-premium rounded-3xl p-6 h-full relative overflow-hidden"
        >
            <div className="flex items-center justify-between mb-6 relative z-10">
                <div className="flex items-center gap-3">
                    <div className="p-2 rounded-xl bg-indigo-500/10 border border-indigo-500/20">
                        <Shield className="w-5 h-5 text-indigo-400" />
                    </div>
                    <div>
                        <h3 className="text-sm font-medium text-zinc-400 uppercase tracking-wider">Risk Analysis</h3>
                        <p className="text-[10px] text-zinc-500 mt-0.5">AI-Powered Predictions</p>
                    </div>
                </div>
                <button className="text-xs font-medium text-indigo-400 hover:text-indigo-300 transition-colors uppercase tracking-wider">
                    View All
                </button>
            </div>

            <div className="space-y-3 relative z-10">
                {risks.map((risk, index) => {
                    const styles = getLevelStyles(risk.level);

                    return (
                        <motion.div
                            key={risk.type}
                            initial={{ opacity: 0, x: -20 }}
                            animate={{ opacity: 1, x: 0 }}
                            transition={{ delay: index * 0.1 }}
                            className="bg-zinc-900/40 rounded-xl p-3 border border-white/5 hover:border-white/10 transition-colors group"
                        >
                            <div className="flex items-center justify-between mb-3">
                                <div className="flex items-center gap-2">
                                    {risk.level === 'low' ? (
                                        <CheckCircle className="w-4 h-4 text-emerald-500" />
                                    ) : (
                                        <AlertTriangle className={`w-4 h-4 ${styles.text}`} />
                                    )}
                                    <span className="font-medium text-zinc-200 text-sm">{risk.type}</span>
                                </div>
                                <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase tracking-wider ${styles.bg} ${styles.text} border ${styles.border}`}>
                                    {risk.level}
                                </span>
                            </div>

                            <div className="space-y-2">
                                <div className="flex items-center justify-between text-xs">
                                    <span className="text-zinc-500">Probability</span>
                                    <span className="text-zinc-300 font-mono">{(risk.probability * 100).toFixed(0)}%</span>
                                </div>
                                <div className="h-1.5 bg-zinc-800 rounded-full overflow-hidden">
                                    <motion.div
                                        className={`h-full ${styles.bar}`}
                                        initial={{ width: 0 }}
                                        animate={{ width: `${(risk.probability ?? 0) * 100}%` }}
                                        transition={{ duration: 1, delay: index * 0.1 }}
                                    />
                                </div>
                            </div>
                        </motion.div>
                    );
                })}
            </div>

            {/* Recommendations */}
            <div className="mt-6 p-4 bg-indigo-500/5 rounded-xl border border-indigo-500/10 relative z-10">
                <h4 className="font-medium text-indigo-400 text-xs uppercase tracking-wider mb-3 flex items-center gap-2">
                    <Sparkles className="w-3 h-3" /> AI Recommendations
                </h4>
                <ul className="text-xs text-zinc-400 space-y-2">
                    <li className="flex items-start gap-2">
                        <span className="text-indigo-500 mt-0.5">•</span>
                        Consider Vitamin D supplementation
                    </li>
                    <li className="flex items-start gap-2">
                        <span className="text-indigo-500 mt-0.5">•</span>
                        Increase physical activity to 150 min/week
                    </li>
                    <li className="flex items-start gap-2">
                        <span className="text-indigo-500 mt-0.5">•</span>
                        Schedule follow-up lipid panel in 3 months
                    </li>
                </ul>
            </div>

            {/* Decorative Background Blob */}
            <div className="absolute -bottom-20 -right-20 w-64 h-64 bg-indigo-500/10 rounded-full blur-3xl pointer-events-none" />
        </motion.div>
    );
}
