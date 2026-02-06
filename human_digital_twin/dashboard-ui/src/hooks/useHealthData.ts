'use client';

import { useState, useEffect, useCallback, useRef } from 'react';

export interface HealthSnapshot {
    id: string;
    timestamp: string;
    // Profile Data
    firstName: string;
    lastName: string;
    age: number;
    gender: string;
    height: number;
    weight: number;
    bloodType: string;
    // Vitals
    heartRate: number;
    systolicBP: number;
    diastolicBP: number;
    temperature: number;
    spO2: number;
    respiratoryRate: number;
    // Conditions & Medications
    conditions: string[];
    medications: string[];
    allergies: string[];
    // Lifestyle
    smokingStatus: string;
    alcoholConsumption: string;
    exerciseFrequency: string;
}

interface UseHealthDataReturn {
    currentSnapshot: HealthSnapshot | null;
    history: HealthSnapshot[];
    saveSnapshot: (data: Omit<HealthSnapshot, 'id' | 'timestamp'>) => void;
    deleteSnapshot: (id: string) => void;
    clearHistory: () => void;
    getTrend: (metric: keyof HealthSnapshot, periodDays?: number) => { change: number; direction: 'up' | 'down' | 'stable'; percentage: number } | null;
    getMetricHistory: (metric: keyof HealthSnapshot) => { date: string; value: number }[];
    simulatedVitals: {
        heartRate: number;
        systolicBP: number;
        diastolicBP: number;
        temperature: number;
        spO2: number;
        respiratoryRate: number;
    } | null;
    startSimulation: (baseVitals?: any, isLiveMode?: boolean) => void;
    stopSimulation: () => void;
    connectDevice: (provider: string) => Promise<void>;
    disconnectDevice: () => Promise<void>;
    deviceStatus: { status: string; provider?: string };
}

const STORAGE_KEY = 'digital_twin_health_history';

