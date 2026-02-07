import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';

// Types matching backend API
export interface SimulationState {
    session_id: string | null;
    status: 'idle' | 'running' | 'paused' | 'completed';
    current_hour: number;
    max_hour: number;
    speed: number;
    is_simulated: boolean;
}

export interface TimelinePoint {
    hour: number;
    timestamp: string;
    risk_score: number;
    vitals: {
        systolic_bp: number;
        diastolic_bp: number;
        heart_rate: number;
        glucose: number;
        [key: string]: number;
    };
    organ_function: {
        [key: string]: number;
    };
    events: string[];
}

interface SimulationContextType extends SimulationState {
    startSimulation: (drugs: string[]) => Promise<void>;
    play: () => Promise<void>;
    pause: () => Promise<void>;
    seek: (hour: number) => Promise<void>;
    setSpeed: (speed: number) => void;
    timelineData: TimelinePoint[];
    currentData: TimelinePoint | null;
    loading: boolean;
}

const SimulationContext = createContext<SimulationContextType | undefined>(undefined);

export const SimulationProvider = ({ children }: { children: ReactNode }) => {
    const [state, setState] = useState<SimulationState>({
        session_id: null,
        status: 'idle',
        current_hour: 0,
        max_hour: 72,
        speed: 1,
        is_simulated: false,
    });

    const [timelineData, setTimelineData] = useState<TimelinePoint[]>([]);
    const [currentData, setCurrentData] = useState<TimelinePoint | null>(null);
    const [loading, setLoading] = useState(false);

    // Poll for updates when running
    useEffect(() => {
        let interval: NodeJS.Timeout;

        if (state.status === 'running' && state.session_id) {
            interval = setInterval(async () => {
                // In a real app, we'd fetch the latest state from backend
                // For smoother UI, we might just increment local time and seek occasionally

                setState(prev => {
                    const nextHour = Math.min(prev.current_hour + (0.5 * prev.speed), prev.max_hour);
                    if (nextHour >= prev.max_hour) {
                        return { ...prev, current_hour: prev.max_hour, status: 'completed' };
                    }
                    return { ...prev, current_hour: nextHour };
                });
            }, 500); // Update every 500ms
        }

        return () => clearInterval(interval);
    }, [state.status, state.session_id, state.speed]);

    // Sync current data based on hour
    useEffect(() => {
        if (timelineData.length > 0) {
            const point = timelineData.reduce((prev, curr) =>
                Math.abs(curr.hour - state.current_hour) < Math.abs(prev.hour - state.current_hour) ? curr : prev
            );
            setCurrentData(point);
        }
    }, [state.current_hour, timelineData]);

    const startSimulation = async (drugs: string[]) => {
        setLoading(true);
        try {
            // 1. Create Session
            const res = await fetch('http://localhost:8000/api/v1/interactive/session/create', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ drugs, duration_hours: 72 })
            });
            const data = await res.json();

            setState(prev => ({
                ...prev,
                session_id: data.session_id,
                status: 'paused', // Start paused so user can play
                current_hour: 0,
                is_simulated: true
            }));

            // 2. Fetch Timeline
            const timelineRes = await fetch(`http://localhost:8000/api/v1/interactive/session/${data.session_id}/timeline?resolution=72`);
            const timelineJson = await timelineRes.json();
            setTimelineData(timelineJson.points);

        } catch (error) {
            console.error("Failed to start simulation:", error);
        } finally {
            setLoading(false);
        }
    };

    const play = async () => {
        if (!state.session_id) return;
        try {
            await fetch(`http://localhost:8000/api/v1/interactive/session/${state.session_id}/play`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ speed: state.speed })
            });
            setState(prev => ({ ...prev, status: 'running' }));
        } catch (e) {
            console.error(e);
        }
    };

    const pause = async () => {
        if (!state.session_id) return;
        try {
            await fetch(`http://localhost:8000/api/v1/interactive/session/${state.session_id}/pause`, { method: 'POST' });
            setState(prev => ({ ...prev, status: 'paused' }));
        } catch (e) {
            console.error(e);
        }
    };

    const seek = async (hour: number) => {
        if (!state.session_id) return;
        // Optimistic update
        setState(prev => ({ ...prev, current_hour: hour }));

        // Debounce actual API call in real implementation
        // await fetch(...) 
    };

    const setSpeed = (speed: number) => {
        setState(prev => ({ ...prev, speed }));
    };

    return (
        <SimulationContext.Provider value={{
            ...state,
            startSimulation,
            play,
            pause,
            seek,
            setSpeed,
            timelineData,
            currentData,
            loading
        }}>
            {children}
        </SimulationContext.Provider>
    );
};

export const useSimulation = () => {
    const context = useContext(SimulationContext);
    if (context === undefined) {
        throw new Error('useSimulation must be used within a SimulationProvider');
    }
    return context;
};
