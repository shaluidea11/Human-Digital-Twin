'use client';

import { useState, Suspense } from 'react';
import { motion } from 'framer-motion';
import { Brain, Heart, Eye, Maximize2, RotateCcw, ZoomIn, ZoomOut, Info, CheckCircle, AlertTriangle } from 'lucide-react';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Html, Environment } from '@react-three/drei';
import * as THREE from 'three';
import { useRef } from 'react';

interface AnatomyPageProps {
    patient: {
        name: string;
        age: number;
        conditions: string[];
    };
}

const getOrganStatus = (organ: string, conditions: string[] = []) => {
    const organConditions: Record<string, string[]> = {
        heart: ['High Blood Pressure', 'Hypertension', 'Arrhythmia'],
        lungs: ['Asthma', 'COPD', 'Bronchitis'],
        liver: ['Fatty Liver', 'Hepatitis'],
        kidneys: ['CKD', 'Kidney Stones'],
        brain: ['Migraine', 'Stroke'],
        stomach: ['GERD', 'Ulcer'],
        intestines: ['IBS', "Crohn's"],
        bladder: ['UTI']
    };

    const hasCondition = conditions.some(c => organConditions[organ]?.some(oc => c.toLowerCase().includes(oc.toLowerCase())));
    return hasCondition ? 'Monitor' : 'Healthy';
};

import HumanBodyModel, { ORGANS, OrganDefinition } from '../HumanBodyModel';


const getOrganInfo = (organ: string, status: string) => {
    const info: Record<string, { description: string; metrics: { label: string; value: string }[] }> = {
        brain: {
            description: status === 'Monitor' ? 'Monitoring neurological factors based on history.' : 'Neurological function normal.',
            metrics: [
                { label: 'Status', value: status },
                { label: 'Stress Level', value: 'Tracking...' },
            ],
        },
        heart: {
            description: status === 'Monitor' ? 'Cardiovascular monitoring active.' : 'Cardiovascular function optimal.',
            metrics: [
                { label: 'Heart Rate', value: 'See Vitals' },
                { label: 'Blood Pressure', value: 'See Vitals' },
            ],
        },
        lungs: {
            description: 'Respiratory status assessment.',
            metrics: [
                { label: 'Respiratory Rate', value: 'See Vitals' },
                { label: 'SpO2', value: 'See Vitals' },
            ],
        },
        liver: {
            description: 'Hepatic function overview.',
            metrics: [
                { label: 'Enzymes', value: 'Pending Lab' },
            ],
        },
        stomach: {
            description: 'Digestive health status.',
            metrics: [
                { label: 'Digestion', value: 'Normal' },
            ],
        },
        kidneys: {
            description: 'Renal function overview.',
            metrics: [
                { label: 'Hydration', value: 'Good' },
            ],
        },
        intestines: {
            description: 'Gastrointestinal health.',
            metrics: [
                { label: 'Regularity', value: 'Normal' },
            ],
        },
        bladder: {
            description: 'Urinary tract health.',
            metrics: [
                { label: 'Function', value: 'Normal' },
            ],
        },
    };
    return info[organ] || { description: '', metrics: [] };
};

// HumanBody component moved to HumanBodyModel.tsx

