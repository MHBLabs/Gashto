// components/places/PlaceList.tsx
import React from 'react';
import type { Place } from '../../types';
import PlaceCard from './PlaceCard';
import './PlaceList.css';

interface PlaceListProps {
    places: Place[] | null | undefined;
}

const PlaceList: React.FC<PlaceListProps> = ({ places }) => {
    if (!places) {
        return <div className="no-places">No places available</div>;
    }

    if (!Array.isArray(places)) {
        console.error('PlaceList: places is not an array:', places);
        return <div className="no-places">Invalid places data</div>;
    }

    if (places.length === 0) {
        return <div className="no-places">No places found</div>;
    }

    return (
        <div className="place-list">
            {places.map(place => (
                <PlaceCard key={place.id} place={place} />
            ))}
        </div>
    );
};

export default PlaceList;