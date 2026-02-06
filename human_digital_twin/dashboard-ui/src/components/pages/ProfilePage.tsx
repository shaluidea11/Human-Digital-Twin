'use client';

import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
    User, Heart, Pill, Activity, ChevronRight, ChevronLeft,
    Check, AlertCircle, Scale, Ruler, Calendar, Droplets
} from 'lucide-react';

interface UserProfile {
    // Personal Info
    firstName: string;
    lastName: string;
    dateOfBirth: string;
    gender: string;
    height: number;
    weight: number;
    bloodType: string;

    // Health Metrics
    systolicBP: number;
    diastolicBP: number;
    heartRate: number;
    fastingGlucose: number;
    hba1c: number;
    cholesterol: number;
    hdl: number;
    ldl: number;

    // Lifestyle
    smokingStatus: string;
    alcoholConsumption: string;
    exerciseFrequency: string;
    dietType: string;
    sleepHours: number;
    stressLevel: string;

    // Medical History
    conditions: string[];
    allergies: string[];
    familyHistory: string[];
    medications: { name: string; dosage: string; frequency: string }[];
}

const defaultProfile: UserProfile = {
    firstName: '',
    lastName: '',
    dateOfBirth: '',
    gender: '',
    height: 170,
    weight: 70,
    bloodType: '',
    systolicBP: 120,
    diastolicBP: 80,
    heartRate: 72,
    fastingGlucose: 95,
    hba1c: 5.5,
    cholesterol: 180,
    hdl: 55,
    ldl: 100,
    smokingStatus: 'never',
    alcoholConsumption: 'none',
    exerciseFrequency: 'moderate',
    dietType: 'balanced',
    sleepHours: 7,
    stressLevel: 'moderate',
    conditions: [],
    allergies: [],
    familyHistory: [],
    medications: []
};

const steps = [
    { id: 1, title: 'Personal Info', icon: User, description: 'Basic information about you' },
    { id: 2, title: 'Health Metrics', icon: Heart, description: 'Your current vital signs' },
    { id: 3, title: 'Lifestyle', icon: Activity, description: 'Daily habits and routines' },
    { id: 4, title: 'Medical History', icon: Pill, description: 'Conditions and medications' }
];

const conditionOptions = [
    'Diabetes Type 1', 'Diabetes Type 2', 'Hypertension', 'Heart Disease',
    'Asthma', 'COPD', 'Arthritis', 'Thyroid Disorder', 'Kidney Disease',
    'Liver Disease', 'Cancer', 'Depression', 'Anxiety', 'None'
];

const familyHistoryOptions = [
    'Diabetes', 'Heart Disease', 'High Blood Pressure', 'Cancer',
    'Stroke', 'Alzheimer\'s', 'Mental Health', 'Obesity', 'None'
];

interface ProfilePageProps {
    saveSnapshot?: (data: any) => void;
}

