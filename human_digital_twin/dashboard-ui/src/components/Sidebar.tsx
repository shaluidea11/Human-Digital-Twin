import { motion, AnimatePresence } from 'framer-motion';
import {
    LayoutDashboard,
    Activity,
    AlertTriangle,
    User,
    Pill,
    Apple,
    FileText,
    Settings,
    History,
    LineChart,
    Hammer,
    LogOut,
    Menu,
    X,
    ChevronRight
} from 'lucide-react';
import { useState } from 'react';

interface SidebarProps {
    activeTab: string;
    onTabChange: (tab: string) => void;
}

export default function Sidebar({ activeTab, onTabChange }: SidebarProps) {
    const [isOpen, setIsOpen] = useState(false);

    const navItems = [
        { id: 'overview', label: 'Overview', icon: LayoutDashboard },
        { id: 'vitals', label: 'Vitals', icon: Activity },
        { id: 'risks', label: 'Risk Analysis', icon: AlertTriangle },
        { id: 'anatomy', label: '3D Anatomy', icon: User },
        { id: 'medications', label: 'Medications', icon: Pill },
        { id: 'nutrition', label: 'Nutrition', icon: Apple },
        { id: 'reports', label: 'Reports', icon: FileText },
        { id: 'predictions', label: 'Predictions', icon: LineChart },
        { id: 'history', label: 'History', icon: History },
        { id: 'anatomy-builder', label: 'Builder', icon: Hammer },
        { id: 'settings', label: 'Settings', icon: Settings },
    ];

    const toggleSidebar = () => setIsOpen(!isOpen);

    const sidebarContent = (
        <div className="flex flex-col h-full bg-zinc-950/80 backdrop-blur-xl border-r border-white/5 w-72 p-6 transition-all duration-300">
            {/* Logo Section */}
            <div className="flex items-center gap-3 mb-10 px-2 group cursor-pointer">
                <div className="relative w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-400 to-blue-600 flex items-center justify-center shadow-lg shadow-cyan-500/20 group-hover:shadow-cyan-500/40 transition-all duration-300">
                    <Activity className="w-6 h-6 text-white" />
                    <div className="absolute inset-0 bg-white/20 rounded-xl animate-pulse-glow" />
                </div>
                <div>
                    <h1 className="text-2xl font-bold text-white tracking-tight font-[Outfit]">BioTwin <span className="text-cyan-400">AI</span></h1>
                    <p className="text-[10px] text-zinc-500 uppercase tracking-widest">Medical Digital Twin</p>
                </div>
            </div>

            {/* Navigation Items */}
            <div className="flex-1 overflow-y-auto space-y-1 pr-2 custom-scrollbar">
                {navItems.map((item) => {
                    const Icon = item.icon;
                    const isActive = activeTab === item.id;

                    return (
                        <button
                            key={item.id}
                            onClick={() => {
                                onTabChange(item.id);
                                setIsOpen(false);
                            }}
                            className={`relative w-full flex items-center gap-4 px-4 py-3.5 rounded-2xl transition-all duration-300 group overflow-hidden ${isActive
                                    ? 'text-white'
                                    : 'text-zinc-400 hover:bg-white/5 hover:text-cyan-100'
                                }`}
                        >
                            {/* Active Background & Glow */}
                            {isActive && (
                                <motion.div
                                    layoutId="active-bg"
                                    className="absolute inset-0 bg-gradient-to-r from-cyan-500/20 to-blue-600/20 border border-cyan-500/30 rounded-2xl"
                                    initial={false}
                                    transition={{ type: "spring", stiffness: 300, damping: 30 }}
                                />
                            )}

                            {/* Icon Container */}
                            <div className={`relative z-10 p-2 rounded-xl transition-all duration-300 ${isActive
                                    ? 'bg-gradient-to-br from-cyan-400 to-blue-500 text-white shadow-lg shadow-cyan-500/30'
                                    : 'bg-zinc-900/50 text-zinc-500 group-hover:bg-cyan-500/20 group-hover:text-cyan-400'
                                }`}>
                                <Icon className="w-5 h-5" />
                            </div>

                            {/* Label */}
                            <span className={`relative z-10 font-medium text-sm tracking-wide ${isActive ? 'text-white' : ''}`}>
                                {item.label}
                            </span>

                            {/* Chevron for active */}
                            {isActive && (
                                <motion.div
                                    initial={{ opacity: 0, x: -10 }}
                                    animate={{ opacity: 1, x: 0 }}
                                    className="ml-auto relative z-10"
                                >
                                    <ChevronRight className="w-4 h-4 text-cyan-400" />
                                </motion.div>
                            )}
                        </button>
                    );
                })}
            </div>

            {/* User Profile / Logout Section */}
            <div className="mt-auto pt-6 border-t border-white/5">
                <button
                    onClick={() => { }}
                    className="w-full flex items-center gap-3 px-4 py-3.5 rounded-2xl text-zinc-400 hover:bg-red-500/10 hover:text-red-400 hover:border-red-500/20 border border-transparent transition-all duration-300 group"
                >
                    <div className="p-2 rounded-xl bg-zinc-900/50 group-hover:bg-red-500/20 transition-colors">
                        <LogOut className="w-5 h-5" />
                    </div>
                    <div>
                        <span className="block font-medium text-sm">Sign Out</span>
                        <span className="text-[10px] text-zinc-600 group-hover:text-red-400/70">End Session</span>
                    </div>
                </button>
            </div>
        </div>
    );

    return (
        <>
            {/* Mobile Menu Button */}
            <div className="lg:hidden fixed top-4 left-4 z-50">
                <button
                    onClick={toggleSidebar}
                    className="p-3 bg-zinc-900/90 backdrop-blur-md border border-white/10 rounded-xl text-white shadow-xl hover:bg-zinc-800 transition-colors"
                >
                    {isOpen ? <X className="w-6 h-6" /> : <Menu className="w-6 h-6" />}
                </button>
            </div>

            {/* Desktop Sidebar */}
            <div className="hidden lg:block fixed left-0 top-0 bottom-0 z-40">
                {sidebarContent}
            </div>

            {/* Mobile Sidebar Overlay */}
            <AnimatePresence>
                {isOpen && (
                    <>
                        <motion.div
                            initial={{ opacity: 0 }}
                            animate={{ opacity: 1 }}
                            exit={{ opacity: 0 }}
                            onClick={() => setIsOpen(false)}
                            className="lg:hidden fixed inset-0 bg-black/80 backdrop-blur-sm z-40"
                        />
                        <motion.div
                            initial={{ x: -300 }}
                            animate={{ x: 0 }}
                            exit={{ x: -300 }}
                            transition={{ type: "spring", damping: 25, stiffness: 200 }}
                            className="lg:hidden fixed left-0 top-0 bottom-0 z-50 shadow-2xl shadow-cyan-900/20"
                        >
                            {sidebarContent}
                        </motion.div>
                    </>
                )}
            </AnimatePresence>
        </>
    );
}
