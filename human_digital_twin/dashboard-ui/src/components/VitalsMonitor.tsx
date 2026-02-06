'use client';

import { motion } from 'framer-motion';
import { Heart, Thermometer, Wind, Droplets, Activity, Plus } from 'lucide-react';

interface VitalsData {
    heartRate: number;
    bloodPressure: { systolic: number; diastolic: number };
    temperature: number;
    spO2: number;
    respiratoryRate: number;
}

interface VitalsMonitorProps {
    vitals: VitalsData;
}

export default function VitalsMonitor({ vitals }: VitalsMonitorProps) {
    const vitalCards = [
        {
            label: 'Heart Rate',
            value: vitals.heartRate,
            unit: 'bpm',
            icon: Heart,
            status: vitals.heartRate >= 60 && vitals.heartRate <= 100 ? 'normal' : 'warning',
        },
        {
            label: 'Blood Pressure',
            value: `${vitals.bloodPressure.systolic}/${vitals.bloodPressure.diastolic}`,
            unit: 'mmHg',
            icon: Activity,
            status: vitals.bloodPressure.systolic < 130 ? 'normal' : 'warning',
        },
        {
            label: 'Temperature',
            value: vitals.temperature,
            unit: '°F',
            icon: Thermometer,
            status: vitals.temperature >= 97 && vitals.temperature <= 99 ? 'normal' : 'warning',
        },
        {
            label: 'SpO2',
            value: vitals.spO2,
            unit: '%',
            icon: Droplets,
            status: vitals.spO2 >= 95 ? 'normal' : 'warning',
        },
        {
            label: 'Respiratory',
            value: vitals.respiratoryRate,
            unit: '/min',
            icon: Wind,
            status: vitals.respiratoryRate >= 12 && vitals.respiratoryRate <= 20 ? 'normal' : 'warning',
        },
    ];

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-zinc-900/80 backdrop-blur-xl border border-zinc-800 rounded-3xl p-8 h-full"
        >
            <div className="flex items-center justify-between mb-8">
                <div>
                    <h3 className="text-xs font-bold text-zinc-500 uppercase tracking-widest mb-1">Vital Signs</h3>
                    <div className="flex items-center gap-2">
                        <span className="w-1.5 h-1.5 rounded-full bg-lime-500 animate-pulse shadow-[0_0_8px_rgba(132,204,22,0.5)]" />
                        <span className="text-[10px] text-lime-400 font-bold uppercase tracking-wide">Live Monitoring</span>
                    </div>
                </div>
                <button className="w-8 h-8 rounded-full bg-zinc-800 border border-zinc-700 flex items-center justify-center hover:bg-zinc-700 transition-colors text-zinc-400 hover:text-white">
                    <Plus className="w-4 h-4" />
                </button>
            </div>

            <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
                {vitalCards.map((vital, index) => {
                    const Icon = vital.icon;
                    return (
                        <motion.div
                            key={vital.label}
                            initial={{ opacity: 0, scale: 0.9 }}
                            animate={{ opacity: 1, scale: 1 }}
                            transition={{ delay: index * 0.1 }}
                            whileHover={{ y: -4 }}
                            className="bg-zinc-800/50 rounded-2xl p-5 border border-zinc-700/50 hover:border-zinc-600 hover:bg-zinc-800 transition-all group"
                        >
                            <div className="flex items-start justify-between mb-3">
                                <div className={`w-8 h-8 rounded-lg flex items-center justify-center transition-colors ${vital.status === 'normal' ? 'bg-zinc-900 text-zinc-400 group-hover:text-lime-400' : 'bg-orange-500/10 text-orange-400'}`}>
                                    <Icon className="w-4 h-4" />
                                </div>
                                <div className={`w-1.5 h-1.5 rounded-full ${vital.status === 'normal' ? 'bg-zinc-600 group-hover:bg-lime-500' : 'bg-orange-500'}`} />
                            </div>

                            <div>
                                <p className="text-2xl font-bold text-white tracking-tight group-hover:scale-105 transition-transform origin-left">{vital.value}</p>
                                <div className="flex items-baseline gap-1 mt-1">
                                    <p className="text-[10px] font-bold text-zinc-500 uppercase tracking-wider">{vital.label}</p>
                                    <span className="text-[10px] text-zinc-600 font-medium">{vital.unit}</span>
                                </div>
                            </div>
                        </motion.div>
                    );
                })}
            </div>

            {/* Simulated ECG with Modern Style */}
            <div className="mt-8 relative h-24 bg-black/40 rounded-2xl overflow-hidden border border-zinc-800 shadow-inner">
                <div className="absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.03)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.03)_1px,transparent_1px)] bg-[size:20px_20px]"></div>
                <svg className="w-full h-full relative z-10" viewBox="0 0 400 60" preserveAspectRatio="none">
                    <motion.path
                        d="M0,30 L50,30 L60,30 L70,10 L80,50 L90,30 L140,30 L150,30 L160,10 L170,50 L180,30 L230,30 L240,30 L250,10 L260,50 L270,30 L320,30 L330,30 L340,10 L350,50 L360,30 L400,30"
                        fill="none"
                        stroke="#84cc16"
                        strokeWidth="1.5"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        initial={{ pathLength: 0, opacity: 0 }}
                        animate={{ pathLength: 1, opacity: 1 }}
                        transition={{ duration: 3, repeat: Infinity, ease: "linear" }}
                        filter="drop-shadow(0 0 4px rgba(132, 204, 22, 0.5))"
                    />
                </svg>
                <div className="absolute top-3 left-4 flex gap-2 items-center">
                    <span className="w-1.5 h-1.5 bg-lime-500 rounded-full animate-pulse"></span>
                    <span className="text-lime-500/80 text-[10px] font-mono tracking-widest uppercase">ECG Live</span>
                </div>
            </div>
        </motion.div>
    );
}
