import { useState, useEffect, useCallback } from 'react';

// Types matching backend API
export interface UserProfile {
    firstName: string;
    lastName: string;
    dateOfBirth: string;
    gender: string;
    height: number;
    weight: number;
    bloodType: string;
    systolicBP: number;
    diastolicBP: number;
    heartRate: number;
    fastingGlucose: number;
    hba1c: number;
    cholesterol: number;
    hdl: number;
    ldl: number;
    triglycerides?: number;
    smoker?: boolean;
    alcoholWeekly?: number;
    exerciseHoursWeekly?: number;
    conditions: string[];
    medications: { name: string; dosage: string; frequency: string }[];
    familyHistory?: string[];
}

export interface RiskPrediction {
    type: string;
    level: 'low' | 'moderate' | 'high';
    probability: number;
    trend: 'improving' | 'stable' | 'worsening';
    contributing_factors: Array<{
        factor: string;
        value: string | number;
        contribution: number;
        explanation: string;
    }>;
    confidence: number;
    explanation: string;
}

export interface AIRecommendation {
    title: string;
    category: 'nutrition' | 'lifestyle' | 'medication' | 'monitoring';
    priority: 'high' | 'medium' | 'low';
    rationale: string;
    expected_impact: string;
}

export interface AIPredictionResponse {
    timestamp: string;
    patient_summary: {
        age: number;
        bmi: number;
        blood_pressure: string;
        fasting_glucose: number;
        total_conditions: number;
        total_medications: number;
    };
    risks: RiskPrediction[];
    recommendations: AIRecommendation[];
    overall_health_score: number;
    confidence_assessment: {
        confidence_percent: number;
        confidence_level: string;
        investor_tooltip: string;
    };
    ai_insights: string[];
}

const API_BASE = 'http://localhost:8000/api/v1';

export function useAIPrediction(userProfile: UserProfile | null) {
    const [predictions, setPredictions] = useState<AIPredictionResponse | null>(null);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const [lastFetched, setLastFetched] = useState<Date | null>(null);

    const fetchPredictions = useCallback(async () => {
        if (!userProfile) {
            setPredictions(null);
            return;
        }

        setLoading(true);
        setError(null);

        try {
            // Transform frontend profile to backend format
            const request = {
                profile: {
                    first_name: userProfile.firstName,
                    last_name: userProfile.lastName,
                    date_of_birth: userProfile.dateOfBirth,
                    gender: userProfile.gender,
                    height: userProfile.height,
                    weight: userProfile.weight,
                    blood_type: userProfile.bloodType,
                    systolic_bp: userProfile.systolicBP,
                    diastolic_bp: userProfile.diastolicBP,
                    heart_rate: userProfile.heartRate,
                    fasting_glucose: userProfile.fastingGlucose,
                    hba1c: userProfile.hba1c,
                    cholesterol: userProfile.cholesterol,
                    hdl: userProfile.hdl,
                    ldl: userProfile.ldl,
                    triglycerides: userProfile.triglycerides || 120,
                    smoker: userProfile.smoker || false,
                    alcohol_weekly: userProfile.alcoholWeekly || 0,
                    exercise_hours_weekly: userProfile.exerciseHoursWeekly || 2,
                    conditions: userProfile.conditions,
                    medications: userProfile.medications,
                    family_history: userProfile.familyHistory || []
                },
                prediction_types: [
                    "cardiovascular",
                    "diabetes",
                    "vitamin_d",
                    "kidney",
                    "liver",
                    "cancer"
                ]
            };

            const response = await fetch(`${API_BASE}/ai/predict`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify(request),
            });

            if (!response.ok) {
                throw new Error(`AI prediction failed: ${response.statusText}`);
            }

            const data: AIPredictionResponse = await response.json();
            setPredictions(data);
            setLastFetched(new Date());
        } catch (err) {
            console.error('AI Prediction Error:', err);
            setError(err instanceof Error ? err.message : 'Unknown error');
            // Fall back to generating local predictions if API fails
            setPredictions(generateFallbackPredictions(userProfile));
        } finally {
            setLoading(false);
        }
    }, [userProfile]);

    // Fetch on mount and when profile changes
    useEffect(() => {
        if (userProfile) {
            fetchPredictions();
        }
    }, [userProfile?.firstName, userProfile?.systolicBP, userProfile?.fastingGlucose, fetchPredictions]);

    // Refetch function for manual refresh
    const refetch = useCallback(() => {
        fetchPredictions();
    }, [fetchPredictions]);

    return {
        predictions,
        loading,
        error,
        refetch,
        lastFetched,
        // Convenience getters
        risks: predictions?.risks || [],
        recommendations: predictions?.recommendations || [],
        healthScore: predictions?.overall_health_score || 0,
        insights: predictions?.ai_insights || [],
        confidence: predictions?.confidence_assessment || null
    };
}

