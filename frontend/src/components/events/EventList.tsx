// components/events/EventList.tsx
import React from 'react';
import type { Event } from '../../types';
import EventCard from './EventCard';
import './EventList.css';

interface EventListProps {
    events: Event[] | null | undefined;
}

const EventList: React.FC<EventListProps> = ({ events }) => {
    if (!events) {
        return (
            <div className="no-events">
                <div className="no-events-icon">📅</div>
                <h3>No Events Available</h3>
                <p>Events data could not be loaded.</p>
            </div>
        );
    }

    if (!Array.isArray(events)) {
        console.error('EventList: events is not an array:', events);
        return (
            <div className="no-events">
                <div className="no-events-icon">❌</div>
                <h3>Invalid Data</h3>
                <p>Events data is in an unexpected format.</p>
            </div>
        );
    }

    if (events.length === 0) {
        return (
            <div className="no-events">
                <div className="no-events-icon">🔍</div>
                <h3>No Events Found</h3>
                <p>There are no events available at the moment.</p>
                <p>Check back later or try creating a new event!</p>
            </div>
        );
    }

    return (
        <div className="event-list">
            {events.map(event => (
                <EventCard key={event.id} event={event} />
            ))}
        </div>
    );
};

export default EventList;