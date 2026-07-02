// components/events/EventCard.tsx
import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { apiService } from '../../services/api';
import type { Event, User } from '../../types'; // Added User import
import RatingComponent from '../common/Rating';
import './EventCard.css';

interface EventCardProps {
    event: Event;
    onJoin?: (eventId: number) => void;
}

const EventCard: React.FC<EventCardProps> = ({ event, onJoin }) => {
    const { user } = useAuth();
    const [showRating, setShowRating] = useState<boolean>(false);
    const [joining, setJoining] = useState<boolean>(false);
    const [joinError, setJoinError] = useState<string>('');
    const [participants, setParticipants] = useState<User[]>(event.participants || []);

    const handleJoinEvent = async (): Promise<void> => {
        if (!user) {
            setJoinError('Please log in to join events');
            return;
        }

        try {
            setJoining(true);
            setJoinError('');
            await apiService.joinEvent(event.id);

            // Update local participants state
            const updatedParticipants = [...participants, user];
            setParticipants(updatedParticipants);

            // Call the onJoin callback if provided
            if (onJoin) {
                onJoin(event.id);
            }

            // Show success message
            setJoinError('Successfully joined the event!');
            setTimeout(() => setJoinError(''), 3000);
        } catch (err) {
            setJoinError('Failed to join event. Please try again.');
        } finally {
            setJoining(false);
        }
    };

    const isUserJoined = user && participants.some(participant => participant.id === user.id);
    const isUserCreator = user && event.creator.id === user.id;

    return (
        <div className="event-card">
            <div className="event-header">
                <h3>{event.title}</h3>
                <span className="budget">${event.budget}</span>
            </div>

            <div className="event-details">
                <p><strong>Location:</strong> {event.location.name}</p>
                <p><strong>Date:</strong> {new Date(event.date).toLocaleDateString()}</p>
                <p><strong>Time:</strong> {event.time}</p>
                <p><strong>Creator:</strong> {event.creator.username}</p>
                <p><strong>Participants:</strong> {participants.length}</p>
            </div>

            {joinError && (
                <div className={`join-message ${joinError.includes('Successfully') ? 'success' : 'error'}`}>
                    {joinError}
                </div>
            )}

            <div className="event-actions">
                {user && !isUserCreator && (
                    <>
                        <button
                            onClick={handleJoinEvent}
                            disabled={joining || !!isUserJoined} // Fixed: Convert to boolean with !!
                            className={`join-button ${isUserJoined ? 'joined' : ''}`}
                        >
                            {joining ? 'Joining...' : isUserJoined ? 'Already Joined' : 'Join Event'}
                        </button>
                        <button
                            onClick={() => setShowRating(!showRating)}
                            className="rate-button"
                        >
                            Rate Event
                        </button>
                    </>
                )}
                {isUserCreator && (
                    <span className="creator-badge">You created this event</span>
                )}
            </div>

            {showRating && user && (
                <div className="rating-section">
                    <RatingComponent eventId={event.id} />
                </div>
            )}
        </div>
    );
};

export default EventCard;