export default function AnatomyPage({ patient }: AnatomyPageProps) {
    const [selectedOrgan, setSelectedOrgan] = useState<string | null>('heart');
    const [viewMode, setViewMode] = useState<'3d' | 'systems'>('3d');
    const [isMaximized, setIsMaximized] = useState(false);
    const [zoomLevel, setZoomLevel] = useState(3);
    const [resetTrigger, setResetTrigger] = useState(0);

    const handleZoomIn = () => setZoomLevel(prev => Math.max(prev - 0.5, 1.5));
    const handleZoomOut = () => setZoomLevel(prev => Math.min(prev + 0.5, 5));
    const handleReset = () => {
        setZoomLevel(3);
        setSelectedOrgan(null);
        setResetTrigger(prev => prev + 1);
    };

    const CameraRig = ({ zoom }: { zoom: number }) => {
        useFrame((state) => {
            state.camera.position.z = THREE.MathUtils.lerp(state.camera.position.z, zoom, 0.1);
        });
        return null;
    };

    const systems = [
        { name: 'Cardiovascular', status: 'good', icon: Heart, color: 'text-red-500', details: 'Heart rate and blood pressure within normal range.', organs: ['Heart', 'Blood Vessels'] },
        { name: 'Neurological', status: 'healthy', icon: Brain, color: 'text-pink-500', details: 'Cognitive function and reflexes nominal.', organs: ['Brain', 'Nerves'] },
        { name: 'Respiratory', status: 'healthy', icon: Eye, color: 'text-blue-500', details: 'Oxygen saturation optimal.', organs: ['Lungs', 'Trachea'] },
        { name: 'Digestive', status: 'healthy', icon: Eye, color: 'text-orange-500', details: 'Metabolism active, no inflammation.', organs: ['Stomach', 'Liver', 'Intestines'] },
        { name: 'Renal', status: 'healthy', icon: Eye, color: 'text-green-500', details: 'Fluid balance maintained.', organs: ['Kidneys', 'Bladder'] },
        { name: 'Hepatic', status: 'monitor', icon: Eye, color: 'text-purple-500', details: 'Elevated liver enzymes detected.', organs: ['Liver'] },
    ];

    const selectedOrganStatus = selectedOrgan ? getOrganStatus(selectedOrgan, patient.conditions) : 'Healthy';
    const selectedOrganDetails = selectedOrgan ? getOrganInfo(selectedOrgan, selectedOrganStatus) : null;

    return (
        <motion.div
            key="anatomy"
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            className={`space-y-6 ${isMaximized ? 'fixed inset-4 z-50 bg-white shadow-2xl rounded-3xl p-6 overflow-y-auto' : ''}`}
        >
            {/* Header Controls */}
            <div className="flex items-center justify-between">
                <div className="flex gap-2">
                    <button
                        onClick={() => setViewMode('3d')}
                        className={`px-4 py-2 rounded-lg font-medium transition-colors ${viewMode === '3d' ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                            }`}
                    >
                        3D Model
                    </button>
                    <button
                        onClick={() => setViewMode('systems')}
                        className={`px-4 py-2 rounded-lg font-medium transition-colors ${viewMode === 'systems' ? 'bg-blue-600 text-white' : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                            }`}
                    >
                        Body Systems
                    </button>
                </div>
                {isMaximized && (
                    <button onClick={() => setIsMaximized(false)} className="p-2 bg-slate-100 rounded-full hover:bg-slate-200">
                        <Maximize2 className="w-5 h-5 text-slate-600" />
                    </button>
                )}
            </div>

            <div className="grid grid-cols-12 gap-6 h-full">
                {/* Main View Area */}
                <div className="col-span-12 lg:col-span-8 h-full flex flex-col">
                    {viewMode === '3d' ? (
                        <div className={`glass rounded-2xl p-6 flex flex-col ${isMaximized ? 'flex-grow' : 'h-[500px]'}`}>
                            <div className="flex items-center justify-between mb-4">
                                <h3 className="text-lg font-semibold text-slate-700">Interactive Anatomy Model</h3>
                                <div className="flex gap-2">
                                    <button onClick={handleZoomIn} className="p-2 rounded-lg bg-slate-100 hover:bg-slate-200 transition-colors">
                                        <ZoomIn className="w-4 h-4 text-slate-600" />
                                    </button>
                                    <button onClick={handleZoomOut} className="p-2 rounded-lg bg-slate-100 hover:bg-slate-200 transition-colors">
                                        <ZoomOut className="w-4 h-4 text-slate-600" />
                                    </button>
                                    <button onClick={handleReset} className="p-2 rounded-lg bg-slate-100 hover:bg-slate-200 transition-colors">
                                        <RotateCcw className="w-4 h-4 text-slate-600" />
                                    </button>
                                    <button onClick={() => setIsMaximized(!isMaximized)} className="p-2 rounded-lg bg-slate-100 hover:bg-slate-200 transition-colors">
                                        <Maximize2 className="w-4 h-4 text-slate-600" />
                                    </button>
                                </div>
                            </div>
                            <div className="anatomy-canvas flex-grow w-full rounded-xl overflow-hidden relative">
                                <Canvas camera={{ position: [0, 0.5, 3], fov: 50 }}>
                                    <Suspense fallback={null}>
                                        <ambientLight intensity={0.5} />
                                        <pointLight position={[10, 10, 10]} intensity={1} />
                                        <pointLight position={[-10, -10, -10]} intensity={0.5} />
                                        <HumanBodyModel selectedOrgan={selectedOrgan} onOrganClick={setSelectedOrgan} />
                                        <OrbitControls enablePan={true} minDistance={1.5} maxDistance={6} />
                                        <Environment preset="studio" />
                                        <CameraRig zoom={zoomLevel} />
                                    </Suspense>
                                </Canvas>
                                {/* Overlay instruction */}
                                <div className="absolute bottom-4 left-4 bg-black/50 text-white text-xs px-3 py-1 rounded-full backdrop-blur-sm pointer-events-none">
                                    Left Click to Rotate • Right Click to Pan • Scroll to Zoom
                                </div>
                            </div>

                            {/* Organ Quick Select */}
                            <div className="mt-4 flex gap-2 flex-wrap justify-center">
                                {ORGANS.map((organ: OrganDefinition) => (
                                    <button
                                        key={organ.name}
                                        onClick={() => setSelectedOrgan(organ.name)}
                                        className={`px-3 py-1.5 rounded-full text-sm transition-colors ${selectedOrgan === organ.name
                                            ? 'text-white'
                                            : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                                            }`}
                                        style={selectedOrgan === organ.name ? { backgroundColor: organ.color } : {}}
                                    >
                                        {organ.name.charAt(0).toUpperCase() + organ.name.slice(1)}
                                    </button>
                                ))}
                            </div>
                        </div>
                    ) : (
                        <div className="glass rounded-2xl p-6 h-full overflow-y-auto">
                            <div className="flex items-center justify-between mb-6">
                                <h3 className="text-xl font-bold text-slate-700">Detailed Body Systems</h3>
                                <span className="text-sm text-slate-500">Comprehensive Analysis</span>
                            </div>
                            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                {systems.map((system) => {
                                    const Icon = system.icon;
                                    return (
                                        <div key={system.name} className="p-4 bg-slate-50 rounded-xl border border-slate-100 hover:border-slate-300 transition-all hover:shadow-md cursor-pointer group">
                                            <div className="flex items-center justify-between mb-3">
                                                <div className="flex items-center gap-3">
                                                    <div className={`p-2 rounded-lg bg-white shadow-sm ${system.color}`}>
                                                        <Icon className="w-5 h-5" />
                                                    </div>
                                                    <h4 className="font-semibold text-slate-800">{system.name}</h4>
                                                </div>
                                                {system.status === 'healthy' || system.status === 'good' ? (
                                                    <CheckCircle className="w-5 h-5 text-green-500" />
                                                ) : (
                                                    <AlertTriangle className="w-5 h-5 text-yellow-500" />
                                                )}
                                            </div>
                                            <p className="text-sm text-slate-600 mb-3">{system.details}</p>
                                            <div className="flex flex-wrap gap-2">
                                                {system.organs.map(organ => (
                                                    <span key={organ} className="px-2 py-0.5 bg-white text-slate-500 text-xs rounded border border-slate-200">
                                                        {organ}
                                                    </span>
                                                ))}
                                            </div>
                                        </div>
                                    )
                                })}
                            </div>
                        </div>
                    )}
                </div>

                {/* Side Panel Details */}
                <div className="col-span-12 lg:col-span-4 space-y-4">
                    {/* Only show organ details if in 3D mode */}
                    {viewMode === '3d' && (
                        <>
                            {selectedOrgan && selectedOrganDetails ? (
                                <motion.div
                                    key={selectedOrgan}
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    className="glass rounded-2xl p-6"
                                >
                                    <div className="flex items-center justify-between mb-4">
                                        <h3 className="text-lg font-semibold text-slate-700 capitalize">{selectedOrgan}</h3>
                                        <span className={`px-3 py-1 rounded-full text-xs font-medium ${selectedOrganStatus === 'Healthy' ? 'bg-green-100 text-green-700' :
                                            'bg-yellow-100 text-yellow-700'
                                            }`}>
                                            {selectedOrganStatus}
                                        </span>
                                    </div>

                                    <p className="text-sm text-slate-600 mb-4">{selectedOrganDetails.description}</p>

                                    <div className="space-y-3">
                                        {selectedOrganDetails.metrics.map((metric) => (
                                            <div key={metric.label} className="flex justify-between items-center p-2 bg-slate-50 rounded-lg">
                                                <span className="text-sm text-slate-500">{metric.label}</span>
                                                <span className="font-semibold text-slate-800">{metric.value}</span>
                                            </div>
                                        ))}
                                    </div>
                                    <div className="mt-4 pt-4 border-t border-slate-100">
                                        <button className="w-full py-2 bg-slate-100 text-slate-600 rounded-lg text-sm font-medium hover:bg-slate-200 transition-colors flex items-center justify-center gap-2">
                                            <Info className="w-4 h-4" />
                                            View Full Report
                                        </button>
                                    </div>
                                </motion.div>
                            ) : (
                                <div className="glass rounded-2xl p-8 flex flex-col items-center justify-center text-center text-slate-400 min-h-[200px]">
                                    <Info className="w-8 h-8 mb-2 opacity-50" />
                                    <p>Select an organ from the model or list to view detailed metrics.</p>
                                </div>
                            )}
                        </>
                    )}

                    {/* Show quick system status summary always, but smaller version if in systems mode */}
                    <div className="glass rounded-2xl p-6">
                        <h4 className="font-semibold text-slate-700 mb-4">System Status</h4>
                        <div className="space-y-2 max-h-[300px] overflow-y-auto pr-2">
                            {systems.map((system) => {
                                const Icon = system.icon;
                                return (
                                    <div key={system.name} className="flex items-center justify-between p-3 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors cursor-pointer">
                                        <div className="flex items-center gap-3">
                                            <div className={`p-1.5 rounded-md ${system.color.replace('text-', 'bg-').replace('500', '100')}`}>
                                                <Icon className={`w-4 h-4 ${system.color}`} />
                                            </div>
                                            <span className="text-sm font-medium text-slate-700">{system.name}</span>
                                        </div>
                                        {system.status === 'healthy' || system.status === 'good' ? (
                                            <div className="flex items-center gap-2">
                                                <span className="text-xs text-green-600 font-medium hidden sm:inline">Normal</span>
                                                <CheckCircle className="w-4 h-4 text-green-500" />
                                            </div>
                                        ) : (
                                            <div className="flex items-center gap-2">
                                                <span className="text-xs text-yellow-600 font-medium hidden sm:inline">Check</span>
                                                <AlertTriangle className="w-4 h-4 text-yellow-500" />
                                            </div>
                                        )}
                                    </div>
                                );
                            })}
                        </div>
                    </div>
                </div>
            </div>
        </motion.div>
    );
}
