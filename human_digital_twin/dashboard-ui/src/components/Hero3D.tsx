'use client';

import { Canvas, useFrame } from '@react-three/fiber';
import { useRef, useMemo } from 'react';
import * as THREE from 'three';
import { Points, PointMaterial } from '@react-three/drei';

export function ParticleHuman() {
    // Generate particles in a shape that roughly resembles a human/DNA/abstract tech
    // Using an interesting mathematical shape (Spiral/Toroid) to represent "Structure"
    const count = 3000;
    const items = useMemo(() => {
        const positions = new Float32Array(count * 3);
        for (let i = 0; i < count; i++) {
            const theta = THREE.MathUtils.randFloatSpread(360);
            const phi = THREE.MathUtils.randFloatSpread(360);

            // Sphere-like distribution containing the "human soul"
            const x = 2 * Math.sin(theta) * Math.cos(phi);
            const y = 2 * Math.sin(theta) * Math.sin(phi);
            const z = 2 * Math.cos(theta);

            positions[i * 3] = x;
            positions[i * 3 + 1] = y;
            positions[i * 3 + 2] = z;
        }
        return positions;
    }, []);

    const points = useRef<THREE.Points>(null!);

    useFrame((state) => {
        const time = state.clock.getElapsedTime();
        // Rotate the entire particle system
        points.current.rotation.y = time * 0.1;
        points.current.rotation.x = time * 0.05;

        // Pulse effect
        const scale = 1 + Math.sin(time) * 0.05;
        points.current.scale.set(scale, scale, scale);
    });

    return (
        <points ref={points}>
            <bufferGeometry>
                <bufferAttribute
                    attach="attributes-position"
                    count={items.length / 3}
                    array={items}
                    itemSize={3}
                />
            </bufferGeometry>
            <PointMaterial
                transparent
                color="#00D4FF" // Neon Blue (Primary-400)
                size={0.03}
                sizeAttenuation={true}
                depthWrite={false}
                blending={THREE.AdditiveBlending}
            />
        </points>
    );
}

export default function Hero3D() {
    return (
        <div className="absolute inset-0 z-0">
            <Canvas camera={{ position: [0, 0, 5], fov: 60 }}>
                <ambientLight intensity={0.5} />
                <ParticleHuman />
                {/* Add some floating connection lines for "tech" feel */}
                <fog attach="fog" args={['#000', 3, 10]} />
            </Canvas>
        </div>
    );
}
