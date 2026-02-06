'use client';

import { useState, useEffect, useCallback } from 'react';

export interface MedicalRecord {
    id: string;
    name: string;
    category: 'blood_test' | 'scan' | 'prescription' | 'other';
    date: string;
    uploadedAt: string;
    mimeType: string;
    dataUrl: string;
    notes?: string;
}

const STORAGE_KEY = 'medical_records_v1';

export function useMedicalRecords() {
    const [records, setRecords] = useState<MedicalRecord[]>([]);
    const [isLoading, setIsLoading] = useState(true);

    // Load records from localStorage on mount
    useEffect(() => {
        try {
            const saved = localStorage.getItem(STORAGE_KEY);
            if (saved) {
                setRecords(JSON.parse(saved));
            }
        } catch (e) {
            console.error('Failed to load medical records:', e);
        } finally {
            setIsLoading(false);
        }
    }, []);

    // Save records to localStorage whenever they change
    const saveRecords = useCallback((newRecords: MedicalRecord[]) => {
        try {
            localStorage.setItem(STORAGE_KEY, JSON.stringify(newRecords));
        } catch (e) {
            console.error('Failed to save medical records:', e);
            // Handle quota exceeded for large files
            if (e instanceof DOMException && e.name === 'QuotaExceededError') {
                alert('Storage limit reached. Please delete some old records to add new ones.');
            }
        }
    }, []);

    // Add a new medical record
    const addRecord = useCallback(async (
        file: File,
        category: MedicalRecord['category'],
        date: string,
        notes?: string
    ): Promise<MedicalRecord | null> => {
        return new Promise((resolve) => {
            const reader = new FileReader();

            reader.onload = () => {
                const dataUrl = reader.result as string;

                const newRecord: MedicalRecord = {
                    id: `record_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
                    name: file.name,
                    category,
                    date,
                    uploadedAt: new Date().toISOString(),
                    mimeType: file.type,
                    dataUrl,
                    notes
                };

                setRecords(prev => {
                    const updated = [...prev, newRecord];
                    saveRecords(updated);
                    return updated;
                });

                resolve(newRecord);
            };

            reader.onerror = () => {
                console.error('Failed to read file');
                resolve(null);
            };

            reader.readAsDataURL(file);
        });
    }, [saveRecords]);

    // Delete a medical record
    const deleteRecord = useCallback((id: string) => {
        setRecords(prev => {
            const updated = prev.filter(r => r.id !== id);
            saveRecords(updated);
            return updated;
        });
    }, [saveRecords]);

    // Get records by category
    const getRecordsByCategory = useCallback((category: MedicalRecord['category']) => {
        return records.filter(r => r.category === category);
    }, [records]);

    // Get recent records (last 30 days)
    const getRecentRecords = useCallback((days: number = 30) => {
        const cutoff = new Date();
        cutoff.setDate(cutoff.getDate() - days);
        return records.filter(r => new Date(r.uploadedAt) >= cutoff);
    }, [records]);

    // Get summary for AI/reports context
    const getRecordsSummary = useCallback(() => {
        if (records.length === 0) return 'No medical records uploaded.';

        const byCategory = {
            blood_test: records.filter(r => r.category === 'blood_test'),
            scan: records.filter(r => r.category === 'scan'),
            prescription: records.filter(r => r.category === 'prescription'),
            other: records.filter(r => r.category === 'other')
        };

        const parts: string[] = [];

        if (byCategory.blood_test.length > 0) {
            const latest = byCategory.blood_test.sort((a, b) =>
                new Date(b.date).getTime() - new Date(a.date).getTime()
            )[0];
            parts.push(`${byCategory.blood_test.length} blood test(s), latest from ${latest.date}`);
        }

        if (byCategory.scan.length > 0) {
            const latest = byCategory.scan.sort((a, b) =>
                new Date(b.date).getTime() - new Date(a.date).getTime()
            )[0];
            parts.push(`${byCategory.scan.length} scan(s), latest from ${latest.date}`);
        }

        if (byCategory.prescription.length > 0) {
            parts.push(`${byCategory.prescription.length} prescription(s)`);
        }

        if (byCategory.other.length > 0) {
            parts.push(`${byCategory.other.length} other document(s)`);
        }

        return `Medical Records: ${parts.join(', ')}.`;
    }, [records]);

    return {
        records,
        isLoading,
        addRecord,
        deleteRecord,
        getRecordsByCategory,
        getRecentRecords,
        getRecordsSummary
    };
}

// Static function to get records summary without hook (for use in non-component contexts)
export function getMedicalRecordsSummary(): string {
    try {
        const saved = localStorage.getItem(STORAGE_KEY);
        if (!saved) return 'No medical records uploaded.';

        const records: MedicalRecord[] = JSON.parse(saved);
        if (records.length === 0) return 'No medical records uploaded.';

        const byCategory = {
            blood_test: records.filter(r => r.category === 'blood_test'),
            scan: records.filter(r => r.category === 'scan'),
            prescription: records.filter(r => r.category === 'prescription'),
            other: records.filter(r => r.category === 'other')
        };

        const parts: string[] = [];

        if (byCategory.blood_test.length > 0) {
            const latest = byCategory.blood_test.sort((a, b) =>
                new Date(b.date).getTime() - new Date(a.date).getTime()
            )[0];
            parts.push(`${byCategory.blood_test.length} blood test(s), latest from ${latest.date}`);
        }

        if (byCategory.scan.length > 0) {
            const latest = byCategory.scan.sort((a, b) =>
                new Date(b.date).getTime() - new Date(a.date).getTime()
            )[0];
            parts.push(`${byCategory.scan.length} scan(s), latest from ${latest.date}`);
        }

        if (byCategory.prescription.length > 0) {
            parts.push(`${byCategory.prescription.length} prescription(s)`);
        }

        if (byCategory.other.length > 0) {
            parts.push(`${byCategory.other.length} other document(s)`);
        }

        return `Medical Records: ${parts.join(', ')}.`;
    } catch {
        return 'No medical records uploaded.';
    }
}
