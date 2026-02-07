'use client';

import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';

/**
 * Digital Twin User interface
 */
export interface TwinUser {
    id: string;           // Unique Twin ID (used as patient_id in API)
    firstName: string;
    lastName: string;
    dateOfBirth: string;
    gender: 'male' | 'female' | 'other';
    bloodType: string;
    height: number;       // in cm
    weight: number;       // in kg
    createdAt: string;
    lastActiveAt: string;
}

interface UserContextValue {
    users: TwinUser[];
    activeUser: TwinUser | null;
    isLoading: boolean;

    // Actions
    setActiveUser: (userId: string) => void;
    createUser: (userData: Omit<TwinUser, 'id' | 'createdAt' | 'lastActiveAt'>) => Promise<TwinUser>;
    deleteUser: (userId: string) => void;
    updateUser: (userId: string, updates: Partial<TwinUser>) => void;
}

const UserContext = createContext<UserContextValue | undefined>(undefined);

const STORAGE_KEY = 'digitalTwinUsers';
const ACTIVE_USER_KEY = 'activeDigitalTwinUser';

/**
 * Generate unique Twin ID
 */
function generateTwinId(): string {
    const prefix = 'twin';
    const timestamp = Date.now().toString(36);
    const random = Math.random().toString(36).substring(2, 8);
    return `${prefix}-${timestamp}-${random}`;
}

/**
 * UserProvider - Manages multiple digital twin users
 * 
 * Features:
 * - Users stored in localStorage
 * - Active user tracked separately
 * - On user switch: triggers full state reload
 */
export function UserProvider({ children }: { children: React.ReactNode }) {
    const [users, setUsers] = useState<TwinUser[]>([]);
    const [activeUser, setActiveUserState] = useState<TwinUser | null>(null);
    const [isLoading, setIsLoading] = useState(true);

    // Load users from localStorage on mount
    useEffect(() => {
        try {
            const storedUsers = localStorage.getItem(STORAGE_KEY);
            const storedActiveId = localStorage.getItem(ACTIVE_USER_KEY);

            if (storedUsers) {
                const parsedUsers = JSON.parse(storedUsers) as TwinUser[];
                setUsers(parsedUsers);

                // Restore active user
                if (storedActiveId) {
                    const active = parsedUsers.find(u => u.id === storedActiveId);
                    if (active) {
                        setActiveUserState(active);
                    }
                }
            }
        } catch (e) {
            console.error('[UserContext] Failed to load users:', e);
        }
        setIsLoading(false);
    }, []);

    // Persist users to localStorage
    const persistUsers = useCallback((updatedUsers: TwinUser[]) => {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(updatedUsers));
        setUsers(updatedUsers);
    }, []);

    /**
     * Switch active user
     */
    const setActiveUser = useCallback((userId: string) => {
        const user = users.find(u => u.id === userId);
        if (user) {
            // Update last active timestamp
            const updatedUser = { ...user, lastActiveAt: new Date().toISOString() };
            const updatedUsers = users.map(u => u.id === userId ? updatedUser : u);
            persistUsers(updatedUsers);

            setActiveUserState(updatedUser);
            localStorage.setItem(ACTIVE_USER_KEY, userId);

            console.log('[UserContext] Switched to user:', updatedUser.firstName, updatedUser.lastName);
        }
    }, [users, persistUsers]);

    /**
     * Create new user
     */
    const createUser = useCallback(async (userData: Omit<TwinUser, 'id' | 'createdAt' | 'lastActiveAt'>): Promise<TwinUser> => {
        const now = new Date().toISOString();
        const newUser: TwinUser = {
            ...userData,
            id: generateTwinId(),
            createdAt: now,
            lastActiveAt: now,
        };

        const updatedUsers = [...users, newUser];
        persistUsers(updatedUsers);

        // Auto-switch to new user
        setActiveUserState(newUser);
        localStorage.setItem(ACTIVE_USER_KEY, newUser.id);

        // Initialize user state in backend
        try {
            await fetch(`http://localhost:8000/api/v1/visual-state/${newUser.id}/init`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    patient_id: newUser.id,
                    name: `${newUser.firstName} ${newUser.lastName}`,
                }),
            });
        } catch (e) {
            console.warn('[UserContext] Backend init failed (will use demo state):', e);
        }

        console.log('[UserContext] Created new user:', newUser.id);
        return newUser;
    }, [users, persistUsers]);

    /**
     * Delete user
     */
    const deleteUser = useCallback((userId: string) => {
        const updatedUsers = users.filter(u => u.id !== userId);
        persistUsers(updatedUsers);

        // If deleting active user, switch to first remaining or null
        if (activeUser?.id === userId) {
            if (updatedUsers.length > 0) {
                setActiveUser(updatedUsers[0].id);
            } else {
                setActiveUserState(null);
                localStorage.removeItem(ACTIVE_USER_KEY);
            }
        }
    }, [users, activeUser, persistUsers, setActiveUser]);

    /**
     * Update user data
     */
    const updateUser = useCallback((userId: string, updates: Partial<TwinUser>) => {
        const updatedUsers = users.map(u =>
            u.id === userId ? { ...u, ...updates } : u
        );
        persistUsers(updatedUsers);

        // Update active user reference if needed
        if (activeUser?.id === userId) {
            setActiveUserState({ ...activeUser, ...updates });
        }
    }, [users, activeUser, persistUsers]);

    return (
        <UserContext.Provider value={{
            users,
            activeUser,
            isLoading,
            setActiveUser,
            createUser,
            deleteUser,
            updateUser,
        }}>
            {children}
        </UserContext.Provider>
    );
}

/**
 * useUserContext - Hook to access user context
 */
export function useUserContext() {
    const context = useContext(UserContext);
    if (!context) {
        throw new Error('useUserContext must be used within a UserProvider');
    }
    return context;
}
