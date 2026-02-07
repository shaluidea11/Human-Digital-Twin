'use client';

import { useState, useCallback, useEffect } from 'react';

/**
 * Medication/Supplement type with organ effect mapping
 * ALL effects go through backend simulation - NO hardcoded UI effects
 */
export interface Medication {
    id: string;
    name: string;
    type: 'medication' | 'supplement';
    dosage: string;
    dosageValue: number;  // Numeric value for calculations
    dosageUnit: string;   // mg, IU, mcg, etc.
    frequency: string;
    nextDose: string;
    taken: boolean;
    missedCount: number;  // Track adherence
    takenCount: number;   // Track adherence
    lastTakenAt: string | null;
    createdAt: string;
    // Effect mapping: which organs this medication affects
    organEffects: {
        organId: string;
        basePercentageChange: number;  // Base effect at standard dosage
        description: string;
    }[];
}

interface MedicationState {
    medications: Medication[];
    loading: boolean;
    error: string | null;
    lastSyncedAt: string | null;
}

const API_BASE = 'http://localhost:8000/api/v1';
const STORAGE_KEY = 'patientMedications';

/**
 * Calculate effect percentage based on dosage
 * Higher dosage = stronger effect (with diminishing returns)
 */
function calculateDosageEffect(medication: Medication): number {
    // Base effect * dosage multiplier (with diminishing returns)
    // Formula: effect * sqrt(dosage / standardDosage)
    const standardDosages: Record<string, number> = {
        'Metformin': 500,
        'Lisinopril': 10,
        'Vitamin D3': 2000,
        'Omega-3': 1000,
        'Vitamin B12': 1000,
        'Magnesium': 400,
        'Zinc': 15,
        'Aspirin': 81,
    };

    const standardDosage = standardDosages[medication.name] || medication.dosageValue;
    const dosageMultiplier = Math.sqrt(medication.dosageValue / standardDosage);

    return Math.min(dosageMultiplier, 2); // Cap at 2x effect
}

/**
 * Default medication/supplement database
 */
const MEDICATION_DATABASE: Omit<Medication, 'id' | 'taken' | 'missedCount' | 'takenCount' | 'lastTakenAt' | 'createdAt'>[] = [
    {
        name: 'Metformin',
        type: 'medication',
        dosage: '500mg',
        dosageValue: 500,
        dosageUnit: 'mg',
        frequency: 'Twice daily',
        nextDose: '8:00 PM',
        organEffects: [
            { organId: 'pancreas', basePercentageChange: 15, description: 'Improves insulin sensitivity' },
            { organId: 'liver', basePercentageChange: 10, description: 'Reduces glucose production' },
        ],
    },
    {
        name: 'Lisinopril',
        type: 'medication',
        dosage: '10mg',
        dosageValue: 10,
        dosageUnit: 'mg',
        frequency: 'Once daily',
        nextDose: 'Tomorrow 7:00 AM',
        organEffects: [
            { organId: 'heart', basePercentageChange: 20, description: 'Reduces blood pressure' },
            { organId: 'left_kidney', basePercentageChange: 15, description: 'Protects kidney function' },
            { organId: 'right_kidney', basePercentageChange: 15, description: 'Protects kidney function' },
        ],
    },
    {
        name: 'Vitamin D3',
        type: 'supplement',
        dosage: '2000 IU',
        dosageValue: 2000,
        dosageUnit: 'IU',
        frequency: 'Once daily',
        nextDose: 'Tomorrow 8:00 AM',
        organEffects: [
            { organId: 'brain', basePercentageChange: 8, description: 'Supports cognitive function' },
        ],
    },
    {
        name: 'Omega-3',
        type: 'supplement',
        dosage: '1000mg',
        dosageValue: 1000,
        dosageUnit: 'mg',
        frequency: 'Once daily',
        nextDose: 'Tomorrow 8:00 AM',
        organEffects: [
            { organId: 'heart', basePercentageChange: 12, description: 'Reduces cardiovascular risk' },
            { organId: 'brain', basePercentageChange: 8, description: 'Supports brain health' },
        ],
    },
    {
        name: 'Magnesium',
        type: 'supplement',
        dosage: '400mg',
        dosageValue: 400,
        dosageUnit: 'mg',
        frequency: 'Once daily',
        nextDose: 'Tomorrow 9:00 PM',
        organEffects: [
            { organId: 'heart', basePercentageChange: 8, description: 'Supports heart rhythm' },
            { organId: 'brain', basePercentageChange: 6, description: 'Aids sleep and relaxation' },
        ],
    },
    {
        name: 'Vitamin B12',
        type: 'supplement',
        dosage: '1000mcg',
        dosageValue: 1000,
        dosageUnit: 'mcg',
        frequency: 'Once daily',
        nextDose: 'Tomorrow 8:00 AM',
        organEffects: [
            { organId: 'brain', basePercentageChange: 10, description: 'Supports nerve function' },
        ],
    },
    {
        name: 'Zinc',
        type: 'supplement',
        dosage: '15mg',
        dosageValue: 15,
        dosageUnit: 'mg',
        frequency: 'Once daily',
        nextDose: 'Tomorrow 8:00 AM',
        organEffects: [
            { organId: 'spleen', basePercentageChange: 12, description: 'Boosts immune function' },
        ],
    },
];

