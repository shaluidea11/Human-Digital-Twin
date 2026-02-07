'use client';

import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { User, UserPlus } from 'lucide-react';
import Sidebar from '@/components/Sidebar';
import HealthScoreCard from '@/components/HealthScoreCard';
import VitalsMonitor from '@/components/VitalsMonitor';
import RiskAssessmentPanel from '@/components/RiskAssessmentPanel';
import MedicationTracker from '@/components/MedicationTracker';
import NutritionPanel from '@/components/NutritionPanel';
import AnatomyViewer from '@/components/AnatomyViewer';
import VitalsPage from '@/components/pages/VitalsPage';
import RisksPage from '@/components/pages/RisksPage';
import AnatomyPage from '@/components/pages/AnatomyPage';
import MedicationsPage from '@/components/pages/MedicationsPage';
import NutritionPage from '@/components/pages/NutritionPage';
import ReportsPage from '@/components/pages/ReportsPage';
import ProfilePage from '@/components/pages/ProfilePage';
import AnatomyBuilderPage from '@/components/pages/AnatomyBuilderPage';
import PredictionPage from '@/components/pages/PredictionPage';
import HistoryPage from '@/components/pages/HistoryPage';
import SettingsPage from '@/components/pages/SettingsPage';
import AIAssistant from '@/components/AIAssistant';
import WearableConnectModal from '@/components/wearables/WearableConnectModal';
import { useHealthData, HealthSnapshot } from '@/hooks/useHealthData';
import { useAIPrediction, RiskPrediction, AIRecommendation } from '@/hooks/useAIPrediction';
import { useVisualState } from '@/hooks/useVisualState';
import { useMedications } from '@/hooks/useMedications';
import VisualStateDebugPanel from '@/components/VisualStateDebugPanel';
import { UserProvider, useUserContext } from '@/hooks/useUserContext';
import UserSwitcher from '@/components/UserSwitcher';
import UserRegistrationModal from '@/components/UserRegistrationModal';

interface UserProfile {
    firstName: string;
    lastName: string;
    dateOfBirth: string;
    gender: string;
    height: number;
    weight: number;
    bloodType: string;
    systolicBP: number;
    diastolicBP: number;
    heartRate: number;
    fastingGlucose: number;
    hba1c: number;
    cholesterol: number;
    hdl: number;
    ldl: number;
    conditions: string[];
    medications: { name: string; dosage: string; frequency: string }[];
}

const pageVariants = {
    initial: { opacity: 0, x: 20 },
    animate: { opacity: 1, x: 0 },
    exit: { opacity: 0, x: -20 }
};

// Calculate age from date of birth
const calculateAge = (dob: string) => {
    if (!dob) return 0;
    const birthDate = new Date(dob);
    const today = new Date();
    let age = today.getFullYear() - birthDate.getFullYear();
    const m = today.getMonth() - birthDate.getMonth();
    if (m < 0 || (m === 0 && today.getDate() < birthDate.getDate())) age--;
    return age;
};

// Calculate health score from profile data
const calculateHealthScore = (profile: UserProfile | null) => {
    if (!profile) return 0;
    let score = 100;

    // BMI penalty
    const bmi = profile.weight / ((profile.height / 100) ** 2);
    if (bmi > 30) score -= 15;
    else if (bmi > 25) score -= 8;

    // BP penalty
    if (profile.systolicBP > 140 || profile.diastolicBP > 90) score -= 15;
    else if (profile.systolicBP > 130 || profile.diastolicBP > 80) score -= 8;

    // Glucose penalty
    if (profile.fastingGlucose > 126) score -= 20;
    else if (profile.fastingGlucose > 100) score -= 10;

    // Cholesterol penalty
    if (profile.cholesterol > 240) score -= 10;
    if (profile.ldl > 160) score -= 10;

    // Conditions penalty
    score -= profile.conditions.length * 5;

    return Math.max(0, Math.min(100, score));
};

import { SimulationProvider } from '@/components/simulation/SimulationProvider';
import { TimelineScrubber } from '@/components/simulation/TimelineScrubber';
import { ExplainableOverlay } from '@/components/simulation/ExplainableOverlay';

