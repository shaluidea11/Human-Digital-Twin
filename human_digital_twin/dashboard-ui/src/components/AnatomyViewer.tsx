'use client';

import { useState, Suspense, useCallback } from 'react';
import { motion } from 'framer-motion';
import { Canvas } from '@react-three/fiber';
import { OrbitControls, Environment } from '@react-three/drei';
import { Brain, Maximize2, RotateCcw, RefreshCw, AlertCircle, Minimize2 } from 'lucide-react';
import HumanBodyModel, { ORGANS } from './HumanBodyModel';
import WhyPanel from './WhyPanel';
import { useVisualState, OrganVisualState } from '@/hooks/useVisualState';

/**
 * Scene component for 3D rendering
 */
function Scene({
    selectedOrgan,
    onOrganClick,
    organStates,
    activeMedicationEffects,
    visualMode = 'live'
}: {
    selectedOrgan: string | null;
    onOrganClick: (organ: string) => void;
    organStates: OrganVisualState[];
    activeMedicationEffects: string[];
    visualMode?: 'live' | 'historical' | 'simulation' | 'report';
}) {
    return (
        <>
            <ambientLight intensity={0.5} />
            <pointLight position={[10, 10, 10]} intensity={1} />
            <pointLight position={[-10, -10, -10]} intensity={0.5} />
            <HumanBodyModel
                selectedOrgan={selectedOrgan}
                onOrganClick={onOrganClick}
                organStates={organStates}
                activeMedicationEffects={activeMedicationEffects}
                visualMode={visualMode}
            />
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

interface AnatomyViewerProps {
    patientId?: string;
    isLarge?: boolean;  // For overview page - larger size
}

/**
 * AnatomyViewer - 3D anatomy visualization with integrated explanation panel
 * 
 * Connected to Visual State API for real-time updates.
 * Shows WHY each organ is in its current state.
 * Shows medication effects with toggle to visualize improvement.
 */
export default function AnatomyViewer({ patientId = 'demo-patient-1', isLarge = false }: AnatomyViewerProps) {
    const [selectedOrgan, setSelectedOrgan] = useState<string | null>(null);
    const [isFullscreen, setIsFullscreen] = useState(false);
    const [activeMedicationEffects, setActiveMedicationEffects] = useState<string[]>([]);

    // Fetch visual state from API - SINGLE SOURCE OF TRUTH
    const {
        visualState,
        loading,
        error,
        refetch,
        lastUpdated,
        mode,
        getModeStyles,
        applySimulation,
        clearSimulation,
        scrubToTimestamp,
        returnToLive
    } = useVisualState(patientId);

    /**
     * Get selected organ state from API data
     */
    const getSelectedOrganData = useCallback((): OrganVisualState | null => {
        if (!selectedOrgan || !visualState) return null;
        return visualState.organs.find(o => o.organ_id === selectedOrgan) ?? null;
    }, [selectedOrgan, visualState]);

    /**
     * Toggle medication effect visualization on 3D model
     */
    const handleMedicationEffectToggle = useCallback((medicationId: string, showEffect: boolean) => {
        setActiveMedicationEffects(prev =>
            showEffect
                ? [...prev, medicationId]
                : prev.filter(id => id !== medicationId)
        );
    }, []);

    const selectedOrganData = getSelectedOrganData();

    // Transform API medication effects for the panel
    const medicationEffects = visualState?.medication_effects?.map(m => ({
        medicationId: m.medicationId,
        name: m.name,
        effect: m.effect,
        percentage: m.percentage,
        description: m.description,
    })) || [];

    // Determine height based on size mode
    const canvasHeight = isLarge ? 'h-[550px]' : 'h-64';
    const containerClass = isLarge
        ? "glass-premium rounded-3xl p-6 relative overflow-hidden"
        : "glass-premium rounded-3xl p-6 h-full relative overflow-hidden";

    // Loading state
    if (loading && !visualState) {
        return (
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className={`${containerClass} flex items-center justify-center`}
            >
                <div className="flex items-center gap-3 text-zinc-400">
                    <RefreshCw className="w-5 h-5 animate-spin text-indigo-500" />
                    Loading anatomy data...
                </div>
            </motion.div>
        );
    }

    // Error state
    if (error && !visualState) {
        return (
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className={`${containerClass} flex items-center justify-center border-red-800/50`}
            >
                <div className="text-center">
                    <AlertCircle className="w-8 h-8 text-red-500 mx-auto mb-2" />
                    <p className="text-red-400 font-medium">Failed to load organ data</p>
                    <p className="text-zinc-500 text-sm mt-1">{error}</p>
                    <button
                        onClick={refetch}
                        className="mt-3 px-3 py-1 bg-red-500/10 text-red-400 rounded text-sm hover:bg-red-500/20 border border-red-500/20 transition-colors"
                    >
                        Retry
                    </button>
                </div>
            </motion.div>
        );
    }

    // Fullscreen mode
    if (isFullscreen) {
        return (
            <div className="fixed inset-0 z-50 bg-black/95 backdrop-blur-3xl flex flex-col">
                <div className="flex items-center justify-between p-4 border-b border-white/5">
                    <div className="flex items-center gap-3">
                        <div className="p-2 rounded-lg bg-indigo-500/20">
                            <Brain className="w-6 h-6 text-indigo-400" />
                        </div>
                        <h2 className="text-xl font-bold text-white font-[Outfit]">3D Anatomy Viewer</h2>
                        <span className={`text-xs px-2 py-0.5 rounded ${getModeStyles().indicatorColor === '#22c55e' ? 'bg-green-500/20 text-green-400' : getModeStyles().indicatorColor === '#a855f7' ? 'bg-purple-500/20 text-purple-400' : getModeStyles().indicatorColor === '#f59e0b' ? 'bg-amber-500/20 text-amber-400' : 'bg-blue-500/20 text-blue-400'}`}>
                            {getModeStyles().label}
                        </span>
                    </div>
                    <button
                        onClick={() => setIsFullscreen(false)}
                        className="p-2 rounded-lg bg-white/5 border border-white/5 hover:bg-white/10 transition-colors"
                    >
                        <Minimize2 className="w-5 h-5 text-zinc-400" />
                    </button>
                </div>
                <div className="flex-1 grid grid-cols-12 gap-4 p-4">
                    <div className="col-span-8 bg-zinc-900/50 rounded-2xl overflow-hidden border border-white/5 relative">
                        {/* Grid Background */}
                        <div className="absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.02)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.02)_1px,transparent_1px)] bg-[size:40px_40px] pointer-events-none" />

                        <Canvas camera={{ position: [0, 0.5, 3], fov: 50 }}>
                            <Suspense fallback={null}>
                                <Scene
                                    selectedOrgan={selectedOrgan}
                                    onOrganClick={setSelectedOrgan}
                                    organStates={visualState?.organs || []}
                                    activeMedicationEffects={activeMedicationEffects}
                                    visualMode={mode}
                                />
                            </Suspense>
                        </Canvas>
                    </div>
                    <div className="col-span-4 h-full overflow-auto glass-card rounded-2xl p-4">
                        <WhyPanel
                            selectedOrgan={selectedOrganData}
                            organDisplayName={ORGANS.find(o => o.name === selectedOrgan)?.displayName}
                            className="h-full"
                        />
                    </div>
                </div>
            </div>
        );
    }

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className={containerClass}
        >
            {/* Background Glow */}
            <div className="absolute top-0 right-0 w-64 h-64 bg-indigo-500/10 rounded-full blur-3xl -z-10 pointer-events-none" />

            {/* Header */}
            <div className="flex items-center justify-between mb-4 relative z-10">
                <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-xl bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center">
                        <Brain className="w-5 h-5 text-indigo-400" />
                    </div>
                    <div>
                        <div className="flex items-center gap-2">
                            <h3 className="text-lg font-semibold text-white font-[Outfit]">3D Anatomy</h3>
                            <span className={`text-[10px] px-1.5 py-0.5 rounded font-medium ${getModeStyles().indicatorColor === '#22c55e' ? 'bg-green-500/20 text-green-400' : getModeStyles().indicatorColor === '#a855f7' ? 'bg-purple-500/20 text-purple-400' : getModeStyles().indicatorColor === '#f59e0b' ? 'bg-amber-500/20 text-amber-400' : 'bg-blue-500/20 text-blue-400'}`}>
                                {getModeStyles().label}
                            </span>
                        </div>
                        <p className="text-xs text-zinc-500">
                            Live Twin Simulation
                        </p>
                    </div>
                </div>
                <div className="flex gap-2">
                    <button
                        onClick={refetch}
                        className="p-2 rounded-lg bg-white/5 border border-white/5 hover:bg-white/10 transition-colors"
                        title="Refresh data"
                    >
                        <RefreshCw className="w-4 h-4 text-zinc-400" />
                    </button>
                    <button
                        onClick={() => setSelectedOrgan(null)}
                        className="p-2 rounded-lg bg-white/5 border border-white/5 hover:bg-white/10 transition-colors"
                        title="Reset View"
                    >
                        <RotateCcw className="w-4 h-4 text-zinc-400" />
                    </button>
                    <button
                        onClick={() => setIsFullscreen(true)}
                        className="p-2 rounded-lg bg-white/5 border border-white/5 hover:bg-white/10 transition-colors"
                        title="Fullscreen"
                    >
                        <Maximize2 className="w-4 h-4 text-zinc-400" />
                    </button>
                </div>
            </div>

            {/* Main Content - 3D Canvas + Explanation Panel */}
            <div className={`grid ${isLarge ? 'grid-cols-12' : 'grid-cols-12'} gap-4 relative z-10`}>
                {/* 3D Canvas */}
                <div className={`${isLarge ? 'col-span-8' : 'col-span-8'} bg-zinc-900/30 ${canvasHeight} rounded-xl overflow-hidden border border-white/5 relative`}>
                    {/* Grid Background */}
                    <div className="absolute inset-0 bg-[linear-gradient(rgba(255,255,255,0.02)_1px,transparent_1px),linear-gradient(90deg,rgba(255,255,255,0.02)_1px,transparent_1px)] bg-[size:20px_20px] pointer-events-none" />

                    <Canvas camera={{ position: [0, 0.5, 3], fov: 50 }}>
                        <Suspense fallback={null}>
                            <Scene
                                selectedOrgan={selectedOrgan}
                                onOrganClick={setSelectedOrgan}
                                organStates={visualState?.organs || []}
                                activeMedicationEffects={activeMedicationEffects}
                                visualMode={mode}
                            />
                        </Suspense>
                    </Canvas>

                    {/* Overlay Controls or Info */}
                    <div className="absolute bottom-4 left-4 pointer-events-none">
                        <div className="px-2 py-1 rounded bg-black/40 text-[10px] text-zinc-400 border border-white/5 backdrop-blur-sm">
                            Controls: Left Click to Select • Right Click to Rotate
                        </div>
                    </div>
                </div>

                {/* Why Panel - Shows WHY organ is in current state */}
                <div className={`${isLarge ? 'col-span-4' : 'col-span-4'} ${canvasHeight} overflow-auto`}>
                    <WhyPanel
                        selectedOrgan={selectedOrganData}
                        organDisplayName={ORGANS.find(o => o.name === selectedOrgan)?.displayName}
                        className="h-full"
                    />
                </div>
            </div>

            {/* Organ Quick Select - FROM API */}
            <div className="mt-4 flex gap-2 flex-wrap relative z-10">
                {visualState?.organs.map((organ) => (
                    <button
                        key={organ.organ_id}
                        onClick={() => setSelectedOrgan(organ.organ_id)}
                        className={`px-3 py-1.5 rounded-full text-xs transition-all flex items-center gap-1.5 border ${selectedOrgan === organ.organ_id
                            ? 'bg-indigo-500/20 text-indigo-300 border-indigo-500/30'
                            : 'bg-white/5 text-zinc-400 border-white/5 hover:border-white/10 hover:text-zinc-300'
                            }`}
                    >
                        {/* Status indicator dot */}
                        <span className={`w-1.5 h-1.5 rounded-full ${organ.color_hint === 'green' ? 'bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.5)]' :
                            organ.color_hint === 'yellow' ? 'bg-amber-500 shadow-[0_0_8px_rgba(245,158,11,0.5)]' :
                                organ.color_hint === 'orange' ? 'bg-orange-500 shadow-[0_0_8px_rgba(249,115,22,0.5)]' : 'bg-red-500 shadow-[0_0_8px_rgba(239,68,68,0.5)]'
                            }`} />
                        {organ.display_name}
                    </button>
                ))}
            </div>
        </motion.div>
    );
}
