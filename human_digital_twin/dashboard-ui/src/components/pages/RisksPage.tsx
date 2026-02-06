'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import {
    Shield, AlertTriangle, CheckCircle, TrendingUp, TrendingDown,
    Minus, Activity, Heart, Brain, Pill, Info, ChevronRight
} from 'lucide-react';
import {
    RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar,
    ResponsiveContainer, BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip
} from 'recharts';

interface Risk {
    type: string;
    level: 'low' | 'moderate' | 'high' | 'critical';
    probability: number;
    trend: 'improving' | 'stable' | 'worsening';
}

interface RisksPageProps {
    patient: {
        name: string;
        age: number;
        conditions: string[];
    };
    risks: Risk[];
}

const riskFactors = [
    { factor: 'Age', score: 45, max: 100 },
    { factor: 'BMI', score: 28, max: 50 },
    { factor: 'Blood Pressure', score: 65, max: 100 },
    { factor: 'Cholesterol', score: 42, max: 100 },
    { factor: 'Blood Sugar', score: 55, max: 100 },
    { factor: 'Smoking', score: 0, max: 100 },
    { factor: 'Exercise', score: 30, max: 100 },
    { factor: 'Family History', score: 60, max: 100 },
];

const radarData = [
    { subject: 'Cardiovascular', A: 23, fullMark: 100 },
    { subject: 'Diabetes', A: 12, fullMark: 100 },
    { subject: 'Vitamin D', A: 65, fullMark: 100 },
    { subject: 'Kidney', A: 8, fullMark: 100 },
    { subject: 'Liver', A: 5, fullMark: 100 },
    { subject: 'Cancer', A: 15, fullMark: 100 },
];

const recommendations = [
    { id: 1, title: 'Increase Vitamin D intake', priority: 'high', category: 'Nutrition' },
    { id: 2, title: 'Regular cardiovascular exercise', priority: 'medium', category: 'Lifestyle' },
    { id: 3, title: 'Monitor blood pressure weekly', priority: 'medium', category: 'Monitoring' },
    { id: 4, title: 'Schedule lipid panel test', priority: 'low', category: 'Testing' },
    { id: 5, title: 'Reduce sodium intake', priority: 'medium', category: 'Nutrition' },
];

