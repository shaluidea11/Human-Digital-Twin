'use client';

import { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { MessageSquare, X, Send, Sparkles, User, Bot, ChevronDown } from 'lucide-react';
import { getMedicalRecordsSummary } from '@/hooks/useMedicalRecords';

interface Message {
    id: string;
    text: string;
    sender: 'user' | 'ai';
    timestamp: Date;
}

interface AIAssistantProps {
    userProfile: any;
    getTrend?: (metric: any) => { change: number; direction: 'up' | 'down' | 'stable'; percentage: number } | null;
    historyCount?: number;
    insights?: string[];
    recommendations?: any[];
    currentVitals?: any;
    onAction?: (action: any) => void;
}

export default function AIAssistant({
    userProfile,
    getTrend,
    historyCount = 0,
    insights = [],
    recommendations = [],
    currentVitals,
    onAction
}: AIAssistantProps) {
    const [isOpen, setIsOpen] = useState(false);
    const [messages, setMessages] = useState<Message[]>([
        {
            id: '1',
            text: insights.length > 0
                ? `Hello! I've analyzed your latest data. ${insights[0]} How strictly should we focus on these risks today?`
                : "Hello! I'm your Twin AI assistant. I can analyze your health metrics, risk factors, and medical records to provide personalized insights. How can I help you today?",
            sender: 'ai',
            timestamp: new Date(),
        },
    ]);
    const [inputValue, setInputValue] = useState('');
    const [isTyping, setIsTyping] = useState(false);
    const messagesEndRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    const handleSendMessage = () => {
        if (!inputValue.trim()) return;

        const userMessage: Message = {
            id: Date.now().toString(),
            text: inputValue,
            sender: 'user',
            timestamp: new Date(),
        };

        setMessages((prev) => [...prev, userMessage]);
        setInputValue('');
        setIsTyping(true);

        // Simulate AI response
        setTimeout(() => {
            const aiResponse: Message = {
                id: (Date.now() + 1).toString(),
                text: generateAIResponse(inputValue, userProfile),
                sender: 'ai',
                timestamp: new Date(),
            };
            setMessages((prev) => [...prev, aiResponse]);
            setIsTyping(false);
        }, 1000 + Math.random() * 1000);
    };

    const generateAIResponse = (text: string, profile: any): string => {
        const lowerText = text.toLowerCase();

        // Helper to get trend insight
        const getTrendInsight = (metric: string, label: string) => {
            if (!getTrend) return '';
            const trend = getTrend(metric);
            if (!trend) return '';
            const dir = trend.direction === 'up' ? '↑' : trend.direction === 'down' ? '↓' : '→';
            return ` (${dir} ${trend.percentage.toFixed(1)}% from last snapshot)`;
        };

        // Recommendations query
        if (lowerText.includes('recommend') || lowerText.includes('suggestion') || lowerText.includes('advice')) {
            if (recommendations && recommendations.length > 0) {
                const topRec = recommendations[0];
                return `Based on your AI analysis, I strongly recommend: ${topRec.title}. ${topRec.rationale}`;
            }
            return "I recommend maintaining a balanced diet and regular exercise. Update your profile for more specific advice.";
        }

        // Heart rate queries
        if (lowerText.includes('heart') || lowerText.includes('cardiac') || lowerText.includes('pulse')) {
            if (profile?.heartRate) {
                const trend = getTrendInsight('heartRate', 'heart rate');
                return `Based on your live vitals, your heart rate is ${profile.heartRate} bpm${trend}. ${profile.heartRate < 60 ? 'This indicates excellent cardiovascular conditioning.' :
                    profile.heartRate > 100 ? 'This is slightly elevated. I recommend monitoring this trend.' :
                        'This is within the optimal range.'}`;
            }
            return "I don't have your heart rate data yet. Please complete your health profile to get personalized insights.";
        }

        // Blood pressure queries
        if (lowerText.includes('blood pressure') || lowerText.includes('bp')) {
            if (profile?.systolicBP && profile?.diastolicBP) {
                const systolicTrend = getTrendInsight('systolicBP', 'systolic BP');
                return `Your blood pressure is ${profile.systolicBP}/${profile.diastolicBP} mmHg${systolicTrend}. ${profile.systolicBP < 120 && profile.diastolicBP < 80 ? 'This is optimal!' :
                    profile.systolicBP >= 140 || profile.diastolicBP >= 90 ? 'This is elevated. I advise consulting a healthcare provider.' :
                        'This is within the normal-to-elevated range.'}`;
            }
            return "I don't have your blood pressure data. Please update your profile.";
        }

        // Medical records queries
        if (lowerText.includes('medical record') || lowerText.includes('records') || lowerText.includes('documents')) {
            const recordsSummary = getMedicalRecordsSummary() as any;
            if (recordsSummary.totalRecords === 0) {
                return "You haven't uploaded any medical records yet. Go to the Reports section to upload and manage your medical documents.";
            }
            return `You have ${recordsSummary.totalRecords} medical record(s) on file. ${Object.entries(recordsSummary.byCategory)
                .map(([cat, count]) => `${count} ${cat}`)
                .join(', ')}. Would you like me to summarize any specific record?`;
        }

        // Medication queries
        if (lowerText.includes('medication') || lowerText.includes('medicine') || lowerText.includes('drug')) {
            if (profile?.medications && profile.medications.length > 0) {
                return `You're currently taking ${profile.medications.length} medication(s): ${profile.medications.map((m: any) => `${m.name} (${m.dosage})`).join(', ')
                    }. Would you like reliable information about interactions or side effects?`;
            }
            return "No medications are recorded in your profile. If you're taking any medications, please add them to your health profile.";
        }

        // BMI/Weight queries
        if (lowerText.includes('bmi') || lowerText.includes('weight') || lowerText.includes('obesity')) {
            if (profile?.height && profile?.weight) {
                const heightM = profile.height / 100;
                const bmi = (profile.weight / (heightM * heightM)).toFixed(1);
                const weightTrend = getTrendInsight('weight', 'weight');
                return `Your BMI is ${bmi}${weightTrend}. ${parseFloat(bmi) < 18.5 ? 'This is underweight.' :
                    parseFloat(bmi) < 25 ? 'This is in the healthy range.' :
                        parseFloat(bmi) < 30 ? 'This is in the overweight range. I can suggest nutrition plans.' :
                            'This is in the obese range. I recommend a consultation.'} Would you like nutrition recommendations?`;
            }
            return "I need your height and weight to calculate BMI. Please update your profile.";
        }

        // Risk/prediction queries
        if (lowerText.includes('risk') || lowerText.includes('predict') || lowerText.includes('future')) {
            return `Based on your profile data, I can analyze various health risks. Key factors I consider include: your vitals, family history, lifestyle factors, and current conditions. Visit the 'Timeline' tab for detailed 5-year predictions, or ask me about a specific condition.`;
        }

        // History/trends
        if (lowerText.includes('trend') || lowerText.includes('history') || lowerText.includes('progress')) {
            if (historyCount > 0) {
                return `You have ${historyCount} health snapshot(s) saved. I can track trends in your vitals over time. Your most recent measurements show changes in key metrics. Visit the 'History' tab for detailed charts and comparisons.`;
            }
            return "You don't have any health history snapshots yet. Save your current data to start tracking trends over time.";
        }

        // Default response
        return "I can help you with questions about your heart health, blood pressure, medications, BMI, health risks, and more. I also have access to your medical records if you've uploaded any. What would you like to know?";
    };

    const suggestions = [
        "How is my heart health?",
        "View my medical records",
        "Analyze my blood tests",
        "Predict my 5-year risk"
    ];

    return (
        <>
            {/* Floating Toggle Button */}
            <motion.button
                initial={{ scale: 0, opacity: 0 }}
                animate={{ scale: 1, opacity: 1 }}
                whileHover={{ scale: 1.1 }}
                whileTap={{ scale: 0.9 }}
                onClick={() => setIsOpen(true)}
                className={`fixed bottom-6 right-6 w-14 h-14 rounded-full bg-gradient-to-r from-lime-500 to-emerald-600 text-black shadow-xl shadow-lime-500/30 flex items-center justify-center z-50 ${isOpen ? 'hidden' : 'flex'}`}
            >
                <Sparkles className="w-6 h-6" />
                <span className="absolute top-0 right-0 w-3 h-3 bg-rose-500 rounded-full border-2 border-zinc-900 animate-pulse"></span>
            </motion.button>

            {/* Chat Interface */}
            <AnimatePresence>
                {isOpen && (
                    <motion.div
                        initial={{ opacity: 0, y: 100, scale: 0.9 }}
                        animate={{ opacity: 1, y: 0, scale: 1 }}
                        exit={{ opacity: 0, y: 100, scale: 0.9 }}
                        className="fixed bottom-6 right-6 w-96 h-[600px] max-h-[85vh] bg-zinc-900/95 backdrop-blur-xl border border-zinc-800 shadow-2xl rounded-2xl flex flex-col z-50 overflow-hidden"
                    >
                        {/* Header */}
                        <div className="p-4 bg-gradient-to-r from-zinc-800 to-zinc-900 text-white flex items-center justify-between shrink-0 border-b border-zinc-700">
                            <div className="flex items-center gap-3">
                                <div className="w-10 h-10 rounded-full bg-gradient-to-br from-lime-500 to-emerald-600 flex items-center justify-center shadow-lg shadow-lime-500/20">
                                    <Sparkles className="w-5 h-5 text-black" />
                                </div>
                                <div>
                                    <h3 className="font-semibold text-sm">Twin AI Assistant</h3>
                                    <div className="flex items-center gap-1.5">
                                        <span className="w-2 h-2 bg-lime-500 rounded-full animate-pulse shadow-[0_0_8px_rgba(132,204,22,0.8)]"></span>
                                        <span className="text-xs text-lime-400">Online</span>
                                    </div>
                                </div>
                            </div>
                            <button
                                onClick={() => setIsOpen(false)}
                                className="p-2 hover:bg-white/10 rounded-lg transition-colors"
                            >
                                <ChevronDown className="w-5 h-5 text-zinc-400" />
                            </button>
                        </div>

                        {/* Messages Area */}
                        <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-black/20">
                            {messages.map((msg) => (
                                <motion.div
                                    initial={{ opacity: 0, y: 10 }}
                                    animate={{ opacity: 1, y: 0 }}
                                    key={msg.id}
                                    className={`flex items-start gap-3 ${msg.sender === 'user' ? 'flex-row-reverse' : ''}`}
                                >
                                    <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${msg.sender === 'user' ? 'bg-zinc-800' : 'bg-zinc-800'
                                        }`}>
                                        {msg.sender === 'user' ? (
                                            <User className="w-4 h-4 text-zinc-400" />
                                        ) : (
                                            <Bot className="w-4 h-4 text-lime-400" />
                                        )}
                                    </div>
                                    <div className={`max-w-[80%] p-3 rounded-2xl text-sm ${msg.sender === 'user'
                                        ? 'bg-zinc-800 text-white rounded-tr-none border border-zinc-700'
                                        : 'bg-gradient-to-br from-zinc-800 to-zinc-900 text-zinc-200 border border-zinc-700 rounded-tl-none'
                                        }`}>
                                        <p className="leading-relaxed">{msg.text}</p>
                                        <p className={`text-[10px] mt-1 ${msg.sender === 'user' ? 'text-zinc-500' : 'text-zinc-500'
                                            }`}>
                                            {msg.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                                        </p>
                                    </div>
                                </motion.div>
                            ))}
                            {isTyping && (
                                <div className="flex items-center gap-2 pl-12">
                                    <span className="w-2 h-2 bg-lime-500 rounded-full animate-bounce"></span>
                                    <span className="w-2 h-2 bg-lime-500 rounded-full animate-bounce" style={{ animationDelay: '0.2s' }}></span>
                                    <span className="w-2 h-2 bg-lime-500 rounded-full animate-bounce" style={{ animationDelay: '0.4s' }}></span>
                                </div>
                            )}
                            <div ref={messagesEndRef} />
                        </div>

                        {/* Suggestions */}
                        {messages.length < 3 && (
                            <div className="px-4 py-2 bg-black/20 flex gap-2 overflow-x-auto no-scrollbar">
                                {suggestions.map((suggestion) => (
                                    <button
                                        key={suggestion}
                                        onClick={() => {
                                            setInputValue(suggestion);
                                        }}
                                        className="whitespace-nowrap px-3 py-1.5 bg-zinc-800 border border-zinc-700 text-lime-400 text-xs rounded-full hover:bg-zinc-700 transition-colors shadow-sm"
                                    >
                                        {suggestion}
                                    </button>
                                ))}
                            </div>
                        )}

                        {/* Input Area */}
                        <div className="p-4 bg-zinc-900 border-t border-zinc-800">
                            <form
                                onSubmit={(e) => {
                                    e.preventDefault();
                                    handleSendMessage();
                                }}
                                className="flex items-center gap-2"
                            >
                                <input
                                    type="text"
                                    value={inputValue}
                                    onChange={(e) => setInputValue(e.target.value)}
                                    placeholder="Ask about your health..."
                                    className="flex-1 bg-zinc-950 border border-zinc-800 rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-1 focus:ring-lime-500/50 focus:border-lime-500 transition-all text-white placeholder:text-zinc-600"
                                />
                                <button
                                    type="submit"
                                    disabled={!inputValue.trim() || isTyping}
                                    className="p-3 bg-lime-500 text-black font-bold rounded-xl hover:bg-lime-400 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                                >
                                    <Send className="w-4 h-4" />
                                </button>
                            </form>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </>
    );
}
