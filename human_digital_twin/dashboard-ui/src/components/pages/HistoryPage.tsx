'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import {
    History, TrendingUp, TrendingDown, Minus, Trash2,
    Calendar, Weight, Heart, Thermometer, Activity
} from 'lucide-react';
import {
    LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer
} from 'recharts';
import { HealthSnapshot } from '@/hooks/useHealthData';

interface HistoryPageProps {
    history: HealthSnapshot[];
    onDeleteSnapshot: (id: string) => void;
    getMetricHistory: (metric: keyof HealthSnapshot) => { date: string; value: number }[];
    getTrend: (metric: keyof HealthSnapshot) => { change: number; direction: 'up' | 'down' | 'stable'; percentage: number } | null;
}

const metricConfigs = [
    { key: 'weight', label: 'Weight (kg)', icon: Weight, color: '#3b82f6', goodDirection: 'down' },
    { key: 'heartRate', label: 'Heart Rate (bpm)', icon: Heart, color: '#ef4444', goodDirection: 'stable' },
    { key: 'systolicBP', label: 'Systolic BP (mmHg)', icon: Activity, color: '#8b5cf6', goodDirection: 'down' },
    { key: 'diastolicBP', label: 'Diastolic BP (mmHg)', icon: Activity, color: '#6366f1', goodDirection: 'down' },
    { key: 'temperature', label: 'Temperature (°C)', icon: Thermometer, color: '#f59e0b', goodDirection: 'stable' },
    { key: 'spO2', label: 'SpO2 (%)', icon: Activity, color: '#10b981', goodDirection: 'up' },
] as const;

