'use client';

import { useState, useEffect, Suspense } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Canvas } from '@react-three/fiber';
import { OrbitControls, Text, Float } from '@react-three/drei';
import {
    Brain, Heart, Wind, Activity, Bone, Droplets, Eye,
    ChevronRight, ChevronLeft, Check, Sparkles, Zap
} from 'lucide-react';

interface BodySystemStatus {
    cardiovascular: 'healthy' | 'concern' | 'critical' | 'unknown';
    respiratory: 'healthy' | 'concern' | 'critical' | 'unknown';
    digestive: 'healthy' | 'concern' | 'critical' | 'unknown';
    nervous: 'healthy' | 'concern' | 'critical' | 'unknown';
    musculoskeletal: 'healthy' | 'concern' | 'critical' | 'unknown';
    endocrine: 'healthy' | 'concern' | 'critical' | 'unknown';
    immune: 'healthy' | 'concern' | 'critical' | 'unknown';
    renal: 'healthy' | 'concern' | 'critical' | 'unknown';
}

interface QuestionnaireAnswers {
    heartHealth: string;
    chestPain: string;
    breathingDifficulty: string;
    digestiveIssues: string;
    jointPain: string;
    headaches: string;
    fatigue: string;
    skinConditions: string;
    visionProblems: string;
    urinaryIssues: string;
    bloodSugar: string;
    immuneHealth: string;
}

