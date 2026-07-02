// services/auth.ts
import type { LoginCredentials, RegisterData, AuthResponse, ProfileFormData, ChangePasswordData, UserProfile } from '../types';

const BASE_URL = 'http://localhost:8000/api';

export const authService = {
    async login(credentials: LoginCredentials): Promise<AuthResponse> {
        const response = await fetch(`${BASE_URL}/login/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(credentials)
        });

        if (!response.ok) throw new Error('Login failed');
        const data: AuthResponse = await response.json();
        const accessToken = data.access || data.token;

        if (accessToken) {
            localStorage.setItem('access_token', accessToken);
            localStorage.setItem('refresh_token', data.refresh);
        }

        return {
            ...data,
            access: accessToken,
            user: data.user || {
                id: 0,
                username: data.username,
                email: ''
            }
        };
    },

    async register(userData: RegisterData): Promise<AuthResponse> {
        const response = await fetch(`${BASE_URL}/register/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify(userData)
        });

        if (!response.ok) throw new Error('Registration failed');
        return response.json();
    },

    async logout(): Promise<void> {
        const token = localStorage.getItem('access_token');
        await fetch(`${BASE_URL}/logout/`, {
            method: 'POST',
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
    },

    async getProfile(): Promise<any> {
        const token = localStorage.getItem('access_token');
        if (!token) {
            throw new Error('No authentication token');
        }

        const response = await fetch(`${BASE_URL}/profile/`, {
            headers: {
                'Authorization': `Bearer ${token}`
            }
        });

        if (!response.ok) {
            console.error('Profile fetch failed:', response.status, response.statusText);
            throw new Error('Failed to fetch profile');
        }

        const data = await response.json();
        console.log('Profile API response:', data);
        return data;
    },

    async updateProfile(profileData: ProfileFormData): Promise<UserProfile> {
        const token = localStorage.getItem('access_token');

        // Handle file upload separately if avatar is present
        if (profileData.avatar) {
            const formData = new FormData();
            Object.keys(profileData).forEach(key => {
                const value = profileData[key as keyof ProfileFormData];
                if (value !== undefined && value !== null) {
                    formData.append(key, value as string | Blob);
                }
            });

            const response = await fetch(`${BASE_URL}/profile/`, {
                method: 'PUT',
                headers: {
                    'Authorization': `Bearer ${token}`
                },
                body: formData
            });

            if (!response.ok) throw new Error('Failed to update profile');
            return response.json();
        } else {
            const response = await fetch(`${BASE_URL}/profile/`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify(profileData)
            });

            if (!response.ok) throw new Error('Failed to update profile');
            return response.json();
        }
    },

    async changePassword(passwordData: ChangePasswordData): Promise<{ message: string }> {
        const token = localStorage.getItem('access_token');
        const response = await fetch(`${BASE_URL}/change-password/`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'Authorization': `Bearer ${token}`
            },
            body: JSON.stringify(passwordData)
        });

        if (!response.ok) throw new Error('Failed to change password');
        return response.json();
    }
};
