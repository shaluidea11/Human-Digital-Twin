import { motion } from 'framer-motion';
import { Activity, Heart, Wind, Droplets } from 'lucide-react';
import { LineChart, Line, ResponsiveContainer, YAxis } from 'recharts';

interface VitalsMonitorProps {
    vitals: {
        heartRate: number;
        bloodPressure: {
            systolic: number;
            diastolic: number;
        };
        temperature: number;
        spO2: number;
        respiratoryRate: number;
    };
}

// Sparkline Component
const Sparkline = ({ data, color }: { data: any[], color: string }) => (
    <div className="h-12 w-24">
        <ResponsiveContainer width="100%" height="100%">
            <LineChart data={data}>
                <YAxis domain={['dataMin - 5', 'dataMax + 5']} hide />
                <Line
                    type="monotone"
                    dataKey="value"
                    stroke={color}
                    strokeWidth={2}
                    dot={false}
                    isAnimationActive={false}
                />
            </LineChart>
        </ResponsiveContainer>
    </div>
);

// Mock history data generator
const generateMockHistory = (baseValue: number, count: number = 20) => {
    return Array.from({ length: count }).map((_, i) => ({
        time: i,
        value: baseValue + (Math.random() * 4 - 2)
    }));
};

export default function VitalsMonitor({ vitals }: VitalsMonitorProps) {
    const metrics = [
        {
            id: 'hr',
            label: 'Heart Rate',
            value: vitals.heartRate,
            unit: 'bpm',
            icon: Heart,
            color: '#ef4444', // Red
            data: generateMockHistory(vitals.heartRate)
        },
        {
            id: 'bp',
            label: 'Blood Pressure',
            value: `${vitals.bloodPressure.systolic}/${vitals.bloodPressure.diastolic}`,
            unit: 'mmHg',
            icon: Activity,
            color: '#8b5cf6', // Violet
            data: generateMockHistory(vitals.bloodPressure.systolic) // Graphing systolic
        },
        {
            id: 'spo2',
            label: 'SpO2',
            value: vitals.spO2,
            unit: '%',
            icon: Droplets,
            color: '#06b6d4', // Cyan
            data: generateMockHistory(vitals.spO2)
        },
        {
            id: 'rr',
            label: 'Resp. Rate',
            value: vitals.respiratoryRate,
            unit: 'br/min',
            icon: Wind,
            color: '#84cc16', // Lime
            data: generateMockHistory(vitals.respiratoryRate)
        }
    ];

    return (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
            {metrics.map((metric, index) => {
                const Icon = metric.icon;

                return (
                    <motion.div
                        key={metric.id}
                        initial={{ opacity: 0, y: 20 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ delay: index * 0.1 }}
                        className="glass-card rounded-2xl p-4 flex flex-col justify-between group h-40"
                    >
                        <div className="flex justify-between items-start">
                            <div className="flex items-center gap-2">
                                <div className={`p-1.5 rounded-lg bg-zinc-950/50 border border-white/5`}>
                                    <Icon className="w-4 h-4" style={{ color: metric.color }} />
                                </div>
                                <span className="text-sm font-medium text-zinc-400">{metric.label}</span>
                            </div>
                            {/* Live Indicator */}
                            <span className="flex h-2 w-2 relative">
                                <span className="animate-ping absolute inline-flex h-full w-full rounded-full opacity-75" style={{ backgroundColor: metric.color }}></span>
                                <span className="relative inline-flex rounded-full h-2 w-2" style={{ backgroundColor: metric.color }}></span>
                            </span>
                        </div>

                        <div className="flex items-end justify-between mt-4">
                            <div>
                                <div className="text-3xl font-bold text-white font-[Outfit] tracking-tight">
                                    {metric.value}
                                    <span className="text-xs text-zinc-500 font-normal ml-1 mb-1 inline-block">{metric.unit}</span>
                                </div>
                            </div>

                            {/* Sparkline Graph */}
                            <Sparkline data={metric.data} color={metric.color} />
                        </div>
                    </motion.div>
                );
            })}
        </div>
    );
}
