import { motion } from 'framer-motion';
import { Apple, Droplets, Flame } from 'lucide-react';
import { BarChart, Bar, ResponsiveContainer, Tooltip } from 'recharts';

interface NutritionPanelProps {
    calories: { current: number; target: number };
    waterIntake: { current: number; target: number };
    macros: {
        protein: { current: number; target: number };
        carbs: { current: number; target: number };
        fats: { current: number; target: number };
    };
    weeklyData: any[];
}

const MacroRing = ({ label, current, target, color }: { label: string, current: number, target: number, color: string }) => {
    const percentage = Math.min((current / target) * 100, 100);
    const circumference = 2 * Math.PI * 24;
    const strokeDashoffset = circumference - (percentage / 100) * circumference;

    return (
        <div className="flex flex-col items-center gap-2">
            <div className="relative w-16 h-16 flex items-center justify-center">
                <svg className="w-full h-full transform -rotate-90">
                    <circle cx="32" cy="32" r="24" stroke="#1f2937" strokeWidth="4" fill="transparent" />
                    <motion.circle
                        initial={{ strokeDashoffset: circumference }}
                        animate={{ strokeDashoffset }}
                        transition={{ duration: 1, ease: "easeOut" }}
                        cx="32" cy="32" r="24" stroke={color} strokeWidth="4" fill="transparent"
                        strokeDasharray={circumference} strokeLinecap="round"
                    />
                </svg>
                <div className="absolute inset-0 flex items-center justify-center text-xs font-bold text-white">
                    {Math.round(percentage)}%
                </div>
            </div>
            <div className="text-center">
                <p className="text-xs font-medium text-zinc-400">{label}</p>
                <p className="text-[10px] text-zinc-500">{current}/{target}g</p>
            </div>
        </div>
    );
};

export default function NutritionPanel({ calories, waterIntake, macros, weeklyData }: NutritionPanelProps) {
    return (
        <div className="grid grid-cols-1 md:grid-cols-12 gap-6">
            {/* Main Calories Card */}
            <motion.div
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                className="md:col-span-4 glass-premium rounded-3xl p-6 relative overflow-hidden"
            >
                <div className="flex justify-between items-start mb-6">
                    <div>
                        <h3 className="text-zinc-400 text-sm font-medium uppercase tracking-wider">Daily Fuel</h3>
                        <p className="text-[10px] text-zinc-500 mt-1">Net Calories</p>
                    </div>
                    <div className="p-2 rounded-xl bg-orange-500/10 border border-orange-500/20">
                        <Flame className="w-5 h-5 text-orange-500" />
                    </div>
                </div>

                <div className="mb-6">
                    <div className="flex items-baseline gap-2">
                        <span className="text-4xl font-bold text-white font-[Outfit]">{calories.current}</span>
                        <span className="text-sm text-zinc-400">/ {calories.target} kcal</span>
                    </div>
                    <div className="w-full h-2 bg-zinc-800 rounded-full mt-4 overflow-hidden">
                        <motion.div
                            initial={{ width: 0 }}
                            animate={{ width: `${(calories.current / calories.target) * 100}%` }}
                            className="h-full bg-gradient-to-r from-orange-500 to-red-500"
                        />
                    </div>
                </div>

                <div className="grid grid-cols-2 gap-4 pt-6 border-t border-white/5">
                    <div>
                        <p className="text-xs text-zinc-500 mb-1">Burned</p>
                        <p className="text-lg font-bold text-white">480 <span className="text-[10px] font-normal text-zinc-500">kcal</span></p>
                    </div>
                    <div>
                        <p className="text-xs text-zinc-500 mb-1">Remaining</p>
                        <p className="text-lg font-bold text-zinc-300">{calories.target - calories.current} <span className="text-[10px] font-normal text-zinc-500">kcal</span></p>
                    </div>
                </div>
            </motion.div>

            {/* Macros Breakdown */}
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.1 }}
                className="md:col-span-5 glass-card rounded-3xl p-6"
            >
                <div className="flex justify-between items-start mb-6">
                    <h3 className="text-zinc-400 text-sm font-medium uppercase tracking-wider">Macros</h3>
                    <Apple className="w-5 h-5 text-green-500" />
                </div>

                <div className="flex justify-between items-center px-4">
                    <MacroRing label="Protein" current={macros.protein.current} target={macros.protein.target} color="#4ade80" />
                    <MacroRing label="Carbs" current={macros.carbs.current} target={macros.carbs.target} color="#60a5fa" />
                    <MacroRing label="Fats" current={macros.fats.current} target={macros.fats.target} color="#f472b6" />
                </div>
            </motion.div>

            {/* Hydration / Weekly */}
            <motion.div
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: 0.2 }}
                className="md:col-span-3 glass-card rounded-3xl p-6 flex flex-col justify-between"
            >
                <div className="flex justify-between items-start">
                    <div>
                        <h3 className="text-zinc-400 text-sm font-medium uppercase tracking-wider">Hydration</h3>
                        <p className="text-2xl font-bold text-white mt-1 font-[Outfit]">{waterIntake.current}L <span className="text-xs font-normal text-zinc-500">/ {waterIntake.target}L</span></p>
                    </div>
                    <Droplets className="w-5 h-5 text-cyan-400" />
                </div>

                <div className="h-32 mt-4">
                    <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={weeklyData}>
                            <Tooltip
                                cursor={{ fill: 'rgba(255,255,255,0.05)' }}
                                contentStyle={{ backgroundColor: '#18181b', border: '1px solid #27272a', borderRadius: '8px' }}
                            />
                            <Bar dataKey="water" fill="#06b6d4" radius={[4, 4, 0, 0]} />
                        </BarChart>
                    </ResponsiveContainer>
                </div>
            </motion.div>
        </div>
    );
}
