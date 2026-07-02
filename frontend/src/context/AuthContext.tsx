// context/AuthContext.tsx
import React, { createContext, useState, useContext, useEffect } from 'react';
import type { ReactNode } from 'react';
import { authService } from '../services/auth';
import type { RegisterData, User } from '../types';

interface AuthContextType {
    user: User | null;
    login: (credentials: { username: string; password: string }) => Promise<void>;
    register: (userData: RegisterData) => Promise<void>;
    logout: () => void;
    loading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

interface AuthProviderProps {
    children: ReactNode;
}

export const useAuth = (): AuthContextType => {
    const context = useContext(AuthContext);
    if (context === undefined) {
        throw new Error('useAuth must be used within an AuthProvider');
    }
    return context;
};

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
    const [user, setUser] = useState<User | null>(null);
    const [loading, setLoading] = useState<boolean>(true);

    useEffect(() => {
        const initializeAuth = async (): Promise<void> => {
            const token = localStorage.getItem('access_token');
            console.log('AuthProvider - Initializing, token exists:', !!token);

            if (token) {
                try {
                    console.log('AuthProvider - Fetching user profile...');
                    const userData = await authService.getProfile();
                    console.log('AuthProvider - User profile fetched:', userData);
                    setUser(userData);
                } catch (error) {
                    console.error('AuthProvider - Failed to fetch profile:', error);
                    // If profile fetch fails, clear invalid token
                    localStorage.removeItem('access_token');
                    localStorage.removeItem('refresh_token');
                    setUser(null);
                }
            }
            setLoading(false);
        };

        initializeAuth();
    }, []);

    const login = async (credentials: { username: string; password: string }): Promise<void> => {
        try {
            console.log('AuthProvider - Logging in...');
            const data = await authService.login(credentials);
            console.log('AuthProvider - Login successful, user:', data.user);
            setUser(data.user || null);
        } catch (error) {
            console.error('AuthProvider - Login failed:', error);
            throw error;
        }
    };

    const register = async (userData: RegisterData): Promise<void> => {
        await authService.register(userData);
    };

    const logout = (): void => {
        console.log('AuthProvider - Logging out...');
        authService.logout();
        setUser(null);
    };

    const value: AuthContextType = {
        user,
        login,
        register,
        logout,
        loading
    };

    return (
        <AuthContext.Provider value={value}>
            {!loading && children}
        </AuthContext.Provider>
    );
};
