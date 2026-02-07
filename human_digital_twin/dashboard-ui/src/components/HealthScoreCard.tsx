'use client';

import { motion } from 'framer-motion';
import { Activity, TrendingUp, ChevronRight } from 'lucide-react';

interface HealthScoreCardProps {
    score: number;
}

export default function HealthScoreCard({ score }: HealthScoreCardProps) {
    const circumference = 2 * Math.PI * 45; // Radius 45
    const strokeDashoffset = circumference - (score / 100) * circumference;

    const getScoreColor = (s: number) => {
        if (s >= 90) return '#84cc16'; // Lime
        if (s >= 70) return '#06b6d4'; // Cyan
        if (s >= 50) return '#f59e0b'; // Amber
        return '#ef4444'; // Red
    };

    const color = getScoreColor(score);
    const label = score >= 90 ? 'Excellent' : score >= 70 ? 'Good' : score >= 50 ? 'Fair' : 'Critical';

    return (
        <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            className="glass-premium rounded-3xl p-6 relative overflow-hidden"
        >
            {/* Background Glow */}
            <div
                className="absolute top-0 right-0 w-32 h-32 blur-3xl rounded-full opacity-20 pointer-events-none"
                style={{ backgroundColor: color }}
            />

            <div className="flex justify-between items-start mb-6">
                <div>
                    <h3 className="text-zinc-400 text-sm font-medium uppercase tracking-wider">Health Score</h3>
                    <p className="text-[10px] text-zinc-500 mt-1">Real-time AI Analysis</p>
                </div>
                <div className="p-2 rounded-xl bg-white/5 border border-white/10">
                    <Activity className="w-5 h-5 text-white" />
                </div>
            </div>

            <div className="flex items-center gap-8">
                {/* Circular Gauge */}
                <div className="relative w-32 h-32 flex items-center justify-center">
                    <svg className="w-full h-full transform -rotate-90">
                        {/* Track */}
                        <circle
                            cx="64"
                            cy="64"
                            r="45"
                            stroke="#1f2937"
                            strokeWidth="8"
                            fill="transparent"
                        />
                        {/* Progress */}
                        <motion.circle
                            initial={{ strokeDashoffset: circumference }}
                            animate={{ strokeDashoffset }}
                            transition={{ duration: 1.5, ease: "easeOut" }}
                            cx="64"
                            cy="64"
                            r="45"
                            stroke={color}
                            strokeWidth="8"
                            fill="transparent"
                            strokeDasharray={circumference}
                            strokeLinecap="round"
                            className="filter drop-shadow-[0_0_8px_rgba(0,0,0,0.5)]"
                        />
                    </svg>
                    <div className="absolute inset-0 flex flex-col items-center justify-center">
                        <span className="text-3xl font-bold text-white font-[Outfit]">{Math.round(score)}</span>
                    </div>
                </div>

                {/* Metrics */}
                <div className="flex-1 space-y-4">
                    <div>
                        <h4 className="text-2xl font-bold text-white tracking-tight">{label}</h4>
                        <p className="text-sm text-zinc-400">Top 5% of age group</p>
                    </div>

                    <div className="flex items-center gap-2 px-3 py-1.5 bg-white/5 rounded-lg w-fit border border-white/5">
                        <TrendingUp className="w-3 h-3 text-lime-400" />
                        <span className="text-xs font-medium text-lime-400">+2.4%</span>
                        <span className="text-[10px] text-zinc-500">this week</span>
                    </div>
                </div>
            </div>

            {/* Bottom Actions */}
            <button className="w-full mt-6 py-3 rounded-xl bg-white/5 hover:bg-white/10 border border-white/5 text-xs font-medium text-white transition-colors uppercase tracking-wider flex items-center justify-center gap-2 group">
                View Analysis
                <ChevronRight className="w-3 h-3 group-hover:translate-x-1 transition-transform" />
            </button>
        </motion.div>
    );
}
