// components/layout/Footer.tsx
import React from 'react';
import { Link } from 'react-router-dom';
import './Footer.css';

const Footer: React.FC = () => {
    return (
        <footer className="footer">
            <div className="container">
                <div className="footer-content">
                    <div className="footer-section">
                        <h3>EventFinder</h3>
                        <p>Discover amazing events and places based on your budget and location preferences.</p>
                        <div className="social-links">
                            <a href="#" aria-label="Facebook">📘</a>
                            <a href="#" aria-label="Twitter">🐦</a>
                            <a href="#" aria-label="Instagram">📷</a>
                            <a href="#" aria-label="LinkedIn">💼</a>
                        </div>
                    </div>

                    <div className="footer-section">
                        <h4>Quick Links</h4>
                        <ul>
                            <li><Link to="/">Home</Link></li>
                            <li><Link to="/events">Events</Link></li>
                            <li><Link to="/places">Places</Link></li>
                            <li><Link to="/search">Search</Link></li>
                        </ul>
                    </div>

                    <div className="footer-section">
                        <h4>Account</h4>
                        <ul>
                            <li><Link to="/login">Login</Link></li>
                            <li><Link to="/register">Register</Link></li>
                            <li><Link to="/profile">Profile</Link></li>
                        </ul>
                    </div>

                    <div className="footer-section">
                        <h4>Support</h4>
                        <ul>
                            <li><a href="/help">Help Center</a></li>
                            <li><a href="/contact">Contact Us</a></li>
                            <li><a href="/privacy">Privacy Policy</a></li>
                            <li><a href="/terms">Terms of Service</a></li>
                        </ul>
                    </div>

                    <div className="footer-section">
                        <h4>Contact Info</h4>
                        <ul className="contact-info">
                            <li>📧 support@eventfinder.com</li>
                            <li>📞 +1 (555) 123-4567</li>
                            <li>📍 123 Event Street, City, Country</li>
                        </ul>
                    </div>
                </div>

                <div className="footer-bottom">
                    <p>&copy; {new Date().getFullYear()} EventFinder. All rights reserved.</p>
                    <p>Made with ❤️ for amazing experiences</p>
                </div>
            </div>
        </footer>
    );
};

export default Footer;