'use client';

import React, { useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import { Html } from '@react-three/drei';
import * as THREE from 'three';

export interface Organ {
    name: string;
    position: [number, number, number];
    color: string;
    size: number;
}

// Optimized organ positions for the new humanoid scale
export const defaultOrgans: Organ[] = [
    { name: 'brain', position: [0, 1.65, 0.05], color: '#ec4899', size: 0.13 },
    { name: 'heart', position: [0.05, 1.05, 0.15], color: '#ef4444', size: 0.11 },
    { name: 'lungs', position: [0, 1.1, 0.05], color: '#3b82f6', size: 0.22 },
    { name: 'liver', position: [0.15, 0.85, 0.1], color: '#8b5cf6', size: 0.14 },
    { name: 'stomach', position: [-0.15, 0.8, 0.1], color: '#f59e0b', size: 0.12 },
    { name: 'kidneys', position: [0, 0.65, -0.1], color: '#10b981', size: 0.09 },
    { name: 'intestines', position: [0, 0.5, 0.12], color: '#06b6d4', size: 0.16 },
    { name: 'bladder', position: [0, 0.2, 0.1], color: '#6366f1', size: 0.08 },
];

interface HumanBodyModelProps {
    selectedOrgan: string | null;
    onOrganClick: (organ: string) => void;
    autoRotate?: boolean;
}

export default function HumanBodyModel({ selectedOrgan, onOrganClick, autoRotate = true }: HumanBodyModelProps) {
    const groupRef = useRef<THREE.Group>(null);

    useFrame((state) => {
        if (groupRef.current && autoRotate) {
            groupRef.current.rotation.y = Math.sin(state.clock.elapsedTime * 0.15) * 0.15;
        }
    });

    const BodyPart = ({
        position,
        args,
        geometry = 'box',
        opacity = 0.15
    }: {
        position: [number, number, number];
        args: any[];
        geometry?: 'box' | 'sphere' | 'cylinder';
        opacity?: number
    }) => {
        return (
            <mesh position={position}>
                {geometry === 'box' && <boxGeometry args={args as [number, number, number]} />}
                {geometry === 'sphere' && <sphereGeometry args={args as [number, number, number]} />}
                {/* cylinder args: [radiusTop, radiusBottom, height, radialSegments] */}
                {geometry === 'cylinder' && <cylinderGeometry args={args as [number, number, number, number]} />}
                <meshStandardMaterial color="#64748b" transparent opacity={opacity} wireframe />
            </mesh>
        );
    };

    return (
        <group ref={groupRef}>
            {/* --- CORE SKELETON / SHELL --- */}

            {/* Head */}
            <BodyPart position={[0, 1.65, 0]} args={[0.22, 32, 32]} geometry="sphere" opacity={0.2} />

            {/* Neck */}
            <BodyPart position={[0, 1.45, 0]} args={[0.1, 0.12, 0.15, 16]} geometry="cylinder" />

            {/* Upper Torso (Chest) */}
            <BodyPart position={[0, 1.15, 0]} args={[0.35, 0.28, 0.5, 16]} geometry="cylinder" opacity={0.1} />

            {/* Lower Torso (Abdomen/Hips) */}
            <BodyPart position={[0, 0.65, 0]} args={[0.26, 0.28, 0.55, 16]} geometry="cylinder" opacity={0.1} />

            {/* Shoulders */}
            <BodyPart position={[-0.4, 1.3, 0]} args={[0.14, 16, 16]} geometry="sphere" />
            <BodyPart position={[0.4, 1.3, 0]} args={[0.14, 16, 16]} geometry="sphere" />

            {/* Arms (Upper) */}
            <BodyPart position={[-0.45, 1.05, 0]} args={[0.1, 0.08, 0.45, 12]} geometry="cylinder" />
            <BodyPart position={[0.45, 1.05, 0]} args={[0.1, 0.08, 0.45, 12]} geometry="cylinder" />

            {/* Elbows */}
            <BodyPart position={[-0.48, 0.8, 0]} args={[0.09, 12, 12]} geometry="sphere" />
            <BodyPart position={[0.48, 0.8, 0]} args={[0.09, 12, 12]} geometry="sphere" />

            {/* Arms (Lower) */}
            <BodyPart position={[-0.52, 0.55, 0]} args={[0.07, 0.06, 0.45, 12]} geometry="cylinder" />
            <BodyPart position={[0.52, 0.55, 0]} args={[0.07, 0.06, 0.45, 12]} geometry="cylinder" />

            {/* Hands */}
            <BodyPart position={[-0.55, 0.25, 0]} args={[0.1, 0.15, 0.05]} geometry="box" />
            <BodyPart position={[0.55, 0.25, 0]} args={[0.1, 0.15, 0.05]} geometry="box" />

            {/* Hips/Pelvis Connection */}
            <BodyPart position={[0, 0.35, 0]} args={[0.28, 0.25, 0.2, 16]} geometry="cylinder" />

            {/* Legs (Upper) */}
            <BodyPart position={[-0.2, -0.1, 0]} args={[0.13, 0.1, 0.6, 16]} geometry="cylinder" />
            <BodyPart position={[0.2, -0.1, 0]} args={[0.13, 0.1, 0.6, 16]} geometry="cylinder" />

            {/* Knees */}
            <BodyPart position={[-0.2, -0.45, 0]} args={[0.11, 16, 16]} geometry="sphere" />
            <BodyPart position={[0.2, -0.45, 0]} args={[0.11, 16, 16]} geometry="sphere" />

            {/* Legs (Lower) */}
            <BodyPart position={[-0.2, -0.8, 0]} args={[0.09, 0.07, 0.6, 16]} geometry="cylinder" />
            <BodyPart position={[0.2, -0.8, 0]} args={[0.09, 0.07, 0.6, 16]} geometry="cylinder" />

            {/* Feet */}
            <BodyPart position={[-0.2, -1.15, 0.1]} args={[0.12, 0.08, 0.25]} geometry="box" />
            <BodyPart position={[0.2, -1.15, 0.1]} args={[0.12, 0.08, 0.25]} geometry="box" />


            {/* --- ORGANS --- */}
            {defaultOrgans.map((organ) => (
                <mesh
                    key={organ.name}
                    position={organ.position}
                    onClick={() => onOrganClick(organ.name)}
                    onPointerOver={(e) => {
                        e.stopPropagation();
                        document.body.style.cursor = 'pointer';
                    }}
                    onPointerOut={() => {
                        document.body.style.cursor = 'auto';
                    }}
                >
                    <sphereGeometry args={[organ.size, 16, 16]} />
                    <meshStandardMaterial
                        color={organ.color}
                        emissive={selectedOrgan === organ.name ? organ.color : '#000000'}
                        emissiveIntensity={selectedOrgan === organ.name ? 0.8 : 0.2}
                        roughness={0.2}
                        metalness={0.5}
                    />
                    {selectedOrgan === organ.name && (
                        <Html distanceFactor={3}>
                            <div className="bg-black/80 backdrop-blur-md text-white px-3 py-2 rounded-lg text-sm whitespace-nowrap border border-white/20 shadow-xl">
                                <p className="font-bold capitalize tracking-wide">{organ.name}</p>
                                <p className="text-[10px] text-slate-300">Click for analysis</p>
                            </div>
                        </Html>
                    )}
                </mesh>
            ))}
        </group>
    );
}