export default function HistoryPage({ history, onDeleteSnapshot, getMetricHistory, getTrend }: HistoryPageProps) {
    const [selectedMetric, setSelectedMetric] = useState<string>('weight');

    const chartData = getMetricHistory(selectedMetric as keyof HealthSnapshot);
    const selectedConfig = metricConfigs.find(m => m.key === selectedMetric);

    const getTrendIcon = (direction: 'up' | 'down' | 'stable', goodDirection: string) => {
        if (direction === 'stable') return <Minus className="w-4 h-4 text-slate-500" />;
        const isGood = direction === goodDirection || (goodDirection === 'stable' && Math.abs(0) < 5);
        const Icon = direction === 'up' ? TrendingUp : TrendingDown;
        return <Icon className={`w-4 h-4 ${isGood ? 'text-green-500' : 'text-red-500'}`} />;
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
                        <History className="w-8 h-8 text-indigo-600" />
                        Health History
                    </h2>
                    <p className="text-slate-500">Track your progress over time</p>
                </div>
                <div className="px-4 py-2 bg-indigo-50 text-indigo-700 rounded-xl font-medium border border-indigo-100">
                    {history.length} Records
                </div>
            </div>

            {history.length === 0 ? (
                <div className="glass rounded-2xl p-12 text-center">
                    <History className="w-16 h-16 text-slate-300 mx-auto mb-4" />
                    <h3 className="text-xl font-semibold text-slate-600 mb-2">No History Yet</h3>
                    <p className="text-slate-500">Save your profile data to start tracking your health journey.</p>
                </div>
            ) : (
                <div className="grid grid-cols-12 gap-6">
                    {/* Metric Selector & Trends */}
                    <div className="col-span-12 lg:col-span-4 space-y-4">
                        <div className="glass rounded-2xl p-6">
                            <h3 className="font-semibold text-slate-700 mb-4">Select Metric</h3>
                            <div className="space-y-2">
                                {metricConfigs.map((config) => {
                                    const trend = getTrend(config.key as keyof HealthSnapshot);
                                    const Icon = config.icon;
                                    return (
                                        <button
                                            key={config.key}
                                            onClick={() => setSelectedMetric(config.key)}
                                            className={`w-full flex items-center justify-between p-3 rounded-xl border transition-all ${selectedMetric === config.key
                                                    ? 'bg-indigo-50 border-indigo-200 text-indigo-700'
                                                    : 'bg-white border-slate-100 text-slate-600 hover:bg-slate-50'
                                                }`}
                                        >
                                            <div className="flex items-center gap-3">
                                                <Icon className="w-5 h-5" style={{ color: config.color }} />
                                                <span className="font-medium text-sm">{config.label}</span>
                                            </div>
                                            {trend && (
                                                <div className="flex items-center gap-1">
                                                    {getTrendIcon(trend.direction, config.goodDirection)}
                                                    <span className="text-xs font-medium">{Math.abs(trend.percentage)}%</span>
                                                </div>
                                            )}
                                        </button>
                                    );
                                })}
                            </div>
                        </div>
                    </div>

                    {/* Chart Area */}
                    <div className="col-span-12 lg:col-span-8">
                        <div className="glass rounded-2xl p-6">
                            <h3 className="font-semibold text-slate-700 mb-4">{selectedConfig?.label} Over Time</h3>
                            <div className="h-72 w-full">
                                {chartData.length > 0 ? (
                                    <ResponsiveContainer width="100%" height="100%">
                                        <LineChart data={chartData} margin={{ top: 10, right: 30, left: 0, bottom: 0 }}>
                                            <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e2e8f0" />
                                            <XAxis dataKey="date" axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 12 }} />
                                            <YAxis axisLine={false} tickLine={false} tick={{ fill: '#94a3b8', fontSize: 12 }} />
                                            <Tooltip
                                                contentStyle={{ borderRadius: '12px', border: 'none', boxShadow: '0 10px 15px -3px rgb(0 0 0 / 0.1)' }}
                                            />
                                            <Line
                                                type="monotone"
                                                dataKey="value"
                                                stroke={selectedConfig?.color || '#3b82f6'}
                                                strokeWidth={3}
                                                dot={{ fill: selectedConfig?.color || '#3b82f6', strokeWidth: 2, r: 4 }}
                                                activeDot={{ r: 6, strokeWidth: 2 }}
                                            />
                                        </LineChart>
                                    </ResponsiveContainer>
                                ) : (
                                    <div className="h-full flex items-center justify-center text-slate-400">
                                        Not enough data points for this metric
                                    </div>
                                )}
                            </div>
                        </div>
                    </div>

                    {/* Snapshot Timeline */}
                    <div className="col-span-12">
                        <div className="glass rounded-2xl p-6">
                            <h3 className="font-semibold text-slate-700 mb-4">All Snapshots</h3>
                            <div className="space-y-3 max-h-80 overflow-y-auto">
                                {[...history].reverse().map((snapshot) => (
                                    <div
                                        key={snapshot.id}
                                        className="flex items-center justify-between p-4 bg-slate-50 rounded-xl hover:bg-slate-100 transition-colors"
                                    >
                                        <div className="flex items-center gap-4">
                                            <div className="w-10 h-10 rounded-full bg-indigo-100 flex items-center justify-center">
                                                <Calendar className="w-5 h-5 text-indigo-600" />
                                            </div>
                                            <div>
                                                <p className="font-medium text-slate-700">
                                                    {new Date(snapshot.timestamp).toLocaleDateString('en-US', {
                                                        year: 'numeric', month: 'long', day: 'numeric'
                                                    })}
                                                </p>
                                                <p className="text-sm text-slate-500">
                                                    {snapshot.weight}kg • BP: {snapshot.systolicBP}/{snapshot.diastolicBP} • HR: {snapshot.heartRate}bpm
                                                </p>
                                            </div>
                                        </div>
                                        <button
                                            onClick={() => onDeleteSnapshot(snapshot.id)}
                                            className="p-2 text-slate-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-colors"
                                        >
                                            <Trash2 className="w-4 h-4" />
                                        </button>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>
            )}
        </motion.div>
    );
}
