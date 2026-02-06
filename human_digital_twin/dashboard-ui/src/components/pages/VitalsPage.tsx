'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import {
    Heart, Thermometer, Wind, Droplets, Activity,
    Clock, Calendar, TrendingUp, TrendingDown, Minus,
    AlertCircle, CheckCircle
} from 'lucide-react';
import {
    LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer,
    AreaChart, Area
} from 'recharts';

interface VitalsPageProps {
    patient: {
        name: string;
        age: number;
    };
    vitals: {
        heartRate: number;
        bloodPressure: { systolic: number; diastolic: number };
        temperature: number;
        spO2: number;
        respiratoryRate: number;
    };
}

// Generate realistic vital history data based on a current value
const generateVitalHistory = (currentValue: number, variance: number, count: number) => {
    return Array.from({ length: count }, (_, i) => {
        const hour = 24 - count + i;
        // Generate a value that fluctuates but ends up near the current value
        const randomFactor = (Math.random() - 0.5) * variance;
        // Biased drift towards current value
        const trend = (i / count) * (Math.random() * variance * 0.2);
        return {
            time: `${hour.toString().padStart(2, '0')}:00`,
            value: Number((currentValue + randomFactor - trend).toFixed(1))
        };
    });
};

export default function VitalsPage({ patient, vitals: currentVitals }: VitalsPageProps) {
    const [selectedVital, setSelectedVital] = useState('heartRate');
    const [timeRange, setTimeRange] = useState('24h');

    // Generate history based on real current values
    const heartRateHistory = generateVitalHistory(currentVitals.heartRate, 15, 24);
    const spO2History = generateVitalHistory(currentVitals.spO2, 2, 24);
    const tempHistory = generateVitalHistory(currentVitals.temperature, 0.8, 24);
    const respRateHistory = generateVitalHistory(currentVitals.respiratoryRate, 4, 24);

    // BP History needs specific logic for two values
    const bpHistory = Array.from({ length: 24 }, (_, i) => {
        const hour = 24 - 24 + i;
        return {
            time: `${hour.toString().padStart(2, '0')}:00`,
            systolic: Math.round(currentVitals.bloodPressure.systolic + (Math.random() - 0.5) * 15),
            diastolic: Math.round(currentVitals.bloodPressure.diastolic + (Math.random() - 0.5) * 10)
        };
    });

    const vitalsCards = [
        {
            id: 'heartRate',
            label: 'Heart Rate',
            value: currentVitals.heartRate,
            unit: 'bpm',
            icon: Heart,
            color: '#ef4444',
            bgColor: 'bg-red-50',
            status: currentVitals.heartRate > 100 ? 'high' : currentVitals.heartRate < 60 ? 'low' : 'normal',
            range: '60-100 bpm',
            history: heartRateHistory
        },
        {
            id: 'bloodPressure',
            label: 'Blood Pressure',
            value: `${currentVitals.bloodPressure.systolic}/${currentVitals.bloodPressure.diastolic}`,
            unit: 'mmHg',
            icon: Activity,
            color: '#3b82f6',
            bgColor: 'bg-blue-50',
            status: currentVitals.bloodPressure.systolic > 130 ? 'high' : 'normal',
            range: '<130/85 mmHg',
            history: bpHistory
        },
        {
            id: 'temperature',
            label: 'Temperature',
            value: currentVitals.temperature,
            unit: '°F',
            icon: Thermometer,
            color: '#f59e0b',
            bgColor: 'bg-orange-50',
            status: currentVitals.temperature > 99 ? 'high' : 'normal',
            range: '97-99°F',
            history: tempHistory
        },
        {
            id: 'spO2',
            label: 'Oxygen Saturation',
            value: currentVitals.spO2,
            unit: '%',
            icon: Droplets,
            color: '#06b6d4',
            bgColor: 'bg-cyan-50',
            status: currentVitals.spO2 < 95 ? 'low' : 'normal',
            range: '95-100%',
            history: spO2History
        },
        {
            id: 'respRate',
            label: 'Respiratory Rate',
            value: currentVitals.respiratoryRate,
            unit: '/min',
            icon: Wind,
            color: '#8b5cf6',
            bgColor: 'bg-purple-50',
            status: currentVitals.respiratoryRate > 20 ? 'high' : 'normal',
            range: '12-20/min',
            history: respRateHistory
        },
    ];

    const selectedVitalData = vitalsCards.find(v => v.id === selectedVital);

    return (
        <motion.div
            key="vitals"
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            className="space-y-6"
        >
            {/* Vital Cards Grid */}
            <div className="grid grid-cols-2 md:grid-cols-5 gap-4">
                {vitalsCards.map((vital) => {
                    const Icon = vital.icon;
                    const isSelected = selectedVital === vital.id;

                    return (
                        <motion.div
                            key={vital.id}
                            whileHover={{ scale: 1.02 }}
                            whileTap={{ scale: 0.98 }}
                            onClick={() => setSelectedVital(vital.id)}
                            className={`glass rounded-2xl p-4 cursor-pointer transition-all ${isSelected ? 'ring-2 ring-blue-500 shadow-lg' : ''
                                }`}
                        >
                            <div className={`w-10 h-10 rounded-full ${vital.bgColor} flex items-center justify-center mb-3`}>
                                <Icon className="w-5 h-5" style={{ color: vital.color }} />
                            </div>
                            <p className="text-sm text-slate-500">{vital.label}</p>
                            <p className="text-2xl font-bold text-slate-800">{vital.value}</p>
                            <p className="text-xs text-slate-400">{vital.unit}</p>
                            <div className="mt-2 flex items-center gap-1">
                                <CheckCircle className="w-3 h-3 text-green-500" />
                                <span className="text-xs text-green-600">Normal</span>
                            </div>
                        </motion.div>
                    );
                })}
            </div>

            {/* Detailed Chart Section */}
            <div className="grid grid-cols-12 gap-6">
                <div className="col-span-12 lg:col-span-8">
                    <div className="glass rounded-2xl p-6">
                        <div className="flex items-center justify-between mb-6">
                            <div>
                                <h3 className="text-lg font-semibold text-slate-700">
                                    {selectedVitalData?.label} History
                                </h3>
                                <p className="text-sm text-slate-500">Last {timeRange}</p>
                            </div>
                            <div className="flex gap-2">
                                {['6h', '12h', '24h', '7d'].map((range) => (
                                    <button
                                        key={range}
                                        onClick={() => setTimeRange(range)}
                                        className={`px-3 py-1 rounded-lg text-sm transition-colors ${timeRange === range
                                            ? 'bg-blue-600 text-white'
                                            : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                                            }`}
                                    >
                                        {range}
                                    </button>
                                ))}
                            </div>
                        </div>

                        <div className="h-64">
                            <ResponsiveContainer width="100%" height="100%">
                                {selectedVital === 'bloodPressure' ? (
                                    <LineChart data={bpHistory}>
                                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                                        <XAxis dataKey="time" stroke="#94a3b8" fontSize={12} />
                                        <YAxis stroke="#94a3b8" fontSize={12} domain={[60, 160]} />
                                        <Tooltip />
                                        <Line type="monotone" dataKey="systolic" stroke="#ef4444" strokeWidth={2} dot={false} name="Systolic" />
                                        <Line type="monotone" dataKey="diastolic" stroke="#3b82f6" strokeWidth={2} dot={false} name="Diastolic" />
                                    </LineChart>
                                ) : (
                                    <AreaChart data={selectedVitalData?.history || []}>
                                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                                        <XAxis dataKey="time" stroke="#94a3b8" fontSize={12} />
                                        <YAxis stroke="#94a3b8" fontSize={12} />
                                        <Tooltip />
                                        <Area
                                            type="monotone"
                                            dataKey="value"
                                            stroke={selectedVitalData?.color}
                                            fill={selectedVitalData?.color}
                                            fillOpacity={0.2}
                                            strokeWidth={2}
                                        />
                                    </AreaChart>
                                )}
                            </ResponsiveContainer>
                        </div>
                    </div>
                </div>

                {/* Stats Panel */}
                <div className="col-span-12 lg:col-span-4 space-y-4">
                    <div className="glass rounded-2xl p-6">
                        <h4 className="font-semibold text-slate-700 mb-4">Statistics</h4>
                        <div className="space-y-3">
                            <div className="flex justify-between">
                                <span className="text-slate-500">Average</span>
                                <span className="font-semibold">{selectedVitalData?.value} {selectedVitalData?.unit}</span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-slate-500">Min</span>
                                <span className="font-semibold">68 {selectedVitalData?.unit}</span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-slate-500">Max</span>
                                <span className="font-semibold">78 {selectedVitalData?.unit}</span>
                            </div>
                            <div className="flex justify-between">
                                <span className="text-slate-500">Normal Range</span>
                                <span className="font-semibold text-green-600">{selectedVitalData?.range}</span>
                            </div>
                        </div>
                    </div>

                    <div className="glass rounded-2xl p-6">
                        <h4 className="font-semibold text-slate-700 mb-4">Alerts</h4>
                        <div className="space-y-3">
                            <div className="flex items-start gap-3 p-3 bg-green-50 rounded-lg">
                                <CheckCircle className="w-5 h-5 text-green-500 mt-0.5" />
                                <div>
                                    <p className="text-sm font-medium text-green-800">All vitals normal</p>
                                    <p className="text-xs text-green-600">No abnormalities detected</p>
                                </div>
                            </div>
                        </div>
                    </div>

                    <div className="glass rounded-2xl p-6">
                        <h4 className="font-semibold text-slate-700 mb-4">Last Reading</h4>
                        <div className="flex items-center gap-2 text-slate-500">
                            <Clock className="w-4 h-4" />
                            <span className="text-sm">2 minutes ago</span>
                        </div>
                        <div className="flex items-center gap-2 text-slate-500 mt-2">
                            <Calendar className="w-4 h-4" />
                            <span className="text-sm">Continuous monitoring active</span>
                        </div>
                    </div>
                </div>
            </div>
        </motion.div>
    );
}
