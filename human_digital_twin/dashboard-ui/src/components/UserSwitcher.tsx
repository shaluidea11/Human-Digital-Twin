'use client';

import React, { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { ChevronDown, User, Plus, Check, Trash2, UserCircle } from 'lucide-react';
import { useUserContext } from '@/hooks/useUserContext';

interface UserSwitcherProps {
    onCreateNew: () => void;
}

/**
 * UserSwitcher - Dropdown to switch between digital twin users
 * 
 * Placed in dashboard header.
 * On switch: triggers full state reload via context.
 */
export default function UserSwitcher({ onCreateNew }: UserSwitcherProps) {
    const { users, activeUser, setActiveUser, deleteUser } = useUserContext();
    const [isOpen, setIsOpen] = useState(false);
    const dropdownRef = useRef<HTMLDivElement>(null);

    // Close dropdown when clicking outside
    useEffect(() => {
        function handleClickOutside(event: MouseEvent) {
            if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
                setIsOpen(false);
            }
        }
        document.addEventListener('mousedown', handleClickOutside);
        return () => document.removeEventListener('mousedown', handleClickOutside);
    }, []);

    const handleUserSelect = (userId: string) => {
        setActiveUser(userId);
        setIsOpen(false);
    };

    const handleDelete = (e: React.MouseEvent, userId: string) => {
        e.stopPropagation();
        if (confirm('Delete this digital twin? All data will be lost.')) {
            deleteUser(userId);
        }
    };

    // Calculate initials
    const getInitials = (firstName: string, lastName: string) => {
        return `${firstName[0] || ''}${lastName[0] || ''}`.toUpperCase();
    };

    // Format date
    const formatDate = (dateStr: string) => {
        return new Date(dateStr).toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            year: 'numeric'
        });
    };

    return (
        <div className="relative" ref={dropdownRef}>
            {/* Trigger Button */}
            <button
                onClick={() => setIsOpen(!isOpen)}
                className="flex items-center gap-2 px-3 py-2 bg-zinc-800/50 border border-zinc-700/50 rounded-xl hover:border-zinc-600 transition-colors"
            >
                {activeUser ? (
                    <>
                        <div className="w-8 h-8 rounded-full bg-gradient-to-br from-cyan-500 to-purple-500 flex items-center justify-center text-white text-xs font-bold">
                            {getInitials(activeUser.firstName, activeUser.lastName)}
                        </div>
                        <div className="text-left hidden sm:block">
                            <p className="text-sm font-medium text-white">
                                {activeUser.firstName} {activeUser.lastName}
                            </p>
                            <p className="text-[10px] text-zinc-500 font-mono">
                                {activeUser.id.slice(0, 15)}...
                            </p>
                        </div>
                    </>
                ) : (
                    <>
                        <UserCircle className="w-8 h-8 text-zinc-500" />
                        <span className="text-sm text-zinc-400">No user selected</span>
                    </>
                )}
                <ChevronDown className={`w-4 h-4 text-zinc-400 transition-transform ${isOpen ? 'rotate-180' : ''}`} />
            </button>

            {/* Dropdown */}
            <AnimatePresence>
                {isOpen && (
                    <motion.div
                        initial={{ opacity: 0, y: -10, scale: 0.95 }}
                        animate={{ opacity: 1, y: 0, scale: 1 }}
                        exit={{ opacity: 0, y: -10, scale: 0.95 }}
                        transition={{ duration: 0.15 }}
                        className="absolute right-0 top-full mt-2 w-72 bg-zinc-900 border border-zinc-700 rounded-xl shadow-2xl overflow-hidden z-50"
                    >
                        {/* Header */}
                        <div className="px-4 py-3 border-b border-zinc-800 bg-zinc-800/30">
                            <p className="text-xs font-semibold text-zinc-500 uppercase tracking-wider">
                                Switch Digital Twin
                            </p>
                        </div>

                        {/* User List */}
                        <div className="max-h-64 overflow-y-auto">
                            {users.length === 0 ? (
                                <div className="px-4 py-6 text-center">
                                    <UserCircle className="w-10 h-10 text-zinc-600 mx-auto mb-2" />
                                    <p className="text-sm text-zinc-500">No digital twins yet</p>
                                    <p className="text-xs text-zinc-600">Create your first one below</p>
                                </div>
                            ) : (
                                users.map(user => (
                                    <button
                                        key={user.id}
                                        onClick={() => handleUserSelect(user.id)}
                                        className={`w-full flex items-center gap-3 px-4 py-3 hover:bg-zinc-800/50 transition-colors group ${activeUser?.id === user.id ? 'bg-cyan-500/10' : ''
                                            }`}
                                    >
                                        {/* Avatar */}
                                        <div className={`w-10 h-10 rounded-full flex items-center justify-center text-white text-sm font-bold ${activeUser?.id === user.id
                                                ? 'bg-gradient-to-br from-cyan-500 to-purple-500'
                                                : 'bg-zinc-700'
                                            }`}>
                                            {getInitials(user.firstName, user.lastName)}
                                        </div>

                                        {/* Info */}
                                        <div className="flex-1 text-left">
                                            <p className="text-sm font-medium text-white">
                                                {user.firstName} {user.lastName}
                                            </p>
                                            <p className="text-[10px] text-zinc-500">
                                                Created {formatDate(user.createdAt)}
                                            </p>
                                        </div>

                                        {/* Active Check / Delete */}
                                        {activeUser?.id === user.id ? (
                                            <Check className="w-4 h-4 text-cyan-400" />
                                        ) : (
                                            <button
                                                onClick={(e) => handleDelete(e, user.id)}
                                                className="p-1 opacity-0 group-hover:opacity-100 hover:bg-red-500/20 rounded transition-all"
                                            >
                                                <Trash2 className="w-3 h-3 text-red-400" />
                                            </button>
                                        )}
                                    </button>
                                ))
                            )}
                        </div>

                        {/* Create New Button */}
                        <div className="p-2 border-t border-zinc-800">
                            <button
                                onClick={() => {
                                    setIsOpen(false);
                                    onCreateNew();
                                }}
                                className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-gradient-to-r from-cyan-500/20 to-purple-500/20 border border-transparent hover:border-cyan-500/30 text-cyan-400 text-sm font-medium transition-all"
                            >
                                <Plus className="w-4 h-4" />
                                Create New Digital Twin
                            </button>
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </div>
    );
}
