// components/events/CreateEvent.tsx
import React, { useState, useEffect } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import { apiService } from '../../services/api';
import type { Location } from '../../types';
import './CreateEvent.css';

interface CreateEventForm {
    title: string;
    location: number;
    date: string;
    time: string;
    budget: string;
}

const CreateEvent: React.FC = () => {
    const { user } = useAuth();
    const navigate = useNavigate();
    const [searchParams] = useSearchParams();

    const [formData, setFormData] = useState<CreateEventForm>({
        title: '',
        location: 0,
        date: '',
        time: '',
        budget: ''
    });

    const [locations, setLocations] = useState<Location[]>([]);
    const [loading, setLoading] = useState<boolean>(false);
    const [locationsLoading, setLocationsLoading] = useState<boolean>(true);
    const [error, setError] = useState<string>('');
    const [success, setSuccess] = useState<boolean>(false);

    useEffect(() => {
        const fetchLocations = async (): Promise<void> => {
            try {
                setLocationsLoading(true);
                const data = await apiService.getLocations();
                setLocations(data);

                // Pre-fill form if URL parameters exist (from PlaceCard)
                const locationId = searchParams.get('location');
                const title = searchParams.get('title');
                const date = searchParams.get('date');
                const time = searchParams.get('time');
                const budget = searchParams.get('budget');

                if (locationId) {
                    setFormData(prev => ({
                        ...prev,
                        location: parseInt(locationId),
                        title: title || prev.title,
                        date: date || prev.date,
                        time: time || prev.time,
                        budget: budget || prev.budget
                    }));
                }
            } catch (err: any) {
                console.error('Error fetching locations:', err);
                if (err.message.includes('Authentication required')) {
                    setError('Please log in to create events');
                } else {
                    setError('Failed to load locations. Please try again.');
                }
            } finally {
                setLocationsLoading(false);
            }
        };

        fetchLocations();
    }, [searchParams]);

    const handleSubmit = async (e: React.FormEvent): Promise<void> => {
        e.preventDefault();

        if (!user) {
            setError('Please log in to create events');
            return;
        }

        // Validation
        if (!formData.title.trim()) {
            setError('Please enter an event title');
            return;
        }

        if (!formData.location) {
            setError('Please select a location');
            return;
        }

        if (!formData.date) {
            setError('Please select a date');
            return;
        }

        if (!formData.time) {
            setError('Please select a time');
            return;
        }

        if (!formData.budget || parseInt(formData.budget) <= 0) {
            setError('Please enter a valid budget');
            return;
        }

        try {
            setLoading(true);
            setError('');

            await apiService.createEvent({
                title: formData.title,
                location: formData.location,
                date: formData.date,
                time: formData.time,
                budget: parseInt(formData.budget)
            });

            setSuccess(true);
            setTimeout(() => {
                navigate('/events');
            }, 2000);
        } catch (err: any) {
            console.error('Error creating event:', err);
            if (err.message.includes('Authentication required')) {
                setError('Please log in to create events');
            } else if (err.message.includes('Failed to create event')) {
                setError('Failed to create event. Please check your input and try again.');
            } else {
                setError('An unexpected error occurred. Please try again.');
            }
        } finally {
            setLoading(false);
        }
    };

    const handleChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>): void => {
        const { name, value } = e.target;
        setFormData(prev => ({
            ...prev,
            [name]: name === 'location' || name === 'budget' ? value : value
            // Note: We're keeping location as string for the select, will convert to number on submit
        }));
    };

    const handleCancel = (): void => {
        navigate('/events');
    };

    const getSelectedLocation = (): Location | undefined => {
        return locations.find(loc => loc.id === parseInt(formData.location as any));
    };

    if (!user) {
        return (
            <div className="create-event-page">
                <div className="container">
                    <div className="auth-required">
                        <div className="auth-required-icon">🔐</div>
                        <h2>Authentication Required</h2>
                        <p>Please log in to create events.</p>
                        <button
                            onClick={() => navigate('/login')}
                            className="login-redirect-button"
                        >
                            Log In
                        </button>
                    </div>
                </div>
            </div>
        );
    }

    if (success) {
        return (
            <div className="create-event-page">
                <div className="container">
                    <div className="success-message">
                        <div className="success-icon">🎉</div>
                        <h2>Event Created Successfully!</h2>
                        <p>Your event has been created and is now visible to other users.</p>
                        <p>Redirecting to events page...</p>
                    </div>
                </div>
            </div>
        );
    }

    const selectedLocation = getSelectedLocation();

    return (
        <div className="create-event-page">
            <div className="container">
                <div className="create-event-header">
                    <h1>Create New Event</h1>
                    <p>Organize a new event for others to join</p>
                </div>

                {error && (
                    <div className="error-message">
                        <strong>Error:</strong> {error}
                    </div>
                )}

                <form onSubmit={handleSubmit} className="create-event-form">
                    <div className="form-section">
                        <h3>Event Details</h3>

                        <div className="form-group">
                            <label htmlFor="title">Event Title *</label>
                            <input
                                type="text"
                                id="title"
                                name="title"
                                value={formData.title}
                                onChange={handleChange}
                                required
                                placeholder="Enter a descriptive event title"
                                maxLength={200}
                            />
                            <div className="char-count">{formData.title.length}/200</div>
                        </div>

                        <div className="form-group">
                            <label htmlFor="location">Location *</label>
                            {locationsLoading ? (
                                <div className="loading-locations">Loading locations...</div>
                            ) : locations.length === 0 ? (
                                <div className="no-locations">No locations available</div>
                            ) : (
                                <select
                                    id="location"
                                    name="location"
                                    value={formData.location}
                                    onChange={handleChange}
                                    required
                                >
                                    <option value="">Select a location</option>
                                    {locations.map(location => (
                                        <option key={location.id} value={location.id}>
                                            {location.name} - {location.city} ({location.category.name})
                                        </option>
                                    ))}
                                </select>
                            )}
                        </div>

                        {selectedLocation && (
                            <div className="location-preview">
                                <h4>Selected Location:</h4>
                                <div className="location-details">
                                    <p><strong>Address:</strong> {selectedLocation.address}</p>
                                    <p><strong>Hours:</strong> {selectedLocation.open_time} - {selectedLocation.close_time}</p>
                                    <p><strong>Price Range:</strong> ${selectedLocation.price_range_min} - ${selectedLocation.price_range_max}</p>
                                </div>
                            </div>
                        )}
                    </div>

                    <div className="form-section">
                        <h3>Date & Time</h3>

                        <div className="form-row">
                            <div className="form-group">
                                <label htmlFor="date">Date *</label>
                                <input
                                    type="date"
                                    id="date"
                                    name="date"
                                    value={formData.date}
                                    onChange={handleChange}
                                    required
                                    min={new Date().toISOString().split('T')[0]}
                                />
                            </div>

                            <div className="form-group">
                                <label htmlFor="time">Time *</label>
                                <input
                                    type="time"
                                    id="time"
                                    name="time"
                                    value={formData.time}
                                    onChange={handleChange}
                                    required
                                />
                            </div>
                        </div>
                    </div>

                    <div className="form-section">
                        <h3>Budget</h3>

                        <div className="form-group">
                            <label htmlFor="budget">Budget per person ($) *</label>
                            <input
                                type="number"
                                id="budget"
                                name="budget"
                                value={formData.budget}
                                onChange={handleChange}
                                required
                                min="1"
                                step="1"
                                placeholder="Enter budget amount per person"
                            />
                            <div className="budget-help">
                                This is the estimated cost per person for this event.
                            </div>
                        </div>
                    </div>

                    <div className="form-actions">
                        <button
                            type="submit"
                            disabled={loading || locationsLoading}
                            className="create-button"
                        >
                            {loading ? (
                                <>
                                    <span className="loading-spinner"></span>
                                    Creating Event...
                                </>
                            ) : (
                                'Create Event'
                            )}
                        </button>
                        <button
                            type="button"
                            onClick={handleCancel}
                            className="cancel-button"
                            disabled={loading}
                        >
                            Cancel
                        </button>
                    </div>
                </form>

                <div className="create-event-help">
                    <h3>Tips for creating a great event:</h3>
                    <ul>
                        <li>Choose a clear and descriptive title</li>
                        <li>Select a location that's accessible to participants</li>
                        <li>Set a realistic budget that matches the location</li>
                        <li>Pick a date and time that works for most people</li>
                        <li>Consider the capacity and amenities of the location</li>
                    </ul>
                </div>
            </div>
        </div>
    );
};

export default CreateEvent;