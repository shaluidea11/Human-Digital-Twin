'use client';

import { useState, useRef, Suspense } from 'react';
import { motion } from 'framer-motion';
import { Canvas, useFrame } from '@react-three/fiber';
import { OrbitControls, Html, Environment } from '@react-three/drei';
import { Brain, Heart as HeartIcon, Maximize2, RotateCcw } from 'lucide-react';
import * as THREE from 'three';
import HumanBodyModel from './HumanBodyModel';

// HumanBody component moved to HumanBodyModel.tsx

function Scene({ selectedOrgan, onOrganClick }: { selectedOrgan: string | null; onOrganClick: (organ: string) => void }) {
    return (
        <>
            <ambientLight intensity={0.5} />
            <pointLight position={[10, 10, 10]} intensity={1} />
            <pointLight position={[-10, -10, -10]} intensity={0.5} />
            <HumanBodyModel selectedOrgan={selectedOrgan} onOrganClick={onOrganClick} />
            <OrbitControls
                enablePan={false}
                minDistance={2}
                maxDistance={5}
                minPolarAngle={Math.PI / 4}
                maxPolarAngle={Math.PI / 1.5}
            />
            <Environment preset="studio" />
        </>
    );
}

interface OrganMetric {
    label: string;
    value: string;
}

interface OrganStatus {
    status: string;
    metrics: OrganMetric[];
}

interface AnatomyViewerProps {
    organData?: Record<string, OrganStatus>;
}

const defaultOrganData: Record<string, OrganStatus> = {
    brain: { status: 'Healthy', metrics: [{ label: 'Cognitive', value: '95/100' }] },
    heart: { status: 'Healthy', metrics: [{ label: 'EF', value: '60%' }] },
    lungs: { status: 'Healthy', metrics: [{ label: 'SpO2', value: '98%' }] },
    liver: { status: 'Healthy', metrics: [{ label: 'ALT', value: 'Normal' }] },
    stomach: { status: 'Healthy', metrics: [{ label: 'Digestion', value: 'Good' }] },
    kidneys: { status: 'Healthy', metrics: [{ label: 'GFR', value: 'Normal' }] },
};

export default function AnatomyViewer({ organData = defaultOrganData }: AnatomyViewerProps) {
    const [selectedOrgan, setSelectedOrgan] = useState<string | null>(null);
    const [isFullscreen, setIsFullscreen] = useState(false);

    const getStatusColor = (status: string) => {
        switch (status) {
            case 'Healthy': return 'bg-emerald-500/20 text-emerald-400 border-emerald-500/30';
            case 'Good': return 'bg-lime-500/20 text-lime-400 border-lime-500/30';
            case 'Monitor': return 'bg-amber-500/20 text-amber-400 border-amber-500/30';
            default: return 'bg-zinc-700 text-zinc-300 border-zinc-600';
        }
    };

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="bg-zinc-900/80 backdrop-blur-xl border border-zinc-800 rounded-3xl p-6 h-full"
        >
            <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-violet-500 to-purple-600 flex items-center justify-center shadow-lg shadow-violet-500/20">
                        <Brain className="w-5 h-5 text-white" />
                    </div>
                    <div>
                        <h3 className="text-lg font-semibold text-white">3D Anatomy</h3>
                        <p className="text-sm text-zinc-500">Interactive body model</p>
                    </div>
                </div>
                <div className="flex gap-2">
                    <button
                        onClick={() => setSelectedOrgan(null)}
                        className="p-2 rounded-lg bg-zinc-800 border border-zinc-700 hover:border-zinc-600 transition-colors"
                    >
                        <RotateCcw className="w-4 h-4 text-zinc-400" />
                    </button>
                    <button
                        onClick={() => setIsFullscreen(!isFullscreen)}
                        className="p-2 rounded-lg bg-zinc-800 border border-zinc-700 hover:border-zinc-600 transition-colors"
                    >
                        <Maximize2 className="w-4 h-4 text-zinc-400" />
                    </button>
                </div>
            </div>

            <div className="grid grid-cols-12 gap-4">
                {/* 3D Canvas */}
                <div className="col-span-8 bg-gradient-to-br from-zinc-900 to-zinc-950 h-64 rounded-xl overflow-hidden border border-zinc-800">
                    <Canvas camera={{ position: [0, 0.5, 3], fov: 50 }}>
                        <Suspense fallback={null}>
                            <Scene selectedOrgan={selectedOrgan} onOrganClick={setSelectedOrgan} />
                        </Suspense>
                    </Canvas>
                </div>

                {/* Organ Info Panel */}
                <div className="col-span-4">
                    {selectedOrgan && organData[selectedOrgan] ? (
                        <motion.div
                            initial={{ opacity: 0, x: 20 }}
                            animate={{ opacity: 1, x: 0 }}
                            className="h-full bg-zinc-800/50 border border-zinc-700/50 rounded-xl p-4"
                        >
                            <h4 className="font-semibold text-white capitalize mb-2">
                                {selectedOrgan}
                            </h4>
                            <span className={`inline-block px-2 py-1 rounded-full text-xs font-medium mb-3 border ${getStatusColor(organData[selectedOrgan].status)}`}>
                                {organData[selectedOrgan].status}
                            </span>
                            <div className="space-y-2">
                                {organData[selectedOrgan].metrics.map((metric) => (
                                    <div key={metric.label} className="text-sm">
                                        <span className="text-zinc-500">{metric.label}</span>
                                        <span className="float-right font-medium text-white">{metric.value}</span>
                                    </div>
                                ))}
                            </div>
                        </motion.div>
                    ) : (
                        <div className="h-full bg-zinc-800/50 border border-zinc-700/50 rounded-xl p-4 flex items-center justify-center text-center">
                            <div>
                                <p className="text-zinc-400 text-sm">Click on an organ</p>
                                <p className="text-zinc-600 text-xs">to view health data</p>
                            </div>
                        </div>
                    )}
                </div>
            </div>

            {/* Organ Quick Select */}
            <div className="mt-4 flex gap-2 flex-wrap">
                {Object.keys(organData).map((organ) => (
                    <button
                        key={organ}
                        onClick={() => setSelectedOrgan(organ)}
                        className={`px-3 py-1 rounded-full text-sm transition-all ${selectedOrgan === organ
                            ? 'bg-gradient-to-r from-violet-500 to-purple-600 text-white shadow-lg shadow-violet-500/20'
                            : 'bg-zinc-800 text-zinc-400 border border-zinc-700 hover:border-zinc-600'
                            }`}
                    >
                        {organ.charAt(0).toUpperCase() + organ.slice(1)}
                    </button>
                ))}
            </div>
        </motion.div>
    );
}
