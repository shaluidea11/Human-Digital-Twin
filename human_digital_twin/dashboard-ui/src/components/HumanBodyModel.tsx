'use client';

import React, { useRef, useMemo } from 'react';
import { useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import * as THREE from 'three';

/**
 * OrganVisualState type matching the API response
 */
interface OrganVisualState {
    organ_id: string;
    status: 'stable' | 'stressed' | 'critical';
    intensity: number;
    color_hint: 'green' | 'yellow' | 'orange' | 'red';
    pulse_rate: number | null;
    display_name: string;
    contributing_factors: string[];
    confidence: number;
}

/**
 * Anatomically accurate organ definition
 * Positions are based on real human anatomy proportions
 * Using a 2m tall body model as reference
 */
interface OrganDefinition {
    name: string;
    displayName: string;
    position: [number, number, number];  // [x, y, z] - anatomically accurate
    scale: [number, number, number];     // [width, height, depth]
    shape: 'sphere' | 'ellipsoid' | 'box' | 'torus';  // Approximate shape
    color: string;
    description: string;
}

/**
 * ANATOMICALLY ACCURATE organ positions
 * Based on medical reference: organs positioned relative to spine center
 * Y=0 is at pelvis level, Y=2 is top of head
 */
export const ORGANS: OrganDefinition[] = [
    // BRAIN - Fills cranial cavity
    {
        name: 'brain',
        displayName: 'Brain',
        position: [0, 1.75, 0],
        scale: [0.14, 0.12, 0.15],
        shape: 'ellipsoid',
        color: '#f472b6',
        description: 'Central nervous system control center'
    },
    // HEART - Left-center chest, tilted left
    {
        name: 'heart',
        displayName: 'Heart',
        position: [-0.06, 1.25, 0.08],
        scale: [0.08, 0.1, 0.07],
        shape: 'ellipsoid',
        color: '#ef4444',
        description: 'Pumps blood throughout the circulatory system'
    },
    // LEFT LUNG - Left chest cavity
    {
        name: 'left_lung',
        displayName: 'Left Lung',
        position: [-0.12, 1.28, 0],
        scale: [0.1, 0.18, 0.1],
        shape: 'ellipsoid',
        color: '#60a5fa',
        description: 'Oxygenates blood, smaller due to heart'
    },
    // RIGHT LUNG - Right chest cavity (slightly larger)
    {
        name: 'right_lung',
        displayName: 'Right Lung',
        position: [0.12, 1.28, 0],
        scale: [0.11, 0.18, 0.1],
        shape: 'ellipsoid',
        color: '#3b82f6',
        description: 'Oxygenates blood, three lobes'
    },
    // LIVER - Upper right abdomen, under ribs
    {
        name: 'liver',
        displayName: 'Liver',
        position: [0.1, 0.95, 0.06],
        scale: [0.15, 0.1, 0.08],
        shape: 'ellipsoid',
        color: '#a855f7',
        description: 'Metabolizes nutrients, detoxifies blood'
    },
    // STOMACH - Upper left abdomen
    {
        name: 'stomach',
        displayName: 'Stomach',
        position: [-0.08, 0.88, 0.08],
        scale: [0.08, 0.1, 0.07],
        shape: 'ellipsoid',
        color: '#fbbf24',
        description: 'Digests food with acid and enzymes'
    },
    // SPLEEN - Left side, behind stomach
    {
        name: 'spleen',
        displayName: 'Spleen',
        position: [-0.15, 0.9, -0.02],
        scale: [0.05, 0.08, 0.04],
        shape: 'ellipsoid',
        color: '#7c3aed',
        description: 'Filters blood, immune function'
    },
    // PANCREAS - Behind stomach, horizontal
    {
        name: 'pancreas',
        displayName: 'Pancreas',
        position: [0, 0.82, 0],
        scale: [0.12, 0.03, 0.03],
        shape: 'box',
        color: '#fcd34d',
        description: 'Produces insulin and digestive enzymes'
    },
    // LEFT KIDNEY - Left posterior abdomen
    {
        name: 'left_kidney',
        displayName: 'Left Kidney',
        position: [-0.1, 0.75, -0.06],
        scale: [0.04, 0.07, 0.03],
        shape: 'ellipsoid',
        color: '#34d399',
        description: 'Filters blood, produces urine'
    },
    // RIGHT KIDNEY - Right posterior abdomen (slightly lower due to liver)
    {
        name: 'right_kidney',
        displayName: 'Right Kidney',
        position: [0.1, 0.72, -0.06],
        scale: [0.04, 0.07, 0.03],
        shape: 'ellipsoid',
        color: '#10b981',
        description: 'Filters blood, produces urine'
    },
    // SMALL INTESTINE - Central abdomen
    {
        name: 'small_intestine',
        displayName: 'Small Intestine',
        position: [0, 0.55, 0.05],
        scale: [0.12, 0.12, 0.06],
        shape: 'torus',
        color: '#22d3d1',
        description: 'Absorbs nutrients from digested food'
    },
    // LARGE INTESTINE / COLON - Frames small intestine
    {
        name: 'colon',
        displayName: 'Large Intestine',
        position: [0, 0.5, 0.04],
        scale: [0.16, 0.16, 0.05],
        shape: 'torus',
        color: '#14b8a6',
        description: 'Absorbs water, forms feces'
    },
    // BLADDER - Lower pelvis, front
    {
        name: 'bladder',
        displayName: 'Bladder',
        position: [0, 0.25, 0.08],
        scale: [0.06, 0.05, 0.05],
        shape: 'sphere',
        color: '#818cf8',
        description: 'Stores urine until excretion'
    },
];

/**
 * Map old organ names to new API organ IDs
 */
const ORGAN_ID_ALIAS: Record<string, string[]> = {
    'brain': ['brain'],
    'heart': ['heart'],
    'lungs': ['left_lung', 'right_lung'],
    'left_lung': ['left_lung', 'lungs'],
    'right_lung': ['right_lung', 'lungs'],
    'liver': ['liver'],
    'stomach': ['stomach'],
    'kidney': ['left_kidney', 'right_kidney'],
    'kidneys': ['left_kidney', 'right_kidney'],
    'left_kidney': ['left_kidney', 'kidney', 'kidneys'],
    'right_kidney': ['right_kidney', 'kidney', 'kidneys'],
    'pancreas': ['pancreas'],
    'intestines': ['small_intestine', 'colon'],
    'small_intestine': ['small_intestine', 'intestines'],
    'colon': ['colon', 'intestines'],
    'bladder': ['bladder'],
    'spleen': ['spleen'],
};

/**
 * Map color_hint from API to hex colors
 */
const COLOR_HINT_MAP: Record<string, string> = {
    green: '#22c55e',
    yellow: '#eab308',
    orange: '#f97316',
    red: '#ef4444',
};

interface HumanBodyModelProps {
    selectedOrgan: string | null;
    onOrganClick: (organ: string) => void;
    autoRotate?: boolean;
    organStates?: OrganVisualState[];
    activeMedicationEffects?: string[];
    visualMode?: 'live' | 'historical' | 'simulation' | 'report';
}

/**
 * Individual Organ Mesh Component
 * BACKEND-BOUND: Visual properties derived from Visual State API
 * - Color = organ stress (color_hint from API)
 * - Size/Glow = intensity (0-1 from API)
 * - Pulse = activity (pulse_rate or status from API)
 */
function OrganMesh({
    organ,
    isSelected,
    visualProps,
    onClick,
    visualMode = 'live',
}: {
    organ: OrganDefinition;
    isSelected: boolean;
    visualProps: {
        color: string;
        intensity: number;
        status: string;
        hasApiData: boolean;
        factors: string[];
        pulseRate: number | null;
    };
    onClick: () => void;
    visualMode?: 'live' | 'historical' | 'simulation' | 'report';
}) {
    const meshRef = useRef<THREE.Mesh>(null);

    // SIZE SCALING based on intensity (1.0 to 1.15x)
    const sizeScale = visualProps.hasApiData
        ? 1 + (visualProps.intensity * 0.15)
        : 0.9; // Smaller if no data

    // GLOW intensity based on API intensity (stronger for higher stress)
    const emissiveIntensity = isSelected
        ? 1.0  // Full glow when selected
        : visualProps.hasApiData
            ? 0.3 + (visualProps.intensity * 0.7)  // 0.3 to 1.0 based on intensity
            : 0.05; // Almost no glow if no backend data

    // PULSE animation based on status or pulse_rate from API
    useFrame((state) => {
        if (meshRef.current && visualProps.hasApiData) {
            // Use pulse_rate from API if available, otherwise derive from status
            const basePulseRate = visualProps.pulseRate ||
                (visualProps.status === 'critical' ? 3 :
                    visualProps.status === 'stressed' ? 1.5 : 0.5);

            const pulseAmount = visualProps.status === 'critical' ? 0.1 :
                visualProps.status === 'stressed' ? 0.06 : 0.02;

            const pulse = 1 + Math.sin(state.clock.elapsedTime * basePulseRate) * pulseAmount;

            // Apply size scale AND pulse
            meshRef.current.scale.set(
                organ.scale[0] * sizeScale * pulse,
                organ.scale[1] * sizeScale * pulse,
                organ.scale[2] * sizeScale * pulse
            );
        } else if (meshRef.current) {
            // Static size for non-connected organs
            meshRef.current.scale.set(
                organ.scale[0] * sizeScale,
                organ.scale[1] * sizeScale,
                organ.scale[2] * sizeScale
            );
        }
    });

    // Create geometry based on shape
    const geometry = useMemo(() => {
        switch (organ.shape) {
            case 'sphere':
                return <sphereGeometry args={[1, 24, 24]} />;
            case 'ellipsoid':
                return <sphereGeometry args={[1, 24, 24]} />;
            case 'box':
                return <boxGeometry args={[1, 1, 1]} />;
            case 'torus':
                return <torusGeometry args={[1, 0.3, 12, 24]} />;
            default:
                return <sphereGeometry args={[1, 24, 24]} />;
        }
    }, [organ.shape]);

    return (
        <mesh
            ref={meshRef}
            position={organ.position}
            scale={organ.scale} // Base scale, animated in useFrame
            onClick={(e) => { e.stopPropagation(); onClick(); }}
            onPointerOver={(e) => { e.stopPropagation(); document.body.style.cursor = 'pointer'; }}
            onPointerOut={() => { document.body.style.cursor = 'auto'; }}
        >
            {geometry}
            <meshStandardMaterial
                color={visualProps.hasApiData ? visualProps.color : '#374151'}
                emissive={visualProps.hasApiData ? visualProps.color : '#1f2937'}
                emissiveIntensity={
                    visualMode === 'simulation'
                        ? emissiveIntensity * 1.3  // Brighter for simulation
                        : visualMode === 'historical'
                            ? emissiveIntensity * 0.7  // Dimmer for historical
                            : emissiveIntensity
                }
                roughness={visualMode === 'simulation' ? 0.2 : 0.3}
                metalness={visualMode === 'simulation' ? 0.5 : 0.4}
                transparent={true}
                opacity={
                    !visualProps.hasApiData ? 0.25 :
                        visualMode === 'simulation' ? 0.85 :  // Slightly transparent for simulation
                            visualMode === 'historical' ? 0.75 :  // More transparent for historical
                                0.95
                }
            />

            {/* Simulation mode indicator - dashed ring */}
            {visualMode === 'simulation' && visualProps.hasApiData && (
                <mesh position={[0, 0, 0]} scale={[1.25, 1.25, 0.05]}>
                    <ringGeometry args={[0.9, 1, 16]} />
                    <meshBasicMaterial color="#a855f7" transparent opacity={0.6} />
                </mesh>
            )}

            {/* Tooltip on selection */}
            {isSelected && (
                <Html distanceFactor={2.5} center>
                    <div className="bg-black/90 backdrop-blur-md text-white px-4 py-3 rounded-xl text-sm whitespace-nowrap border border-white/20 shadow-2xl min-w-[200px]">
                        <p className="font-bold text-base tracking-wide">{organ.displayName}</p>
                        <p className="text-[11px] text-slate-300 mt-1">{organ.description}</p>

                        {visualProps.hasApiData ? (
                            <>
                                <div className="flex items-center justify-between mt-2 pt-2 border-t border-white/10">
                                    <span className={`text-xs font-semibold uppercase ${visualProps.status === 'stable' ? 'text-green-400' :
                                        visualProps.status === 'stressed' ? 'text-orange-400' : 'text-red-400'
                                        }`}>
                                        {visualProps.status}
                                    </span>
                                    <span className={`text-[10px] flex items-center gap-1 ${visualMode === 'simulation' ? 'text-purple-400' :
                                        visualMode === 'historical' ? 'text-amber-400' :
                                            visualMode === 'report' ? 'text-blue-400' : 'text-cyan-400'
                                        }`}>
                                        <span className={`w-1.5 h-1.5 rounded-full ${visualMode === 'simulation' ? 'bg-purple-400 animate-ping' :
                                            visualMode === 'historical' ? 'bg-amber-400' :
                                                visualMode === 'report' ? 'bg-blue-400' : 'bg-cyan-400 animate-pulse'
                                            }`} />
                                        {visualMode === 'simulation' ? 'SIMULATION' :
                                            visualMode === 'historical' ? 'HISTORICAL' :
                                                visualMode === 'report' ? 'FROM REPORT' : 'LIVE'}
                                    </span>
                                </div>
                                <div className="flex items-center gap-2 mt-2 text-[10px] text-zinc-400">
                                    <span>Intensity: <span className="text-white">{(visualProps.intensity * 100).toFixed(0)}%</span></span>
                                </div>
                                {visualProps.factors.length > 0 && (
                                    <p className="text-[10px] text-orange-300 mt-2 border-t border-white/10 pt-2">
                                        ⚠ {visualProps.factors[0]}
                                    </p>
                                )}
                            </>
                        ) : (
                            <div className="mt-2 pt-2 border-t border-white/10 text-center">
                                <span className="text-[10px] text-zinc-500">No backend data</span>
                            </div>
                        )}
                    </div>
                </Html>
            )}
        </mesh>
    );
}

/**
 * Human Body Wireframe Shell
 */
function BodyShell() {
    return (
        <group>
            {/* Head */}
            <mesh position={[0, 1.75, 0]}>
                <sphereGeometry args={[0.16, 24, 24]} />
                <meshStandardMaterial color="#475569" transparent opacity={0.12} wireframe />
            </mesh>

            {/* Neck */}
            <mesh position={[0, 1.55, 0]}>
                <cylinderGeometry args={[0.06, 0.08, 0.12, 12]} />
                <meshStandardMaterial color="#475569" transparent opacity={0.1} wireframe />
            </mesh>

            {/* Torso - Ribcage */}
            <mesh position={[0, 1.25, 0]}>
                <cylinderGeometry args={[0.2, 0.25, 0.35, 16]} />
                <meshStandardMaterial color="#475569" transparent opacity={0.08} wireframe />
            </mesh>

            {/* Torso - Abdomen */}
            <mesh position={[0, 0.85, 0]}>
                <cylinderGeometry args={[0.22, 0.2, 0.4, 16]} />
                <meshStandardMaterial color="#475569" transparent opacity={0.08} wireframe />
            </mesh>

            {/* Pelvis */}
            <mesh position={[0, 0.55, 0]}>
                <cylinderGeometry args={[0.2, 0.22, 0.2, 16]} />
                <meshStandardMaterial color="#475569" transparent opacity={0.08} wireframe />
            </mesh>

            {/* Spine indicator */}
            <mesh position={[0, 1.1, -0.1]}>
                <boxGeometry args={[0.03, 0.9, 0.02]} />
                <meshStandardMaterial color="#64748b" transparent opacity={0.15} />
            </mesh>
        </group>
    );
}

/**
 * HumanBodyModel - Anatomically accurate 3D human body with organ visualization
 */
export default function HumanBodyModel({
    selectedOrgan,
    onOrganClick,
    autoRotate = true,
    organStates = [],
    activeMedicationEffects = [],
    visualMode = 'live'
}: HumanBodyModelProps) {
    const groupRef = useRef<THREE.Group>(null);

    // Gentle rotation
    useFrame((state) => {
        if (groupRef.current && autoRotate) {
            groupRef.current.rotation.y = Math.sin(state.clock.elapsedTime * 0.1) * 0.2;
        }
    });

    /**
     * Get visual properties from API state
     */
    const getOrganVisualProps = (organName: string) => {
        // Check all possible aliases for this organ
        const aliases = ORGAN_ID_ALIAS[organName] || [organName];

        for (const alias of aliases) {
            const apiState = organStates.find(s => s.organ_id === alias);
            if (apiState) {
                return {
                    color: COLOR_HINT_MAP[apiState.color_hint] || '#64748b',
                    intensity: apiState.intensity,
                    status: apiState.status,
                    factors: apiState.contributing_factors,
                    hasApiData: true,
                    pulseRate: apiState.pulse_rate,  // From API
                };
            }
        }

        // Fallback - NO backend data, ghost appearance
        const organ = ORGANS.find(o => o.name === organName);
        return {
            color: organ?.color || '#64748b',
            intensity: 0.2,
            status: 'stable' as const,
            factors: [] as string[],
            hasApiData: false,
            pulseRate: null,  // No API data
        };
    };

    return (
        <group ref={groupRef} position={[0, -0.9, 0]}>
            {/* Wireframe body shell */}
            <BodyShell />

            {/* Anatomically positioned organs */}
            {ORGANS.map((organ) => {
                const visualProps = getOrganVisualProps(organ.name);
                const isSelected = selectedOrgan === organ.name;

                return (
                    <OrganMesh
                        key={organ.name}
                        organ={organ}
                        isSelected={isSelected}
                        visualProps={visualProps}
                        onClick={() => onOrganClick(organ.name)}
                        visualMode={visualMode}
                    />
                );
            })}
        </group>
    );
}

export type { OrganDefinition };

