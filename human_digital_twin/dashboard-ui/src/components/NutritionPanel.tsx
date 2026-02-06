'use client';

import { motion } from 'framer-motion';
import { Apple, Droplets, Flame, Beef, Salad, TrendingUp } from 'lucide-react';
import {
    PieChart, Pie, Cell, ResponsiveContainer,
    BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip
} from 'recharts';

interface Nutrient {
    name: string;
    current: number;
    target: number;
    unit: string;
    percentage: number;
}

interface NutritionPanelProps {
    calories?: number;
    calorieTarget?: number;
    macros?: { name: string; value: number; color: string }[];
    weeklyData?: { day: string; calories: number; target: number }[];
    nutrients?: Nutrient[];
    waterIntake?: number;
}

export default function NutritionPanel({
    calories = 1850,
    calorieTarget = 2000,
    macros = [
        { name: 'Protein', value: 25, color: '#f43f5e' },
        { name: 'Carbs', value: 50, color: '#84cc16' },
        { name: 'Fat', value: 25, color: '#f97316' },
    ],
    weeklyData = [],
    nutrients = [],
    waterIntake = 6
}: NutritionPanelProps) {
    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-zinc-900/80 backdrop-blur-xl border border-zinc-800 rounded-3xl p-6 h-full"
        >
            <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-lime-500 to-emerald-500 flex items-center justify-center shadow-lg shadow-lime-500/20">
                        <Apple className="w-5 h-5 text-black" />
                    </div>
                    <div>
                        <h3 className="text-lg font-semibold text-white">Nutrition Overview</h3>
                        <p className="text-sm text-zinc-500">Today's intake</p>
                    </div>
                </div>
                <button className="text-sm text-lime-400 hover:text-lime-300 font-medium transition-colors">
                    Meal Plan →
                </button>
            </div>

            <div className="grid grid-cols-12 gap-6">
                {/* Calories Today */}
                <div className="col-span-4">
                    <div className="text-center p-4 bg-orange-500/10 border border-orange-500/20 rounded-xl">
                        <Flame className="w-8 h-8 text-orange-400 mx-auto mb-2" />
                        <p className="text-3xl font-bold text-white">1,850</p>
                        <p className="text-sm text-zinc-500">/ 2,000 kcal</p>
                        <div className="mt-2 h-2 bg-zinc-800 rounded-full overflow-hidden">
                            <div className="h-full w-[92%] bg-gradient-to-r from-orange-400 to-amber-500 rounded-full" />
                        </div>
                    </div>
                </div>

                {/* Macros Pie Chart */}
                <div className="col-span-4">
                    <div className="h-32">
                        <ResponsiveContainer width="100%" height="100%">
                            <PieChart>
                                <Pie
                                    data={macros}
                                    cx="50%"
                                    cy="50%"
                                    innerRadius={30}
                                    outerRadius={50}
                                    paddingAngle={5}
                                    dataKey="value"
                                >
                                    {macros.map((entry, index) => (
                                        <Cell key={`cell-${index}`} fill={entry.color} />
                                    ))}
                                </Pie>
                            </PieChart>
                        </ResponsiveContainer>
                    </div>
                    <div className="flex justify-center gap-4 text-xs">
                        {macros.map((macro) => (
                            <div key={macro.name} className="flex items-center gap-1">
                                <span className="w-2 h-2 rounded-full" style={{ backgroundColor: macro.color }} />
                                <span className="text-zinc-400">{macro.name}</span>
                            </div>
                        ))}
                    </div>
                </div>

                {/* Water Intake */}
                <div className="col-span-4">
                    <div className="text-center p-4 bg-cyan-500/10 border border-cyan-500/20 rounded-xl">
                        <Droplets className="w-8 h-8 text-cyan-400 mx-auto mb-2" />
                        <p className="text-3xl font-bold text-white">6</p>
                        <p className="text-sm text-zinc-500">/ 8 glasses</p>
                        <div className="mt-2 flex justify-center gap-1">
                            {[...Array(8)].map((_, i) => (
                                <div
                                    key={i}
                                    className={`w-3 h-3 rounded-full ${i < 6 ? 'bg-cyan-500' : 'bg-zinc-700'}`}
                                />
                            ))}
                        </div>
                    </div>
                </div>

                {/* Weekly Calories Chart */}
                <div className="col-span-7">
                    <h4 className="font-medium text-white mb-3">Weekly Calorie Trend</h4>
                    <div className="h-40">
                        <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={weeklyData}>
                                <CartesianGrid strokeDasharray="3 3" stroke="#27272a" />
                                <XAxis dataKey="day" tick={{ fontSize: 12, fill: '#71717a' }} stroke="#3f3f46" />
                                <YAxis tick={{ fontSize: 12, fill: '#71717a' }} stroke="#3f3f46" />
                                <Tooltip
                                    contentStyle={{
                                        backgroundColor: '#18181b',
                                        border: '1px solid #3f3f46',
                                        borderRadius: '8px',
                                        color: '#fff'
                                    }}
                                />
                                <Bar dataKey="calories" fill="#84cc16" radius={[4, 4, 0, 0]} />
                            </BarChart>
                        </ResponsiveContainer>
                    </div>
                </div>

                {/* Nutrient Tracking */}
                <div className="col-span-5">
                    <h4 className="font-medium text-white mb-3">Key Nutrients</h4>
                    <div className="space-y-3">
                        {nutrients.map((nutrient) => (
                            <div key={nutrient.name}>
                                <div className="flex justify-between text-sm mb-1">
                                    <span className="text-zinc-400">{nutrient.name}</span>
                                    <span className="text-zinc-500">
                                        {nutrient.current}/{nutrient.target} {nutrient.unit}
                                    </span>
                                </div>
                                <div className="h-2 bg-zinc-800 rounded-full overflow-hidden">
                                    <motion.div
                                        className={`h-full rounded-full ${nutrient.percentage >= 80 ? 'bg-lime-500' :
                                            nutrient.percentage >= 50 ? 'bg-amber-500' : 'bg-rose-500'
                                            }`}
                                        initial={{ width: 0 }}
                                        animate={{ width: `${nutrient.percentage ?? 0}%` }}
                                        transition={{ duration: 1 }}
                                    />
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            </div>
        </motion.div>
    );
}
