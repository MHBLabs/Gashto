// services/api.ts
import type { SearchParams, SearchResults, Event, Rating, Category, Location } from '../types';

const BASE_URL = 'http://localhost:8000/api';

// Helper function to get auth headers only when needed
const getAuthHeaders = (requireAuth: boolean = false): HeadersInit => {
    if (requireAuth) {
        const token = localStorage.getItem('access_token');
        if (!token) {
            throw new Error('Authentication required. Please log in.');
        }
        return {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${token}`
        };
    }
    return {
        'Content-Type': 'application/json'
    };
};

export const apiService = {
    async search(queryParams: SearchParams): Promise<SearchResults> {
        try {
            const params = new URLSearchParams(queryParams as Record<string, string>);

            // Public endpoints - no auth required
            const headers = getAuthHeaders(false);

            // Search events
            const eventsResponse = await fetch(`${BASE_URL}/events/events/?${params}`, {
                headers
            });

            let eventsData = [];
            if (eventsResponse.ok) {
                eventsData = await eventsResponse.json();
            } else if (eventsResponse.status === 401) {
                console.log('Events endpoint requires authentication, returning empty events');
                eventsData = [];
            } else {
                throw new Error(`Events search failed: ${eventsResponse.status}`);
            }

            // Search locations (places)
            const locationsResponse = await fetch(`${BASE_URL}/search/locations/?${params}`, {
                headers
            });

            let locationsData = [];
            if (locationsResponse.ok) {
                locationsData = await locationsResponse.json();
            } else if (locationsResponse.status === 401) {
                console.log('Locations endpoint requires authentication, returning empty locations');
                locationsData = [];
            } else {
                throw new Error(`Locations search failed: ${locationsResponse.status}`);
            }

            return {
                events: Array.isArray(eventsData) ? eventsData : [],
                places: Array.isArray(locationsData) ? locationsData : []
            };
        } catch (error) {
            console.error('Search error:', error);
            // Return empty results instead of throwing error
            return { events: [], places: [] };
        }
    },

    async getEvents(params: Record<string, string> = {}): Promise<Event[]> {
        const queryString = new URLSearchParams(params).toString();
        const headers = getAuthHeaders(false); // Public

        const response = await fetch(`${BASE_URL}/events/events/${queryString ? `?${queryString}` : ''}`, {
            headers
        });

        if (!response.ok) {
            if (response.status === 401) {
                console.log('Events endpoint requires authentication, returning empty array');
                return [];
            }
            throw new Error(`Failed to fetch events: ${response.status}`);
        }

        const data = await response.json();
        return Array.isArray(data) ? data : [];
    },

    async getCategories(): Promise<Category[]> {
        const headers = getAuthHeaders(false); // Public
        const response = await fetch(`${BASE_URL}/search/categories/`, {
            headers
        });

        if (!response.ok) {
            if (response.status === 401) {
                console.log('Categories endpoint requires authentication, returning empty array');
                return [];
            }
            throw new Error(`Failed to fetch categories: ${response.status}`);
        }

        const data = await response.json();
        return Array.isArray(data) ? data : [];
    },

    async getLocations(params: Record<string, string> = {}): Promise<Location[]> {
        const queryString = new URLSearchParams(params).toString();
        const headers = getAuthHeaders(false); // Public

        const response = await fetch(`${BASE_URL}/search/locations/${queryString ? `?${queryString}` : ''}`, {
            headers
        });

        if (!response.ok) {
            if (response.status === 401) {
                console.log('Locations endpoint requires authentication, returning empty array');
                return [];
            }
            throw new Error(`Failed to fetch locations: ${response.status}`);
        }

        const data = await response.json();
        return Array.isArray(data) ? data : [];
    },

    // Private endpoints that require authentication
    async createEvent(eventData: {
        title: string;
        location: number;
        date: string;
        time: string;
        budget: number;
    }): Promise<Event> {
        const headers = getAuthHeaders(true); // Requires auth

        const response = await fetch(`${BASE_URL}/events/events/`, {
            method: 'POST',
            headers,
            body: JSON.stringify(eventData)
        });

        if (!response.ok) {
            throw new Error(`Failed to create event: ${response.status}`);
        }

        return response.json();
    },

    async joinEvent(eventId: number): Promise<{ status: string }> {
        const headers = getAuthHeaders(true); // Requires auth

        const response = await fetch(`${BASE_URL}/events/events/${eventId}/join/`, {
            method: 'POST',
            headers
        });

        if (!response.ok) {
            throw new Error(`Failed to join event: ${response.status}`);
        }

        return response.json();
    },

    async createRating(ratingData: { event: number; score: number; comment: string }): Promise<Rating> {
        const headers = getAuthHeaders(true); // Requires auth

        const response = await fetch(`${BASE_URL}/ratings/`, {
            method: 'POST',
            headers,
            body: JSON.stringify(ratingData)
        });

        if (!response.ok) {
            throw new Error(`Failed to create rating: ${response.status}`);
        }

        return response.json();
    },

    async getRatings(eventId: number): Promise<Rating[]> {
        const headers = getAuthHeaders(false); // Public

        const response = await fetch(`${BASE_URL}/ratings/?event=${eventId}`, {
            headers
        });

        if (!response.ok) {
            if (response.status === 401) {
                console.log('Ratings endpoint requires authentication, returning empty array');
                return [];
            }
            throw new Error(`Failed to fetch ratings: ${response.status}`);
        }

        const data = await response.json();
        return Array.isArray(data) ? data : [];
    }
};