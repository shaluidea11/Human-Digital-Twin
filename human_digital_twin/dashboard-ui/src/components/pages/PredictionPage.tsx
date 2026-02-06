'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import {
    TrendingUp, Calendar, Activity, Heart, Scale,
    AlertCircle, CheckCircle, ArrowRight
} from 'lucide-react';
import {
    LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
    AreaChart, Area
} from 'recharts';

interface PredictionPageProps {
    patient: {
        name: string;
        age: number;
        gender: string;
        weight: number;
        height: number;
    };
}

// Generate predictive data based on current age/stats
const generatePredictions = (startAge: number, startWeight: number) => {
    const years = [0, 5, 10, 15, 20];
    return years.map(year => {
        const age = startAge + year;
        const weightTrend = startWeight + (year * 0.5); // Slight gain trend
        const heartRisk = 10 + (age * 0.5) + (year * 0.2); // Risk increases with age

        return {
            year: `+${year}y`,
            age,
            weight: weightTrend,
            heartRisk: Math.min(100, heartRisk),
            metabolicScore: Math.max(0, 100 - (age * 0.8)),
            activityLevel: Math.max(0, 80 - (age * 0.3))
        };
    });
};

export default function PredictionPage({ patient }: PredictionPageProps) {
    const [selectedMetric, setSelectedMetric] = useState('heartRisk');
    const [intervention, setIntervention] = useState('none'); // none, lifestyle, medication

    // Base predictions
    const baseData = generatePredictions(patient.age, patient.weight);

    // Modified data based on intervention
    const predictionData = baseData.map(d => {
        if (intervention === 'lifestyle') {
            return {
                ...d,
                weight: d.weight * 0.95, // 5% weight loss
                heartRisk: d.heartRisk * 0.7, // 30% risk reduction
                metabolicScore: d.metabolicScore * 1.2 // 20% improvement
            };
        }
        if (intervention === 'medication') {
            return {
                ...d,
                heartRisk: d.heartRisk * 0.85, // 15% risk reduction
                metabolicScore: d.metabolicScore * 1.1
            };
        }
        return d;
    });

    const getMetricLabel = (key: string) => {
        switch (key) {
            case 'heartRisk': return 'CV Risk Probability (%)';
            case 'metabolicScore': return 'Metabolic Health Score';
            case 'weight': return 'Projected Weight (kg)';
            default: return '';
        }
    };

    const getMetricColor = (key: string) => {
        switch (key) {
            case 'heartRisk': return '#ef4444';
            case 'metabolicScore': return '#22c55e';
            case 'weight': return '#3b82f6';
            default: return '#64748b';
        }
    };

    return (
        <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            className="space-y-6"
        >
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h2 className="text-2xl font-bold text-slate-800 flex items-center gap-2">
                        <TrendingUp className="w-8 h-8 text-violet-600" />
                        Predictive Health Timeline
                    </h2>
                    <p className="text-slate-500">AI-powered long-term health projections</p>
                </div>
                <div className="flex items-center gap-2 px-4 py-2 bg-violet-50 text-violet-700 rounded-xl font-medium border border-violet-100">
                    <Calendar className="w-4 h-4" />
                    Projection: 2024 - 2044
                </div>
            </div>

            <div className="grid grid-cols-12 gap-6">
                {/* Main Intevention Controls */}
                <div className="col-span-12 lg:col-span-4 space-y-4">
                    <div className="glass rounded-2xl p-6">
                        <h3 className="font-semibold text-slate-700 mb-4">Simulation Parameters</h3>

                        <div className="space-y-4">
                            <div>
                                <label className="block text-sm text-slate-500 mb-2">Lifestyle Intervention</label>
                                <div className="space-y-2">
                                    <button
                                        onClick={() => setIntervention('none')}
                                        className={`w-full flex items-center justify-between p-3 rounded-xl border transition-all ${intervention === 'none'
                                                ? 'bg-slate-800 text-white border-slate-800'
                                                : 'bg-white text-slate-600 border-slate-200 hover:border-slate-300'
                                            }`}
                                    >
                                        <div className="flex items-center gap-3">
                                            <div className="w-2 h-2 rounded-full bg-slate-400"></div>
                                            <span>Current Trajectory</span>
                                        </div>
                                    </button>

                                    <button
                                        onClick={() => setIntervention('lifestyle')}
                                        className={`w-full flex items-center justify-between p-3 rounded-xl border transition-all ${intervention === 'lifestyle'
                                                ? 'bg-green-600 text-white border-green-600'
                                                : 'bg-white text-green-700 border-green-200 hover:bg-green-50'
                                            }`}
                                    >
                                        <div className="flex items-center gap-3">
                                            <div className="w-2 h-2 rounded-full bg-green-400"></div>
                                            <span>Optimum Lifestyle</span>
                                        </div>
                                        {intervention === 'lifestyle' && <CheckCircle className="w-4 h-4 text-white" />}
                                    </button>

                                    <button
                                        onClick={() => setIntervention('medication')}
                                        className={`w-full flex items-center justify-between p-3 rounded-xl border transition-all ${intervention === 'medication'
                                                ? 'bg-blue-600 text-white border-blue-600'
                                                : 'bg-white text-blue-700 border-blue-200 hover:bg-blue-50'
                                            }`}
                                    >
                                        <div className="flex items-center gap-3">
                                            <div className="w-2 h-2 rounded-full bg-blue-400"></div>
                                            <span>Medical Intervention</span>
                                        </div>
                                        {intervention === 'medication' && <CheckCircle className="w-4 h-4 text-white" />}
                                    </button>
                                </div>
                            </div>

                            <div className="p-4 bg-slate-50 rounded-xl border border-slate-100">
                                <h4 className="font-medium text-slate-700 mb-2 text-sm">Projected Outcomes</h4>
                                <ul className="space-y-2 text-sm text-slate-600">
                                    <li className="flex items-center justify-between">
                                        <span>Life Expectancy</span>
                                        <span className={`font-semibold ${intervention !== 'none' ? 'text-green-600' : ''}`}>
                                            {intervention === 'lifestyle' ? '+5.2 years' : intervention === 'medication' ? '+2.1 years' : 'Baseline'}
                                        </span>
                                    </li>
                                    <li className="flex items-center justify-between">
                                        <span>Disease Onset</span>
                                        <span className={`font-semibold ${intervention !== 'none' ? 'text-green-600' : ''}`}>
                                            {intervention === 'lifestyle' ? 'Delayed 8y' : intervention === 'medication' ? 'Delayed 3y' : 'Baseline'}
                                        </span>
                                    </li>
                                </ul>
                            </div>
                        </div>
                    </div>
                </div>

                {/* Charts Area */}
                <div className="col-span-12 lg:col-span-8">
                    <div className="glass rounded-2xl p-6 h-full">
                        <div className="flex items-center gap-4 mb-6">
                            {(['heartRisk', 'metabolicScore', 'weight'] as const).map((metric) => (
                                <button
                                    key={metric}
                                    onClick={() => setSelectedMetric(metric)}
                                    className={`px-4 py-2 rounded-lg text-sm font-medium transition-colors ${selectedMetric === metric
                                            ? 'bg-slate-800 text-white shadow-lg shadow-slate-500/20'
                                            : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                                        }`}
                                >
                                    {getMetricLabel(metric)}
                                </button>
                            ))}
                        </div>

                        <div className="h-80 w-full">
                            <ResponsiveContainer width="100%" height="100%">
                                <AreaChart data={predictionData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                                    <defs>
                                        <linearGradient id="colorMetric" x1="0" y1="0" x2="0" y2="1">
                                            <stop offset="5%" stopColor={getMetricColor(selectedMetric)} stopOpacity={0.8} />
                                            <stop offset="95%" stopColor={getMetricColor(selectedMetric)} stopOpacity={0} />
                                        </linearGradient>
                                    </defs>
                                    <XAxis dataKey="year" axisLine={false} tickLine={false} tick={{ fill: '#94a3b8' }} />
                                    <YAxis axisLine={false} tickLine={false} tick={{ fill: '#94a3b8' }} />
                                    <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                                    <Tooltip
                                        contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }}
                                    />
                                    <Area
                                        type="monotone"
                                        dataKey={selectedMetric}
                                        stroke={getMetricColor(selectedMetric)}
                                        fillOpacity={1}
                                        fill="url(#colorMetric)"
                                        strokeWidth={3}
                                    />
                                </AreaChart>
                            </ResponsiveContainer>
                        </div>

                        <div className="mt-6 flex items-start gap-3 p-4 bg-yellow-50 rounded-xl border border-yellow-100">
                            <AlertCircle className="w-5 h-5 text-yellow-600 shrink-0 mt-0.5" />
                            <div>
                                <h4 className="font-medium text-yellow-800">AI Insight</h4>
                                <p className="text-sm text-yellow-700 mt-1">
                                    Current trajectory indicates a modest increase in cardiovascular risk over the next 10 years.
                                    Implementing lifestyle changes now could flatten this curve significantly.
                                </p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </motion.div>
    );
}
