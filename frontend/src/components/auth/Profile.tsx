// components/auth/Profile.tsx
import React, { useState, useEffect } from 'react';
import { authService } from '../../services/auth';
import type { ProfileFormData, ChangePasswordData } from '../../types';
import './Profile.css';

// Define the complete user profile type that includes both User and Profile fields
interface UserProfile {
    id: number;
    username: string;
    email: string;
    first_name?: string;
    last_name?: string;
    profile: {
        bio: string;
        phone_number: string;
        birth_date: string | null;
        avatar: string | null;
        city: string;
        created_at: string;
        updated_at: string;
    };
}

const Profile: React.FC = () => {
    const [userProfile, setUserProfile] = useState<UserProfile | null>(null);
    const [loading, setLoading] = useState<boolean>(true);
    const [editing, setEditing] = useState<boolean>(false);
    const [changingPassword, setChangingPassword] = useState<boolean>(false);
    const [message, setMessage] = useState<string>('');
    const [error, setError] = useState<string>('');

    const [profileForm, setProfileForm] = useState<ProfileFormData>({
        bio: '',
        phone_number: '',
        birth_date: '',
        city: '',
        avatar: null
    });

    const [passwordForm, setPasswordForm] = useState<ChangePasswordData>({
        old_password: '',
        new_password: '',
        new_password2: ''
    });

    useEffect(() => {
        fetchProfile();
    }, []);

    const fetchProfile = async (): Promise<void> => {
        try {
            setLoading(true);
            const profileData = await authService.getProfile();
            setUserProfile(profileData);
            setProfileForm({
                bio: profileData.profile?.bio || '',
                phone_number: profileData.profile?.phone_number || '',
                birth_date: profileData.profile?.birth_date || '',
                city: profileData.profile?.city || '',
                avatar: null
            });
        } catch (err) {
            setError('Failed to fetch profile');
        } finally {
            setLoading(false);
        }
    };

    const handleProfileChange = (e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>): void => {
        const { name, value } = e.target;
        setProfileForm(prev => ({
            ...prev,
            [name]: value
        }));
    };

    const handleAvatarChange = (e: React.ChangeEvent<HTMLInputElement>): void => {
        if (e.target.files && e.target.files[0]) {
            setProfileForm(prev => ({
                ...prev,
                avatar: e.target.files![0]
            }));
        }
    };

    const handleProfileSubmit = async (e: React.FormEvent): Promise<void> => {
        e.preventDefault();
        try {
            setLoading(true);
            await authService.updateProfile(profileForm);
            setMessage('Profile updated successfully!');
            setEditing(false);
            await fetchProfile(); // Refresh profile data
        } catch (err) {
            setError('Failed to update profile');
        } finally {
            setLoading(false);
        }
    };

    const handlePasswordChange = (e: React.ChangeEvent<HTMLInputElement>): void => {
        const { name, value } = e.target;
        setPasswordForm(prev => ({
            ...prev,
            [name]: value
        }));
    };

    const handlePasswordSubmit = async (e: React.FormEvent): Promise<void> => {
        e.preventDefault();

        if (passwordForm.new_password !== passwordForm.new_password2) {
            setError('New passwords do not match');
            return;
        }

        try {
            setLoading(true);
            await authService.changePassword(passwordForm);
            setMessage('Password changed successfully!');
            setChangingPassword(false);
            setPasswordForm({
                old_password: '',
                new_password: '',
                new_password2: ''
            });
        } catch (err) {
            setError('Failed to change password');
        } finally {
            setLoading(false);
        }
    };

    if (loading && !userProfile) return <div className="loading">Loading profile...</div>;

    return (
        <div className="profile-page">
            <div className="container">
                <div className="profile-header">
                    <h1>Profile</h1>
                    <p>Manage your account settings and preferences</p>
                </div>

                {message && <div className="success-message">{message}</div>}
                {error && <div className="error-message">{error}</div>}

                <div className="profile-content">
                    <div className="profile-card">
                        <div className="profile-card-header">
                            <h2>Personal Information</h2>
                            {!editing && (
                                <button
                                    onClick={() => setEditing(true)}
                                    className="edit-button"
                                >
                                    Edit Profile
                                </button>
                            )}
                        </div>

                        {!editing ? (
                            <div className="profile-details">
                                <div className="avatar-section">
                                    {userProfile?.profile?.avatar ? (
                                        <img
                                            src={`http://localhost:8000${userProfile.profile.avatar}`}
                                            alt="Profile"
                                            className="avatar"
                                        />
                                    ) : (
                                        <div className="avatar-placeholder">
                                            {userProfile?.username?.charAt(0).toUpperCase()}
                                        </div>
                                    )}
                                </div>

                                <div className="detail-grid">
                                    <div className="detail-item">
                                        <label>Username</label>
                                        <p>{userProfile?.username}</p>
                                    </div>
                                    <div className="detail-item">
                                        <label>Email</label>
                                        <p>{userProfile?.email}</p>
                                    </div>
                                    <div className="detail-item">
                                        <label>Bio</label>
                                        <p>{userProfile?.profile?.bio || 'No bio provided'}</p>
                                    </div>
                                    <div className="detail-item">
                                        <label>Phone</label>
                                        <p>{userProfile?.profile?.phone_number || 'No phone number provided'}</p>
                                    </div>
                                    <div className="detail-item">
                                        <label>Birth Date</label>
                                        <p>{userProfile?.profile?.birth_date ? new Date(userProfile.profile.birth_date).toLocaleDateString() : 'No birth date provided'}</p>
                                    </div>
                                    <div className="detail-item">
                                        <label>City</label>
                                        <p>{userProfile?.profile?.city || 'No city provided'}</p>
                                    </div>
                                </div>
                            </div>
                        ) : (
                            <form onSubmit={handleProfileSubmit} className="profile-form">
                                <div className="form-group">
                                    <label htmlFor="bio">Bio</label>
                                    <textarea
                                        id="bio"
                                        name="bio"
                                        value={profileForm.bio}
                                        onChange={handleProfileChange}
                                        rows={4}
                                        placeholder="Tell us about yourself..."
                                    />
                                </div>

                                <div className="form-group">
                                    <label htmlFor="phone_number">Phone Number</label>
                                    <input
                                        type="tel"
                                        id="phone_number"
                                        name="phone_number"
                                        value={profileForm.phone_number}
                                        onChange={handleProfileChange}
                                        placeholder="Your phone number"
                                    />
                                </div>

                                <div className="form-group">
                                    <label htmlFor="birth_date">Birth Date</label>
                                    <input
                                        type="date"
                                        id="birth_date"
                                        name="birth_date"
                                        value={profileForm.birth_date}
                                        onChange={handleProfileChange}
                                    />
                                </div>

                                <div className="form-group">
                                    <label htmlFor="city">City</label>
                                    <input
                                        type="text"
                                        id="city"
                                        name="city"
                                        value={profileForm.city}
                                        onChange={handleProfileChange}
                                        placeholder="Your city"
                                    />
                                </div>

                                <div className="form-group">
                                    <label htmlFor="avatar">Profile Picture</label>
                                    <input
                                        type="file"
                                        id="avatar"
                                        name="avatar"
                                        accept="image/*"
                                        onChange={handleAvatarChange}
                                    />
                                </div>

                                <div className="form-actions">
                                    <button type="submit" disabled={loading} className="save-button">
                                        {loading ? 'Saving...' : 'Save Changes'}
                                    </button>
                                    <button
                                        type="button"
                                        onClick={() => {
                                            setEditing(false);
                                            setError('');
                                            setMessage('');
                                            fetchProfile();
                                        }}
                                        className="cancel-button"
                                    >
                                        Cancel
                                    </button>
                                </div>
                            </form>
                        )}
                    </div>

                    <div className="profile-card">
                        <div className="profile-card-header">
                            <h2>Change Password</h2>
                            {!changingPassword && (
                                <button
                                    onClick={() => setChangingPassword(true)}
                                    className="edit-button"
                                >
                                    Change Password
                                </button>
                            )}
                        </div>

                        {changingPassword && (
                            <form onSubmit={handlePasswordSubmit} className="password-form">
                                <div className="form-group">
                                    <label htmlFor="old_password">Current Password</label>
                                    <input
                                        type="password"
                                        id="old_password"
                                        name="old_password"
                                        value={passwordForm.old_password}
                                        onChange={handlePasswordChange}
                                        required
                                    />
                                </div>

                                <div className="form-group">
                                    <label htmlFor="new_password">New Password</label>
                                    <input
                                        type="password"
                                        id="new_password"
                                        name="new_password"
                                        value={passwordForm.new_password}
                                        onChange={handlePasswordChange}
                                        required
                                    />
                                </div>

                                <div className="form-group">
                                    <label htmlFor="new_password2">Confirm New Password</label>
                                    <input
                                        type="password"
                                        id="new_password2"
                                        name="new_password2"
                                        value={passwordForm.new_password2}
                                        onChange={handlePasswordChange}
                                        required
                                    />
                                </div>

                                <div className="form-actions">
                                    <button type="submit" disabled={loading} className="save-button">
                                        {loading ? 'Changing...' : 'Change Password'}
                                    </button>
                                    <button
                                        type="button"
                                        onClick={() => {
                                            setChangingPassword(false);
                                            setError('');
                                            setMessage('');
                                            setPasswordForm({
                                                old_password: '',
                                                new_password: '',
                                                new_password2: ''
                                            });
                                        }}
                                        className="cancel-button"
                                    >
                                        Cancel
                                    </button>
                                </div>
                            </form>
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Profile;