const questions = [
    {
        id: 'heartHealth',
        system: 'cardiovascular',
        icon: Heart,
        color: '#ef4444',
        question: 'How would you describe your heart health?',
        options: [
            { value: 'excellent', label: 'Excellent - No issues', score: 0 },
            { value: 'good', label: 'Good - Occasional palpitations', score: 1 },
            { value: 'fair', label: 'Fair - Some concerns (high BP, etc.)', score: 2 },
            { value: 'poor', label: 'Poor - Diagnosed heart condition', score: 3 }
        ]
    },
    {
        id: 'chestPain',
        system: 'cardiovascular',
        icon: Heart,
        color: '#ef4444',
        question: 'Do you experience chest pain or discomfort?',
        options: [
            { value: 'never', label: 'Never', score: 0 },
            { value: 'rarely', label: 'Rarely (once a month or less)', score: 1 },
            { value: 'sometimes', label: 'Sometimes (weekly)', score: 2 },
            { value: 'often', label: 'Often (daily)', score: 3 }
        ]
    },
    {
        id: 'breathingDifficulty',
        system: 'respiratory',
        icon: Wind,
        color: '#3b82f6',
        question: 'How is your breathing?',
        options: [
            { value: 'normal', label: 'Normal - No issues', score: 0 },
            { value: 'mild', label: 'Mild shortness with exertion', score: 1 },
            { value: 'moderate', label: 'Moderate breathing difficulty', score: 2 },
            { value: 'severe', label: 'Severe - Asthma/COPD diagnosed', score: 3 }
        ]
    },
    {
        id: 'digestiveIssues',
        system: 'digestive',
        icon: Activity,
        color: '#22c55e',
        question: 'Do you have any digestive issues?',
        options: [
            { value: 'none', label: 'None - Digestion is good', score: 0 },
            { value: 'mild', label: 'Mild - Occasional bloating/discomfort', score: 1 },
            { value: 'moderate', label: 'Moderate - Regular issues (IBS, reflux)', score: 2 },
            { value: 'severe', label: 'Severe - Chronic condition', score: 3 }
        ]
    },
    {
        id: 'jointPain',
        system: 'musculoskeletal',
        icon: Bone,
        color: '#f59e0b',
        question: 'Do you experience joint or muscle pain?',
        options: [
            { value: 'none', label: 'None', score: 0 },
            { value: 'mild', label: 'Mild - Occasional stiffness', score: 1 },
            { value: 'moderate', label: 'Moderate - Regular pain', score: 2 },
            { value: 'severe', label: 'Severe - Arthritis/chronic pain', score: 3 }
        ]
    },
    {
        id: 'headaches',
        system: 'nervous',
        icon: Brain,
        color: '#a855f7',
        question: 'How often do you get headaches?',
        options: [
            { value: 'rarely', label: 'Rarely (once a month or less)', score: 0 },
            { value: 'sometimes', label: 'Sometimes (weekly)', score: 1 },
            { value: 'often', label: 'Often (several times a week)', score: 2 },
            { value: 'daily', label: 'Daily migraines', score: 3 }
        ]
    },
    {
        id: 'fatigue',
        system: 'endocrine',
        icon: Zap,
        color: '#ec4899',
        question: 'How is your energy level?',
        options: [
            { value: 'high', label: 'High - Energetic most days', score: 0 },
            { value: 'normal', label: 'Normal - Occasional tiredness', score: 1 },
            { value: 'low', label: 'Low - Often fatigued', score: 2 },
            { value: 'exhausted', label: 'Exhausted - Chronic fatigue', score: 3 }
        ]
    },
    {
        id: 'bloodSugar',
        system: 'endocrine',
        icon: Droplets,
        color: '#06b6d4',
        question: 'What is your blood sugar status?',
        options: [
            { value: 'normal', label: 'Normal range', score: 0 },
            { value: 'prediabetes', label: 'Prediabetes/borderline', score: 2 },
            { value: 'diabetes', label: 'Diabetes (managed)', score: 2 },
            { value: 'uncontrolled', label: 'Diabetes (uncontrolled)', score: 3 }
        ]
    },
    {
        id: 'urinaryIssues',
        system: 'renal',
        icon: Droplets,
        color: '#14b8a6',
        question: 'Any kidney or urinary health concerns?',
        options: [
            { value: 'none', label: 'None', score: 0 },
            { value: 'mild', label: 'Mild - Occasional issues', score: 1 },
            { value: 'moderate', label: 'Moderate - UTIs/kidney stones', score: 2 },
            { value: 'severe', label: 'Severe - Chronic kidney disease', score: 3 }
        ]
    },
    {
        id: 'immuneHealth',
        system: 'immune',
        icon: Activity,
        color: '#8b5cf6',
        question: 'How often do you get sick?',
        options: [
            { value: 'rarely', label: 'Rarely - Strong immune system', score: 0 },
            { value: 'sometimes', label: 'Sometimes - 2-3 colds per year', score: 1 },
            { value: 'often', label: 'Often - Easily catch infections', score: 2 },
            { value: 'autoimmune', label: 'Autoimmune condition', score: 3 }
        ]
    }
];

