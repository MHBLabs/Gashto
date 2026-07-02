// pages/Home.tsx
import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { apiService } from '../services/api';
import type { SearchParams, Category } from '../types';
import './Home.css';

const Home: React.FC = () => {
    const navigate = useNavigate();
    const [searchParams, setSearchParams] = useState<SearchParams>({
        city: '',
        budget: '',
        category: ''
    });
    const [categories, setCategories] = useState<Category[]>([]);

    useEffect(() => {
        const fetchCategories = async (): Promise<void> => {
            try {
                const data = await apiService.getCategories();
                setCategories(data);
            } catch (error) {
                console.error('Error fetching categories:', error);
            }
        };

        fetchCategories();
    }, []);

    const handleSearch = (e: React.FormEvent): void => {
        e.preventDefault();
        const params = new URLSearchParams();
        if (searchParams.city) params.append('city', searchParams.city);
        if (searchParams.budget) params.append('budget', searchParams.budget);
        if (searchParams.category) params.append('category', searchParams.category);

        navigate(`/search?${params.toString()}`);
    };

    const handleInputChange = (e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>): void => {
        const { name, value } = e.target;
        setSearchParams(prev => ({
            ...prev,
            [name]: value
        }));
    };

    return (
        <div className="home-page">
            <section className="hero-section">
                <div className="hero-content">
                    <h1>Find Amazing Events & Places</h1>
                    <p>Discover the best experiences based on your budget and location</p>

                    <form onSubmit={handleSearch} className="search-form">
                        <div className="form-grid">
                            <input
                                type="text"
                                name="city"
                                placeholder="Enter city"
                                value={searchParams.city}
                                onChange={handleInputChange}
                                className="search-input"
                            />
                            <input
                                type="number"
                                name="budget"
                                placeholder="Max budget"
                                value={searchParams.budget}
                                onChange={handleInputChange}
                                className="search-input"
                            />
                            <select
                                name="category"
                                value={searchParams.category}
                                onChange={handleInputChange}
                                className="search-input"
                            >
                                <option value="">All Categories</option>
                                {categories.map(category => (
                                    <option key={category.id} value={category.name}>
                                        {category.name}
                                    </option>
                                ))}
                            </select>
                            <button type="submit" className="search-button">
                                Search
                            </button>
                        </div>
                    </form>
                </div>
            </section>

            <section className="features-section">
                <div className="container">
                    <h2>How It Works</h2>
                    <div className="features-grid">
                        <div className="feature-card">
                            <h3>Set Your Budget</h3>
                            <p>Find events and places that match your budget</p>
                        </div>
                        <div className="feature-card">
                            <h3>Choose Location</h3>
                            <p>Discover amazing spots in your city</p>
                        </div>
                        <div className="feature-card">
                            <h3>Read Reviews</h3>
                            <p>See ratings and comments from other users</p>
                        </div>
                    </div>
                </div>
            </section>
        </div>
    );
};

export default Home;
