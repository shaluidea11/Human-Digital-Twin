'use client';

import { useState, useMemo } from 'react';
import { motion } from 'framer-motion';
import {
    Apple, Droplets, Flame, Beef, Wheat, Salad,
    Plus, Search, TrendingUp, Target, Calendar, ChevronRight
} from 'lucide-react';
import {
    PieChart, Pie, Cell, ResponsiveContainer,
    BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip
} from 'recharts';

interface NutritionPageProps {
    patient: {
        name: string;
        age: number;
        gender: string;
        height: number;
        weight: number;
    };
    nutritionData?: {
        calories: number;
        waterIntake: number;
        macros: { name: string; value: number; color: string }[];
        weeklyData: { day: string; calories: number; target: number }[];
    };
}

export default function NutritionPage({ patient, nutritionData }: NutritionPageProps) {
    const [activeTab, setActiveTab] = useState<'today' | 'weekly' | 'goals'>('today');
    const [searchFood, setSearchFood] = useState('');

    // Calculate BMR and TDEE (Total Daily Energy Expenditure)
    const targets = useMemo(() => {
        // Mifflin-St Jeor Equation
        const weightKg = patient.weight;
        const heightCm = patient.height;
        const age = patient.age;

        let bmr = (10 * weightKg) + (6.25 * heightCm) - (5 * age);
        if (patient.gender.toLowerCase() === 'male') {
            bmr += 5;
        } else {
            bmr -= 161;
        }

        // Assuming 'Sedentary' for baseline, factor 1.2
        const tdee = Math.round(bmr * 1.2);

        return {
            calories: tdee,
            protein: Math.round(weightKg * 1.6), // 1.6g per kg
            carbs: Math.round((tdee * 0.45) / 4), // 45% of calories
            fat: Math.round((tdee * 0.25) / 9),   // 25% of calories
            fiber: 30, // General recommendation
            water: 8   // Consumption in glasses
        };
    }, [patient]);

    const dailyNutrition = {
        calories: { consumed: nutritionData?.calories || 0, target: targets.calories, unit: 'kcal' },
        protein: { consumed: nutritionData?.macros.find(m => m.name === 'Protein')?.value ? Math.round((nutritionData.calories * 0.3) / 4) : 0, target: targets.protein, unit: 'g' }, // Estimate grams from cal %
        carbs: { consumed: nutritionData?.macros.find(m => m.name === 'Carbs')?.value ? Math.round((nutritionData.calories * 0.45) / 4) : 0, target: targets.carbs, unit: 'g' },
        fat: { consumed: nutritionData?.macros.find(m => m.name === 'Fat')?.value ? Math.round((nutritionData.calories * 0.25) / 9) : 0, target: targets.fat, unit: 'g' },
        fiber: { consumed: 12, target: targets.fiber, unit: 'g' }, // Mock value
        water: { consumed: nutritionData?.waterIntake || 2, target: targets.water, unit: 'glasses' },
    };

    const macroData = nutritionData?.macros || [
        { name: 'Protein', value: 0, color: '#ef4444' },
        { name: 'Carbs', value: 0, color: '#3b82f6' },
        { name: 'Fat', value: 0, color: '#f59e0b' },
    ];

    const weeklyCalories = nutritionData?.weeklyData || [
        { day: 'Mon', calories: 0, target: targets.calories },
        { day: 'Tue', calories: 0, target: targets.calories },
        { day: 'Wed', calories: 0, target: targets.calories },
        { day: 'Thu', calories: 0, target: targets.calories },
        { day: 'Fri', calories: 0, target: targets.calories },
        { day: 'Sat', calories: 0, target: targets.calories },
        { day: 'Sun', calories: 0, target: targets.calories },
    ];

    const meals: any[] = []; // Empty meals for clean state

    const suggestions = [
        { food: 'Spinach Salad', reason: 'Rich in iron and vitamin K', calories: 45 },
        { food: 'Greek Yogurt', reason: 'High protein, probiotics', calories: 120 },
        { food: 'Salmon', reason: 'Omega-3 for heart health', calories: 280 },
        { food: 'Quinoa Bowl', reason: 'Complete protein source', calories: 220 },
    ];

    return (
        <motion.div
            key="nutrition"
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            className="space-y-6"
        >
            {/* Quick Stats */}
            <div className="grid grid-cols-2 md:grid-cols-6 gap-4">
                {Object.entries(dailyNutrition).map(([key, value]) => {
                    const icons: Record<string, any> = {
                        calories: Flame,
                        protein: Beef,
                        carbs: Wheat,
                        fat: Apple,
                        fiber: Salad,
                        water: Droplets,
                    };
                    const colors: Record<string, string> = {
                        calories: 'bg-orange-100 text-orange-600',
                        protein: 'bg-red-100 text-red-600',
                        carbs: 'bg-blue-100 text-blue-600',
                        fat: 'bg-yellow-100 text-yellow-600',
                        fiber: 'bg-green-100 text-green-600',
                        water: 'bg-cyan-100 text-cyan-600',
                    };
                    const Icon = icons[key];
                    const progress = value.target > 0 ? (value.consumed / value.target) * 100 : 0;

                    return (
                        <motion.div
                            key={key}
                            whileHover={{ scale: 1.02 }}
                            className="glass rounded-2xl p-4"
                        >
                            <div className={`w-8 h-8 rounded-lg ${colors[key]?.split(' ')[0]} flex items-center justify-center mb-2`}>
                                <Icon className={`w-4 h-4 ${colors[key]?.split(' ')[1]}`} />
                            </div>
                            <p className="text-xs text-slate-500 capitalize">{key}</p>
                            <p className="text-lg font-bold text-slate-800">{value.consumed}</p>
                            <p className="text-xs text-slate-400">of {value.target} {value.unit}</p>
                            <div className="mt-2 h-1.5 bg-slate-200 rounded-full overflow-hidden">
                                <motion.div
                                    initial={{ width: 0 }}
                                    animate={{ width: `${Math.min(progress ?? 0, 100)}%` }}
                                    className={`h-full rounded-full ${(progress ?? 0) > 100 ? 'bg-red-500' : 'bg-green-500'}`}
                                />
                            </div>
                        </motion.div>
                    );
                })}
            </div>

            {/* Tabs */}
            <div className="flex gap-2">
                {(['today', 'weekly', 'goals'] as const).map((tab) => (
                    <button
                        key={tab}
                        onClick={() => setActiveTab(tab)}
                        className={`px-4 py-2 rounded-lg font-medium capitalize transition-colors ${activeTab === tab
                            ? 'bg-blue-600 text-white'
                            : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                            }`}
                    >
                        {tab}
                    </button>
                ))}
            </div>

            <div className="grid grid-cols-12 gap-6">
                {/* Main Content */}
                <div className="col-span-12 lg:col-span-8">
                    {activeTab === 'today' && (
                        <div className="glass rounded-2xl p-6">
                            <div className="flex items-center justify-between mb-6">
                                <h3 className="text-lg font-semibold text-slate-700">Today's Meals</h3>
                                <button className="flex items-center gap-2 px-3 py-1.5 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 transition-colors">
                                    <Plus className="w-4 h-4" />
                                    Log Meal
                                </button>
                            </div>

                            {/* Food Search */}
                            <div className="relative mb-6">
                                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                                <input
                                    type="text"
                                    placeholder="Search for food..."
                                    value={searchFood}
                                    onChange={(e) => setSearchFood(e.target.value)}
                                    className="w-full pl-10 pr-4 py-3 bg-slate-50 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                />
                            </div>

                            {/* Meal Timeline */}
                            <div className="space-y-4">
                                {meals.length === 0 ? (
                                    <div className="text-center py-8 text-slate-500">
                                        No meals logged today. Start by logging your breakfast!
                                    </div>
                                ) : (
                                    meals.map((meal, index) => (
                                        <motion.div
                                            key={meal.id}
                                            initial={{ opacity: 0, y: 10 }}
                                            animate={{ opacity: 1, y: 0 }}
                                            transition={{ delay: index * 0.05 }}
                                            className="p-4 bg-slate-50 rounded-xl hover:bg-slate-100 transition-colors cursor-pointer"
                                        >
                                            <div className="flex items-center justify-between mb-2">
                                                <div className="flex items-center gap-3">
                                                    <span className="text-sm text-slate-500">{meal.time}</span>
                                                    <span className="font-semibold text-slate-800">{meal.name}</span>
                                                </div>
                                                <span className="text-sm font-medium text-orange-600">{meal.calories} kcal</span>
                                            </div>
                                            <div className="flex flex-wrap gap-2 mb-3">
                                                {meal.items.map((item: string, i: number) => (
                                                    <span key={i} className="px-2 py-1 bg-white rounded-full text-xs text-slate-600 border">
                                                        {item}
                                                    </span>
                                                ))}
                                            </div>
                                            <div className="flex gap-4 text-xs text-slate-500">
                                                <span>P: {meal.macros.protein}g</span>
                                                <span>C: {meal.macros.carbs}g</span>
                                                <span>F: {meal.macros.fat}g</span>
                                            </div>
                                        </motion.div>
                                    ))
                                )}
                            </div>
                        </div>
                    )}

                    {activeTab === 'weekly' && (
                        <div className="glass rounded-2xl p-6">
                            <h3 className="text-lg font-semibold text-slate-700 mb-6">Weekly Calorie Intake</h3>
                            <div className="h-72">
                                <ResponsiveContainer width="100%" height="100%">
                                    <BarChart data={weeklyCalories}>
                                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                                        <XAxis dataKey="day" stroke="#94a3b8" fontSize={12} />
                                        <YAxis stroke="#94a3b8" fontSize={12} />
                                        <Tooltip />
                                        <Bar dataKey="calories" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                                        <Bar dataKey="target" fill="#e2e8f0" radius={[4, 4, 0, 0]} />
                                    </BarChart>
                                </ResponsiveContainer>
                            </div>
                        </div>
                    )}

                    {activeTab === 'goals' && (
                        <div className="glass rounded-2xl p-6">
                            <h3 className="text-lg font-semibold text-slate-700 mb-6">Nutrition Goals</h3>
                            <div className="space-y-4">
                                {[
                                    { label: 'Daily Calories', current: targets.calories, progress: 0 },
                                    { label: 'Protein Target', current: targets.protein, progress: 0 },
                                    { label: 'Water Intake', current: targets.water, progress: 25 },
                                    { label: 'Fiber Intake', current: targets.fiber, progress: 0 },
                                ].map((goal, i) => (
                                    <div key={i} className="p-4 bg-slate-50 rounded-xl">
                                        <div className="flex justify-between mb-2">
                                            <span className="font-medium text-slate-700">{goal.label}</span>
                                            <span className="text-sm text-slate-500">{goal.progress}% achieved</span>
                                        </div>
                                        <div className="h-2 bg-slate-200 rounded-full overflow-hidden">
                                            <motion.div
                                                initial={{ width: 0 }}
                                                animate={{ width: `${goal.progress ?? 0}%` }}
                                                className="h-full bg-blue-500 rounded-full"
                                            />
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </div>

                {/* Side Panel */}
                <div className="col-span-12 lg:col-span-4 space-y-4">
                    {/* Macros Pie */}
                    <div className="glass rounded-2xl p-6">
                        <h4 className="font-semibold text-slate-700 mb-4">Macro Balance</h4>
                        <div className="h-48">
                            <ResponsiveContainer width="100%" height="100%">
                                <PieChart>
                                    <Pie
                                        data={macroData}
                                        cx="50%"
                                        cy="50%"
                                        innerRadius={50}
                                        outerRadius={70}
                                        dataKey="value"
                                    >
                                        <Cell fill="#e2e8f0" />
                                    </Pie>
                                    <Tooltip />
                                </PieChart>
                            </ResponsiveContainer>
                        </div>
                        <div className="flex justify-center gap-4 mt-2">
                            {macroData.map((macro) => (
                                <div key={macro.name} className="flex items-center gap-2">
                                    <div className="w-3 h-3 rounded-full" style={{ backgroundColor: macro.color }} />
                                    <span className="text-sm text-slate-600">{macro.name}</span>
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* AI Suggestions */}
                    <div className="glass rounded-2xl p-6">
                        <h4 className="font-semibold text-slate-700 mb-4">Suggested Foods</h4>
                        <div className="space-y-3">
                            {suggestions.map((item, i) => (
                                <div key={i} className="flex items-center justify-between p-3 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors cursor-pointer">
                                    <div>
                                        <p className="font-medium text-slate-700">{item.food}</p>
                                        <p className="text-xs text-slate-500">{item.reason}</p>
                                    </div>
                                    <ChevronRight className="w-4 h-4 text-slate-400" />
                                </div>
                            ))}
                        </div>
                    </div>

                    {/* Water Tracker */}
                    <div className="glass rounded-2xl p-6">
                        <h4 className="font-semibold text-slate-700 mb-4">Water Intake</h4>
                        <div className="flex gap-2 flex-wrap">
                            {Array.from({ length: 8 }).map((_, i) => (
                                <motion.div
                                    key={i}
                                    whileHover={{ scale: 1.1 }}
                                    className={`w-10 h-10 rounded-full flex items-center justify-center cursor-pointer ${i < 2 ? 'bg-cyan-500' : 'bg-slate-200'
                                        }`}
                                >
                                    <Droplets className={`w-5 h-5 ${i < 2 ? 'text-white' : 'text-slate-400'}`} />
                                </motion.div>
                            ))}
                        </div>
                        <p className="text-center mt-4 text-sm text-slate-500">2 of 8 glasses completed</p>
                    </div>
                </div>
            </div>
        </motion.div>
    );
}
