'use client';

import { motion } from 'framer-motion';
import { Pill, Clock, Calendar, CheckCircle, AlertCircle, Plus } from 'lucide-react';

interface Medication {
    name: string;
    dosage: string;
    frequency: string;
    nextDose: string;
    taken: boolean;
}

interface MedicationTrackerProps {
    medications?: Medication[];
}

export default function MedicationTracker({ medications = [] }: MedicationTrackerProps) {
    const takenCount = medications.filter(m => m.taken).length;

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-zinc-900/80 backdrop-blur-xl border border-zinc-800 rounded-3xl p-6 h-full"
        >
            <div className="flex items-center justify-between mb-6">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-emerald-500 to-teal-500 flex items-center justify-center shadow-lg shadow-emerald-500/20">
                        <Pill className="w-5 h-5 text-white" />
                    </div>
                    <div>
                        <h3 className="text-lg font-semibold text-white">Medications</h3>
                        <p className="text-sm text-zinc-500">{takenCount}/{medications.length} taken today</p>
                    </div>
                </div>
            </div>

            {/* Progress Bar */}
            <div className="mb-6">
                <div className="h-2 bg-zinc-800 rounded-full overflow-hidden">
                    <motion.div
                        className="h-full bg-gradient-to-r from-emerald-500 to-teal-500"
                        initial={{ width: 0 }}
                        animate={{ width: `${medications.length > 0 ? (takenCount / medications.length) * 100 : 0}%` }}
                        transition={{ duration: 1 }}
                    />
                </div>
            </div>

            {/* Medication List */}
            <div className="space-y-3">
                {medications.map((med, index) => (
                    <motion.div
                        key={med.name}
                        initial={{ opacity: 0, x: -20 }}
                        animate={{ opacity: 1, x: 0 }}
                        transition={{ delay: index * 0.1 }}
                        className={`p-3 rounded-xl border ${med.taken
                            ? 'bg-emerald-500/10 border-emerald-500/20'
                            : 'bg-zinc-800/50 border-zinc-700/50'
                            }`}
                    >
                        <div className="flex items-center justify-between">
                            <div className="flex items-center gap-3">
                                {med.taken ? (
                                    <CheckCircle className="w-5 h-5 text-emerald-400" />
                                ) : (
                                    <AlertCircle className="w-5 h-5 text-amber-400" />
                                )}
                                <div>
                                    <p className="font-medium text-white">{med.name}</p>
                                    <p className="text-xs text-zinc-500">{med.dosage} • {med.frequency}</p>
                                </div>
                            </div>
                            <div className="text-right">
                                <div className="flex items-center gap-1 text-xs text-zinc-500">
                                    <Clock className="w-3 h-3" />
                                    {med.nextDose}
                                </div>
                            </div>
                        </div>
                    </motion.div>
                ))}
            </div>

            {/* Add Reminder Button */}
            <motion.button
                whileHover={{ scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                className="w-full mt-4 py-3 border-2 border-dashed border-zinc-700 rounded-xl text-zinc-500 hover:border-lime-500/50 hover:text-lime-400 transition-colors flex items-center justify-center gap-2"
            >
                <Plus className="w-4 h-4" />
                Add Medication
            </motion.button>
        </motion.div>
    );
}