// Fallback local prediction if API is down
function generateFallbackPredictions(profile: UserProfile): AIPredictionResponse {
    const age = calculateAge(profile.dateOfBirth);
    const bmi = calculateBMI(profile.weight, profile.height);

    const risks: RiskPrediction[] = [
        {
            type: 'Cardiovascular',
            level: profile.systolicBP > 140 ? 'high' : profile.systolicBP > 130 ? 'moderate' : 'low',
            probability: profile.systolicBP > 140 ? 0.35 : profile.systolicBP > 130 ? 0.18 : 0.08,
            trend: 'stable',
            contributing_factors: [
                { factor: 'Blood Pressure', value: `${profile.systolicBP}/${profile.diastolicBP}`, contribution: 70, explanation: 'Primary risk factor' },
                { factor: 'BMI', value: bmi, contribution: 50, explanation: 'Weight affects heart health' },
                { factor: 'Age', value: age, contribution: 40, explanation: 'Risk increases with age' }
            ],
            confidence: 0.75,
            explanation: 'Based on key cardiovascular risk factors'
        },
        {
            type: 'Type 2 Diabetes',
            level: profile.fastingGlucose > 126 ? 'high' : profile.fastingGlucose > 100 ? 'moderate' : 'low',
            probability: profile.hba1c > 6.5 ? 0.55 : profile.hba1c > 5.7 ? 0.22 : 0.06,
            trend: 'stable',
            contributing_factors: [
                { factor: 'Fasting Glucose', value: profile.fastingGlucose, contribution: 80, explanation: 'Blood sugar levels' },
                { factor: 'HbA1c', value: profile.hba1c, contribution: 75, explanation: '3-month glucose average' },
                { factor: 'BMI', value: bmi, contribution: 55, explanation: 'Obesity promotes insulin resistance' }
            ],
            confidence: 0.80,
            explanation: 'Based on glucose control markers'
        },
        {
            type: 'Vitamin D Deficiency',
            level: 'moderate',
            probability: 0.35,
            trend: 'stable',
            contributing_factors: [
                { factor: 'Lifestyle', value: 'Indoor work likely', contribution: 50, explanation: 'Limited sun exposure' }
            ],
            confidence: 0.55,
            explanation: 'Estimated based on common prevalence'
        }
    ];

    const recommendations: AIRecommendation[] = [];

    if (profile.systolicBP >= 130) {
        recommendations.push({
            title: 'Monitor blood pressure weekly',
            category: 'monitoring',
            priority: 'high',
            rationale: `BP of ${profile.systolicBP}/${profile.diastolicBP} is elevated`,
            expected_impact: 'Early detection of hypertension'
        });
    }

    if (profile.fastingGlucose >= 100) {
        recommendations.push({
            title: 'Consider low-glycemic diet',
            category: 'nutrition',
            priority: 'high',
            rationale: 'Prediabetic glucose levels detected',
            expected_impact: 'Reduce HbA1c by 0.5-1.0%'
        });
    }

    recommendations.push({
        title: 'Regular cardiovascular exercise',
        category: 'lifestyle',
        priority: 'medium',
        rationale: 'Improves insulin sensitivity and heart health',
        expected_impact: '20-30% reduction in disease risk'
    });

    return {
        timestamp: new Date().toISOString(),
        patient_summary: {
            age,
            bmi,
            blood_pressure: `${profile.systolicBP}/${profile.diastolicBP}`,
            fasting_glucose: profile.fastingGlucose,
            total_conditions: profile.conditions.length,
            total_medications: profile.medications.length
        },
        risks,
        recommendations,
        overall_health_score: calculateHealthScore(profile, risks),
        confidence_assessment: {
            confidence_percent: 75,
            confidence_level: 'medium',
            investor_tooltip: 'Fallback mode - API temporarily unavailable'
        },
        ai_insights: [
            '⚠️ Running in fallback mode - connect to API for full predictions',
            `Current health score: ${calculateHealthScore(profile, risks)}/100`
        ]
    };
}

function calculateAge(dob: string): number {
    if (!dob) return 40;
    const birth = new Date(dob);
    const today = new Date();
    let age = today.getFullYear() - birth.getFullYear();
    const m = today.getMonth() - birth.getMonth();
    if (m < 0 || (m === 0 && today.getDate() < birth.getDate())) age--;
    return age;
}

function calculateBMI(weight: number, height: number): number {
    const heightM = height / 100;
    return Math.round((weight / (heightM * heightM)) * 10) / 10;
}

function calculateHealthScore(profile: UserProfile, risks: RiskPrediction[]): number {
    let score = 100;
    risks.forEach(risk => {
        if (risk.level === 'high') score -= 12;
        else if (risk.level === 'moderate') score -= 6;
    });
    const bmi = calculateBMI(profile.weight, profile.height);
    if (bmi >= 30) score -= 10;
    else if (bmi >= 25) score -= 5;
    return Math.max(0, Math.min(100, score));
}
