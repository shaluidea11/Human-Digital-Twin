'use client';

import { motion } from 'framer-motion';
import { Activity, TrendingUp, Zap, ArrowUpRight } from 'lucide-react';

interface HealthScoreCardProps {
    score: number;
}

export default function HealthScoreCard({ score }: HealthScoreCardProps) {
    const radius = 60;
    const circumference = 2 * Math.PI * radius;
    const strokeDashoffset = circumference - (score / 100) * circumference;

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-zinc-900/80 backdrop-blur-xl border border-zinc-800 rounded-3xl p-8 relative overflow-hidden h-full flex flex-col justify-between group"
        >
            {/* Ambient Background */}
            <div className="absolute top-0 right-0 w-64 h-64 bg-lime-500/10 rounded-full mix-blend-screen filter blur-3xl opacity-20 animate-blob"></div>
            <div className="absolute -bottom-8 -left-8 w-64 h-64 bg-emerald-500/10 rounded-full mix-blend-screen filter blur-3xl opacity-20 animate-blob animation-delay-2000"></div>

            <div className="flex justify-between items-start z-10">
                <div>
                    <h3 className="text-xs font-bold text-zinc-500 uppercase tracking-widest mb-1">Health Score</h3>
                    <p className="text-[10px] text-zinc-400 font-medium">REAL-TIME ANALYSIS</p>
                </div>
                <div className="w-10 h-10 rounded-full bg-zinc-800 flex items-center justify-center border border-zinc-700 shadow-sm">
                    <Activity className="w-4 h-4 text-lime-400" />
                </div>
            </div>

            <div className="flex items-center gap-8 mt-6 z-10">
                <div className="relative w-32 h-32 flex items-center justify-center">
                    {/* Background Ring */}
                    <svg className="w-full h-full transform -rotate-90">
                        <circle
                            cx="64"
                            cy="64"
                            r={radius}
                            stroke="#27272a"
                            strokeWidth="12"
                            fill="transparent"
                        />
                        <motion.circle
                            cx="64"
                            cy="64"
                            r={radius}
                            stroke="url(#gradient)"
                            strokeWidth="12"
                            strokeDasharray={circumference}
                            initial={{ strokeDashoffset: circumference }}
                            animate={{ strokeDashoffset }}
                            transition={{ duration: 1.5, ease: "easeInOut" }}
                            strokeLinecap="round"
                            fill="transparent"
                        />
                        <defs>
                            <linearGradient id="gradient" x1="0%" y1="0%" x2="100%" y2="0%">
                                <stop offset="0%" stopColor="#84cc16" />
                                <stop offset="100%" stopColor="#10b981" />
                            </linearGradient>
                        </defs>
                    </svg>
                    <div className="absolute inset-0 flex flex-col items-center justify-center">
                        <motion.span
                            initial={{ opacity: 0, scale: 0.5 }}
                            animate={{ opacity: 1, scale: 1 }}
                            transition={{ delay: 0.5 }}
                            className="text-4xl font-black text-white tracking-tighter"
                        >
                            {score}
                        </motion.span>
                    </div>
                </div>

                <div className="flex-1">
                    <div className="mb-4">
                        <p className="text-3xl font-bold text-white tracking-tight">Excellent</p>
                        <p className="text-zinc-500 text-xs font-medium mt-1">Top 5% of age group</p>
                    </div>

                    <div className="inline-flex items-center gap-2 px-3 py-1.5 bg-lime-500/10 rounded-lg border border-lime-500/20">
                        <TrendingUp className="w-3 h-3 text-lime-400" />
                        <span className="text-xs font-bold text-lime-400">+2.4%</span>
                    </div>
                </div>
            </div>

            <div className="mt-8 pt-6 border-t border-zinc-800 z-10">
                <button className="w-full py-3 bg-white text-black rounded-xl font-semibold text-xs uppercase tracking-wide hover:bg-lime-400 transition-all flex items-center justify-center gap-2 group-hover:shadow-lg group-hover:shadow-lime-500/20 group-hover:-translate-y-0.5">
                    View Analysis <ArrowUpRight className="w-3 h-3" />
                </button>
            </div>
        </motion.div>
    );
}
