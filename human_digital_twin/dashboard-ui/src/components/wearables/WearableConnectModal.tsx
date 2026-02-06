'use client';

import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Watch, X, Check, Activity, Smartphone } from 'lucide-react';
import { useHealthData } from '@/hooks/useHealthData';

interface WearableConnectModalProps {
    isOpen: boolean;
    onClose: () => void;
}

const providers = [
    { id: 'apple', name: 'Apple Health', icon: Activity, color: 'bg-black text-white' },
    { id: 'fitbit', name: 'Fitbit', icon: Watch, color: 'bg-teal-500 text-white' },
    { id: 'garmin', name: 'Garmin Connect', icon: Watch, color: 'bg-blue-500 text-white' },
    { id: 'google', name: 'Google Fit', icon: Smartphone, color: 'bg-red-500 text-white' },
    { id: 'sandbox', name: 'Sandbox Mode', icon: Activity, color: 'bg-gray-500 text-white' },
];

export default function WearableConnectModal({ isOpen, onClose }: WearableConnectModalProps) {
    const [connecting, setConnecting] = useState<string | null>(null);
    const { connectDevice, deviceStatus } = useHealthData();

    const handleConnect = async (providerId: string) => {
        setConnecting(providerId);
        try {
            // Call Backend to get OAuth URL
            // In a real app the base URL should be in env vars
            const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';
            const DUMMY_PATIENT_ID = '00000000-0000-0000-0000-000000000000';

            let endpoint = `${API_BASE}/api/v1/wearables/auth/login/${providerId}?patient_id=${DUMMY_PATIENT_ID}`;

            // Use new Google Fit specific router if google
            if (providerId === 'google') {
                endpoint = `${API_BASE}/api/v1/wearable-fit/auth/google`;
            }

            const response = await fetch(endpoint);

            if (!response.ok) {
                const err = await response.json();
                throw new Error(err.detail || 'Failed to initiate connection');
            }

            const data = await response.json();

            // Redirect user to Provider Auth Page
            if (data.url) {
                window.location.href = data.url;
            }

        } catch (e) {
            console.error(e);
            alert("Failed to connect: " + String(e));
            setConnecting(null);
        }
    };

    if (!isOpen) return null;

    return (
        <AnimatePresence>
            <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                exit={{ opacity: 0 }}
                className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-sm"
                onClick={onClose}
            >
                <motion.div
                    initial={{ scale: 0.9, opacity: 0 }}
                    animate={{ scale: 1, opacity: 1 }}
                    exit={{ scale: 0.9, opacity: 0 }}
                    className="w-full max-w-md bg-zinc-900 border border-zinc-800 rounded-3xl p-6 shadow-2xl"
                    onClick={e => e.stopPropagation()}
                >
                    <div className="flex items-center justify-between mb-6">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-full bg-lime-500/20 flex items-center justify-center">
                                <Watch className="w-5 h-5 text-lime-500" />
                            </div>
                            <div>
                                <h3 className="text-xl font-bold text-white">Connect Device</h3>
                                <p className="text-sm text-zinc-400">Sync your health data</p>
                            </div>
                        </div>
                        <button
                            onClick={onClose}
                            className="p-2 rounded-full hover:bg-zinc-800 transition-colors"
                        >
                            <X className="w-5 h-5 text-zinc-400" />
                        </button>
                    </div>

                    <div className="space-y-3">
                        {providers.map((provider) => {
                            const Icon = provider.icon;
                            const isConnected = deviceStatus?.provider === provider.id;
                            const isLoading = connecting === provider.id;

                            return (
                                <button
                                    key={provider.id}
                                    onClick={() => handleConnect(provider.id)}
                                    disabled={isConnected || isLoading || !!deviceStatus?.status && deviceStatus.status === 'connected'}
                                    className={`w-full flex items-center justify-between p-4 rounded-xl border transition-all ${isConnected
                                        ? 'bg-emerald-500/10 border-emerald-500/50 cursor-default'
                                        : 'bg-zinc-800/50 border-zinc-700 hover:border-lime-500/50 hover:bg-zinc-800'
                                        }`}
                                >
                                    <div className="flex items-center gap-4">
                                        <div className={`w-10 h-10 rounded-full flex items-center justify-center ${provider.color}`}>
                                            <Icon className="w-5 h-5" />
                                        </div>
                                        <div className="text-left">
                                            <p className="font-semibold text-white">{provider.name}</p>
                                            <p className="text-xs text-zinc-400">
                                                {isConnected ? 'Connected' : 'Click to sync'}
                                            </p>
                                        </div>
                                    </div>
                                    {isConnected ? (
                                        <Check className="w-5 h-5 text-emerald-500" />
                                    ) : isLoading ? (
                                        <div className="w-5 h-5 border-2 border-zinc-500 border-t-white rounded-full animate-spin" />
                                    ) : null}
                                </button>
                            );
                        })}
                    </div>

                    <p className="mt-6 text-xs text-center text-zinc-500">
                        Redirecting to provider via OAuth 2.0. Health data is encrypted end-to-end.
                    </p>
                </motion.div>
            </motion.div>
        </AnimatePresence>
    );
}
