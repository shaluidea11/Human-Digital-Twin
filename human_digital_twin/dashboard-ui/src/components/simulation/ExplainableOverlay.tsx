import React, { useEffect, useState } from 'react';
import { useSimulation } from './SimulationProvider';
import { motion, AnimatePresence } from 'framer-motion';
import { AlertCircle, TrendingUp, TrendingDown, ArrowRight } from 'lucide-react';

interface Change {
    metric: string;
    from: string;
    to: string;
    delta: string;
    why: string;
}

interface OverlayData {
    changes: Change[];
    summary: string;
    key_insight: string;
}

export const ExplainableOverlay = () => {
    const { is_simulated, current_hour, session_id, status } = useSimulation();
    const [data, setData] = useState<OverlayData | null>(null);
    const [visible, setVisible] = useState(false);

    // Fetch explanation when paused or periodically
    useEffect(() => {
        if (!is_simulated || !session_id) return;

        const fetchChanges = async () => {
            // Look back 24 hours or from start
            const fromHour = Math.max(0, current_hour - 24);
            if (fromHour === current_hour) return;

            try {
                const res = await fetch(`http://localhost:8000/api/v1/interactive/session/${session_id}/changes?from_hour=${fromHour}&to_hour=${current_hour}`);
                const json = await res.json();

                if (json.changes && json.changes.length > 0) {
                    setData(json);
                    setVisible(true);
                } else {
                    setVisible(false);
                }
            } catch (e) {
                console.error(e);
            }
        };

        // Auto-show when paused after running, or every significant interval
        if (status === 'paused' && current_hour > 0) {
            fetchChanges();
        } else {
            setVisible(false);
        }

    }, [is_simulated, session_id, current_hour, status]);

    if (!visible || !data) return null;

    return (
        <AnimatePresence>
            <motion.div
                initial={{ opacity: 0, y: 20, x: 20 }}
                animate={{ opacity: 1, y: 0, x: 0 }}
                exit={{ opacity: 0, y: 20 }}
                className="fixed bottom-6 right-6 w-96 bg-slate-900/95 border border-blue-500/30 rounded-xl shadow-2xl backdrop-blur-xl z-50 overflow-hidden"
            >
                {/* Header */}
                <div className="bg-gradient-to-r from-blue-900/50 to-slate-900/50 p-4 border-b border-white/5 flex justify-between items-start">
                    <div>
                        <h3 className="text-white font-semibold flex items-center gap-2">
                            <AlertCircle className="w-4 h-4 text-blue-400" />
                            What Changed?
                        </h3>
                        <p className="text-xs text-blue-200/70 mt-1">Analysis of last 24 hours</p>
                    </div>
                    <button onClick={() => setVisible(false)} className="text-slate-400 hover:text-white">×</button>
                </div>

                {/* Content */}
                <div className="p-4 space-y-4 max-h-[60vh] overflow-y-auto">

                    {/* Key Insight */}
                    <div className="bg-blue-500/10 border border-blue-500/20 rounded-lg p-3">
                        <p className="text-sm text-blue-100 italic">
                            "{data.key_insight}"
                        </p>
                    </div>

                    {/* Changes List */}
                    <div className="space-y-3">
                        {data.changes.map((change, idx) => (
                            <div key={idx} className="group">
                                <div className="flex justify-between items-center mb-1">
                                    <span className="text-slate-300 text-sm font-medium">{change.metric}</span>
                                    <span className={`text-xs font-bold px-1.5 py-0.5 rounded ${change.delta.startsWith('+') ? 'bg-red-500/20 text-red-400' : 'bg-green-500/20 text-green-400'}`}>
                                        {change.delta}
                                    </span>
                                </div>

                                <div className="flex items-center gap-2 text-xs text-slate-500 mb-1">
                                    <span>{change.from}</span>
                                    <ArrowRight className="w-3 h-3" />
                                    <span className="text-slate-300">{change.to}</span>
                                </div>

                                <p className="text-xs text-slate-400 border-l-2 border-slate-700 pl-2 mt-1">
                                    {change.why}
                                </p>
                            </div>
                        ))}
                    </div>

                </div>

                {/* Footer */}
                <div className="p-3 bg-slate-950/30 text-center border-t border-white/5">
                    <span className="text-[10px] text-slate-500 uppercase tracking-widest">AI-Powered Causal Analysis</span>
                </div>
            </motion.div>
        </AnimatePresence>
    );
};
