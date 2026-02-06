'use client';

import { motion } from 'framer-motion';
import Link from 'next/link';
import { ArrowRight, Activity, Brain, HeartPulse } from 'lucide-react';
import Hero3D from '@/components/Hero3D';

export default function LandingPage() {
    return (
        <main className="relative w-full h-screen bg-black overflow-hidden flex flex-col items-center justify-center text-white">
            {/* 3D Background */}
            <Hero3D />

            {/* Content Overlay */}
            <div className="z-10 text-center px-4 max-w-4xl mx-auto space-y-8">
                <motion.div
                    initial={{ opacity: 0, y: 30 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.8, ease: "easeOut" }}
                    className="space-y-4"
                >
                    <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-950/50 border border-cyan-800 backdrop-blur-md mb-4">
                        <span className="relative flex h-2 w-2">
                            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-cyan-400 opacity-75"></span>
                            <span className="relative inline-flex rounded-full h-2 w-2 bg-cyan-500"></span>
                        </span>
                        <span className="text-xs font-medium text-cyan-300 tracking-wider uppercase">Live System Active</span>
                    </div>

                    <h1 className="text-6xl md:text-8xl font-black tracking-tighter bg-clip-text text-transparent bg-gradient-to-r from-white via-cyan-100 to-cyan-500 pb-2">
                        HUMAN<br />DIGITAL TWIN
                    </h1>

                    <p className="text-xl md:text-2xl text-slate-400 max-w-2xl mx-auto font-light leading-relaxed">
                        A medically-advanced AI replica of your physiology. <br />
                        <span className="text-cyan-400 font-normal">Predict. Prevent. Live.</span>
                    </p>
                </motion.div>

                <motion.div
                    initial={{ opacity: 0, scale: 0.9 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ delay: 0.4, duration: 0.5 }}
                    className="flex flex-col md:flex-row items-center justify-center gap-4 pt-8"
                >
                    <Link
                        href="/dashboard"
                        className="group relative px-8 py-4 bg-cyan-500 hover:bg-cyan-400 text-black text-lg font-bold rounded-full transition-all duration-300 flex items-center gap-2 shadow-[0_0_40px_-10px_rgba(6,182,212,0.5)] hover:shadow-[0_0_60px_-10px_rgba(6,182,212,0.7)]"
                    >
                        Initialize Twin
                        <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
                    </Link>

                    <button className="px-8 py-4 bg-white/5 hover:bg-white/10 border border-white/10 text-white text-lg font-medium rounded-full transition-all backdrop-blur-md">
                        Learn More
                    </button>
                </motion.div>

                {/* Feature Pills */}
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    transition={{ delay: 0.8 }}
                    className="pt-16 flex flex-wrap justify-center gap-8 text-sm font-medium text-slate-500"
                >
                    <div className="flex items-center gap-2">
                        <Activity className="w-4 h-4 text-cyan-500" />
                        <span>Real-time Telemetry</span>
                    </div>
                    <div className="flex items-center gap-2">
                        <Brain className="w-4 h-4 text-purple-500" />
                        <span>Predictive AI</span>
                    </div>
                    <div className="flex items-center gap-2">
                        <HeartPulse className="w-4 h-4 text-rose-500" />
                        <span>Clinical Grade</span>
                    </div>
                </motion.div>
            </div>

            {/* Decorative Grid */}
            <div className="absolute inset-0 bg-[url('/grid.svg')] opacity-20 pointer-events-none z-0" />
            <div className="absolute bottom-0 left-0 w-full h-32 bg-gradient-to-t from-black to-transparent pointer-events-none z-10" />
        </main>
    );
}
