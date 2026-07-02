import React from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import './Header.css';

const Header: React.FC = () => {
    const { user, logout } = useAuth();
    const navigate = useNavigate();

    const handleLogout = (): void => {
        logout();
        navigate('/');
    };

    return (
        <header className="header">
            <div className="container">
                <Link to="/" className="logo">
                    EventFinder
                </Link>

                <nav className="navigation">
                    <Link to="/">Home</Link>
                    <Link to="/events">Events</Link>
                    <Link to="/places">Places</Link>

                    {user ? (
                        <div className="user-menu">
                            <Link to="/create-event" className="create-event-link">
                                Create Event
                            </Link>
                            <Link to="/profile" className="profile-link">
                                {user.username}
                            </Link>
                            <button onClick={handleLogout} className="logout-button">
                                Logout
                            </button>
                        </div>
                    ) : (
                        <div className="auth-links">
                            <Link to="/login" className="login-link">Login</Link>
                            <Link to="/register" className="register-link">Register</Link>
                        </div>
                    )}
                </nav>
            </div>
        </header>
    );
};

export default Header;