// 3D Anatomy Model Component
function AnatomyModel({ systemStatus }: { systemStatus: BodySystemStatus }) {
    const getColor = (status: string) => {
        switch (status) {
            case 'healthy': return '#22c55e';
            case 'concern': return '#f59e0b';
            case 'critical': return '#ef4444';
            default: return '#6b7280';
        }
    };

    return (
        <group>
            {/* Body silhouette */}
            <mesh position={[0, 0, 0]}>
                <capsuleGeometry args={[0.6, 2, 8, 16]} />
                <meshStandardMaterial color="#1e293b" transparent opacity={0.3} />
            </mesh>

            {/* Head */}
            <mesh position={[0, 1.8, 0]}>
                <sphereGeometry args={[0.4, 16, 16]} />
                <meshStandardMaterial color="#334155" />
            </mesh>

            {/* Brain (Nervous System) */}
            <Float speed={2} rotationIntensity={0.2}>
                <mesh position={[0, 1.9, 0]}>
                    <sphereGeometry args={[0.25, 16, 16]} />
                    <meshStandardMaterial
                        color={getColor(systemStatus.nervous)}
                        emissive={getColor(systemStatus.nervous)}
                        emissiveIntensity={0.3}
                    />
                </mesh>
            </Float>

            {/* Heart (Cardiovascular) */}
            <Float speed={3} rotationIntensity={0.3}>
                <mesh position={[-0.15, 0.6, 0.3]}>
                    <sphereGeometry args={[0.18, 16, 16]} />
                    <meshStandardMaterial
                        color={getColor(systemStatus.cardiovascular)}
                        emissive={getColor(systemStatus.cardiovascular)}
                        emissiveIntensity={0.5}
                    />
                </mesh>
            </Float>

            {/* Lungs (Respiratory) */}
            <mesh position={[0.25, 0.5, 0.2]}>
                <sphereGeometry args={[0.2, 16, 16]} />
                <meshStandardMaterial
                    color={getColor(systemStatus.respiratory)}
                    emissive={getColor(systemStatus.respiratory)}
                    emissiveIntensity={0.3}
                />
            </mesh>
            <mesh position={[-0.25, 0.5, 0.2]}>
                <sphereGeometry args={[0.2, 16, 16]} />
                <meshStandardMaterial
                    color={getColor(systemStatus.respiratory)}
                    emissive={getColor(systemStatus.respiratory)}
                    emissiveIntensity={0.3}
                />
            </mesh>

            {/* Stomach/Digestive */}
            <mesh position={[0.1, -0.1, 0.2]}>
                <sphereGeometry args={[0.22, 16, 16]} />
                <meshStandardMaterial
                    color={getColor(systemStatus.digestive)}
                    emissive={getColor(systemStatus.digestive)}
                    emissiveIntensity={0.3}
                />
            </mesh>

            {/* Kidneys (Renal) */}
            <mesh position={[0.3, -0.3, 0.1]}>
                <sphereGeometry args={[0.1, 16, 16]} />
                <meshStandardMaterial
                    color={getColor(systemStatus.renal)}
                    emissive={getColor(systemStatus.renal)}
                    emissiveIntensity={0.3}
                />
            </mesh>
            <mesh position={[-0.3, -0.3, 0.1]}>
                <sphereGeometry args={[0.1, 16, 16]} />
                <meshStandardMaterial
                    color={getColor(systemStatus.renal)}
                    emissive={getColor(systemStatus.renal)}
                    emissiveIntensity={0.3}
                />
            </mesh>

            {/* Joints (Musculoskeletal) - represented as shoulder joints */}
            <mesh position={[0.5, 0.8, 0]}>
                <sphereGeometry args={[0.08, 16, 16]} />
                <meshStandardMaterial
                    color={getColor(systemStatus.musculoskeletal)}
                    emissive={getColor(systemStatus.musculoskeletal)}
                    emissiveIntensity={0.4}
                />
            </mesh>
            <mesh position={[-0.5, 0.8, 0]}>
                <sphereGeometry args={[0.08, 16, 16]} />
                <meshStandardMaterial
                    color={getColor(systemStatus.musculoskeletal)}
                    emissive={getColor(systemStatus.musculoskeletal)}
                    emissiveIntensity={0.4}
                />
            </mesh>

            {/* Thyroid (Endocrine) */}
            <mesh position={[0, 1.3, 0.2]}>
                <sphereGeometry args={[0.08, 16, 16]} />
                <meshStandardMaterial
                    color={getColor(systemStatus.endocrine)}
                    emissive={getColor(systemStatus.endocrine)}
                    emissiveIntensity={0.4}
                />
            </mesh>

            {/* Lighting */}
            <ambientLight intensity={0.4} />
            <pointLight position={[5, 5, 5]} intensity={1} />
            <pointLight position={[-5, 5, 5]} intensity={0.5} />
        </group>
    );
}

