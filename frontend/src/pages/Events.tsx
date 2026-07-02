// pages/Events.tsx
import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { apiService } from '../services/api';
import type { Event } from '../types';
import EventList from '../components/events/EventList';
import './Pages.css';

interface EventFilters {
    city: string;
    budget: string;
    date: string;
}

const Events: React.FC = () => {
    const { user } = useAuth();
    const navigate = useNavigate();
    const [events, setEvents] = useState<Event[]>([]);
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string>('');
    const [filters, setFilters] = useState<EventFilters>({
        city: '',
        budget: '',
        date: ''
    });

    // Debug: log authentication state
    useEffect(() => {
        console.log('Events page - User state:', user);
        console.log('Events page - Token exists:', !!localStorage.getItem('access_token'));
    }, [user]);

    useEffect(() => {
        fetchEvents();
    }, []);

    const fetchEvents = async (params: Record<string, string> = {}): Promise<void> => {
        try {
            setLoading(true);
            setError('');
            console.log('Fetching events with params:', params);

            const data = await apiService.getEvents(params);
            console.log('Fetched events data:', data);

            setEvents(data);
        } catch (error: any) {
            console.error('Error fetching events:', error);
            if (error.message.includes('Authentication required')) {
                setError('Please log in to view events');
            } else {
                setError('Failed to load events. Please try again.');
            }
        } finally {
            setLoading(false);
        }
    };

    const handleFilterChange = (e: React.ChangeEvent<HTMLInputElement>): void => {
        const { name, value } = e.target;
        setFilters(prev => ({
            ...prev,
            [name]: value
        }));
    };

    const handleFilterSubmit = (e: React.FormEvent): void => {
        e.preventDefault();

        const queryParams: Record<string, string> = {};
        Object.entries(filters).forEach(([key, value]) => {
            if (value.trim() !== '') {
                queryParams[key] = value;
            }
        });

        fetchEvents(queryParams);
    };

    const clearFilters = (): void => {
        setFilters({ city: '', budget: '', date: '' });
        fetchEvents();
    };

    const handleLoginRedirect = (): void => {
        navigate('/login');
    };

    if (loading) return <div className="loading">Loading events...</div>;

    if (error) {
        return (
            <div className="page-container">
                <div className="container">
                    <div className="error">
                        <h2>Error Loading Events</h2>
                        <p>{error}</p>
                        <div className="error-actions">
                            <button onClick={() => fetchEvents()} className="retry-button">
                                Try Again
                            </button>
                            {error.includes('log in') && (
                                <button onClick={handleLoginRedirect} className="login-button">
                                    Log In
                                </button>
                            )}
                        </div>
                    </div>
                </div>
            </div>
        );
    }

    // Check if user is logged in - use both user object and token
    const isLoggedIn = user || localStorage.getItem('access_token');

    console.log('Rendering Events page - isLoggedIn:', isLoggedIn, 'user:', user, 'token:', localStorage.getItem('access_token'));

    return (
        <div className="page-container">
            <div className="container">
                <div className="page-header">
                    <h1>All Events</h1>
                    <p>Discover amazing events happening around you</p>

                    {/* Show authentication notice only if NOT logged in */}
                    {!isLoggedIn && (
                        <div className="auth-notice">
                            <p>🔐 You need to be logged in to view events</p>
                        </div>
                    )}
                </div>

                {/* Show events and filters only if logged in */}
                {isLoggedIn ? (
                    <>
                        <div className="filters-section">
                            <form onSubmit={handleFilterSubmit} className="filter-form">
                                <input
                                    type="text"
                                    name="city"
                                    placeholder="Filter by city"
                                    value={filters.city}
                                    onChange={handleFilterChange}
                                />
                                <input
                                    type="number"
                                    name="budget"
                                    placeholder="Max budget"
                                    value={filters.budget}
                                    onChange={handleFilterChange}
                                />
                                <input
                                    type="date"
                                    name="date"
                                    value={filters.date}
                                    onChange={handleFilterChange}
                                />
                                <button type="submit">Apply Filters</button>
                                <button
                                    type="button"
                                    onClick={clearFilters}
                                    className="clear-filters"
                                >
                                    Clear
                                </button>
                            </form>
                        </div>

                        <EventList events={events} />
                    </>
                ) : (
                    // Show empty state when not logged in
                    <div className="empty-state">
                        <div className="empty-state-icon">🔐</div>
                        <h3>Authentication Required</h3>
                        <p>Please log in to view and create events.</p>
                        <button onClick={handleLoginRedirect} className="login-prompt-button">
                            Log In Now
                        </button>
                    </div>
                )}
            </div>
        </div>
    );
};

export default Events;