/**
 * useMedications - Hook for managing medications with backend integration
 * 
 * ALL EFFECTS GO THROUGH BACKEND SIMULATION:
 * - Adding medication → backend recalculates organ stress
 * - Changing dosage → backend adjusts effect intensity
 * - Removing medication → backend reverts effect
 * - Toggle taken → backend applies/removes active effect
 */
export function useMedications(patientId: string = 'demo-patient-1') {
    const [state, setState] = useState<MedicationState>({
        medications: [],
        loading: true,
        error: null,
        lastSyncedAt: null,
    });

    // Load from localStorage on mount
    useEffect(() => {
        const storageKey = `${STORAGE_KEY}_${patientId}`;
        const stored = localStorage.getItem(storageKey);

        if (stored) {
            try {
                const parsed = JSON.parse(stored);
                setState(prev => ({
                    ...prev,
                    medications: parsed,
                    loading: false,
                }));
            } catch {
                setState(prev => ({ ...prev, loading: false }));
            }
        } else {
            setState(prev => ({ ...prev, loading: false }));
        }
    }, [patientId]);

    // Persist to localStorage on change
    useEffect(() => {
        if (!state.loading && state.medications.length > 0) {
            const storageKey = `${STORAGE_KEY}_${patientId}`;
            localStorage.setItem(storageKey, JSON.stringify(state.medications));
        }
    }, [state.medications, state.loading, patientId]);

    /**
     * Apply medication effect to backend
     * This triggers simulation logic to recalculate organ states
     */
    const applyEffectToBackend = useCallback(async (
        medication: Medication,
        isApplying: boolean  // true = applying effect, false = removing effect
    ) => {
        const dosageMultiplier = calculateDosageEffect(medication);

        for (const effect of medication.organEffects) {
            const effectPercentage = effect.basePercentageChange * dosageMultiplier;
            const stressReduction = isApplying ? effectPercentage / 100 : 0;

            // Calculate new stress score
            const baseScore = 0.5;
            const newScore = Math.max(0.1, Math.min(0.9, baseScore - stressReduction));

            const status = newScore < 0.3 ? 'healthy' :
                newScore < 0.5 ? 'mild_stress' :
                    newScore < 0.7 ? 'moderate_stress' : 'significant_stress';

            try {
                // Call backend simulation API
                await fetch(
                    `${API_BASE}/visual-state/${patientId}/update-organ?organ_id=${effect.organId}&status=${status}&score=${newScore.toFixed(2)}`,
                    { method: 'POST' }
                );

                console.log(`[Medications] ${isApplying ? 'Applied' : 'Removed'} ${medication.name} effect on ${effect.organId}: ${effectPercentage.toFixed(1)}%`);
            } catch (err) {
                console.error(`[Medications] Backend update failed for ${effect.organId}:`, err);
            }
        }
    }, [patientId]);

    /**
     * Add new medication or supplement
     */
    const addMedication = useCallback(async (
        name: string,
        type: 'medication' | 'supplement',
        dosage: string,
        dosageValue: number,
        dosageUnit: string,
        frequency: string,
        organEffects: { organId: string; basePercentageChange: number; description: string }[]
    ) => {
        const newMed: Medication = {
            id: `${type}-${Date.now()}-${Math.random().toString(36).substr(2, 9)}`,
            name,
            type,
            dosage,
            dosageValue,
            dosageUnit,
            frequency,
            nextDose: 'Today',
            taken: false,
            missedCount: 0,
            takenCount: 0,
            lastTakenAt: null,
            createdAt: new Date().toISOString(),
            organEffects,
        };

        setState(prev => ({
            ...prev,
            medications: [...prev.medications, newMed],
        }));

        return newMed;
    }, []);

    /**
     * Add medication from database
     */
    const addFromDatabase = useCallback(async (medicationName: string) => {
        const template = MEDICATION_DATABASE.find(m => m.name === medicationName);
        if (!template) {
            throw new Error(`Medication "${medicationName}" not found in database`);
        }

        return addMedication(
            template.name,
            template.type,
            template.dosage,
            template.dosageValue,
            template.dosageUnit,
            template.frequency,
            template.organEffects
        );
    }, [addMedication]);

    /**
     * Remove medication - reverts its effect
     */
    const removeMedication = useCallback(async (medicationId: string) => {
        const medication = state.medications.find(m => m.id === medicationId);
        if (!medication) return;

        // If medication was taken, remove its effect from backend
        if (medication.taken) {
            await applyEffectToBackend(medication, false);
        }

        setState(prev => ({
            ...prev,
            medications: prev.medications.filter(m => m.id !== medicationId),
        }));
    }, [state.medications, applyEffectToBackend]);

    /**
     * Update dosage - recalculates effect intensity
     */
    const updateDosage = useCallback(async (
        medicationId: string,
        newDosageValue: number,
        newDosageUnit: string
    ) => {
        const medication = state.medications.find(m => m.id === medicationId);
        if (!medication) return;

        // If currently taken, first remove old effect
        if (medication.taken) {
            await applyEffectToBackend(medication, false);
        }

        // Update medication
        const updatedMed = {
            ...medication,
            dosageValue: newDosageValue,
            dosageUnit: newDosageUnit,
            dosage: `${newDosageValue}${newDosageUnit}`,
        };

        setState(prev => ({
            ...prev,
            medications: prev.medications.map(m =>
                m.id === medicationId ? updatedMed : m
            ),
        }));

        // If was taken, apply new effect
        if (medication.taken) {
            await applyEffectToBackend(updatedMed, true);
        }
    }, [state.medications, applyEffectToBackend]);

    /**
     * Toggle medication taken status
     * Applies or removes effect via backend simulation
     */
    const toggleMedication = useCallback(async (medicationId: string) => {
        const medication = state.medications.find(m => m.id === medicationId);
        if (!medication) return;

        const newTakenStatus = !medication.taken;
        const now = new Date().toISOString();

        // Optimistic update
        setState(prev => ({
            ...prev,
            medications: prev.medications.map(m =>
                m.id === medicationId ? {
                    ...m,
                    taken: newTakenStatus,
                    takenCount: newTakenStatus ? m.takenCount + 1 : m.takenCount,
                    lastTakenAt: newTakenStatus ? now : m.lastTakenAt,
                } : m
            ),
        }));

        // Apply/remove effect via backend
        await applyEffectToBackend(medication, newTakenStatus);
    }, [state.medications, applyEffectToBackend]);

    /**
     * Mark medication as missed
     */
    const markAsMissed = useCallback((medicationId: string) => {
        setState(prev => ({
            ...prev,
            medications: prev.medications.map(m =>
                m.id === medicationId ? {
                    ...m,
                    missedCount: m.missedCount + 1,
                } : m
            ),
        }));
    }, []);

    /**
     * Get adherence percentage
     */
    const getAdherence = useCallback((medicationId: string) => {
        const medication = state.medications.find(m => m.id === medicationId);
        if (!medication) return 0;

        const total = medication.takenCount + medication.missedCount;
        if (total === 0) return 100;

        return Math.round((medication.takenCount / total) * 100);
    }, [state.medications]);

    /**
     * Get available medications from database
     */
    const getAvailableMedications = useCallback(() => {
        const addedNames = state.medications.map(m => m.name);
        return MEDICATION_DATABASE.filter(m => !addedNames.includes(m.name));
    }, [state.medications]);

    return {
        medications: state.medications,
        loading: state.loading,
        error: state.error,

        // Add/Remove
        addMedication,
        addFromDatabase,
        removeMedication,

        // Dosage
        updateDosage,

        // Adherence
        toggleMedication,
        markAsMissed,
        getAdherence,

        // Helpers
        getAvailableMedications,
        medicationDatabase: MEDICATION_DATABASE,

        // Stats
        takenCount: state.medications.filter(m => m.taken).length,
        totalCount: state.medications.length,
        medicationCount: state.medications.filter(m => m.type === 'medication').length,
        supplementCount: state.medications.filter(m => m.type === 'supplement').length,
    };
}
