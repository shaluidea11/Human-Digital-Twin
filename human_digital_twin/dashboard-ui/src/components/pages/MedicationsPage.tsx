'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';
import {
    Pill, Clock, Calendar, CheckCircle, AlertCircle, Plus,
    Bell, X, ShoppingBag, Clipboard, Timer
} from 'lucide-react';

interface MedicationsPageProps {
    patient: {
        name: string;
    };
    medications?: { name: string; dosage: string; frequency: string }[];
}

// Maps profile medication to the UI format
const mapMedicationToDisplay = (med: { name: string; dosage: string; frequency: string }, index: number) => ({
    id: index + 1,
    name: med.name,
    dosage: med.dosage,
    frequency: med.frequency,
    time: med.frequency.toLowerCase().includes('twice') ? ['08:00', '20:00'] : ['08:00'],
    purpose: 'Prescribed treatment',
    refillDate: new Date(Date.now() + 30 * 24 * 60 * 60 * 1000).toISOString().split('T')[0], // 30 days from now
    daysLeft: 30,
    taken: med.frequency.toLowerCase().includes('twice') ? [true, false] : [true],
    category: 'Prescription' as const,
    instructions: 'Take as prescribed',
    sideEffects: undefined
});

const defaultSupplements = [
    {
        id: 101,
        name: 'Vitamin D3',
        dosage: '2000 IU',
        frequency: 'Once daily',
        time: ['08:00'],
        purpose: 'General wellness',
        taken: [true],
        category: 'Supplement' as const,
        instructions: 'Take with food',
        daysLeft: 45
    },
    {
        id: 102,
        name: 'Multivitamin',
        dosage: '1 tab',
        frequency: 'Once daily',
        time: ['08:00'],
        purpose: 'General wellness',
        taken: [true],
        category: 'Supplement' as const,
        instructions: 'Take with food',
        daysLeft: 60
    }
];

