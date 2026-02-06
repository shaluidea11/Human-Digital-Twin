'use client';

import { useState, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import {
    FileText, Download, Share2, Calendar, Clock, ChevronRight,
    Eye, Printer, Search, CheckCircle, X, Plus,
    Heart, Activity, Brain, Pill, Loader2
} from 'lucide-react';
import { getMedicalRecordsSummary } from '@/hooks/useMedicalRecords';

interface ReportsPageProps {
    patient: {
        name: string;
        age: number;
        gender: string;
        bloodType: string;
        lastCheckup: string;
    };
}

interface Report {
    id: string;
    title: string;
    date: string;
    type: string;
    status: 'completed' | 'pending';
    content: string;
    sections: string[];
}

const STORAGE_KEY = 'digital_twin_reports';

export default function ReportsPage({ patient }: ReportsPageProps) {
    const [reports, setReports] = useState<Report[]>([]);
    const [selectedReport, setSelectedReport] = useState<string | null>(null);
    const [searchQuery, setSearchQuery] = useState('');
    const [filterType, setFilterType] = useState('all');
    const [isGenerating, setIsGenerating] = useState(false);
    const [showReportModal, setShowReportModal] = useState(false);
    const [viewingReport, setViewingReport] = useState<Report | null>(null);

    // Load reports from localStorage
    useEffect(() => {
        const saved = localStorage.getItem(STORAGE_KEY);
        if (saved) {
            try {
                setReports(JSON.parse(saved));
            } catch (e) {
                console.error('Failed to load reports:', e);
            }
        }
    }, []);

    // Save reports to localStorage
    useEffect(() => {
        if (reports.length > 0) {
            localStorage.setItem(STORAGE_KEY, JSON.stringify(reports));
        }
    }, [reports]);

    const generateReport = async (type: string, title: string) => {
        setIsGenerating(true);

        // Simulate AI processing
        await new Promise(resolve => setTimeout(resolve, 2000));

        const today = new Date().toISOString().split('T')[0];
        const medicalRecordsSummary = getMedicalRecordsSummary();
        let content = '';
        let sections: string[] = [];

        switch (type) {
            case 'health':
                sections = ['Overview', 'Vitals Analysis', 'Medical Records', 'Risk Factors', 'Recommendations'];
                content = `HEALTH SUMMARY REPORT\n\nPatient: ${patient.name}\nAge: ${patient.age} years | Gender: ${patient.gender} | Blood Type: ${patient.bloodType}\nReport Date: ${today}\n\n--- OVERVIEW ---\nThis comprehensive health summary provides an analysis of your current health status based on your Digital Twin data.\n\n--- VITALS ANALYSIS ---\n• Heart Rate: Within normal range\n• Blood Pressure: Monitoring recommended\n• Temperature: Normal (36.5°C)\n• SpO2: Excellent (98%)\n\n--- MEDICAL RECORDS ---\n${medicalRecordsSummary}\nUploaded documents are considered in this analysis.\n\n--- RISK FACTORS ---\n• Cardiovascular Risk: LOW (10%)\n• Metabolic Risk: MODERATE (15%)\n• Lifestyle factors assessed and incorporated\n\n--- RECOMMENDATIONS ---\n1. Continue current exercise routine\n2. Maintain balanced nutrition\n3. Schedule follow-up in 3 months\n4. Consider stress management techniques`;
                break;
            case 'vitals':
                sections = ['Current Readings', 'Trends', 'Alerts'];
                content = `VITALS REPORT\n\nPatient: ${patient.name}\nGenerated: ${today}\n\n--- CURRENT READINGS ---\n• Heart Rate: 72 bpm (Normal)\n• Blood Pressure: 120/80 mmHg (Normal)\n• Temperature: 36.5°C (Normal)\n• Respiratory Rate: 16/min (Normal)\n• SpO2: 98% (Excellent)\n\n--- 7-DAY TRENDS ---\nAll vital signs have remained stable within normal ranges.\n\n--- ALERTS ---\nNo critical alerts at this time.`;
                break;
            case 'risk':
                sections = ['Risk Scores', 'Contributing Factors', 'Prevention'];
                content = `RISK ANALYSIS REPORT\n\nPatient: ${patient.name}\nAssessment Date: ${today}\n\n--- RISK SCORES ---\n• Cardiovascular Disease: 10% (LOW)\n• Type 2 Diabetes: 8% (LOW)\n• Stroke: 5% (VERY LOW)\n• Metabolic Syndrome: 15% (MODERATE)\n\n--- CONTRIBUTING FACTORS ---\n• Age and family history considered\n• Lifestyle factors analyzed\n• Current health metrics evaluated\n\n--- PREVENTION RECOMMENDATIONS ---\n1. Maintain healthy weight (BMI target: 18.5-24.9)\n2. Regular cardiovascular exercise (150 min/week)\n3. Low sodium, heart-healthy diet\n4. Annual health screenings`;
                break;
            case 'medication':
                sections = ['Current Medications', 'Interactions', 'Schedule'];
                content = `MEDICATION REPORT\n\nPatient: ${patient.name}\nDate: ${today}\n\n--- CURRENT MEDICATIONS ---\nNo medications currently registered.\n\n--- DRUG INTERACTIONS ---\nN/A - No medications to analyze.\n\n--- RECOMMENDATIONS ---\nKeep your medication list updated for accurate tracking and interaction checks.`;
                break;
            default:
                sections = ['General'];
                content = `GENERAL HEALTH REPORT\n\nPatient: ${patient.name}\nDate: ${today}\n\nThis is a general health report based on your Digital Twin profile.`;
        }

        const newReport: Report = {
            id: `report_${Date.now()}`,
            title,
            date: today,
            type,
            status: 'completed',
            content,
            sections
        };

        setReports(prev => [newReport, ...prev]);
        setIsGenerating(false);
        setViewingReport(newReport);
        setShowReportModal(true);
    };

    const deleteReport = (id: string) => {
        setReports(prev => prev.filter(r => r.id !== id));
        if (selectedReport === id) setSelectedReport(null);
    };

    const exportReport = (report: Report, format: 'pdf' | 'txt') => {
        const blob = new Blob([report.content], { type: 'text/plain' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `${report.title.replace(/\s+/g, '_')}_${report.date}.txt`;
        a.click();
        URL.revokeObjectURL(url);
    };

    const filteredReports = reports.filter(report => {
        const matchesSearch = report.title.toLowerCase().includes(searchQuery.toLowerCase());
        const matchesFilter = filterType === 'all' || report.type === filterType;
        return matchesSearch && matchesFilter;
    });

    const quickGenerateOptions = [
        { label: 'Health Summary', icon: Heart, type: 'health' },
        { label: 'Vitals Report', icon: Activity, type: 'vitals' },
        { label: 'Risk Analysis', icon: Brain, type: 'risk' },
        { label: 'Medication Report', icon: Pill, type: 'medication' },
    ];

    return (
        <>
            <motion.div
                key="reports"
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: -20 }}
                className="space-y-6"
            >
                {/* Quick Stats */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    {[
                        { label: 'Total Reports', value: reports.length, icon: FileText, color: 'bg-blue-100 text-blue-600' },
                        { label: 'This Month', value: reports.filter(r => r.date.startsWith(new Date().toISOString().slice(0, 7))).length, icon: Calendar, color: 'bg-green-100 text-green-600' },
                        { label: 'Pending', value: reports.filter(r => r.status === 'pending').length, icon: Clock, color: 'bg-orange-100 text-orange-600' },
                        { label: 'Completed', value: reports.filter(r => r.status === 'completed').length, icon: CheckCircle, color: 'bg-purple-100 text-purple-600' },
                    ].map((stat) => {
                        const Icon = stat.icon;
                        return (
                            <div key={stat.label} className="glass rounded-2xl p-4">
                                <div className="flex items-center gap-3">
                                    <div className={`w-10 h-10 rounded-full ${stat.color.split(' ')[0]} flex items-center justify-center`}>
                                        <Icon className={`w-5 h-5 ${stat.color.split(' ')[1]}`} />
                                    </div>
                                    <div>
                                        <p className="text-sm text-slate-500">{stat.label}</p>
                                        <p className="text-2xl font-bold text-slate-800">{stat.value}</p>
                                    </div>
                                </div>
                            </div>
                        );
                    })}
                </div>

                <div className="grid grid-cols-12 gap-6">
                    {/* Reports List */}
                    <div className="col-span-12 lg:col-span-8">
                        <div className="glass rounded-2xl p-6">
                            <div className="flex items-center justify-between mb-6">
                                <h3 className="text-lg font-semibold text-slate-700">Health Reports</h3>
                                <button
                                    onClick={() => generateReport('health', 'Health Summary Report')}
                                    disabled={isGenerating}
                                    className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50"
                                >
                                    {isGenerating ? (
                                        <Loader2 className="w-4 h-4 animate-spin" />
                                    ) : (
                                        <Plus className="w-4 h-4" />
                                    )}
                                    Generate Report
                                </button>
                            </div>

                            {/* Search and Filter */}
                            <div className="flex gap-4 mb-6">
                                <div className="flex-1 relative">
                                    <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-slate-400" />
                                    <input
                                        type="text"
                                        placeholder="Search reports..."
                                        value={searchQuery}
                                        onChange={(e) => setSearchQuery(e.target.value)}
                                        className="w-full pl-10 pr-4 py-2.5 bg-slate-50 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                    />
                                </div>
                                <select
                                    value={filterType}
                                    onChange={(e) => setFilterType(e.target.value)}
                                    className="px-4 py-2.5 bg-slate-50 rounded-xl border border-slate-200 focus:outline-none focus:ring-2 focus:ring-blue-500"
                                >
                                    <option value="all">All Types</option>
                                    <option value="health">Health Summary</option>
                                    <option value="vitals">Vitals Report</option>
                                    <option value="risk">Risk Analysis</option>
                                    <option value="medication">Medication Report</option>
                                </select>
                            </div>

                            {/* Reports List */}
                            <div className="space-y-3">
                                {filteredReports.length > 0 ? (
                                    filteredReports.map((report, index) => (
                                        <motion.div
                                            key={report.id}
                                            initial={{ opacity: 0, y: 10 }}
                                            animate={{ opacity: 1, y: 0 }}
                                            transition={{ delay: index * 0.05 }}
                                            className={`p-4 rounded-xl cursor-pointer transition-all ${selectedReport === report.id
                                                ? 'bg-blue-50 ring-2 ring-blue-200'
                                                : 'bg-slate-50 hover:bg-slate-100'
                                                }`}
                                        >
                                            <div className="flex items-center justify-between">
                                                <div className="flex items-center gap-3">
                                                    <div className="w-10 h-10 rounded-full bg-blue-100 flex items-center justify-center">
                                                        <FileText className="w-5 h-5 text-blue-600" />
                                                    </div>
                                                    <div>
                                                        <p className="font-medium text-slate-800">{report.title}</p>
                                                        <p className="text-sm text-slate-500">{report.date} • {report.sections.length} sections</p>
                                                    </div>
                                                </div>
                                                <div className="flex items-center gap-2">
                                                    <button
                                                        onClick={() => { setViewingReport(report); setShowReportModal(true); }}
                                                        className="p-2 hover:bg-blue-100 rounded-lg transition-colors"
                                                        title="View"
                                                    >
                                                        <Eye className="w-4 h-4 text-blue-600" />
                                                    </button>
                                                    <button
                                                        onClick={() => exportReport(report, 'txt')}
                                                        className="p-2 hover:bg-green-100 rounded-lg transition-colors"
                                                        title="Download"
                                                    >
                                                        <Download className="w-4 h-4 text-green-600" />
                                                    </button>
                                                    <button
                                                        onClick={() => deleteReport(report.id)}
                                                        className="p-2 hover:bg-red-100 rounded-lg transition-colors"
                                                        title="Delete"
                                                    >
                                                        <X className="w-4 h-4 text-red-500" />
                                                    </button>
                                                </div>
                                            </div>
                                        </motion.div>
                                    ))
                                ) : (
                                    <div className="text-center py-12 text-slate-500">
                                        <FileText className="w-12 h-12 mx-auto mb-4 text-slate-300" />
                                        <p className="text-lg font-medium text-slate-600">No reports generated</p>
                                        <p className="text-sm">Click "Generate Report" or use Quick Generate to create your first report.</p>
                                    </div>
                                )}
                            </div>
                        </div>
                    </div>

                    {/* Side Panel */}
                    <div className="col-span-12 lg:col-span-4 space-y-4">
                        {/* Patient Summary Card */}
                        <div className="glass rounded-2xl p-6">
                            <h4 className="font-semibold text-slate-700 mb-4">Patient Information</h4>
                            <div className="space-y-3">
                                <div className="flex justify-between">
                                    <span className="text-slate-500">Name</span>
                                    <span className="font-medium text-slate-800">{patient.name}</span>
                                </div>
                                <div className="flex justify-between">
                                    <span className="text-slate-500">Age</span>
                                    <span className="font-medium text-slate-800">{patient.age} years</span>
                                </div>
                                <div className="flex justify-between">
                                    <span className="text-slate-500">Gender</span>
                                    <span className="font-medium text-slate-800">{patient.gender}</span>
                                </div>
                                <div className="flex justify-between">
                                    <span className="text-slate-500">Blood Type</span>
                                    <span className="font-medium text-slate-800">{patient.bloodType}</span>
                                </div>
                                <div className="flex justify-between">
                                    <span className="text-slate-500">Last Checkup</span>
                                    <span className="font-medium text-slate-800">{patient.lastCheckup}</span>
                                </div>
                            </div>
                        </div>

                        {/* Quick Generate */}
                        <div className="glass rounded-2xl p-6">
                            <h4 className="font-semibold text-slate-700 mb-4">Quick Generate</h4>
                            <div className="space-y-2">
                                {quickGenerateOptions.map((action) => {
                                    const Icon = action.icon;
                                    return (
                                        <button
                                            key={action.label}
                                            onClick={() => generateReport(action.type, action.label)}
                                            disabled={isGenerating}
                                            className="w-full flex items-center justify-between p-3 bg-slate-50 rounded-lg hover:bg-slate-100 transition-colors disabled:opacity-50"
                                        >
                                            <div className="flex items-center gap-3">
                                                <Icon className="w-5 h-5 text-slate-600" />
                                                <span className="text-sm font-medium text-slate-700">{action.label}</span>
                                            </div>
                                            {isGenerating ? (
                                                <Loader2 className="w-4 h-4 text-slate-400 animate-spin" />
                                            ) : (
                                                <ChevronRight className="w-4 h-4 text-slate-400" />
                                            )}
                                        </button>
                                    );
                                })}
                            </div>
                        </div>

                        {/* Export Options */}
                        <div className="glass rounded-2xl p-6">
                            <h4 className="font-semibold text-slate-700 mb-4">Export All Data</h4>
                            <div className="flex gap-2">
                                <button
                                    onClick={() => {
                                        const allContent = reports.map(r => r.content).join('\n\n---\n\n');
                                        const blob = new Blob([allContent || 'No reports to export'], { type: 'text/plain' });
                                        const url = URL.createObjectURL(blob);
                                        const a = document.createElement('a');
                                        a.href = url;
                                        a.download = `all_reports_${new Date().toISOString().split('T')[0]}.txt`;
                                        a.click();
                                    }}
                                    className="flex-1 py-2 bg-blue-600 text-white rounded-lg text-sm hover:bg-blue-700 transition-colors"
                                >
                                    TXT
                                </button>
                                <button
                                    onClick={() => {
                                        const csv = 'Title,Date,Type,Status\n' + reports.map(r => `"${r.title}","${r.date}","${r.type}","${r.status}"`).join('\n');
                                        const blob = new Blob([csv], { type: 'text/csv' });
                                        const url = URL.createObjectURL(blob);
                                        const a = document.createElement('a');
                                        a.href = url;
                                        a.download = `reports_${new Date().toISOString().split('T')[0]}.csv`;
                                        a.click();
                                    }}
                                    className="flex-1 py-2 bg-green-600 text-white rounded-lg text-sm hover:bg-green-700 transition-colors"
                                >
                                    CSV
                                </button>
                                <button
                                    onClick={() => {
                                        const json = JSON.stringify(reports, null, 2);
                                        const blob = new Blob([json], { type: 'application/json' });
                                        const url = URL.createObjectURL(blob);
                                        const a = document.createElement('a');
                                        a.href = url;
                                        a.download = `reports_${new Date().toISOString().split('T')[0]}.json`;
                                        a.click();
                                    }}
                                    className="flex-1 py-2 bg-purple-600 text-white rounded-lg text-sm hover:bg-purple-700 transition-colors"
                                >
                                    JSON
                                </button>
                            </div>
                        </div>
                    </div>
                </div>
            </motion.div>

            {/* Report View Modal */}
            <AnimatePresence>
                {showReportModal && viewingReport && (
                    <motion.div
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        exit={{ opacity: 0 }}
                        className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4"
                        onClick={() => setShowReportModal(false)}
                    >
                        <motion.div
                            initial={{ scale: 0.9, opacity: 0 }}
                            animate={{ scale: 1, opacity: 1 }}
                            exit={{ scale: 0.9, opacity: 0 }}
                            onClick={(e) => e.stopPropagation()}
                            className="bg-white rounded-2xl shadow-2xl max-w-2xl w-full max-h-[80vh] overflow-hidden"
                        >
                            <div className="p-6 border-b border-slate-100 flex items-center justify-between">
                                <div>
                                    <h3 className="text-xl font-bold text-slate-800">{viewingReport.title}</h3>
                                    <p className="text-sm text-slate-500">Generated on {viewingReport.date}</p>
                                </div>
                                <div className="flex items-center gap-2">
                                    <button
                                        onClick={() => exportReport(viewingReport, 'txt')}
                                        className="p-2 hover:bg-slate-100 rounded-lg"
                                    >
                                        <Download className="w-5 h-5 text-slate-600" />
                                    </button>
                                    <button
                                        onClick={() => window.print()}
                                        className="p-2 hover:bg-slate-100 rounded-lg"
                                    >
                                        <Printer className="w-5 h-5 text-slate-600" />
                                    </button>
                                    <button
                                        onClick={() => setShowReportModal(false)}
                                        className="p-2 hover:bg-slate-100 rounded-lg"
                                    >
                                        <X className="w-5 h-5 text-slate-600" />
                                    </button>
                                </div>
                            </div>
                            <div className="p-6 overflow-y-auto max-h-[60vh]">
                                <pre className="whitespace-pre-wrap font-mono text-sm text-slate-700 leading-relaxed">
                                    {viewingReport.content}
                                </pre>
                            </div>
                        </motion.div>
                    </motion.div>
                )}
            </AnimatePresence>
        </>
    );
}