export default function RisksPage({ patient, risks }: RisksPageProps) {
    const [selectedRisk, setSelectedRisk] = useState<string | null>(null);

    const allRisks = [
        ...risks,
        { type: 'Kidney Disease', level: 'low' as const, probability: 0.08, trend: 'stable' as const },
        { type: 'Liver Disease', level: 'low' as const, probability: 0.05, trend: 'stable' as const },
        { type: 'Cancer Risk', level: 'low' as const, probability: 0.15, trend: 'stable' as const },
    ];

    const getLevelStyles = (level: string) => {
        switch (level) {
            case 'low': return { bg: 'bg-green-100', text: 'text-green-700', border: 'border-green-200', color: '#22c55e' };
            case 'moderate': return { bg: 'bg-yellow-100', text: 'text-yellow-700', border: 'border-yellow-200', color: '#eab308' };
            case 'high': return { bg: 'bg-orange-100', text: 'text-orange-700', border: 'border-orange-200', color: '#f97316' };
            case 'critical': return { bg: 'bg-red-100', text: 'text-red-700', border: 'border-red-200', color: '#ef4444' };
            default: return { bg: 'bg-slate-100', text: 'text-slate-700', border: 'border-slate-200', color: '#64748b' };
        }
    };

    return (
        <motion.div
            key="risks"
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            className="space-y-6"
        >
            {/* Risk Overview Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 lg:grid-cols-6 gap-4">
                {allRisks.map((risk, index) => {
                    const styles = getLevelStyles(risk.level);
                    return (
                        <motion.div
                            key={risk.type}
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: index * 0.05 }}
                            onClick={() => setSelectedRisk(risk.type)}
                            className={`glass rounded-2xl p-4 cursor-pointer transition-all hover:shadow-lg ${selectedRisk === risk.type ? 'ring-2 ring-blue-500' : ''
                                }`}
                        >
                            <div className="flex items-center justify-between mb-2">
                                <span className={`px-2 py-0.5 rounded-full text-xs font-medium ${styles.bg} ${styles.text}`}>
                                    {risk.level.toUpperCase()}
                                </span>
                                {risk.trend === 'improving' && <TrendingDown className="w-4 h-4 text-green-500" />}
                                {risk.trend === 'worsening' && <TrendingUp className="w-4 h-4 text-red-500" />}
                                {risk.trend === 'stable' && <Minus className="w-4 h-4 text-slate-400" />}
                            </div>
                            <p className="text-sm font-medium text-slate-800 mb-1">{risk.type}</p>
                            <p className="text-2xl font-bold" style={{ color: styles.color }}>
                                {(risk.probability * 100).toFixed(0)}%
                            </p>
                        </motion.div>
                    );
                })}
            </div>

            <div className="grid grid-cols-12 gap-6">
                {/* Radar Chart */}
                <div className="col-span-12 lg:col-span-6">
                    <div className="glass rounded-2xl p-6 h-full">
                        <h3 className="text-lg font-semibold text-slate-700 mb-4">Risk Profile Overview</h3>
                        <div className="h-72">
                            <ResponsiveContainer width="100%" height="100%">
                                <RadarChart data={radarData}>
                                    <PolarGrid stroke="#e2e8f0" />
                                    <PolarAngleAxis dataKey="subject" tick={{ fontSize: 12, fill: '#64748b' }} />
                                    <PolarRadiusAxis angle={30} domain={[0, 100]} tick={{ fontSize: 10 }} />
                                    <Radar name="Risk Score" dataKey="A" stroke="#3b82f6" fill="#3b82f6" fillOpacity={0.3} />
                                </RadarChart>
                            </ResponsiveContainer>
                        </div>
                    </div>
                </div>

                {/* Risk Factors Bar Chart */}
                <div className="col-span-12 lg:col-span-6">
                    <div className="glass rounded-2xl p-6 h-full">
                        <h3 className="text-lg font-semibold text-slate-700 mb-4">Contributing Factors</h3>
                        <div className="h-72">
                            <ResponsiveContainer width="100%" height="100%">
                                <BarChart data={riskFactors} layout="vertical">
                                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                                    <XAxis type="number" domain={[0, 100]} stroke="#94a3b8" fontSize={12} />
                                    <YAxis dataKey="factor" type="category" stroke="#94a3b8" fontSize={12} width={100} />
                                    <Tooltip />
                                    <Bar dataKey="score" fill="#3b82f6" radius={[0, 4, 4, 0]} />
                                </BarChart>
                            </ResponsiveContainer>
                        </div>
                    </div>
                </div>

                {/* AI Recommendations */}
                <div className="col-span-12 lg:col-span-8">
                    <div className="glass rounded-2xl p-6">
                        <div className="flex items-center justify-between mb-4">
                            <h3 className="text-lg font-semibold text-slate-700">AI Recommendations</h3>
                            <span className="text-sm text-slate-500">{recommendations.length} actions suggested</span>
                        </div>
                        <div className="space-y-3">
                            {recommendations.map((rec, index) => (
                                <motion.div
                                    key={rec.id}
                                    initial={{ opacity: 0, x: -20 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    transition={{ delay: index * 0.05 }}
                                    className="flex items-center justify-between p-4 bg-slate-50 rounded-xl hover:bg-slate-100 transition-colors cursor-pointer"
                                >
                                    <div className="flex items-center gap-3">
                                        <div className={`w-2 h-2 rounded-full ${rec.priority === 'high' ? 'bg-red-500' :
                                                rec.priority === 'medium' ? 'bg-yellow-500' : 'bg-green-500'
                                            }`} />
                                        <div>
                                            <p className="font-medium text-slate-800">{rec.title}</p>
                                            <p className="text-sm text-slate-500">{rec.category}</p>
                                        </div>
                                    </div>
                                    <ChevronRight className="w-5 h-5 text-slate-400" />
                                </motion.div>
                            ))}
                        </div>
                    </div>
                </div>

                {/* Quick Stats */}
                <div className="col-span-12 lg:col-span-4 space-y-4">
                    <div className="glass rounded-2xl p-6">
                        <h4 className="font-semibold text-slate-700 mb-4">Risk Summary</h4>
                        <div className="space-y-3">
                            <div className="flex items-center justify-between">
                                <span className="text-slate-500">Overall Risk Level</span>
                                <span className="px-3 py-1 bg-yellow-100 text-yellow-700 rounded-full text-sm font-medium">Moderate</span>
                            </div>
                            <div className="flex items-center justify-between">
                                <span className="text-slate-500">High Priority Items</span>
                                <span className="font-semibold">1</span>
                            </div>
                            <div className="flex items-center justify-between">
                                <span className="text-slate-500">Last Assessment</span>
                                <span className="font-semibold">Today</span>
                            </div>
                        </div>
                    </div>

                    <div className="glass rounded-2xl p-6">
                        <h4 className="font-semibold text-slate-700 mb-4">Current Conditions</h4>
                        <div className="space-y-2">
                            {patient.conditions.map((condition, i) => (
                                <div key={i} className="flex items-center gap-2 p-2 bg-orange-50 rounded-lg">
                                    <AlertTriangle className="w-4 h-4 text-orange-500" />
                                    <span className="text-sm text-orange-800">{condition}</span>
                                </div>
                            ))}
                        </div>
                    </div>
                </div>
            </div>
        </motion.div>
    );
}