function DashboardContent() {
    // ... existing component logic moved here ...
    const [activeTab, setActiveTab] = useState('overview');
    const [userProfile, setUserProfile] = useState<UserProfile | null>(null);
    const [isLoading, setIsLoading] = useState(true);
    const [isWearableModalOpen, setIsWearableModalOpen] = useState(false);

    // Health data & simulation hook
    const {
        currentSnapshot,
        history,
        saveSnapshot,
        deleteSnapshot,
        getTrend,
        getMetricHistory,
        simulatedVitals,
        startSimulation,
        connectDevice,
        deviceStatus
    } = useHealthData();

    // AI Predictions - real data from backend
    const {
        predictions,
        risks: aiRisks,
        recommendations: aiRecommendations,
        healthScore: aiHealthScore,
        insights: aiInsights,
        loading: aiLoading,
        refetch: refetchPredictions
    } = useAIPrediction(userProfile);

    // User context - for multi-user support
    const { activeUser, isLoading: usersLoading } = useUserContext();
    const [isRegistrationModalOpen, setIsRegistrationModalOpen] = useState(false);

    // Get active patient ID (from user context or fallback to demo)
    const activePatientId = activeUser?.id || 'demo-patient-1';

    // Medications hook - wired to backend Visual State API (uses active user)
    const {
        medications: hookMedications,
        loading: medicationsLoading,
        toggleMedication,
        addFromDatabase,
        removeMedication,
        updateDosage,
        getAdherence,
        getAvailableMedications,
        takenCount,
        totalCount
    } = useMedications(activePatientId);

    // Load user profile from localStorage
    useEffect(() => {
        const savedProfile = localStorage.getItem('userProfile');
        if (savedProfile) {
            const profile = JSON.parse(savedProfile);
            setUserProfile(profile);

            // Start simulation with user's baseline data
            startSimulation({
                heartRate: profile.heartRate || 72,
                systolicBP: profile.systolicBP || 120,
                diastolicBP: profile.diastolicBP || 80,
                temperature: 98.6,
                spO2: 98,
                respiratoryRate: 16
            });
        }
        setIsLoading(false);
    }, [startSimulation]);

    const handleTabChange = (tab: string) => {
        if (tab === 'connect-wearable') {
            setIsWearableModalOpen(true);
        } else {
            setActiveTab(tab);
        }
    };

    // Compute dynamic patient data from profile
    const patient = userProfile ? {
        id: 'user-profile',
        name: `${userProfile.firstName} ${userProfile.lastName}`,
        age: calculateAge(userProfile.dateOfBirth),
        gender: userProfile.gender === 'male' ? 'Male' : userProfile.gender === 'female' ? 'Female' : 'Other',
        healthScore: calculateHealthScore(userProfile),
        bloodType: userProfile.bloodType,
        height: userProfile.height,
        weight: userProfile.weight,
        conditions: userProfile.conditions,
        lastCheckup: new Date().toISOString().split('T')[0]
    } : null;

    // Use simulated vitals if available, otherwise profile baseline
    const vitals = simulatedVitals ? {
        heartRate: simulatedVitals.heartRate,
        bloodPressure: { systolic: simulatedVitals.systolicBP, diastolic: simulatedVitals.diastolicBP },
        temperature: simulatedVitals.temperature,
        spO2: simulatedVitals.spO2,
        respiratoryRate: simulatedVitals.respiratoryRate
    } : (userProfile ? {
        heartRate: userProfile.heartRate,
        bloodPressure: { systolic: userProfile.systolicBP, diastolic: userProfile.diastolicBP },
        temperature: 98.6,
        spO2: 98,
        respiratoryRate: 16,
    } : null);

    const renderContent = () => {        // Use AI-generated predictions from backend (no random data!)
        const risks = aiRisks.map(r => ({
            type: r.type,
            level: r.level,
            probability: r.probability,
            trend: r.trend,
            contributingFactors: r.contributing_factors,
            confidence: r.confidence,
            explanation: r.explanation
        }));

        // Use medications hook - wired to backend
        // This replaces the static profile-based medications
        // const medicationsList is now provided by useMedications hook below

        // Generate anatomy status based on AI Risks
        const getOrganStatus = (organ: string) => {
            const risk = aiRisks.find(r => r.type.toLowerCase().includes(organ.toLowerCase()));
            if (!risk) return 'Healthy';
            if (risk.level === 'high') return 'Critical';
            if (risk.level === 'moderate') return 'Monitor';
            return 'Healthy';
        };

        const anatomyData = {
            brain: { status: 'Healthy', metrics: [{ label: 'Cognitive', value: '95/100' }] },
            heart: {
                status: getOrganStatus('cardiovascular') === 'Critical' ? 'Critical' : getOrganStatus('cardiovascular') === 'Monitor' ? 'Monitor' : 'Healthy',
                metrics: [{ label: 'EF', value: '60%' }]
            },
            lungs: { status: 'Healthy', metrics: [{ label: 'SpO2', value: `${vitals?.spO2}%` }] },
            liver: {
                status: getOrganStatus('liver'),
                metrics: [{ label: 'ALT', value: 'Normal' }]
            },
            stomach: { status: 'Healthy', metrics: [{ label: 'Digestion', value: 'Good' }] },
            kidneys: {
                status: getOrganStatus('kidney'),
                metrics: [{ label: 'GFR', value: 'Normal' }]
            },
        };

        // Generate Nutrition Data
        const nutritionData = {
            calories: { current: 1850, target: 2200 },
            waterIntake: { current: 5, target: 8 },
            macros: {
                protein: { current: 120, target: 180 },
                carbs: { current: 200, target: 250 },
                fats: { current: 55, target: 70 }
            },
            weeklyData: [
                { day: 'Mon', water: 6 },
                { day: 'Tue', water: 7 },
                { day: 'Wed', water: 5 },
                { day: 'Thu', water: 8 },
                { day: 'Fri', water: 6 },
                { day: 'Sat', water: 4 },
                { day: 'Sun', water: 7 }
            ]
        };

        // Show prompt to create profile if no user data
        if (!userProfile && activeTab !== 'profile' && activeTab !== 'anatomy-builder') {
            return (
                <motion.div
                    key="no-profile"
                    variants={pageVariants}
                    initial="initial"
                    animate="animate"
                    exit="exit"
                    className="flex flex-col items-center justify-center h-[60vh] text-center"
                >
                    <div className="w-24 h-24 rounded-full bg-gradient-to-br from-cyan-500 to-purple-600 flex items-center justify-center mb-6">
                        <UserPlus className="w-12 h-12 text-white" />
                    </div>
                    <h2 className="text-2xl font-bold text-white mb-2">Create Your Profile</h2>
                    <p className="text-zinc-400 mb-6 max-w-md">
                        Enter your health data to create your personalized digital twin and unlock all features.
                    </p>
                    <button
                        onClick={() => setActiveTab('profile')}
                        className="px-6 py-3 bg-gradient-to-r from-cyan-500 to-purple-600 text-white rounded-xl font-medium hover:opacity-90 transition-opacity"
                    >
                        Create Profile Now
                    </button>
                </motion.div>
            );
        }

        switch (activeTab) {
            case 'overview':
                return (
                    <motion.div
                        key="overview"
                        variants={pageVariants}
                        initial="initial"
                        animate="animate"
                        exit="exit"
                        className="space-y-6"
                    >
                        {/* PRIMARY: 3D Anatomy as Visual Center */}
                        <div className="grid grid-cols-12 gap-6">
                            {/* 3D Anatomy - PRIMARY ELEMENT - Takes 8 columns */}
                            <div className="col-span-12 xl:col-span-8">
                                <div className="bg-gradient-to-br from-zinc-900/90 via-zinc-900/50 to-zinc-950 rounded-3xl border border-zinc-800 p-1 shadow-2xl">
                                    <AnatomyViewer isLarge={true} patientId={activePatientId} />
                                </div>
                            </div>

                            {/* Supporting Info - Right Column */}
                            <div className="col-span-12 xl:col-span-4 space-y-4">
                                {/* Health Score */}
                                <HealthScoreCard score={patient?.healthScore || 0} />

                                {/* Quick Vitals Summary */}
                                <div className="bg-zinc-900/80 backdrop-blur-xl border border-zinc-800 rounded-2xl p-4">
                                    <h4 className="text-sm font-semibold text-zinc-400 mb-3">Live Vitals</h4>
                                    <div className="grid grid-cols-2 gap-3">
                                        <div className="bg-zinc-800/50 rounded-xl p-3 text-center">
                                            <p className="text-2xl font-bold text-white">{vitals?.heartRate || '--'}</p>
                                            <p className="text-xs text-zinc-500">Heart Rate</p>
                                        </div>
                                        <div className="bg-zinc-800/50 rounded-xl p-3 text-center">
                                            <p className="text-2xl font-bold text-white">{vitals?.bloodPressure?.systolic || '--'}/{vitals?.bloodPressure?.diastolic || '--'}</p>
                                            <p className="text-xs text-zinc-500">Blood Pressure</p>
                                        </div>
                                        <div className="bg-zinc-800/50 rounded-xl p-3 text-center">
                                            <p className="text-2xl font-bold text-cyan-400">{vitals?.spO2 || '--'}%</p>
                                            <p className="text-xs text-zinc-500">SpO2</p>
                                        </div>
                                        <div className="bg-zinc-800/50 rounded-xl p-3 text-center">
                                            <p className="text-2xl font-bold text-white">{vitals?.temperature?.toFixed(1) || '--'}°F</p>
                                            <p className="text-xs text-zinc-500">Temp</p>
                                        </div>
                                    </div>
                                </div>

                                {/* Medications Quick View */}
                                <MedicationTracker
                                    medications={hookMedications}
                                    loading={medicationsLoading}
                                    onToggleMedication={toggleMedication}
                                    onAddFromDatabase={addFromDatabase}
                                    onRemoveMedication={removeMedication}
                                    onUpdateDosage={updateDosage}
                                    availableMedications={getAvailableMedications()}
                                    getAdherence={getAdherence}
                                />
                            </div>
                        </div>

                        {/* SECONDARY: Supporting Charts */}
                        <div className="grid grid-cols-12 gap-6">
                            {/* Full Vitals Monitor */}
                            <div className="col-span-12 lg:col-span-8">
                                <VitalsMonitor vitals={vitals || { heartRate: 0, bloodPressure: { systolic: 0, diastolic: 0 }, temperature: 0, spO2: 0, respiratoryRate: 0 }} />
                            </div>

                            {/* Risk Assessment */}
                            <div className="col-span-12 lg:col-span-4">
                                <RiskAssessmentPanel risks={risks} />
                            </div>
                        </div>

                        {/* TERTIARY: Nutrition */}
                        <div className="grid grid-cols-12 gap-6">
                            <div className="col-span-12">
                                <NutritionPanel
                                    calories={nutritionData.calories}
                                    waterIntake={nutritionData.waterIntake}
                                    macros={nutritionData.macros}
                                    weeklyData={nutritionData.weeklyData}
                                />
                            </div>
                        </div>
                    </motion.div>
                );
            case 'vitals':
                return <VitalsPage patient={patient!} vitals={vitals || { heartRate: 0, bloodPressure: { systolic: 0, diastolic: 0 }, temperature: 0, spO2: 0, respiratoryRate: 0 }} />;
            case 'risks':
                return <RisksPage patient={patient!} risks={risks} />;
            case 'anatomy':
                return <AnatomyPage patient={patient!} />;
            case 'medications':
                return <MedicationsPage patient={patient!} medications={userProfile?.medications || []} />;
            case 'nutrition':
                return <NutritionPage patient={patient!} nutritionData={nutritionData} />;
            case 'reports':
                return <ReportsPage patient={patient!} />;
            case 'profile':
                return <ProfilePage saveSnapshot={saveSnapshot} />;
            case 'anatomy-builder':
                return <AnatomyBuilderPage />;
            case 'predictions':
                return <PredictionPage patient={patient!} />;
            case 'history':
                return (
                    <HistoryPage
                        history={history}
                        onDeleteSnapshot={deleteSnapshot}
                        getMetricHistory={getMetricHistory}
                        getTrend={getTrend}
                    />
                );
            case 'settings':
                return <SettingsPage />;
            default:
                return null;
        }
    };

    const getPageTitle = () => {
        const titles: Record<string, { title: string; subtitle: string }> = {
            overview: { title: 'Digital Twin Dashboard', subtitle: 'AI-Powered Health Monitoring & Prediction' },
            vitals: { title: 'Vital Signs Monitor', subtitle: 'Real-time physiological tracking' },
            risks: { title: 'Risk Analysis', subtitle: 'AI-powered disease prediction' },
            anatomy: { title: '3D Anatomy Viewer', subtitle: 'Interactive body visualization' },
            medications: { title: 'Medication Manager', subtitle: 'Track prescriptions & supplements' },
            nutrition: { title: 'Nutrition Center', subtitle: 'Diet planning & analysis' },
            reports: { title: 'Health Reports', subtitle: 'Clinical documentation' },
            profile: { title: 'Create Profile', subtitle: 'Enter your health data' },
            'predictions': { title: 'Health Timeline', subtitle: 'Predictive health modeling & simulation' },
            'history': { title: 'Health History', subtitle: 'Track your progress over time' },
            'settings': { title: 'System Settings', subtitle: 'Global preferences & data management' },
        };
        return titles[activeTab] || titles.overview;
    };

    if (isLoading) return null;

    const pageInfo = getPageTitle();

    return (
        <div className="min-h-screen bg-[#0a0a0a] relative overflow-x-hidden selection:bg-lime-500 selection:text-black">
            <Sidebar activeTab={activeTab} onTabChange={handleTabChange} />

            {/* Main Content with Margin for Fixed Sidebar */}
            <main className="ml-[280px] min-h-screen relative z-10 p-8">

                {/* Header Section */}
                <header className="flex justify-between items-center mb-8">
                    <div>
                        <h2 className="text-3xl font-bold text-white tracking-tight">{pageInfo.title}</h2>
                        <p className="text-zinc-400 mt-1">{pageInfo.subtitle}</p>
                    </div>

                    {/* Top Right Actions */}
                    <div className="flex items-center gap-4">
                        <div className="glass-premium px-4 py-2 rounded-xl flex items-center gap-3">
                            <div className="w-2 h-2 rounded-full bg-red-500 animate-pulse" />
                            <span className="text-xs font-semibold tracking-wider text-zinc-300">LIVE MONITORING</span>
                        </div>
                        <UserSwitcher onCreateNew={() => setIsRegistrationModalOpen(true)} />
                    </div>
                </header>

                {/* Timeline Scrubber - Integrated at the top of content */}
                <div className="mb-8 sticky top-4 z-50">
                    <TimelineScrubber />
                </div>

                <motion.div
                    key={activeTab}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.4 }}
                >
                    {renderContent()}
                </motion.div>
            </main>

            <AIAssistant
                userProfile={userProfile}
                getTrend={getTrend}
                currentVitals={vitals}
                onAction={(action) => console.log('AI Action:', action)}
            />

            <WearableConnectModal
                isOpen={isWearableModalOpen}
                onClose={() => setIsWearableModalOpen(false)}
            />

            {/* User Registration Modal */}
            <UserRegistrationModal
                isOpen={isRegistrationModalOpen}
                onClose={() => setIsRegistrationModalOpen(false)}
            />

            {/* Debug Panel - Shows raw visual state from API */}
            <VisualStateDebugPanel patientId={activePatientId} />
        </div >
    );
}

export default function Dashboard() {
    return (
        <UserProvider>
            <SimulationProvider>
                <DashboardContent />
            </SimulationProvider>
        </UserProvider>
    );
}
