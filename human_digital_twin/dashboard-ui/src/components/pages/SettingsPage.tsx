'use client';

import { motion, useScroll, useTransform } from 'framer-motion';
import { Settings, Shield, Trash2, Moon, Globe, Bell, Download, RefreshCcw, LogOut, ChevronRight, Activity, Plus, X, FileText, Upload, Image, Calendar, Eye, Sparkles, Zap, Heart, Database } from 'lucide-react';
import { useState, useEffect, useRef } from 'react';
import { useMedicalRecords, MedicalRecord } from '@/hooks/useMedicalRecords';

// Animation variants
const fadeInUp = {
    hidden: { opacity: 0, y: 40 },
    visible: {
        opacity: 1,
        y: 0,
        transition: { duration: 0.6, ease: [0.22, 1, 0.36, 1] }
    }
};

const staggerContainer = {
    hidden: { opacity: 0 },
    visible: {
        opacity: 1,
        transition: { staggerChildren: 0.1, delayChildren: 0.1 }
    }
};

const scaleIn = {
    hidden: { opacity: 0, scale: 0.9 },
    visible: {
        opacity: 1,
        scale: 1,
        transition: { duration: 0.5, ease: [0.22, 1, 0.36, 1] }
    }
};

export default function SettingsPage() {
    const [darkMode, setDarkMode] = useState(false);
    const [notifications, setNotifications] = useState(true);
    const [simulationMode, setSimulationMode] = useState(false);

    // Medical Profile State
    const [conditions, setConditions] = useState<string[]>([]);
    const [newCondition, setNewCondition] = useState('');

    // Medical Records State
    const { records, addRecord, deleteRecord } = useMedicalRecords();
    const [selectedCategory, setSelectedCategory] = useState<MedicalRecord['category']>('blood_test');
    const [recordDate, setRecordDate] = useState(new Date().toISOString().split('T')[0]);
    const [recordNotes, setRecordNotes] = useState('');
    const [isUploading, setIsUploading] = useState(false);
    const [previewRecord, setPreviewRecord] = useState<MedicalRecord | null>(null);
    const fileInputRef = useRef<HTMLInputElement>(null);

    // Load settings and profile from localStorage on mount
    useEffect(() => {
        const savedSettings = localStorage.getItem('appSettings');
        if (savedSettings) {
            const parsed = JSON.parse(savedSettings);
            setDarkMode(parsed.darkMode || false);
            setNotifications(parsed.notifications ?? true);
            setSimulationMode(parsed.simulationMode || false);

            if (parsed.darkMode) {
                document.documentElement.classList.add('cinema-mode');
            } else {
                document.documentElement.classList.remove('cinema-mode');
            }
        }

        const savedProfile = localStorage.getItem('userProfile');
        if (savedProfile) {
            const profile = JSON.parse(savedProfile);
            setConditions(profile.conditions || []);
        }
    }, []);

    const saveSettings = (newSettings: any) => {
        localStorage.setItem('appSettings', JSON.stringify(newSettings));
    };

    const updateProfileConditions = (newConditions: string[]) => {
        setConditions(newConditions);
        const savedProfile = localStorage.getItem('userProfile');
        if (savedProfile) {
            const profile = JSON.parse(savedProfile);
            profile.conditions = newConditions;
            localStorage.setItem('userProfile', JSON.stringify(profile));
        }
    };

    const addCondition = () => {
        if (newCondition.trim() && !conditions.includes(newCondition.trim())) {
            updateProfileConditions([...conditions, newCondition.trim()]);
            setNewCondition('');
        }
    };

    const removeCondition = (conditionToRemove: string) => {
        updateProfileConditions(conditions.filter(c => c !== conditionToRemove));
    };

    const toggleDarkMode = () => {
        const newVal = !darkMode;
        setDarkMode(newVal);
        saveSettings({ darkMode: newVal, notifications, simulationMode });
        if (newVal) {
            document.documentElement.classList.add('cinema-mode');
        } else {
            document.documentElement.classList.remove('cinema-mode');
        }
    };

    const toggleNotifications = () => {
        const newVal = !notifications;
        setNotifications(newVal);
        saveSettings({ darkMode, notifications: newVal, simulationMode });
    };

    const handleClearData = () => {
        if (confirm('Are you sure you want to clear ALL health data? This cannot be undone.')) {
            localStorage.removeItem('health_history_v2');
            localStorage.removeItem('userProfile');
            localStorage.removeItem('digital_twin_reports');
            localStorage.removeItem('medical_records_v1');
            window.location.reload();
        }
    };

    const exportData = () => {
        const data = {
            profile: JSON.parse(localStorage.getItem('userProfile') || 'null'),
            history: JSON.parse(localStorage.getItem('health_history_v2') || '[]'),
            reports: JSON.parse(localStorage.getItem('digital_twin_reports') || '[]'),
            medicalRecords: JSON.parse(localStorage.getItem('medical_records_v1') || '[]'),
            settings: JSON.parse(localStorage.getItem('appSettings') || '{}'),
            exportedAt: new Date().toISOString()
        };

        const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `digital-twin-backup-${new Date().toISOString().split('T')[0]}.json`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
    };

    const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
        const file = e.target.files?.[0];
        if (!file) return;

        const validTypes = ['image/jpeg', 'image/png', 'image/webp', 'application/pdf'];
        if (!validTypes.includes(file.type)) {
            alert('Please upload an image (JPEG, PNG, WebP) or PDF file.');
            return;
        }

        if (file.size > 5 * 1024 * 1024) {
            alert('File size must be under 5MB.');
            return;
        }

        setIsUploading(true);
        await addRecord(file, selectedCategory, recordDate, recordNotes || undefined);
        setIsUploading(false);
        setRecordNotes('');

        if (fileInputRef.current) {
            fileInputRef.current.value = '';
        }
    };

    const getCategoryLabel = (category: MedicalRecord['category']) => {
        const labels = {
            blood_test: 'Blood Test',
            scan: 'Scan (CT/MRI/X-Ray)',
            prescription: 'Prescription',
            other: 'Other'
        };
        return labels[category];
    };

    const getCategoryIcon = (category: MedicalRecord['category']) => {
        switch (category) {
            case 'blood_test': return '🩸';
            case 'scan': return '📷';
            case 'prescription': return '💊';
            default: return '📄';
        }
    };

    return (
        <div className="min-h-screen bg-[#0a0a0a] -m-8 p-8 overflow-x-hidden">
            {/* Decorative gradient orbs */}
            <div className="fixed top-20 left-20 w-96 h-96 bg-lime-500/10 rounded-full blur-[120px] pointer-events-none" />
            <div className="fixed bottom-20 right-20 w-96 h-96 bg-orange-500/10 rounded-full blur-[120px] pointer-events-none" />

            <motion.div
                initial="hidden"
                animate="visible"
                variants={staggerContainer}
                className="max-w-7xl mx-auto space-y-8"
            >
                {/* Header */}
                <motion.div
                    variants={fadeInUp}
                    className="flex items-center justify-between"
                >
                    <div>
                        <h1 className="text-4xl font-black text-white tracking-tight">SETTINGS</h1>
                        <p className="text-zinc-500 mt-1">Configure your Digital Twin experience</p>
                    </div>
                    <div className="flex items-center gap-3">
                        <motion.div
                            whileHover={{ scale: 1.05 }}
                            className="px-4 py-2 bg-zinc-900 border border-zinc-800 rounded-full text-sm text-zinc-400 flex items-center gap-2"
                        >
                            <span className="w-2 h-2 rounded-full bg-lime-500 animate-pulse" />
                            System Active
                        </motion.div>
                    </div>
                </motion.div>

                {/* Stats Row */}
                <motion.div
                    variants={staggerContainer}
                    className="grid grid-cols-2 md:grid-cols-4 gap-4"
                >
                    {[
                        { label: 'Conditions', value: conditions.length, icon: Heart, color: 'text-rose-400', bg: 'bg-rose-500/10' },
                        { label: 'Records', value: records.length, icon: FileText, color: 'text-lime-400', bg: 'bg-lime-500/10' },
                        { label: 'Storage', value: '2.4MB', icon: Database, color: 'text-orange-400', bg: 'bg-orange-500/10' },
                        { label: 'Sync', value: 'Local', icon: Zap, color: 'text-cyan-400', bg: 'bg-cyan-500/10' },
                    ].map((stat, i) => (
                        <motion.div
                            key={stat.label}
                            variants={scaleIn}
                            whileHover={{ scale: 1.02, y: -2 }}
                            className="bg-zinc-900/80 border border-zinc-800 rounded-2xl p-5 backdrop-blur-xl"
                        >
                            <div className="flex items-center justify-between mb-3">
                                <span className="text-zinc-500 text-sm font-medium uppercase tracking-wider">{stat.label}</span>
                                <div className={`w-8 h-8 ${stat.bg} rounded-lg flex items-center justify-center`}>
                                    <stat.icon className={`w-4 h-4 ${stat.color}`} />
                                </div>
                            </div>
                            <p className="text-3xl font-bold text-white">{stat.value}</p>
                        </motion.div>
                    ))}
                </motion.div>

                {/* Main Content Grid */}
                <div className="grid grid-cols-12 gap-6">

                    {/* Left Column */}
                    <div className="col-span-12 lg:col-span-8 space-y-6">

                        {/* Health Profile Card */}
                        <motion.div
                            initial={{ opacity: 0, y: 30 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            viewport={{ once: true, margin: "-50px" }}
                            transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
                            className="bg-zinc-900/80 border border-zinc-800 rounded-3xl p-8 backdrop-blur-xl relative overflow-hidden"
                        >
                            {/* Accent line */}
                            <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-lime-500 via-emerald-500 to-teal-500" />

                            <div className="flex items-center gap-4 mb-6">
                                <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-lime-500 to-emerald-600 flex items-center justify-center shadow-lg shadow-lime-500/20">
                                    <Activity className="w-6 h-6 text-white" />
                                </div>
                                <div>
                                    <h3 className="text-xl font-bold text-white">Health Profile</h3>
                                    <p className="text-zinc-500 text-sm">Manage your medical conditions</p>
                                </div>
                            </div>

                            <div className="space-y-4">
                                <div className="flex gap-3">
                                    <input
                                        type="text"
                                        value={newCondition}
                                        onChange={(e) => setNewCondition(e.target.value)}
                                        placeholder="e.g. Asthma, Hypertension, Migraine"
                                        className="flex-1 px-5 py-3 rounded-xl bg-zinc-800/50 border border-zinc-700 text-white placeholder:text-zinc-600 focus:outline-none focus:ring-2 focus:ring-lime-500/50 focus:border-lime-500 transition-all"
                                        onKeyDown={(e) => e.key === 'Enter' && addCondition()}
                                    />
                                    <motion.button
                                        whileHover={{ scale: 1.05 }}
                                        whileTap={{ scale: 0.95 }}
                                        onClick={addCondition}
                                        className="px-6 py-3 bg-gradient-to-r from-lime-500 to-emerald-500 text-black font-bold rounded-xl flex items-center gap-2 shadow-lg shadow-lime-500/20"
                                    >
                                        <Plus className="w-5 h-5" />
                                        Add
                                    </motion.button>
                                </div>

                                <div className="flex flex-wrap gap-2 min-h-[48px]">
                                    {conditions.length === 0 && (
                                        <p className="text-zinc-600 italic text-sm py-2">No conditions added yet</p>
                                    )}
                                    {conditions.map((condition, i) => (
                                        <motion.span
                                            key={condition}
                                            initial={{ opacity: 0, scale: 0.8 }}
                                            animate={{ opacity: 1, scale: 1 }}
                                            exit={{ opacity: 0, scale: 0.8 }}
                                            className="px-4 py-2 bg-rose-500/10 text-rose-400 rounded-xl text-sm font-medium border border-rose-500/20 flex items-center gap-2 group"
                                        >
                                            {condition}
                                            <button
                                                onClick={() => removeCondition(condition)}
                                                className="opacity-50 group-hover:opacity-100 hover:text-rose-300 transition-opacity"
                                            >
                                                <X className="w-4 h-4" />
                                            </button>
                                        </motion.span>
                                    ))}
                                </div>
                            </div>
                        </motion.div>

                        {/* Medical Records Card */}
                        <motion.div
                            initial={{ opacity: 0, y: 30 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            viewport={{ once: true, margin: "-50px" }}
                            transition={{ duration: 0.6, delay: 0.1, ease: [0.22, 1, 0.36, 1] }}
                            className="bg-zinc-900/80 border border-zinc-800 rounded-3xl p-8 backdrop-blur-xl relative overflow-hidden"
                        >
                            {/* Accent line */}
                            <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-orange-500 via-amber-500 to-yellow-500" />

                            <div className="flex items-center gap-4 mb-6">
                                <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-orange-500 to-amber-600 flex items-center justify-center shadow-lg shadow-orange-500/20">
                                    <FileText className="w-6 h-6 text-white" />
                                </div>
                                <div>
                                    <h3 className="text-xl font-bold text-white">Medical Records</h3>
                                    <p className="text-zinc-500 text-sm">Upload blood tests, scans & prescriptions</p>
                                </div>
                            </div>

                            {/* Upload Form */}
                            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-6">
                                <div>
                                    <label className="block text-xs font-medium text-zinc-500 uppercase tracking-wider mb-2">Category</label>
                                    <select
                                        value={selectedCategory}
                                        onChange={(e) => setSelectedCategory(e.target.value as MedicalRecord['category'])}
                                        className="w-full px-4 py-3 rounded-xl bg-zinc-800/50 border border-zinc-700 text-white focus:outline-none focus:ring-2 focus:ring-orange-500/50 focus:border-orange-500 transition-all"
                                    >
                                        <option value="blood_test">🩸 Blood Test</option>
                                        <option value="scan">📷 Scan</option>
                                        <option value="prescription">💊 Prescription</option>
                                        <option value="other">📄 Other</option>
                                    </select>
                                </div>

                                <div>
                                    <label className="block text-xs font-medium text-zinc-500 uppercase tracking-wider mb-2">Date</label>
                                    <input
                                        type="date"
                                        value={recordDate}
                                        onChange={(e) => setRecordDate(e.target.value)}
                                        className="w-full px-4 py-3 rounded-xl bg-zinc-800/50 border border-zinc-700 text-white focus:outline-none focus:ring-2 focus:ring-orange-500/50 focus:border-orange-500 transition-all"
                                    />
                                </div>

                                <div>
                                    <label className="block text-xs font-medium text-zinc-500 uppercase tracking-wider mb-2">Notes</label>
                                    <input
                                        type="text"
                                        value={recordNotes}
                                        onChange={(e) => setRecordNotes(e.target.value)}
                                        placeholder="Optional notes..."
                                        className="w-full px-4 py-3 rounded-xl bg-zinc-800/50 border border-zinc-700 text-white placeholder:text-zinc-600 focus:outline-none focus:ring-2 focus:ring-orange-500/50 focus:border-orange-500 transition-all"
                                    />
                                </div>
                            </div>

                            {/* Upload Zone */}
                            <motion.div
                                whileHover={{ scale: 1.01, borderColor: 'rgb(249 115 22 / 0.5)' }}
                                onClick={() => fileInputRef.current?.click()}
                                className="border-2 border-dashed border-zinc-700 rounded-2xl p-10 text-center cursor-pointer transition-all hover:bg-zinc-800/30"
                            >
                                <input
                                    ref={fileInputRef}
                                    type="file"
                                    accept="image/jpeg,image/png,image/webp,application/pdf"
                                    onChange={handleFileUpload}
                                    className="hidden"
                                />
                                {isUploading ? (
                                    <div className="flex flex-col items-center gap-3">
                                        <div className="w-12 h-12 border-4 border-orange-500 border-t-transparent rounded-full animate-spin" />
                                        <p className="text-zinc-400">Uploading...</p>
                                    </div>
                                ) : (
                                    <>
                                        <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-zinc-800 flex items-center justify-center">
                                            <Upload className="w-8 h-8 text-zinc-500" />
                                        </div>
                                        <p className="text-white font-medium mb-1">Drop files here or click to upload</p>
                                        <p className="text-zinc-500 text-sm">JPEG, PNG, WebP, PDF (max 5MB)</p>
                                    </>
                                )}
                            </motion.div>

                            {/* Records List */}
                            {records.length > 0 && (
                                <div className="mt-6 space-y-2">
                                    <p className="text-xs font-medium text-zinc-500 uppercase tracking-wider mb-3">Uploaded ({records.length})</p>
                                    <div className="max-h-[200px] overflow-y-auto space-y-2 pr-2 custom-scrollbar">
                                        {records.map((record) => (
                                            <motion.div
                                                key={record.id}
                                                initial={{ opacity: 0, x: -20 }}
                                                animate={{ opacity: 1, x: 0 }}
                                                className="flex items-center justify-between p-4 bg-zinc-800/50 rounded-xl border border-zinc-700/50 group hover:border-zinc-600 transition-all"
                                            >
                                                <div className="flex items-center gap-3">
                                                    <span className="text-2xl">{getCategoryIcon(record.category)}</span>
                                                    <div>
                                                        <p className="font-medium text-white text-sm truncate max-w-[200px]">{record.name}</p>
                                                        <p className="text-xs text-zinc-500">{getCategoryLabel(record.category)} • {record.date}</p>
                                                    </div>
                                                </div>
                                                <div className="flex items-center gap-2 opacity-0 group-hover:opacity-100 transition-opacity">
                                                    <button
                                                        onClick={() => setPreviewRecord(record)}
                                                        className="p-2 text-zinc-400 hover:text-orange-400 hover:bg-orange-500/10 rounded-lg transition-all"
                                                    >
                                                        <Eye className="w-4 h-4" />
                                                    </button>
                                                    <button
                                                        onClick={() => deleteRecord(record.id)}
                                                        className="p-2 text-zinc-400 hover:text-rose-400 hover:bg-rose-500/10 rounded-lg transition-all"
                                                    >
                                                        <Trash2 className="w-4 h-4" />
                                                    </button>
                                                </div>
                                            </motion.div>
                                        ))}
                                    </div>
                                </div>
                            )}
                        </motion.div>

                        {/* Appearance Card */}
                        <motion.div
                            initial={{ opacity: 0, y: 30 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            viewport={{ once: true, margin: "-50px" }}
                            transition={{ duration: 0.6, delay: 0.2, ease: [0.22, 1, 0.36, 1] }}
                            className="bg-zinc-900/80 border border-zinc-800 rounded-3xl p-8 backdrop-blur-xl relative overflow-hidden"
                        >
                            <div className="absolute top-0 left-0 right-0 h-1 bg-gradient-to-r from-violet-500 via-purple-500 to-fuchsia-500" />

                            <div className="flex items-center gap-4 mb-6">
                                <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-violet-500 to-purple-600 flex items-center justify-center shadow-lg shadow-violet-500/20">
                                    <Sparkles className="w-6 h-6 text-white" />
                                </div>
                                <div>
                                    <h3 className="text-xl font-bold text-white">Appearance</h3>
                                    <p className="text-zinc-500 text-sm">Customize your experience</p>
                                </div>
                            </div>

                            <div className="space-y-4">
                                <motion.div
                                    whileHover={{ scale: 1.01 }}
                                    className="flex items-center justify-between p-5 bg-zinc-800/50 rounded-2xl border border-zinc-700/50"
                                >
                                    <div className="flex items-center gap-4">
                                        <div className={`w-10 h-10 rounded-xl flex items-center justify-center transition-all ${darkMode ? 'bg-gradient-to-br from-violet-500 to-purple-600' : 'bg-zinc-700'}`}>
                                            <Moon className="w-5 h-5 text-white" />
                                        </div>
                                        <div>
                                            <p className="font-semibold text-white">Cinema Mode</p>
                                            <p className="text-xs text-zinc-500">Dark theme for focused monitoring</p>
                                        </div>
                                    </div>
                                    <label className="relative inline-flex items-center cursor-pointer">
                                        <input type="checkbox" className="sr-only peer" checked={darkMode} onChange={toggleDarkMode} />
                                        <div className="w-14 h-7 bg-zinc-700 rounded-full peer peer-checked:after:translate-x-full after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-zinc-300 after:rounded-full after:h-6 after:w-6 after:transition-all peer-checked:bg-gradient-to-r peer-checked:from-violet-500 peer-checked:to-purple-600 peer-checked:after:bg-white"></div>
                                    </label>
                                </motion.div>

                                <motion.div
                                    whileHover={{ scale: 1.01 }}
                                    className="flex items-center justify-between p-5 bg-zinc-800/50 rounded-2xl border border-zinc-700/50"
                                >
                                    <div className="flex items-center gap-4">
                                        <div className={`w-10 h-10 rounded-xl flex items-center justify-center transition-all ${notifications ? 'bg-gradient-to-br from-cyan-500 to-blue-600' : 'bg-zinc-700'}`}>
                                            <Bell className="w-5 h-5 text-white" />
                                        </div>
                                        <div>
                                            <p className="font-semibold text-white">Notifications</p>
                                            <p className="text-xs text-zinc-500">Get alerts for health changes</p>
                                        </div>
                                    </div>
                                    <label className="relative inline-flex items-center cursor-pointer">
                                        <input type="checkbox" className="sr-only peer" checked={notifications} onChange={toggleNotifications} />
                                        <div className="w-14 h-7 bg-zinc-700 rounded-full peer peer-checked:after:translate-x-full after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-zinc-300 after:rounded-full after:h-6 after:w-6 after:transition-all peer-checked:bg-gradient-to-r peer-checked:from-cyan-500 peer-checked:to-blue-600 peer-checked:after:bg-white"></div>
                                    </label>
                                </motion.div>
                            </div>
                        </motion.div>

                    </div>

                    {/* Right Column */}
                    <div className="col-span-12 lg:col-span-4 space-y-6">

                        {/* Data Management Card */}
                        <motion.div
                            initial={{ opacity: 0, y: 30 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            viewport={{ once: true, margin: "-50px" }}
                            transition={{ duration: 0.6, delay: 0.3, ease: [0.22, 1, 0.36, 1] }}
                            className="bg-zinc-900/80 border border-zinc-800 rounded-3xl p-6 backdrop-blur-xl"
                        >
                            <div className="flex items-center gap-3 mb-6">
                                <div className="w-10 h-10 rounded-xl bg-zinc-800 flex items-center justify-center">
                                    <Shield className="w-5 h-5 text-zinc-400" />
                                </div>
                                <div>
                                    <h3 className="text-lg font-bold text-white">Data & Privacy</h3>
                                    <p className="text-xs text-zinc-500">Manage stored data</p>
                                </div>
                            </div>

                            <div className="space-y-3">
                                <motion.button
                                    whileHover={{ scale: 1.02 }}
                                    whileTap={{ scale: 0.98 }}
                                    onClick={exportData}
                                    className="w-full flex items-center justify-between p-4 bg-zinc-800/50 hover:bg-zinc-800 rounded-xl border border-zinc-700/50 group transition-all"
                                >
                                    <div className="flex items-center gap-3">
                                        <div className="w-9 h-9 rounded-lg bg-lime-500/10 text-lime-400 flex items-center justify-center">
                                            <Download className="w-4 h-4" />
                                        </div>
                                        <div className="text-left">
                                            <p className="font-medium text-white text-sm">Export Data</p>
                                            <p className="text-xs text-zinc-500">Download backup</p>
                                        </div>
                                    </div>
                                    <ChevronRight className="w-5 h-5 text-zinc-600 group-hover:text-zinc-400 transition-colors" />
                                </motion.button>

                                <motion.button
                                    whileHover={{ scale: 1.02 }}
                                    whileTap={{ scale: 0.98 }}
                                    onClick={handleClearData}
                                    className="w-full flex items-center justify-between p-4 bg-rose-500/5 hover:bg-rose-500/10 rounded-xl border border-rose-500/20 group transition-all"
                                >
                                    <div className="flex items-center gap-3">
                                        <div className="w-9 h-9 rounded-lg bg-rose-500/10 text-rose-400 flex items-center justify-center">
                                            <Trash2 className="w-4 h-4" />
                                        </div>
                                        <div className="text-left">
                                            <p className="font-medium text-rose-400 text-sm">Clear All Data</p>
                                            <p className="text-xs text-rose-400/60">Reset everything</p>
                                        </div>
                                    </div>
                                    <ChevronRight className="w-5 h-5 text-rose-500/40 group-hover:text-rose-400/60 transition-colors" />
                                </motion.button>
                            </div>
                        </motion.div>

                        {/* System Info Card */}
                        <motion.div
                            initial={{ opacity: 0, y: 30 }}
                            whileInView={{ opacity: 1, y: 0 }}
                            viewport={{ once: true, margin: "-50px" }}
                            transition={{ duration: 0.6, delay: 0.4, ease: [0.22, 1, 0.36, 1] }}
                            className="bg-gradient-to-br from-zinc-900 to-zinc-950 border border-zinc-800 rounded-3xl p-6 backdrop-blur-xl relative overflow-hidden"
                        >
                            {/* Decorative elements */}
                            <div className="absolute top-0 right-0 w-32 h-32 bg-lime-500/5 rounded-full blur-2xl" />
                            <div className="absolute bottom-0 left-0 w-24 h-24 bg-orange-500/5 rounded-full blur-2xl" />

                            <div className="relative">
                                <h3 className="text-lg font-bold text-white mb-4">Digital Twin</h3>
                                <p className="text-zinc-500 text-sm mb-6">Version 1.0.4 (Beta)</p>

                                <div className="space-y-3 mb-6">
                                    {[
                                        { label: 'Inference Engine', status: 'Active' },
                                        { label: 'Storage System', status: 'Ready' },
                                        { label: 'Medical Records', status: `${records.length} files` },
                                    ].map((item, i) => (
                                        <div key={item.label} className="flex items-center justify-between text-sm">
                                            <span className="text-zinc-400">{item.label}</span>
                                            <div className="flex items-center gap-2">
                                                <span className="w-2 h-2 rounded-full bg-lime-500 animate-pulse" />
                                                <span className="text-lime-400 font-medium">{item.status}</span>
                                            </div>
                                        </div>
                                    ))}
                                </div>

                                <motion.button
                                    whileHover={{ scale: 1.02 }}
                                    whileTap={{ scale: 0.98 }}
                                    className="w-full py-3 bg-gradient-to-r from-lime-500 to-emerald-500 text-black font-bold rounded-xl flex items-center justify-center gap-2 shadow-lg shadow-lime-500/20"
                                >
                                    <RefreshCcw className="w-4 h-4" />
                                    Check for Updates
                                </motion.button>
                            </div>
                        </motion.div>

                    </div>
                </div>
            </motion.div>

            {/* Preview Modal */}
            {previewRecord && (
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    className="fixed inset-0 bg-black/80 backdrop-blur-md z-50 flex items-center justify-center p-4"
                    onClick={() => setPreviewRecord(null)}
                >
                    <motion.div
                        initial={{ scale: 0.9, opacity: 0 }}
                        animate={{ scale: 1, opacity: 1 }}
                        className="bg-zinc-900 border border-zinc-800 rounded-3xl p-6 max-w-3xl max-h-[90vh] overflow-auto shadow-2xl"
                        onClick={(e) => e.stopPropagation()}
                    >
                        <div className="flex items-center justify-between mb-4">
                            <div>
                                <h3 className="text-lg font-bold text-white">{previewRecord.name}</h3>
                                <p className="text-sm text-zinc-500">{getCategoryLabel(previewRecord.category)} • {previewRecord.date}</p>
                            </div>
                            <button onClick={() => setPreviewRecord(null)} className="p-2 hover:bg-zinc-800 rounded-lg transition-colors">
                                <X className="w-5 h-5 text-zinc-400" />
                            </button>
                        </div>
                        {previewRecord.notes && (
                            <p className="text-sm text-zinc-300 mb-4 p-4 bg-zinc-800/50 rounded-xl border border-zinc-700">{previewRecord.notes}</p>
                        )}
                        <div className="rounded-xl overflow-hidden border border-zinc-700">
                            {previewRecord.mimeType === 'application/pdf' ? (
                                <iframe src={previewRecord.dataUrl} className="w-full h-[600px]" title="PDF Preview" />
                            ) : (
                                <img src={previewRecord.dataUrl} alt={previewRecord.name} className="w-full h-auto" />
                            )}
                        </div>
                    </motion.div>
                </motion.div>
            )}

            {/* Custom scrollbar styles */}
            <style jsx global>{`
                .custom-scrollbar::-webkit-scrollbar {
                    width: 6px;
                }
                .custom-scrollbar::-webkit-scrollbar-track {
                    background: transparent;
                }
                .custom-scrollbar::-webkit-scrollbar-thumb {
                    background: #3f3f46;
                    border-radius: 3px;
                }
                .custom-scrollbar::-webkit-scrollbar-thumb:hover {
                    background: #52525b;
                }
            `}</style>
        </div>
    );
}
