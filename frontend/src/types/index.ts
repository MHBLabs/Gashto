// types/index.ts
export interface User {
    id: number;
    username: string;
    email: string;
    first_name?: string;
    last_name?: string;
}

export interface Profile {
    id?: number;
    user: User;
    bio: string;
    phone_number: string;
    birth_date: string | null;
    avatar: string | null;
    city: string;
    created_at: string;
    updated_at: string;
}

// Combined user profile type for the API response
export interface UserProfile {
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

export interface Category {
    id: number;
    name: string;
}

export interface Location {
    id: number;
    name: string;
    description: string;
    city: string;
    category: Category;
    address: string;
    open_time: string;
    close_time: string;
    price_range_min: number;
    price_range_max: number;
    latitude: number | null;
    longitude: number | null;
}

export interface Event {
    id: number;
    title: string;
    location: Location;
    date: string;
    time: string;
    budget: number;
    creator: User;
    participants: User[];
    created_at: string;
}

export interface Place {
    id: number;
    name: string;
    description: string;
    city: string;
    category: Category;
    address: string;
    open_time: string;
    close_time: string;
    price_range_min: number;
    price_range_max: number;
    latitude: number | null;
    longitude: number | null;
}

export interface Rating {
    id: number;
    event: number;
    user: User;
    score: number;
    comment: string;
    created_at: string;
}

export interface SearchParams {
    city?: string;
    budget?: string;
    category?: string;
    date?: string;
}

export interface SearchResults {
    events: Event[];
    places: Place[];
}

export interface LoginCredentials {
    username: string;
    password: string;
}

export interface RegisterData {
    username: string;
    email: string;
    password: string;
    password2: string;
}

export interface AuthResponse {
    token: string;
    access?: string;
    refresh: string;
    username: string;
    user?: User;
}

export interface ProfileFormData {
    bio?: string;
    phone_number?: string;
    birth_date?: string;
    city?: string;
    avatar?: File | null;
}

export interface ChangePasswordData {
    old_password: string;
    new_password: string;
    new_password2: string;
}