export default function ProfilePage({ saveSnapshot }: ProfilePageProps) {
    const [currentStep, setCurrentStep] = useState(1);
    const [profile, setProfile] = useState<UserProfile>(defaultProfile);
    const [isSubmitting, setIsSubmitting] = useState(false);

    // Load saved profile on mount
    useEffect(() => {
        const saved = localStorage.getItem('userProfile');
        if (saved) {
            try {
                setProfile(JSON.parse(saved));
            } catch (e) {
                console.error('Failed to parse profile:', e);
            }
        }
    }, []);
    const [isComplete, setIsComplete] = useState(false);
    const [newMedication, setNewMedication] = useState({ name: '', dosage: '', frequency: '' });

    const updateProfile = (field: string, value: any) => {
        setProfile(prev => ({ ...prev, [field]: value }));
    };

    const toggleArrayItem = (field: 'conditions' | 'allergies' | 'familyHistory', item: string) => {
        setProfile(prev => {
            const arr = prev[field];
            if (arr.includes(item)) {
                return { ...prev, [field]: arr.filter(i => i !== item) };
            }
            return { ...prev, [field]: [...arr, item] };
        });
    };

    const addMedication = () => {
        if (newMedication.name) {
            setProfile(prev => ({
                ...prev,
                medications: [...prev.medications, { ...newMedication }]
            }));
            setNewMedication({ name: '', dosage: '', frequency: '' });
        }
    };

    const removeMedication = (index: number) => {
        setProfile(prev => ({
            ...prev,
            medications: prev.medications.filter((_, i) => i !== index)
        }));
    };

    const handleSubmit = async () => {
        setIsSubmitting(true);
        // Save to localStorage
        localStorage.setItem('userProfile', JSON.stringify(profile));

        // Save health snapshot for history tracking
        if (saveSnapshot) {
            const age = profile.dateOfBirth ? Math.floor((new Date().getTime() - new Date(profile.dateOfBirth).getTime()) / (365.25 * 24 * 60 * 60 * 1000)) : 0;
            saveSnapshot({
                firstName: profile.firstName,
                lastName: profile.lastName,
                age,
                gender: profile.gender,
                height: profile.height,
                weight: profile.weight,
                bloodType: profile.bloodType,
                heartRate: profile.heartRate,
                systolicBP: profile.systolicBP,
                diastolicBP: profile.diastolicBP,
                temperature: 36.5, // Default normal
                spO2: 98, // Default normal
                respiratoryRate: 16, // Default normal
                conditions: profile.conditions,
                medications: profile.medications.map(m => m.name),
                allergies: profile.allergies,
                smokingStatus: profile.smokingStatus,
                alcoholConsumption: profile.alcoholConsumption,
                exerciseFrequency: profile.exerciseFrequency,
            });
        }

        // Simulate API call
        await new Promise(resolve => setTimeout(resolve, 1500));
        setIsSubmitting(false);
        setIsComplete(true);
    };

    const calculateBMI = () => {
        const heightM = profile.height / 100;
        return (profile.weight / (heightM * heightM)).toFixed(1);
    };

    const renderStepContent = () => {
        switch (currentStep) {
            case 1:
                return (
                    <div className="space-y-6">
                        <div className="grid grid-cols-2 gap-4">
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">First Name</label>
                                <input
                                    type="text"
                                    value={profile.firstName}
                                    onChange={(e) => updateProfile('firstName', e.target.value)}
                                    className="w-full px-4 py-3 bg-gray-800/50 border border-gray-700 rounded-xl focus:ring-2 focus:ring-cyan-500 focus:border-transparent text-white"
                                    placeholder="John"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">Last Name</label>
                                <input
                                    type="text"
                                    value={profile.lastName}
                                    onChange={(e) => updateProfile('lastName', e.target.value)}
                                    className="w-full px-4 py-3 bg-gray-800/50 border border-gray-700 rounded-xl focus:ring-2 focus:ring-cyan-500 focus:border-transparent text-white"
                                    placeholder="Doe"
                                />
                            </div>
                        </div>

                        <div className="grid grid-cols-2 gap-4">
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">
                                    <Calendar className="inline w-4 h-4 mr-1" /> Date of Birth
                                </label>
                                <input
                                    type="date"
                                    value={profile.dateOfBirth}
                                    onChange={(e) => updateProfile('dateOfBirth', e.target.value)}
                                    className="w-full px-4 py-3 bg-gray-800/50 border border-gray-700 rounded-xl focus:ring-2 focus:ring-cyan-500 focus:border-transparent text-white"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">Gender</label>
                                <select
                                    value={profile.gender}
                                    onChange={(e) => updateProfile('gender', e.target.value)}
                                    className="w-full px-4 py-3 bg-gray-800/50 border border-gray-700 rounded-xl focus:ring-2 focus:ring-cyan-500 focus:border-transparent text-white"
                                >
                                    <option value="">Select...</option>
                                    <option value="male">Male</option>
                                    <option value="female">Female</option>
                                    <option value="other">Other</option>
                                </select>
                            </div>
                        </div>

                        <div className="grid grid-cols-3 gap-4">
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">
                                    <Ruler className="inline w-4 h-4 mr-1" /> Height (cm)
                                </label>
                                <input
                                    type="number"
                                    value={profile.height}
                                    onChange={(e) => updateProfile('height', Number(e.target.value))}
                                    className="w-full px-4 py-3 bg-gray-800/50 border border-gray-700 rounded-xl focus:ring-2 focus:ring-cyan-500 focus:border-transparent text-white"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">
                                    <Scale className="inline w-4 h-4 mr-1" /> Weight (kg)
                                </label>
                                <input
                                    type="number"
                                    value={profile.weight}
                                    onChange={(e) => updateProfile('weight', Number(e.target.value))}
                                    className="w-full px-4 py-3 bg-gray-800/50 border border-gray-700 rounded-xl focus:ring-2 focus:ring-cyan-500 focus:border-transparent text-white"
                                />
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">
                                    <Droplets className="inline w-4 h-4 mr-1" /> Blood Type
                                </label>
                                <select
                                    value={profile.bloodType}
                                    onChange={(e) => updateProfile('bloodType', e.target.value)}
                                    className="w-full px-4 py-3 bg-gray-800/50 border border-gray-700 rounded-xl focus:ring-2 focus:ring-cyan-500 focus:border-transparent text-white"
                                >
                                    <option value="">Select...</option>
                                    <option value="A+">A+</option>
                                    <option value="A-">A-</option>
                                    <option value="B+">B+</option>
                                    <option value="B-">B-</option>
                                    <option value="AB+">AB+</option>
                                    <option value="AB-">AB-</option>
                                    <option value="O+">O+</option>
                                    <option value="O-">O-</option>
                                </select>
                            </div>
                        </div>

                        {/* BMI Display */}
                        <div className="bg-gradient-to-r from-cyan-500/10 to-purple-500/10 rounded-xl p-4 border border-cyan-500/30">
                            <div className="flex items-center justify-between">
                                <span className="text-gray-300">Calculated BMI</span>
                                <span className="text-2xl font-bold text-cyan-400">{calculateBMI()}</span>
                            </div>
                            <div className="mt-2 text-sm text-gray-400">
                                {Number(calculateBMI()) < 18.5 && 'Underweight'}
                                {Number(calculateBMI()) >= 18.5 && Number(calculateBMI()) < 25 && 'Normal weight'}
                                {Number(calculateBMI()) >= 25 && Number(calculateBMI()) < 30 && 'Overweight'}
                                {Number(calculateBMI()) >= 30 && 'Obese'}
                            </div>
                        </div>
                    </div>
                );

            case 2:
                return (
                    <div className="space-y-6">
                        <div className="grid grid-cols-2 gap-4">
                            <div className="bg-gray-800/30 rounded-xl p-4 border border-gray-700">
                                <label className="block text-sm font-medium text-red-400 mb-2">Blood Pressure</label>
                                <div className="flex items-center gap-2">
                                    <input
                                        type="number"
                                        value={profile.systolicBP}
                                        onChange={(e) => updateProfile('systolicBP', Number(e.target.value))}
                                        className="w-20 px-3 py-2 bg-gray-800/50 border border-gray-700 rounded-lg text-white text-center"
                                    />
                                    <span className="text-gray-500">/</span>
                                    <input
                                        type="number"
                                        value={profile.diastolicBP}
                                        onChange={(e) => updateProfile('diastolicBP', Number(e.target.value))}
                                        className="w-20 px-3 py-2 bg-gray-800/50 border border-gray-700 rounded-lg text-white text-center"
                                    />
                                    <span className="text-gray-400 text-sm">mmHg</span>
                                </div>
                            </div>
                            <div className="bg-gray-800/30 rounded-xl p-4 border border-gray-700">
                                <label className="block text-sm font-medium text-pink-400 mb-2">Heart Rate</label>
                                <div className="flex items-center gap-2">
                                    <input
                                        type="number"
                                        value={profile.heartRate}
                                        onChange={(e) => updateProfile('heartRate', Number(e.target.value))}
                                        className="w-24 px-3 py-2 bg-gray-800/50 border border-gray-700 rounded-lg text-white text-center"
                                    />
                                    <span className="text-gray-400 text-sm">bpm</span>
                                </div>
                            </div>
                        </div>

                        <div className="grid grid-cols-2 gap-4">
                            <div className="bg-gray-800/30 rounded-xl p-4 border border-gray-700">
                                <label className="block text-sm font-medium text-blue-400 mb-2">Fasting Glucose</label>
                                <div className="flex items-center gap-2">
                                    <input
                                        type="number"
                                        value={profile.fastingGlucose}
                                        onChange={(e) => updateProfile('fastingGlucose', Number(e.target.value))}
                                        className="w-24 px-3 py-2 bg-gray-800/50 border border-gray-700 rounded-lg text-white text-center"
                                    />
                                    <span className="text-gray-400 text-sm">mg/dL</span>
                                </div>
                            </div>
                            <div className="bg-gray-800/30 rounded-xl p-4 border border-gray-700">
                                <label className="block text-sm font-medium text-purple-400 mb-2">HbA1c</label>
                                <div className="flex items-center gap-2">
                                    <input
                                        type="number"
                                        step="0.1"
                                        value={profile.hba1c}
                                        onChange={(e) => updateProfile('hba1c', Number(e.target.value))}
                                        className="w-24 px-3 py-2 bg-gray-800/50 border border-gray-700 rounded-lg text-white text-center"
                                    />
                                    <span className="text-gray-400 text-sm">%</span>
                                </div>
                            </div>
                        </div>

                        <div className="grid grid-cols-3 gap-4">
                            <div className="bg-gray-800/30 rounded-xl p-4 border border-gray-700">
                                <label className="block text-sm font-medium text-yellow-400 mb-2">Total Cholesterol</label>
                                <div className="flex items-center gap-2">
                                    <input
                                        type="number"
                                        value={profile.cholesterol}
                                        onChange={(e) => updateProfile('cholesterol', Number(e.target.value))}
                                        className="w-20 px-3 py-2 bg-gray-800/50 border border-gray-700 rounded-lg text-white text-center"
                                    />
                                    <span className="text-gray-400 text-xs">mg/dL</span>
                                </div>
                            </div>
                            <div className="bg-gray-800/30 rounded-xl p-4 border border-gray-700">
                                <label className="block text-sm font-medium text-green-400 mb-2">HDL (Good)</label>
                                <div className="flex items-center gap-2">
                                    <input
                                        type="number"
                                        value={profile.hdl}
                                        onChange={(e) => updateProfile('hdl', Number(e.target.value))}
                                        className="w-20 px-3 py-2 bg-gray-800/50 border border-gray-700 rounded-lg text-white text-center"
                                    />
                                    <span className="text-gray-400 text-xs">mg/dL</span>
                                </div>
                            </div>
                            <div className="bg-gray-800/30 rounded-xl p-4 border border-gray-700">
                                <label className="block text-sm font-medium text-orange-400 mb-2">LDL (Bad)</label>
                                <div className="flex items-center gap-2">
                                    <input
                                        type="number"
                                        value={profile.ldl}
                                        onChange={(e) => updateProfile('ldl', Number(e.target.value))}
                                        className="w-20 px-3 py-2 bg-gray-800/50 border border-gray-700 rounded-lg text-white text-center"
                                    />
                                    <span className="text-gray-400 text-xs">mg/dL</span>
                                </div>
                            </div>
                        </div>
                    </div>
                );

            case 3:
                return (
                    <div className="space-y-6">
                        <div className="grid grid-cols-2 gap-4">
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">Smoking Status</label>
                                <select
                                    value={profile.smokingStatus}
                                    onChange={(e) => updateProfile('smokingStatus', e.target.value)}
                                    className="w-full px-4 py-3 bg-gray-800/50 border border-gray-700 rounded-xl focus:ring-2 focus:ring-cyan-500 text-white"
                                >
                                    <option value="never">Never Smoked</option>
                                    <option value="former">Former Smoker</option>
                                    <option value="current">Current Smoker</option>
                                </select>
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">Alcohol Consumption</label>
                                <select
                                    value={profile.alcoholConsumption}
                                    onChange={(e) => updateProfile('alcoholConsumption', e.target.value)}
                                    className="w-full px-4 py-3 bg-gray-800/50 border border-gray-700 rounded-xl focus:ring-2 focus:ring-cyan-500 text-white"
                                >
                                    <option value="none">None</option>
                                    <option value="occasional">Occasional (1-2/week)</option>
                                    <option value="moderate">Moderate (3-7/week)</option>
                                    <option value="heavy">Heavy (8+/week)</option>
                                </select>
                            </div>
                        </div>

                        <div className="grid grid-cols-2 gap-4">
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">Exercise Frequency</label>
                                <select
                                    value={profile.exerciseFrequency}
                                    onChange={(e) => updateProfile('exerciseFrequency', e.target.value)}
                                    className="w-full px-4 py-3 bg-gray-800/50 border border-gray-700 rounded-xl focus:ring-2 focus:ring-cyan-500 text-white"
                                >
                                    <option value="sedentary">Sedentary (little to none)</option>
                                    <option value="light">Light (1-2 days/week)</option>
                                    <option value="moderate">Moderate (3-4 days/week)</option>
                                    <option value="active">Active (5-6 days/week)</option>
                                    <option value="athlete">Athlete (daily intense)</option>
                                </select>
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">Diet Type</label>
                                <select
                                    value={profile.dietType}
                                    onChange={(e) => updateProfile('dietType', e.target.value)}
                                    className="w-full px-4 py-3 bg-gray-800/50 border border-gray-700 rounded-xl focus:ring-2 focus:ring-cyan-500 text-white"
                                >
                                    <option value="balanced">Balanced</option>
                                    <option value="vegetarian">Vegetarian</option>
                                    <option value="vegan">Vegan</option>
                                    <option value="keto">Keto/Low-Carb</option>
                                    <option value="mediterranean">Mediterranean</option>
                                    <option value="paleo">Paleo</option>
                                </select>
                            </div>
                        </div>

                        <div className="grid grid-cols-2 gap-4">
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">Average Sleep (hours/night)</label>
                                <input
                                    type="range"
                                    min="4"
                                    max="12"
                                    step="0.5"
                                    value={profile.sleepHours}
                                    onChange={(e) => updateProfile('sleepHours', Number(e.target.value))}
                                    className="w-full accent-cyan-500"
                                />
                                <div className="text-center text-cyan-400 font-bold mt-1">{profile.sleepHours} hours</div>
                            </div>
                            <div>
                                <label className="block text-sm font-medium text-gray-300 mb-2">Stress Level</label>
                                <select
                                    value={profile.stressLevel}
                                    onChange={(e) => updateProfile('stressLevel', e.target.value)}
                                    className="w-full px-4 py-3 bg-gray-800/50 border border-gray-700 rounded-xl focus:ring-2 focus:ring-cyan-500 text-white"
                                >
                                    <option value="low">Low</option>
                                    <option value="moderate">Moderate</option>
                                    <option value="high">High</option>
                                    <option value="severe">Severe</option>
                                </select>
                            </div>
                        </div>
                    </div>
                );

            case 4:
                return (
                    <div className="space-y-6">
                        {/* Existing Conditions */}
                        <div>
                            <label className="block text-sm font-medium text-gray-300 mb-3">Existing Health Conditions</label>
                            <div className="flex flex-wrap gap-2">
                                {conditionOptions.map(condition => (
                                    <button
                                        key={condition}
                                        onClick={() => toggleArrayItem('conditions', condition)}
                                        className={`px-3 py-1.5 rounded-full text-sm transition-all ${profile.conditions.includes(condition)
                                            ? 'bg-cyan-500 text-white'
                                            : 'bg-gray-800/50 text-gray-400 border border-gray-700 hover:border-cyan-500'
                                            }`}
                                    >
                                        {condition}
                                    </button>
                                ))}
                            </div>
                        </div>

                        {/* Family History */}
                        <div>
                            <label className="block text-sm font-medium text-gray-300 mb-3">Family History</label>
                            <div className="flex flex-wrap gap-2">
                                {familyHistoryOptions.map(history => (
                                    <button
                                        key={history}
                                        onClick={() => toggleArrayItem('familyHistory', history)}
                                        className={`px-3 py-1.5 rounded-full text-sm transition-all ${profile.familyHistory.includes(history)
                                            ? 'bg-purple-500 text-white'
                                            : 'bg-gray-800/50 text-gray-400 border border-gray-700 hover:border-purple-500'
                                            }`}
                                    >
                                        {history}
                                    </button>
                                ))}
                            </div>
                        </div>

                        {/* Allergies */}
                        <div>
                            <label className="block text-sm font-medium text-gray-300 mb-2">Allergies</label>
                            <div className="flex gap-2">
                                <input
                                    type="text"
                                    placeholder="Type allergy and press Enter"
                                    className="flex-1 px-4 py-3 bg-gray-800/50 border border-gray-700 rounded-xl focus:ring-2 focus:ring-cyan-500 text-white"
                                    onKeyDown={(e) => {
                                        if (e.key === 'Enter' && e.currentTarget.value) {
                                            toggleArrayItem('allergies', e.currentTarget.value);
                                            e.currentTarget.value = '';
                                        }
                                    }}
                                />
                            </div>
                            <div className="flex flex-wrap gap-2 mt-2">
                                {profile.allergies.map(allergy => (
                                    <span key={allergy} className="px-3 py-1 bg-red-500/20 text-red-400 rounded-full text-sm flex items-center gap-1">
                                        {allergy}
                                        <button onClick={() => toggleArrayItem('allergies', allergy)} className="ml-1 hover:text-red-300">×</button>
                                    </span>
                                ))}
                            </div>
                        </div>

                        {/* Medications */}
                        <div>
                            <label className="block text-sm font-medium text-gray-300 mb-2">Current Medications</label>
                            <div className="flex gap-2 mb-2">
                                <input
                                    type="text"
                                    placeholder="Medication name"
                                    value={newMedication.name}
                                    onChange={(e) => setNewMedication(prev => ({ ...prev, name: e.target.value }))}
                                    className="flex-1 px-3 py-2 bg-gray-800/50 border border-gray-700 rounded-lg text-white text-sm"
                                />
                                <input
                                    type="text"
                                    placeholder="Dosage"
                                    value={newMedication.dosage}
                                    onChange={(e) => setNewMedication(prev => ({ ...prev, dosage: e.target.value }))}
                                    className="w-24 px-3 py-2 bg-gray-800/50 border border-gray-700 rounded-lg text-white text-sm"
                                />
                                <select
                                    value={newMedication.frequency}
                                    onChange={(e) => setNewMedication(prev => ({ ...prev, frequency: e.target.value }))}
                                    className="px-3 py-2 bg-gray-800/50 border border-gray-700 rounded-lg text-white text-sm"
                                >
                                    <option value="">Frequency</option>
                                    <option value="daily">Daily</option>
                                    <option value="twice">Twice daily</option>
                                    <option value="weekly">Weekly</option>
                                    <option value="asNeeded">As needed</option>
                                </select>
                                <button
                                    onClick={addMedication}
                                    className="px-4 py-2 bg-cyan-500 hover:bg-cyan-600 text-white rounded-lg transition-colors"
                                >
                                    Add
                                </button>
                            </div>
                            <div className="space-y-2">
                                {profile.medications.map((med, index) => (
                                    <div key={index} className="flex items-center justify-between bg-gray-800/30 px-3 py-2 rounded-lg border border-gray-700">
                                        <span className="text-white">{med.name}</span>
                                        <span className="text-gray-400 text-sm">{med.dosage} • {med.frequency}</span>
                                        <button onClick={() => removeMedication(index)} className="text-red-400 hover:text-red-300">×</button>
                                    </div>
                                ))}
                            </div>
                        </div>
                    </div>
                );

            default:
                return null;
        }
    };

    if (isComplete) {
        return (
            <motion.div
                initial={{ opacity: 0, scale: 0.9 }}
                animate={{ opacity: 1, scale: 1 }}
                className="min-h-[600px] flex items-center justify-center"
            >
                <div className="text-center">
                    <div className="w-20 h-20 bg-green-500/20 rounded-full flex items-center justify-center mx-auto mb-6">
                        <Check className="w-10 h-10 text-green-400" />
                    </div>
                    <h2 className="text-2xl font-bold text-white mb-2">Profile Created Successfully!</h2>
                    <p className="text-gray-400 mb-6">Your digital twin is now ready. Navigate to the Anatomy tab to see your personalized model.</p>
                    <button
                        onClick={() => window.location.reload()}
                        className="px-6 py-3 bg-gradient-to-r from-cyan-500 to-purple-500 text-white rounded-xl font-medium hover:opacity-90 transition-opacity"
                    >
                        View My Digital Twin
                    </button>
                </div>
            </motion.div>
        );
    }

    return (
        <div className="space-y-6">
            {/* Header */}
            <div className="flex items-center justify-between">
                <div>
                    <h1 className="text-2xl font-bold text-white">Create Your Profile</h1>
                    <p className="text-gray-400">Complete your health profile to create your digital twin</p>
                </div>
            </div>

            {/* Progress Steps */}
            <div className="flex items-center justify-between mb-8">
                {steps.map((step, index) => (
                    <div key={step.id} className="flex items-center flex-1">
                        <div className="flex flex-col items-center">
                            <div
                                className={`w-12 h-12 rounded-full flex items-center justify-center transition-all ${currentStep >= step.id
                                    ? 'bg-gradient-to-r from-cyan-500 to-purple-500 text-white'
                                    : 'bg-gray-800 text-gray-500'
                                    }`}
                            >
                                {currentStep > step.id ? <Check className="w-5 h-5" /> : <step.icon className="w-5 h-5" />}
                            </div>
                            <span className={`text-xs mt-2 ${currentStep >= step.id ? 'text-cyan-400' : 'text-gray-500'}`}>
                                {step.title}
                            </span>
                        </div>
                        {index < steps.length - 1 && (
                            <div className={`flex-1 h-1 mx-2 rounded-full ${currentStep > step.id ? 'bg-cyan-500' : 'bg-gray-700'}`} />
                        )}
                    </div>
                ))}
            </div>

            {/* Form Content */}
            <div className="bg-gray-900/50 rounded-2xl border border-gray-800 p-6">
                <div className="mb-6">
                    <h2 className="text-xl font-semibold text-white">{steps[currentStep - 1].title}</h2>
                    <p className="text-gray-400 text-sm">{steps[currentStep - 1].description}</p>
                </div>

                <AnimatePresence mode="wait">
                    <motion.div
                        key={currentStep}
                        initial={{ opacity: 0, x: 20 }}
                        animate={{ opacity: 1, x: 0 }}
                        exit={{ opacity: 0, x: -20 }}
                        transition={{ duration: 0.3 }}
                    >
                        {renderStepContent()}
                    </motion.div>
                </AnimatePresence>
            </div>

            {/* Navigation Buttons */}
            <div className="flex justify-between">
                <button
                    onClick={() => setCurrentStep(prev => prev - 1)}
                    disabled={currentStep === 1}
                    className={`flex items-center gap-2 px-6 py-3 rounded-xl font-medium transition-all ${currentStep === 1
                        ? 'bg-gray-800 text-gray-600 cursor-not-allowed'
                        : 'bg-gray-800 text-white hover:bg-gray-700'
                        }`}
                >
                    <ChevronLeft className="w-5 h-5" /> Previous
                </button>

                {currentStep < steps.length ? (
                    <button
                        onClick={() => setCurrentStep(prev => prev + 1)}
                        className="flex items-center gap-2 px-6 py-3 bg-gradient-to-r from-cyan-500 to-purple-500 text-white rounded-xl font-medium hover:opacity-90 transition-opacity"
                    >
                        Next <ChevronRight className="w-5 h-5" />
                    </button>
                ) : (
                    <button
                        onClick={handleSubmit}
                        disabled={isSubmitting}
                        className="flex items-center gap-2 px-6 py-3 bg-gradient-to-r from-green-500 to-emerald-500 text-white rounded-xl font-medium hover:opacity-90 transition-opacity disabled:opacity-50"
                    >
                        {isSubmitting ? (
                            <>
                                <span className="animate-spin rounded-full h-5 w-5 border-b-2 border-white" />
                                Creating Profile...
                            </>
                        ) : (
                            <>
                                <Check className="w-5 h-5" /> Complete Profile
                            </>
                        )}
                    </button>
                )}
            </div>
        </div>
    );
}
