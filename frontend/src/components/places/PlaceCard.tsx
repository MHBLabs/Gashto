// components/places/PlaceCard.tsx
import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import type { Place } from '../../types';
import './PlaceCard.css';

interface PlaceCardProps {
    place: Place;
}

const PlaceCard: React.FC<PlaceCardProps> = ({ place }) => {
    const { user } = useAuth();
    const navigate = useNavigate();
    const [showEventForm, setShowEventForm] = useState<boolean>(false);
    const [eventForm, setEventForm] = useState({
        title: '',
        date: '',
        time: '',
        budget: ''
    });

    const formatTime = (time: string): string => {
        return new Date(`1970-01-01T${time}`).toLocaleTimeString([], {
            hour: '2-digit',
            minute: '2-digit'
        });
    };

    const handleAddToEvent = (): void => {
        // Check both user object and token for authentication
        const isAuthenticated = user || localStorage.getItem('access_token');

        if (!isAuthenticated) {
            alert('Please log in to create events from places');
            navigate('/login');
            return;
        }

        setShowEventForm(true);
        // Pre-fill the form with place name as default title
        setEventForm(prev => ({
            ...prev,
            title: `Event at ${place.name}`,
            budget: place.price_range_min.toString()
        }));
    };

    const handleEventFormChange = (e: React.ChangeEvent<HTMLInputElement>): void => {
        const { name, value } = e.target;
        setEventForm(prev => ({
            ...prev,
            [name]: value
        }));
    };

    const handleCreateEvent = async (e: React.FormEvent): Promise<void> => {
        e.preventDefault();
        // Redirect to create event page with pre-filled data
        const params = new URLSearchParams({
            location: place.id.toString(),
            title: eventForm.title,
            date: eventForm.date,
            time: eventForm.time,
            budget: eventForm.budget
        });
        navigate(`/create-event?${params.toString()}`);
    };

    const handleCancelEvent = (): void => {
        setShowEventForm(false);
        setEventForm({
            title: '',
            date: '',
            time: '',
            budget: ''
        });
    };

    const isAuthenticated = user || localStorage.getItem('access_token');

    return (
        <div className="place-card">
            <div className="place-header">
                <h3>{place.name}</h3>
                <span className="price-range">
                    ${place.price_range_min} - ${place.price_range_max}
                </span>
            </div>

            <div className="place-details">
                <p><strong>Category:</strong> {place.category.name}</p>
                <p><strong>Address:</strong> {place.address}</p>
                <p><strong>City:</strong> {place.city}</p>
                <p><strong>Hours:</strong> {formatTime(place.open_time)} - {formatTime(place.close_time)}</p>
                <p><strong>Description:</strong> {place.description}</p>
            </div>

            {place.latitude && place.longitude && (
                <div className="map-section">
                    <small>Location: {place.latitude.toFixed(4)}, {place.longitude.toFixed(4)}</small>
                </div>
            )}

            <div className="place-actions">
                <button
                    onClick={handleAddToEvent}
                    className="add-to-event-button"
                >
                    {isAuthenticated ? 'Add to Event' : 'Log in to Create Event'}
                </button>
            </div>

            {showEventForm && (
                <div className="event-form-overlay">
                    <div className="event-form">
                        <h4>Create Event at {place.name}</h4>
                        <form onSubmit={handleCreateEvent}>
                            <div className="form-group">
                                <label>Event Title</label>
                                <input
                                    type="text"
                                    name="title"
                                    value={eventForm.title}
                                    onChange={handleEventFormChange}
                                    required
                                    placeholder="Enter event title"
                                />
                            </div>
                            <div className="form-row">
                                <div className="form-group">
                                    <label>Date</label>
                                    <input
                                        type="date"
                                        name="date"
                                        value={eventForm.date}
                                        onChange={handleEventFormChange}
                                        required
                                        min={new Date().toISOString().split('T')[0]}
                                    />
                                </div>
                                <div className="form-group">
                                    <label>Time</label>
                                    <input
                                        type="time"
                                        name="time"
                                        value={eventForm.time}
                                        onChange={handleEventFormChange}
                                        required
                                    />
                                </div>
                            </div>
                            <div className="form-group">
                                <label>Budget per person ($)</label>
                                <input
                                    type="number"
                                    name="budget"
                                    value={eventForm.budget}
                                    onChange={handleEventFormChange}
                                    required
                                    min={place.price_range_min}
                                    max={place.price_range_max}
                                />
                            </div>
                            <div className="form-actions">
                                <button type="submit" className="create-event-btn">
                                    Create Event
                                </button>
                                <button type="button" onClick={handleCancelEvent} className="cancel-btn">
                                    Cancel
                                </button>
                            </div>
                        </form>
                    </div>
                </div>
            )}
        </div>
    );
};

export default PlaceCard;