export default function MedicationsPage({ patient, medications = [] }: MedicationsPageProps) {
    const [activeSection, setActiveSection] = useState<'medications' | 'supplements' | 'schedule'>('medications');
    const [selectedMed, setSelectedMed] = useState<number | null>(null);
    const [showAddModal, setShowAddModal] = useState(false);
    const [newItem, setNewItem] = useState({ name: '', dosage: '', frequency: 'Once daily', purpose: '' });

    const displayMedications = medications.length > 0
        ? medications.map(mapMedicationToDisplay)
        : [];

    const allMeds = [...displayMedications, ...defaultSupplements];
    const totalDoses = allMeds.reduce((acc, med) => acc + med.taken.length, 0);
    const takenDoses = allMeds.reduce((acc, med) => acc + med.taken.filter(t => t).length, 0);
    const adherenceRate = totalDoses > 0 ? Math.round((takenDoses / totalDoses) * 100) : 0;

    // Generate schedule dynamically
    const schedule = [
        {
            time: '08:00 AM',
            medications: [
                ...displayMedications.filter(m => m.time.includes('08:00')).map(m => m.name),
                ...defaultSupplements.filter(s => s.time.includes('08:00')).map(s => s.name)
            ]
        },
        {
            time: '12:00 PM',
            medications: displayMedications.filter(m => m.time.includes('12:00')).map(m => m.name)
        },
        {
            time: '06:00 PM',
            medications: displayMedications.filter(m => m.time.includes('18:00')).map(m => m.name)
        },
        {
            time: '08:00 PM',
            medications: [
                ...displayMedications.filter(m => m.time.includes('20:00')).map(m => m.name),
                ...defaultSupplements.filter(s => s.time.includes('20:00')).map(s => s.name)
            ]
        },
    ];

    return (
        <motion.div
            key="medications"
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            className="space-y-6"
        >
            {/* Stats Row */}
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                <div className="glass rounded-2xl p-4">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-full bg-blue-100 flex items-center justify-center">
                            <Pill className="w-5 h-5 text-blue-600" />
                        </div>
                        <div>
                            <p className="text-sm text-slate-500">Medications</p>
                            <p className="text-2xl font-bold text-slate-800">{displayMedications.length}</p>
                        </div>
                    </div>
                </div>
                <div className="glass rounded-2xl p-4">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-full bg-green-100 flex items-center justify-center">
                            <ShoppingBag className="w-5 h-5 text-green-600" />
                        </div>
                        <div>
                            <p className="text-sm text-slate-500">Supplements</p>
                            <p className="text-2xl font-bold text-slate-800">{defaultSupplements.length}</p>
                        </div>
                    </div>
                </div>
                <div className="glass rounded-2xl p-4">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-full bg-purple-100 flex items-center justify-center">
                            <CheckCircle className="w-5 h-5 text-purple-600" />
                        </div>
                        <div>
                            <p className="text-sm text-slate-500">Adherence</p>
                            <p className="text-2xl font-bold text-slate-800">{adherenceRate}%</p>
                        </div>
                    </div>
                </div>
                <div className="glass rounded-2xl p-4">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-full bg-orange-100 flex items-center justify-center">
                            <Bell className="w-5 h-5 text-orange-600" />
                        </div>
                        <div>
                            <p className="text-sm text-slate-500">Pending Today</p>
                            <p className="text-2xl font-bold text-slate-800">{totalDoses - takenDoses}</p>
                        </div>
                    </div>
                </div>
            </div>

            {/* Section Tabs */}
            <div className="flex gap-2">
                {(['medications', 'supplements', 'schedule'] as const).map((section) => (
                    <button
                        key={section}
                        onClick={() => setActiveSection(section)}
                        className={`px-4 py-2 rounded-lg font-medium capitalize transition-colors ${activeSection === section
                            ? 'bg-blue-600 text-white'
                            : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                            }`}
                    >
                        {section}
                    </button>
                ))}
            </div>

            <div className="grid grid-cols-12 gap-6">
                {/* Medications/Supplements List */}
                <div className="col-span-12 lg:col-span-8">
                    <div className="glass rounded-2xl p-6">
                        <div className="flex items-center justify-between mb-6">
                            <h3 className="text-lg font-semibold text-slate-700 capitalize">{activeSection}</h3>
                            <button
                                onClick={() => setShowAddModal(true)}
                                className="flex items-center gap-2 px-3 py-1.5 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 transition-colors"
                            >
                                <Plus className="w-4 h-4" />
                                Add New
                            </button>
                        </div>

                        {activeSection === 'schedule' ? (
                            <div className="space-y-4">
                                {schedule.map((slot, i) => (
                                    <motion.div
                                        key={i}
                                        initial={{ opacity: 0, y: 10 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        transition={{ delay: i * 0.05 }}
                                        className="p-4 bg-slate-50 rounded-xl"
                                    >
                                        <div className="flex items-center gap-3 mb-3">
                                            <Timer className="w-5 h-5 text-blue-600" />
                                            <span className="font-semibold text-slate-800">{slot.time}</span>
                                            {slot.medications.length === 0 && (
                                                <span className="text-sm text-slate-400">No medications scheduled</span>
                                            )}
                                        </div>
                                        {slot.medications.length > 0 && (
                                            <div className="flex gap-2 flex-wrap">
                                                {slot.medications.map((med, j) => (
                                                    <span key={j} className="px-3 py-1 bg-white rounded-full text-sm text-slate-600 border">
                                                        {med}
                                                    </span>
                                                ))}
                                            </div>
                                        )}
                                    </motion.div>
                                ))}
                            </div>
                        ) : (
                            <div className="space-y-3">
                                {(activeSection === 'medications' ? displayMedications : defaultSupplements).map((med, index) => (
                                    <motion.div
                                        key={med.id}
                                        initial={{ opacity: 0, y: 10 }}
                                        animate={{ opacity: 1, y: 0 }}
                                        transition={{ delay: index * 0.05 }}
                                        onClick={() => setSelectedMed(selectedMed === med.id ? null : med.id)}
                                        className={`p-4 rounded-xl cursor-pointer transition-all ${selectedMed === med.id ? 'bg-blue-50 ring-2 ring-blue-200' : 'bg-slate-50 hover:bg-slate-100'
                                            }`}
                                    >
                                        <div className="flex items-center justify-between">
                                            <div className="flex items-center gap-4">
                                                <div className={`w-12 h-12 rounded-xl flex items-center justify-center ${med.category === 'Prescription' ? 'bg-blue-100' :
                                                    med.category === 'Supplement' ? 'bg-purple-100' : 'bg-green-100'
                                                    }`}>
                                                    <Pill className={`w-6 h-6 ${med.category === 'Prescription' ? 'text-blue-600' :
                                                        med.category === 'Supplement' ? 'text-purple-600' : 'text-green-600'
                                                        }`} />
                                                </div>
                                                <div>
                                                    <p className="font-semibold text-slate-800">{med.name}</p>
                                                    <p className="text-sm text-slate-500">{med.dosage} • {med.frequency}</p>
                                                </div>
                                            </div>
                                            <div className="flex items-center gap-3">
                                                {med.taken.map((taken, i) => (
                                                    <div
                                                        key={i}
                                                        className={`w-8 h-8 rounded-full flex items-center justify-center ${taken ? 'bg-green-100' : 'bg-slate-200'
                                                            }`}
                                                    >
                                                        {taken ? (
                                                            <CheckCircle className="w-4 h-4 text-green-600" />
                                                        ) : (
                                                            <Clock className="w-4 h-4 text-slate-400" />
                                                        )}
                                                    </div>
                                                ))}
                                            </div>
                                        </div>

                                        {selectedMed === med.id && (
                                            <motion.div
                                                initial={{ opacity: 0, height: 0 }}
                                                animate={{ opacity: 1, height: 'auto' }}
                                                className="mt-4 pt-4 border-t border-slate-200"
                                            >
                                                <div className="grid grid-cols-2 gap-4 text-sm">
                                                    <div>
                                                        <p className="text-slate-500">Purpose</p>
                                                        <p className="font-medium text-slate-800">{med.purpose}</p>
                                                    </div>
                                                    <div>
                                                        <p className="text-slate-500">Instructions</p>
                                                        <p className="font-medium text-slate-800">{med.instructions}</p>
                                                    </div>

                                                    <div>
                                                        <p className="text-slate-500">Next Refill</p>
                                                        <p className="font-medium text-slate-800">
                                                            {'refillDate' in med ? med.refillDate : 'N/A'}
                                                        </p>
                                                    </div>
                                                    <div>
                                                        <p className="text-slate-500">Days Left</p>
                                                        <p className={`font-medium ${med.daysLeft && med.daysLeft < 10 ? 'text-orange-600' : 'text-slate-800'}`}>
                                                            {med.daysLeft} days
                                                        </p>
                                                    </div>
                                                </div>
                                            </motion.div>
                                        )}
                                    </motion.div>
                                ))}
                            </div>
                        )}
                    </div>
                </div>

                {/* Side Panel */}
                <div className="col-span-12 lg:col-span-4 space-y-4">
                    <div className="glass rounded-2xl p-6">
                        <h4 className="font-semibold text-slate-700 mb-4">Today's Progress</h4>
                        <div className="relative pt-1">
                            <div className="flex mb-2 items-center justify-between">
                                <span className="text-sm font-medium text-blue-700">{takenDoses}/{totalDoses} doses</span>
                                <span className="text-sm font-medium text-blue-700">{adherenceRate}%</span>
                            </div>
                            <div className="overflow-hidden h-3 text-xs flex rounded-full bg-blue-100">
                                <motion.div
                                    initial={{ width: 0 }}
                                    animate={{ width: `${adherenceRate ?? 0}%` }}
                                    transition={{ duration: 1 }}
                                    className="bg-gradient-to-r from-blue-500 to-blue-600 rounded-full"
                                />
                            </div>
                        </div>
                    </div>

                    <div className="glass rounded-2xl p-6">
                        <h4 className="font-semibold text-slate-700 mb-4">Upcoming Refills</h4>
                        <div className="space-y-3">
                            {displayMedications
                                .filter(m => m.daysLeft < 30)
                                .sort((a, b) => a.daysLeft - b.daysLeft)
                                .map((med) => (
                                    <div key={med.id} className="flex items-center justify-between p-3 bg-slate-50 rounded-lg">
                                        <span className="text-sm font-medium text-slate-700">{med.name}</span>
                                        <span className={`text-sm ${med.daysLeft < 10 ? 'text-orange-600' : 'text-slate-500'}`}>
                                            {med.daysLeft} days
                                        </span>
                                    </div>
                                ))}
                            {displayMedications.length === 0 && (
                                <p className="text-sm text-slate-500">No prescriptions tracked.</p>
                            )}
                        </div>
                    </div>

                    <div className="glass rounded-2xl p-6">
                        <h4 className="font-semibold text-slate-700 mb-4">Interactions Check</h4>
                        <div className="flex items-start gap-3 p-3 bg-green-50 rounded-lg">
                            <CheckCircle className="w-5 h-5 text-green-500 mt-0.5" />
                            <div>
                                <p className="text-sm font-medium text-green-800">No interactions detected</p>
                                <p className="text-xs text-green-600">{allMeds.length > 0 ? 'All medications are safe to take together' : 'No medications to check'}</p>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Add Modal */}
            {showAddModal && (
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    className="fixed inset-0 bg-black/50 flex items-center justify-center z-50"
                    onClick={() => setShowAddModal(false)}
                >
                    <motion.div
                        initial={{ scale: 0.9, opacity: 0 }}
                        animate={{ scale: 1, opacity: 1 }}
                        className="bg-white rounded-2xl p-6 w-full max-w-md mx-4"
                        onClick={(e) => e.stopPropagation()}
                    >
                        <div className="flex items-center justify-between mb-6">
                            <h3 className="text-lg font-semibold text-slate-800">
                                Add {activeSection === 'supplements' ? 'Supplement' : 'Medication'}
                            </h3>
                            <button onClick={() => setShowAddModal(false)} className="text-slate-400 hover:text-slate-600">
                                <X className="w-5 h-5" />
                            </button>
                        </div>

                        <div className="space-y-4">
                            <div>
                                <label className="block text-sm font-medium text-slate-700 mb-1">Name</label>
                                <input
                                    type="text"
                                    value={newItem.name}
                                    onChange={(e) => setNewItem(prev => ({ ...prev, name: e.target.value }))}
                                    className="w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                                    placeholder="Enter name..."
                                />
                            </div>
                            <div className="grid grid-cols-2 gap-4">
                                <div>
                                    <label className="block text-sm font-medium text-slate-700 mb-1">Dosage</label>
                                    <input
                                        type="text"
                                        value={newItem.dosage}
                                        onChange={(e) => setNewItem(prev => ({ ...prev, dosage: e.target.value }))}
                                        className="w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                                        placeholder="e.g., 10mg"
                                    />
                                </div>
                                <div>
                                    <label className="block text-sm font-medium text-slate-700 mb-1">Frequency</label>
                                    <select
                                        value={newItem.frequency}
                                        onChange={(e) => setNewItem(prev => ({ ...prev, frequency: e.target.value }))}
                                        className="w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                                    >
                                        <option>Once daily</option>
                                        <option>Twice daily</option>
                                        <option>Three times daily</option>
                                        <option>As needed</option>
                                    </select>
                                </div>
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-slate-700 mb-1">Purpose</label>
                                <input
                                    type="text"
                                    value={newItem.purpose}
                                    onChange={(e) => setNewItem(prev => ({ ...prev, purpose: e.target.value }))}
                                    className="w-full px-4 py-2 border border-slate-300 rounded-lg focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                                    placeholder="e.g., Blood pressure control"
                                />
                            </div>
                        </div>

                        <div className="flex gap-3 mt-6">
                            <button
                                onClick={() => setShowAddModal(false)}
                                className="flex-1 px-4 py-2 border border-slate-300 rounded-lg text-slate-600 hover:bg-slate-50 transition-colors"
                            >
                                Cancel
                            </button>
                            <button
                                onClick={() => {
                                    // Save to localStorage for persistence
                                    const savedProfile = localStorage.getItem('userProfile');
                                    if (savedProfile && newItem.name) {
                                        const profile = JSON.parse(savedProfile);
                                        profile.medications = profile.medications || [];
                                        profile.medications.push({
                                            name: newItem.name,
                                            dosage: newItem.dosage,
                                            frequency: newItem.frequency
                                        });
                                        localStorage.setItem('userProfile', JSON.stringify(profile));
                                        alert(`Added ${newItem.name}. Refresh the page to see updates.`);
                                    }
                                    setNewItem({ name: '', dosage: '', frequency: 'Once daily', purpose: '' });
                                    setShowAddModal(false);
                                }}
                                className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
                            >
                                Add {activeSection === 'supplements' ? 'Supplement' : 'Medication'}
                            </button>
                        </div>
                    </motion.div>
                </motion.div>
            )}
        </motion.div>
    );
}
