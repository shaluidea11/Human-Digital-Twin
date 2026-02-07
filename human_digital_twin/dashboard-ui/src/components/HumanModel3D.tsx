'use client';

import React, { useRef, useState } from 'react';
import * as THREE from 'three';

/**
 * Type definitions for Visual State
 */
interface OrganVisualState {
    organ_id: string;
    status: 'stable' | 'stressed' | 'critical';
    intensity: number;
    color_hint: 'green' | 'yellow' | 'orange' | 'red';
    pulse_rate: number | null;
    explanation_reference_id: string;
    display_name: string;
    contributing_factors: string[];
    confidence: number;
}

/**
 * Color mapping from color_hint to THREE.js colors
 */
const COLOR_MAP: Record<string, THREE.Color> = {
    green: new THREE.Color('#22c55e'),
    yellow: new THREE.Color('#eab308'),
    orange: new THREE.Color('#f97316'),
    red: new THREE.Color('#ef4444'),
};

/**
 * Emissive intensity based on status
 */
const EMISSIVE_MAP: Record<string, number> = {
    stable: 0.1,
    stressed: 0.3,
    critical: 0.5,
};

/**
 * Organ positions in the 3D human body (approximate anatomical positions)
 * Y axis: up is positive
 * Z axis: front is positive
 */
const ORGAN_POSITIONS: Record<string, [number, number, number]> = {
    brain: [0, 1.6, 0],
    heart: [-0.1, 0.3, 0.1],
    lungs: [0, 0.35, 0],
    liver: [0.15, -0.1, 0.05],
    kidney: [0, -0.3, -0.1],
    pancreas: [-0.1, -0.2, 0],
};

/**
 * Organ mesh scales
 */
const ORGAN_SCALES: Record<string, [number, number, number]> = {
    brain: [0.15, 0.12, 0.15],
    heart: [0.08, 0.1, 0.08],
    lungs: [0.25, 0.2, 0.12],
    liver: [0.14, 0.08, 0.1],
    kidney: [0.06, 0.1, 0.05],
    pancreas: [0.12, 0.04, 0.06],
};

interface OrganMeshProps {
    organState: OrganVisualState;
    isSelected: boolean;
    onClick: () => void;
}

/**
 * OrganMesh - Individual organ mesh component
 * 
 * Renders an organ as a 3D mesh with visual properties bound to VisualState.
 * All visual changes come from VisualState - NO hardcoded medical logic.
 */
export function OrganMesh({ organState, isSelected, onClick }: OrganMeshProps) {
    const meshRef = useRef<THREE.Mesh>(null);
    const [hovered, setHovered] = useState(false);

    // Get visual properties from state
    const baseColor = COLOR_MAP[organState.color_hint] || COLOR_MAP.green;
    const emissiveIntensity = EMISSIVE_MAP[organState.status] + (organState.intensity * 0.3);
    const position = ORGAN_POSITIONS[organState.organ_id] || [0, 0, 0];
    const scale = ORGAN_SCALES[organState.organ_id] || [0.1, 0.1, 0.1];

    // Animation for pulse (heart only)
    const pulseScale = organState.pulse_rate
        ? 1 + Math.sin(Date.now() * 0.001 * organState.pulse_rate * Math.PI * 2) * 0.05
        : 1;

    // Selection/hover highlight
    const finalScale = scale.map(s => s * (isSelected ? 1.15 : hovered ? 1.08 : 1) * pulseScale) as [number, number, number];

    return (
        <mesh
            ref={meshRef}
            position={position}
            scale={finalScale}
            onClick={(e) => {
                e.stopPropagation();
                onClick();
            }}
            onPointerOver={(e) => {
                e.stopPropagation();
                setHovered(true);
                document.body.style.cursor = 'pointer';
            }}
            onPointerOut={() => {
                setHovered(false);
                document.body.style.cursor = 'auto';
            }}
        >
            {/* Use different geometries for different organs */}
            {organState.organ_id === 'brain' && <sphereGeometry args={[1, 16, 12]} />}
            {organState.organ_id === 'heart' && <sphereGeometry args={[1, 12, 8]} />}
            {organState.organ_id === 'lungs' && <boxGeometry args={[1, 1, 0.6]} />}
            {organState.organ_id === 'liver' && <boxGeometry args={[1, 0.6, 0.8]} />}
            {organState.organ_id === 'kidney' && <capsuleGeometry args={[0.4, 0.8, 4, 8]} />}
            {organState.organ_id === 'pancreas' && <capsuleGeometry args={[0.3, 1.5, 4, 8]} />}

            <meshStandardMaterial
                color={baseColor}
                emissive={baseColor}
                emissiveIntensity={emissiveIntensity}
                transparent
                opacity={isSelected ? 1 : 0.85}
                roughness={0.4}
                metalness={0.1}
            />
        </mesh>
    );
}

interface HumanBodyOutlineProps {
    opacity?: number;
}

/**
 * HumanBodyOutline - Simple silhouette of human body for context
 */
export function HumanBodyOutline({ opacity = 0.1 }: HumanBodyOutlineProps) {
    return (
        <group>
            {/* Head */}
            <mesh position={[0, 1.6, 0]}>
                <sphereGeometry args={[0.12, 16, 12]} />
                <meshStandardMaterial color="#334155" transparent opacity={opacity} />
            </mesh>

            {/* Neck */}
            <mesh position={[0, 1.4, 0]}>
                <cylinderGeometry args={[0.04, 0.05, 0.15, 8]} />
                <meshStandardMaterial color="#334155" transparent opacity={opacity} />
            </mesh>

            {/* Torso */}
            <mesh position={[0, 0.8, 0]}>
                <capsuleGeometry args={[0.22, 0.8, 4, 8]} />
                <meshStandardMaterial color="#334155" transparent opacity={opacity} />
            </mesh>

            {/* Lower body */}
            <mesh position={[0, -0.2, 0]}>
                <capsuleGeometry args={[0.18, 0.4, 4, 8]} />
                <meshStandardMaterial color="#334155" transparent opacity={opacity} />
            </mesh>
        </group>
    );
}

interface HumanModel3DSceneProps {
    organStates: OrganVisualState[];
    selectedOrganId: string | null;
    onOrganClick: (organ: OrganVisualState) => void;
}

/**
 * HumanModel3DScene - The 3D scene content (must be used inside Canvas)
 */
export function HumanModel3DScene({ organStates, selectedOrganId, onOrganClick }: HumanModel3DSceneProps) {
    return (
        <>
            {/* Lighting */}
            <ambientLight intensity={0.4} />
            <directionalLight position={[5, 5, 5]} intensity={0.6} />
            <directionalLight position={[-5, 3, -5]} intensity={0.3} color="#38bdf8" />
            <pointLight position={[0, 2, 3]} intensity={0.5} color="#f0f9ff" />

            {/* Human body outline for context */}
            <HumanBodyOutline opacity={0.15} />

            {/* Organ meshes */}
            {organStates.map((organ) => (
                <OrganMesh
                    key={organ.organ_id}
                    organState={organ}
                    isSelected={selectedOrganId === organ.organ_id}
                    onClick={() => onOrganClick(organ)}
                />
            ))}
        </>
    );
}

export default HumanModel3DScene;
