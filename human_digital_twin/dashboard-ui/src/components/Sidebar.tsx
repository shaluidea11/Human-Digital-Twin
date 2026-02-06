'use client';

import { motion } from 'framer-motion';
import {
    LayoutDashboard, Heart, Brain, Pill, Apple,
    FileText, Settings, Activity, Shield, Bell,
    UserPlus, Sparkles, TrendingUp, History,
    Menu
} from 'lucide-react';
import { useState } from 'react';

interface SidebarProps {
    activeTab: string;
    onTabChange: (tab: string) => void;
}

const menuItems = [
    { id: 'overview', label: 'Overview', icon: LayoutDashboard },
    { id: 'profile', label: 'Profile', icon: UserPlus },
    { id: 'anatomy-builder', label: 'Builder', icon: Sparkles },
    { id: 'predictions', label: 'Timeline', icon: TrendingUp },
    { id: 'history', label: 'History', icon: History },
    { id: 'vitals', label: 'Vitals', icon: Heart },
    { id: 'risks', label: 'Risks', icon: Shield },
    { id: 'anatomy', label: '3D Body', icon: Brain },
    { id: 'medications', label: 'Rx', icon: Pill },
    { id: 'nutrition', label: 'Diet', icon: Apple },
    { id: 'reports', label: 'Reports', icon: FileText },
];

const Sidebar = ({ activeTab, onTabChange }: SidebarProps) => {
    const [isHovered, setIsHovered] = useState(false);

    return (
        <motion.aside
            initial={{ x: -100, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            transition={{ duration: 0.8, ease: [0.25, 1, 0.5, 1] }}
            className="fixed left-4 top-4 bottom-4 w-[260px] bg-dark-900/80 backdrop-blur-xl rounded-3xl z-40 flex flex-col overflow-hidden border border-dark-800 shadow-2xl shadow-black/50"
            onMouseEnter={() => setIsHovered(true)}
            onMouseLeave={() => setIsHovered(false)}
        >
            {/* Logo Area */}
            <div className="p-8 pb-4 relative overflow-hidden">
                <div className="absolute top-0 right-0 w-32 h-32 bg-primary-500/10 rounded-full blur-3xl -mr-16 -mt-16 pointer-events-none"></div>
                <div className="flex items-center gap-3 mb-1 relative z-10">
                    <div className="w-8 h-8 bg-gradient-to-br from-primary-400 to-primary-600 rounded-lg flex items-center justify-center shadow-lg shadow-primary-500/20">
                        <Activity className="w-5 h-5 text-black" />
                    </div>
                    <h1 className="font-bold text-xl tracking-tight text-white">Twins.ai</h1>
                </div>
                <p className="text-[10px] uppercase tracking-widest text-dark-400 font-semibold pl-1 relative z-10">Digital Twin OS</p>
            </div>

            {/* Navigation */}
            <nav className="flex-1 px-4 overflow-y-auto no-scrollbar py-2 relative z-10">
                <ul className="space-y-1">
                    {menuItems.map((item, index) => {
                        const Icon = item.icon;
                        const isActive = activeTab === item.id;

                        return (
                            <motion.li
                                key={item.id}
                                initial={{ opacity: 0, x: -20 }}
                                animate={{ opacity: 1, x: 0 }}
                                transition={{ delay: 0.1 + (index * 0.03) }}
                            >
                                <button
                                    onClick={() => onTabChange(item.id)}
                                    className={`w-full relative flex items-center gap-3 px-4 py-3 text-sm font-medium transition-all duration-300 rounded-xl group overflow-hidden ${isActive ? 'text-white' : 'text-dark-400 hover:text-white hover:bg-dark-800'
                                        }`}
                                >
                                    {isActive && (
                                        <motion.div
                                            layoutId="sidebar-active"
                                            className="absolute inset-0 bg-gradient-to-r from-primary-500/20 to-primary-600/10 border-l-2 border-primary-500"
                                            transition={{ type: "spring", stiffness: 300, damping: 30 }}
                                        />
                                    )}
                                    <Icon className={`w-5 h-5 relative z-10 transition-transform duration-300 ${isActive ? 'scale-110 text-primary-400' : 'group-hover:scale-110'}`} />
                                    <span className="relative z-10">{item.label}</span>
                                </button>
                            </motion.li>
                        );
                    })}
                </ul>
            </nav>

            {/* Bottom Actions */}
            <div className="p-4 border-t border-dark-800 bg-dark-900/50 backdrop-blur-sm relative z-10 space-y-2">
                <button
                    onClick={() => onTabChange('connect-wearable')}
                    className="w-full flex items-center gap-3 px-4 py-3 text-sm font-medium transition-colors rounded-xl text-dark-400 hover:text-white hover:bg-dark-800"
                >
                    <div className="relative">
                        <div className="absolute inset-0 bg-primary-500 rounded-full blur-sm opacity-20 animate-pulse"></div>
                        <Activity className="w-5 h-5 relative z-10 text-primary-500" />
                    </div>
                    <span>Connect Device</span>
                </button>

                <button
                    onClick={() => onTabChange('settings')}
                    className={`w-full flex items-center gap-3 px-4 py-3 text-sm font-medium transition-colors rounded-xl ${activeTab === 'settings'
                        ? 'bg-dark-800 text-white shadow-lg border border-dark-700'
                        : 'text-dark-400 hover:text-white hover:bg-dark-800'
                        }`}
                >
                    <Settings className="w-5 h-5" />
                    <span>Settings</span>
                </button>
            </div>
        </motion.aside>
    );
}

export default Sidebar;
