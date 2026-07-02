// pages/Places.tsx
import React, { useState, useEffect } from 'react';
import { apiService } from '../services/api';
import type { Place } from '../types';
import PlaceList from '../components/places/PlaceList';
import './Pages.css';

const Places: React.FC = () => {
    const [places, setPlaces] = useState<Place[]>([]);
    const [loading, setLoading] = useState<boolean>(true);

    useEffect(() => {
        const fetchPlaces = async (): Promise<void> => {
            try {
                setLoading(true);
                // Use the getLocations method to fetch places
                const data = await apiService.getLocations();
                setPlaces(data);
            } catch (error) {
                console.error('Error fetching places:', error);
            } finally {
                setLoading(false);
            }
        };

        fetchPlaces();
    }, []);

    if (loading) return <div className="loading">Loading places...</div>;

    return (
        <div className="page-container">
            <div className="container">
                <div className="page-header">
                    <h1>All Places</h1>
                    <p>Discover amazing places to visit</p>
                </div>

                <PlaceList places={places} />
            </div>
        </div>
    );
};

export default Places;