export function useHealthData(): UseHealthDataReturn {
    const [history, setHistory] = useState<HealthSnapshot[]>([]);
    const [currentSnapshot, setCurrentSnapshot] = useState<HealthSnapshot | null>(null);
    const [simulatedVitals, setSimulatedVitals] = useState<any>(null);
    const simulationInterval = useRef<NodeJS.Timeout | null>(null);
    const wsRef = useRef<WebSocket | null>(null);

    // Wearable Device State
    const [deviceStatus, setDeviceStatus] = useState<{ status: string; provider?: string }>({ status: 'disconnected' });

    // Load history from localStorage
    useEffect(() => {
        if (typeof window !== 'undefined') {
            const stored = localStorage.getItem(STORAGE_KEY);
            if (stored) {
                try {
                    setHistory(JSON.parse(stored));
                } catch (e) {
                    console.error('Failed to parse health history:', e);
                }
            }
        }
    }, []);

    // Update current snapshot when history changes
    useEffect(() => {
        if (history.length > 0) {
            // Assuming history is stored newest first based on saveSnapshot logic
            setCurrentSnapshot(history[0]);
        } else {
            setCurrentSnapshot(null);
        }
    }, [history]);

    const saveSnapshot = useCallback((data: Omit<HealthSnapshot, 'id' | 'timestamp'>) => {
        const newSnapshot: HealthSnapshot = {
            ...data,
            id: crypto.randomUUID(),
            timestamp: new Date().toISOString(),
        };
        const newHistory = [newSnapshot, ...history];
        setHistory(newHistory);
        if (typeof window !== 'undefined') {
            localStorage.setItem(STORAGE_KEY, JSON.stringify(newHistory));
        }
    }, [history]);

    const deleteSnapshot = useCallback((id: string) => {
        const newHistory = history.filter(s => s.id !== id);
        setHistory(newHistory);
        if (typeof window !== 'undefined') {
            localStorage.setItem(STORAGE_KEY, JSON.stringify(newHistory));
        }
    }, [history]);

    const clearHistory = useCallback(() => {
        setHistory([]);
        if (typeof window !== 'undefined') {
            localStorage.removeItem(STORAGE_KEY);
        }
    }, []);

    const getTrend = useCallback((metric: keyof HealthSnapshot, periodDays: number = 30) => {
        if (history.length < 2) return null;

        const cutoffDate = new Date();
        cutoffDate.setDate(cutoffDate.getDate() - periodDays);

        // Filter history to include only relevant snapshots within the period, and ensure they are numbers
        const relevantSnapshots = history.filter(s => {
            const snapshotDate = new Date(s.timestamp);
            return snapshotDate >= cutoffDate && typeof s[metric] === 'number';
        }).sort((a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()); // Sort oldest first

        if (relevantSnapshots.length < 2) return null;

        const firstValue = relevantSnapshots[0][metric] as number;
        const lastValue = relevantSnapshots[relevantSnapshots.length - 1][metric] as number;

        const change = lastValue - firstValue;
        const percentage = firstValue !== 0 ? Math.round((change / firstValue) * 100) : 0;
        const direction: 'up' | 'down' | 'stable' = change > 0 ? 'up' : change < 0 ? 'down' : 'stable';

        return { change, direction, percentage };
    }, [history]);

    const getMetricHistory = useCallback((metric: keyof HealthSnapshot) => {
        return history
            .filter(s => typeof s[metric] === 'number')
            .map(s => ({
                date: new Date(s.timestamp).toLocaleDateString(),
                value: s[metric] as number
            }))
            .reverse(); // Oldest first for charts
    }, [history]);

    // --- Simulation & Device Logic ---

    // 1. Stop Simulation
    const stopSimulation = useCallback(() => {
        if (simulationInterval.current) {
            clearInterval(simulationInterval.current);
            simulationInterval.current = null;
        }
        if (wsRef.current) {
            wsRef.current.close();
            wsRef.current = null;
        }
        setSimulatedVitals(null);
    }, []);

    // 2. Start Simulation (depends on stopSimulation)
    const startSimulation = useCallback((baseVitals?: any, isLiveMode: boolean = false) => {
        // Clear existing interval first
        if (simulationInterval.current) clearInterval(simulationInterval.current);

        const base = baseVitals || {
            heartRate: 72,
            systolicBP: 120,
            diastolicBP: 80,
            temperature: 98.6,
            spO2: 98,
            respiratoryRate: 16
        };

        if (!isLiveMode) {
            setSimulatedVitals(base);
        }

        simulationInterval.current = setInterval(async () => {
            if (isLiveMode) {
                // Poll Live API from Backend Sync Engine
                try {
                    const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
                    const res = await fetch(`${API_BASE}/api/v1/wearables/vitals/live`);
                    if (res.ok) {
                        const data = await res.json();
                        setSimulatedVitals({
                            heartRate: data.heart_rate || base.heartRate,
                            systolicBP: 120, // Backend might not send BP, keep default
                            diastolicBP: 80,
                            temperature: 98.6,
                            spO2: data.spo2 || base.spO2,
                            respiratoryRate: 18,
                            steps: data.steps
                        });
                    }
                } catch (e) {
                    console.error("Failed to fetch live data", e);
                }
            } else {
                // Local Simulation (Baseline when no device connected)
                setSimulatedVitals((prev: any) => {
                    if (!prev) return base;
                    return {
                        heartRate: Math.round(Math.max(50, Math.min(180, prev.heartRate + (Math.random() - 0.5) * 4))),
                        systolicBP: Math.round(Math.max(90, Math.min(180, prev.systolicBP + (Math.random() - 0.5) * 2))),
                        diastolicBP: Math.round(Math.max(60, Math.min(110, prev.diastolicBP + (Math.random() - 0.5) * 1.5))),
                        temperature: parseFloat(Math.max(97, Math.min(100, prev.temperature + (Math.random() - 0.5) * 0.1)).toFixed(1)),
                        spO2: Math.round(Math.max(90, Math.min(100, prev.spO2 + (Math.random() - 0.5) * 0.5))),
                        respiratoryRate: Math.round(Math.max(12, Math.min(24, prev.respiratoryRate + (Math.random() - 0.5) * 1)))
                    };
                });
            }
        }, 1000); // Poll every second for live feel
    }, []);

    // WebSocket Effect for Google Fit
    useEffect(() => {
        if (deviceStatus.status === 'connected' && deviceStatus.provider === 'google') {
            // Close any existing legacy simulation
            if (simulationInterval.current) clearInterval(simulationInterval.current);

            // Connect WS
            const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
            const WS_BASE = API_BASE.replace(/^http/, 'ws');
            const ws = new WebSocket(`${WS_BASE}/api/v1/wearable-fit/ws/live`);
            wsRef.current = ws;

            ws.onopen = () => console.log("Connected to Google Fit Live Stream");

            ws.onmessage = (event) => {
                try {
                    const data = JSON.parse(event.data);
                    setSimulatedVitals((prev: any) => ({
                        ...(prev || {}),
                        heartRate: data.heart_rate || prev?.heartRate || 72,
                        steps: data.steps || prev?.steps || 0,
                        calories: data.calories || prev?.calories || 0,
                        // Keep other vitals stable/simulated if not provided by stream
                        systolicBP: prev?.systolicBP || 120,
                        diastolicBP: prev?.diastolicBP || 80,
                        temperature: 98.6,
                        spO2: 98,
                        respiratoryRate: 16
                    }));
                } catch (e) {
                    console.error("WS Parse Error", e);
                }
            };

            ws.onclose = () => console.log("Google Fit Live Stream Disconnected");

            return () => {
                ws.close();
            };
        }
    }, [deviceStatus]);

    // 3. Connect Device (depends on startSimulation)
    const connectDevice = useCallback(async (provider: string) => {
        try {
            // Mock API call (Replace with actual fetch in real scenario)
            // const res = await fetch('/api/v1/wearables/connect', { method: 'POST', body: JSON.stringify({ provider }) });
            // const data = await res.json();

            // For now, simulate success directly to keep it simple without full backend running
            setDeviceStatus({ status: 'connected', provider });
            startSimulation(null, true); // Start simulation in "live API mode"
        } catch (e) {
            console.error('Failed to connect:', e);
        }
    }, [startSimulation]);

    // 4. Disconnect Device (depends on stopSimulation)
    const disconnectDevice = useCallback(async () => {
        setDeviceStatus({ status: 'disconnected' });
        stopSimulation();
    }, [stopSimulation]);

    // Cleanup on unmount
    useEffect(() => {
        return () => stopSimulation();
    }, [stopSimulation]);

    // Check Backend Connection Status on Mount
    useEffect(() => {
        const checkConnection = async () => {
            const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
            try {
                const res = await fetch(`${API_BASE}/api/v1/wearables/status`);
                if (res.ok) {
                    const status = await res.json();
                    setDeviceStatus(status);
                    if (status.status === 'connected') {
                        startSimulation(null, true);
                    } else {
                        // Baseline simulation from local profile
                        if (typeof window !== 'undefined') {
                            const savedProfile = localStorage.getItem('userProfile');
                            if (savedProfile) {
                                const profile = JSON.parse(savedProfile);
                                startSimulation({
                                    heartRate: profile.heartRate || 72,
                                    systolicBP: profile.systolicBP || 120,
                                    diastolicBP: profile.diastolicBP || 80,
                                    temperature: 98.6,
                                    spO2: 98,
                                    respiratoryRate: 16
                                }, false);
                            }
                        }
                    }
                }
            } catch (e) {
                console.warn('Backend reachable check failed', e);
            }
        };

        checkConnection();
    }, [startSimulation]);

    return {
        currentSnapshot,
        history,
        saveSnapshot,
        deleteSnapshot,
        clearHistory,
        getTrend,
        getMetricHistory,
        simulatedVitals,
        startSimulation,
        stopSimulation,
        connectDevice,
        disconnectDevice,
        deviceStatus
    };
}
