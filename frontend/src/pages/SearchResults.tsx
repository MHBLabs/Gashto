// pages/SearchResults.tsx
import React, { useState, useEffect } from 'react';
import { useLocation } from 'react-router-dom';
import { apiService } from '../services/api';
import type { SearchResults as SearchResultsType } from '../types';
import EventList from '../components/events/EventList';
import PlaceList from '../components/places/PlaceList';
import './SearchResults.css';

const SearchResults: React.FC = () => {
    const [results, setResults] = useState<SearchResultsType>({ events: [], places: [] });
    const [loading, setLoading] = useState<boolean>(true);
    const [error, setError] = useState<string>('');
    const location = useLocation();

    useEffect(() => {
        const searchParams = new URLSearchParams(location.search);
        const fetchResults = async (): Promise<void> => {
            try {
                setLoading(true);
                setError('');
                const params: Record<string, string> = {};
                searchParams.forEach((value, key) => {
                    params[key] = value;
                });

                console.log('Search params:', params);

                const data = await apiService.search(params);
                console.log('Processed search results:', data);

                setResults({
                    events: Array.isArray(data.events) ? data.events : [],
                    places: Array.isArray(data.places) ? data.places : []
                });
            } catch (err) {
                console.error('Search error:', err);
                setError('Failed to fetch results. Please try again.');
                setResults({ events: [], places: [] });
            } finally {
                setLoading(false);
            }
        };

        fetchResults();
    }, [location.search]);

    if (loading) {
        return (
            <div className="search-results">
                <div className="container">
                    <div className="search-loading">
                        <div className="search-loading-spinner"></div>
                        <p>Searching for events and places...</p>
                    </div>
                </div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="search-results">
                <div className="container">
                    <div className="error">
                        <h2>Search Error</h2>
                        <p>{error}</p>
                        <button
                            onClick={() => window.location.reload()}
                            className="retry-button"
                        >
                            Try Again
                        </button>
                    </div>
                </div>
            </div>
        );
    }

    const eventsCount = results.events?.length || 0;
    const placesCount = results.places?.length || 0;
    const totalResults = eventsCount + placesCount;

    return (
        <div className="search-results">
            <div className="container">
                <div className="search-query">
                    <h3>Search Results</h3>
                    <div className="query-params">
                        {location.search && (
                            <>
                                <span>Found {totalResults} result{totalResults !== 1 ? 's' : ''}</span>
                                {location.search.includes('city') && (
                                    <span>📍 <strong>City:</strong> {new URLSearchParams(location.search).get('city')}</span>
                                )}
                                {location.search.includes('budget') && (
                                    <span>💰 <strong>Budget:</strong> ${new URLSearchParams(location.search).get('budget')}</span>
                                )}
                                {location.search.includes('category') && (
                                    <span>🏷️ <strong>Category:</strong> {new URLSearchParams(location.search).get('category')}</span>
                                )}
                            </>
                        )}
                    </div>
                </div>

                <div className="results-sections">
                    <section className="events-section">
                        <h2>
                            Events
                            <span className="section-count">{eventsCount}</span>
                        </h2>
                        <EventList events={results.events} />
                    </section>

                    <section className="places-section">
                        <h2>
                            Places
                            <span className="section-count">{placesCount}</span>
                        </h2>
                        <PlaceList places={results.places} />
                    </section>

                    {totalResults === 0 && (
                        <div className="no-results">
                            <div className="no-results-icon">🔍</div>
                            <h3>No results found</h3>
                            <p>Try adjusting your search criteria or browse all events and places.</p>
                            <div className="suggestions">
                                <p>Suggestions:</p>
                                <ul>
                                    <li>Check your spelling</li>
                                    <li>Try a different city or location</li>
                                    <li>Adjust your budget range</li>
                                    <li>Browse all categories</li>
                                </ul>
                            </div>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};

export default SearchResults;