export default function AnatomyBuilderPage() {
    const [currentQuestion, setCurrentQuestion] = useState(0);
    const [answers, setAnswers] = useState<Partial<QuestionnaireAnswers>>({});
    const [systemStatus, setSystemStatus] = useState<BodySystemStatus>({
        cardiovascular: 'unknown',
        respiratory: 'unknown',
        digestive: 'unknown',
        nervous: 'unknown',
        musculoskeletal: 'unknown',
        endocrine: 'unknown',
        immune: 'unknown',
        renal: 'unknown'
    });
    const [isComplete, setIsComplete] = useState(false);

    // Update system status based on answers
    useEffect(() => {
        const systemScores: Record<string, number[]> = {
            cardiovascular: [],
            respiratory: [],
            digestive: [],
            nervous: [],
            musculoskeletal: [],
            endocrine: [],
            immune: [],
            renal: []
        };

        questions.forEach(q => {
            const answer = answers[q.id as keyof QuestionnaireAnswers];
            if (answer) {
                const option = q.options.find(o => o.value === answer);
                if (option) {
                    systemScores[q.system].push(option.score);
                }
            }
        });

        const newStatus: BodySystemStatus = { ...systemStatus };

        Object.entries(systemScores).forEach(([system, scores]) => {
            if (scores.length > 0) {
                const avgScore = scores.reduce((a, b) => a + b, 0) / scores.length;
                if (avgScore < 1) {
                    newStatus[system as keyof BodySystemStatus] = 'healthy';
                } else if (avgScore < 2) {
                    newStatus[system as keyof BodySystemStatus] = 'concern';
                } else {
                    newStatus[system as keyof BodySystemStatus] = 'critical';
                }
            }
        });

        setSystemStatus(newStatus);
    }, [answers]);

    const handleAnswer = (questionId: string, value: string) => {
        setAnswers(prev => ({ ...prev, [questionId]: value }));
    };

    const nextQuestion = () => {
        if (currentQuestion < questions.length - 1) {
            setCurrentQuestion(prev => prev + 1);
        } else {
            setIsComplete(true);
        }
    };

    const prevQuestion = () => {
        if (currentQuestion > 0) {
            setCurrentQuestion(prev => prev - 1);
        }
    };

    const currentQ = questions[currentQuestion];
    const currentAnswer = answers[currentQ?.id as keyof QuestionnaireAnswers];

    const getStatusLabel = (status: string) => {
        switch (status) {
            case 'healthy': return { label: 'Healthy', color: 'text-green-400', bg: 'bg-green-500/20' };
            case 'concern': return { label: 'Needs Attention', color: 'text-yellow-400', bg: 'bg-yellow-500/20' };
            case 'critical': return { label: 'Critical', color: 'text-red-400', bg: 'bg-red-500/20' };
            default: return { label: 'Unknown', color: 'text-gray-400', bg: 'bg-gray-500/20' };
        }
    };

    if (isComplete) {
        return (
            <div className="grid grid-cols-2 gap-6 h-[calc(100vh-200px)]">
                {/* 3D Model */}
                <div className="bg-gray-900/50 rounded-2xl border border-gray-800 p-4 relative overflow-hidden">
                    <div className="absolute top-4 left-4 z-10">
                        <h2 className="text-xl font-bold text-white flex items-center gap-2">
                            <Sparkles className="w-5 h-5 text-cyan-400" />
                            Your Digital Twin
                        </h2>
                        <p className="text-gray-400 text-sm">Rotate to explore your anatomy</p>
                    </div>
                    <Canvas camera={{ position: [0, 0, 4], fov: 50 }}>
                        <Suspense fallback={null}>
                            <AnatomyModel systemStatus={systemStatus} />
                            <OrbitControls enableZoom={true} enablePan={false} />
                        </Suspense>
                    </Canvas>
                </div>

                {/* System Status Cards */}
                <div className="space-y-4 overflow-y-auto">
                    <h2 className="text-xl font-bold text-white">Body Systems Analysis</h2>
                    <div className="grid grid-cols-2 gap-3">
                        {Object.entries(systemStatus).map(([system, status]) => {
                            const statusInfo = getStatusLabel(status);
                            const systemName = system.charAt(0).toUpperCase() + system.slice(1);
                            return (
                                <motion.div
                                    key={system}
                                    initial={{ opacity: 0, y: 20 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    className={`${statusInfo.bg} rounded-xl p-4 border border-gray-700`}
                                >
                                    <h3 className="text-white font-medium">{systemName}</h3>
                                    <span className={`text-sm ${statusInfo.color}`}>{statusInfo.label}</span>
                                </motion.div>
                            );
                        })}
                    </div>

                    <div className="bg-gradient-to-r from-cyan-500/10 to-purple-500/10 rounded-xl p-4 border border-cyan-500/30 mt-4">
                        <h3 className="text-white font-medium mb-2">AI Recommendations</h3>
                        <ul className="text-sm text-gray-300 space-y-2">
                            {systemStatus.cardiovascular === 'concern' || systemStatus.cardiovascular === 'critical' ? (
                                <li>⚠️ Consider cardiac health checkup</li>
                            ) : null}
                            {systemStatus.respiratory === 'concern' || systemStatus.respiratory === 'critical' ? (
                                <li>⚠️ Pulmonary function test recommended</li>
                            ) : null}
                            {systemStatus.endocrine === 'concern' || systemStatus.endocrine === 'critical' ? (
                                <li>⚠️ Check thyroid and blood sugar levels</li>
                            ) : null}
                            {systemStatus.digestive === 'concern' || systemStatus.digestive === 'critical' ? (
                                <li>⚠️ Consider dietary changes or gastro consultation</li>
                            ) : null}
                            {Object.values(systemStatus).every(s => s === 'healthy') && (
                                <li>✅ All systems healthy! Keep up the good work!</li>
                            )}
                            <li>💡 Regular exercise and balanced diet recommended</li>
                        </ul>
                    </div>

                    <button
                        onClick={() => {
                            setIsComplete(false);
                            setCurrentQuestion(0);
                            setAnswers({});
                        }}
                        className="w-full py-3 bg-gray-800 hover:bg-gray-700 text-white rounded-xl transition-colors"
                    >
                        Retake Assessment
                    </button>
                </div>
            </div>
        );
    }

    return (
        <div className="grid grid-cols-2 gap-6 h-[calc(100vh-200px)]">
            {/* Live 3D Preview */}
            <div className="bg-gray-900/50 rounded-2xl border border-gray-800 p-4 relative overflow-hidden">
                <div className="absolute top-4 left-4 z-10">
                    <h2 className="text-lg font-semibold text-white">Live Anatomy Preview</h2>
                    <p className="text-gray-400 text-sm">Updates as you answer questions</p>
                </div>

                {/* System Status Legend */}
                <div className="absolute bottom-4 left-4 z-10 space-y-1">
                    <div className="flex items-center gap-2 text-xs">
                        <span className="w-3 h-3 rounded-full bg-green-500"></span>
                        <span className="text-gray-400">Healthy</span>
                    </div>
                    <div className="flex items-center gap-2 text-xs">
                        <span className="w-3 h-3 rounded-full bg-yellow-500"></span>
                        <span className="text-gray-400">Needs Attention</span>
                    </div>
                    <div className="flex items-center gap-2 text-xs">
                        <span className="w-3 h-3 rounded-full bg-red-500"></span>
                        <span className="text-gray-400">Critical</span>
                    </div>
                    <div className="flex items-center gap-2 text-xs">
                        <span className="w-3 h-3 rounded-full bg-gray-500"></span>
                        <span className="text-gray-400">Unknown</span>
                    </div>
                </div>

                <Canvas camera={{ position: [0, 0, 4], fov: 50 }}>
                    <Suspense fallback={null}>
                        <AnatomyModel systemStatus={systemStatus} />
                        <OrbitControls enableZoom={true} enablePan={false} />
                    </Suspense>
                </Canvas>
            </div>

            {/* Questionnaire */}
            <div className="flex flex-col">
                {/* Progress */}
                <div className="mb-4">
                    <div className="flex justify-between items-center mb-2">
                        <span className="text-sm text-gray-400">Question {currentQuestion + 1} of {questions.length}</span>
                        <span className="text-sm text-cyan-400">{Math.round((currentQuestion / questions.length) * 100)}%</span>
                    </div>
                    <div className="w-full bg-gray-800 rounded-full h-2">
                        <motion.div
                            className="bg-gradient-to-r from-cyan-500 to-purple-500 h-2 rounded-full"
                            initial={{ width: 0 }}
                            animate={{ width: `${questions.length > 0 ? ((currentQuestion + 1) / questions.length) * 100 : 0}%` }}
                        />
                    </div>
                </div>

                {/* Question Card */}
                <div className="flex-1 bg-gray-900/50 rounded-2xl border border-gray-800 p-6">
                    <AnimatePresence mode="wait">
                        <motion.div
                            key={currentQuestion}
                            initial={{ opacity: 0, x: 20 }}
                            animate={{ opacity: 1, x: 0 }}
                            exit={{ opacity: 0, x: -20 }}
                            className="h-full flex flex-col"
                        >
                            {/* Question Header */}
                            <div className="flex items-center gap-3 mb-6">
                                <div
                                    className="w-12 h-12 rounded-xl flex items-center justify-center"
                                    style={{ backgroundColor: `${currentQ.color}20` }}
                                >
                                    <currentQ.icon className="w-6 h-6" style={{ color: currentQ.color }} />
                                </div>
                                <div>
                                    <h2 className="text-xl font-semibold text-white">{currentQ.question}</h2>
                                    <span className="text-sm text-gray-400 capitalize">{currentQ.system} System</span>
                                </div>
                            </div>

                            {/* Options */}
                            <div className="flex-1 space-y-3">
                                {currentQ.options.map((option) => (
                                    <button
                                        key={option.value}
                                        onClick={() => handleAnswer(currentQ.id, option.value)}
                                        className={`w-full text-left p-4 rounded-xl border transition-all ${currentAnswer === option.value
                                            ? 'bg-cyan-500/20 border-cyan-500 text-white'
                                            : 'bg-gray-800/50 border-gray-700 text-gray-300 hover:border-gray-600'
                                            }`}
                                    >
                                        <div className="flex items-center justify-between">
                                            <span>{option.label}</span>
                                            {currentAnswer === option.value && (
                                                <Check className="w-5 h-5 text-cyan-400" />
                                            )}
                                        </div>
                                    </button>
                                ))}
                            </div>

                            {/* Navigation */}
                            <div className="flex justify-between mt-6">
                                <button
                                    onClick={prevQuestion}
                                    disabled={currentQuestion === 0}
                                    className={`flex items-center gap-2 px-5 py-2.5 rounded-xl transition-all ${currentQuestion === 0
                                        ? 'bg-gray-800 text-gray-600 cursor-not-allowed'
                                        : 'bg-gray-800 text-white hover:bg-gray-700'
                                        }`}
                                >
                                    <ChevronLeft className="w-4 h-4" /> Back
                                </button>
                                <button
                                    onClick={nextQuestion}
                                    disabled={!currentAnswer}
                                    className={`flex items-center gap-2 px-5 py-2.5 rounded-xl transition-all ${!currentAnswer
                                        ? 'bg-gray-700 text-gray-500 cursor-not-allowed'
                                        : 'bg-gradient-to-r from-cyan-500 to-purple-500 text-white hover:opacity-90'
                                        }`}
                                >
                                    {currentQuestion === questions.length - 1 ? 'Complete' : 'Next'}
                                    <ChevronRight className="w-4 h-4" />
                                </button>
                            </div>
                        </motion.div>
                    </AnimatePresence>
                </div>
            </div>
        </div>
    );
}
