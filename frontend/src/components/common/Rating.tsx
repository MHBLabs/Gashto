// components/common/Rating.tsx
import React, { useState, useEffect } from 'react';
import { useAuth } from '../../context/AuthContext';
import { apiService } from '../../services/api';
import type { Rating as RatingType } from '../../types';
import './Rating.css';

interface RatingComponentProps {
    eventId: number;
    onClose?: () => void;
    showExistingRatings?: boolean;
}

const RatingComponent: React.FC<RatingComponentProps> = ({
    eventId,
    onClose,
    showExistingRatings = true
}) => {
    const { user } = useAuth();
    const [rating, setRating] = useState<number>(0);
    const [comment, setComment] = useState<string>('');
    const [submitting, setSubmitting] = useState<boolean>(false);
    const [success, setSuccess] = useState<boolean>(false);
    const [error, setError] = useState<string>('');
    const [existingRatings, setExistingRatings] = useState<RatingType[]>([]);
    const [showAllRatings, setShowAllRatings] = useState<boolean>(false);
    const [hoverRating, setHoverRating] = useState<number>(0);

    const starLabels = ['Poor', 'Fair', 'Good', 'Very Good', 'Excellent'];

    useEffect(() => {
        if (showExistingRatings) {
            fetchExistingRatings();
        }
    }, [eventId, showExistingRatings]);

    const fetchExistingRatings = async (): Promise<void> => {
        try {
            const ratings = await apiService.getRatings(eventId);
            setExistingRatings(ratings);
        } catch (err) {
            console.error('Failed to fetch ratings:', err);
        }
    };

    const handleSubmit = async (e: React.FormEvent): Promise<void> => {
        e.preventDefault();
        if (!user || rating === 0) return;

        setSubmitting(true);
        setError('');

        try {
            await apiService.createRating({
                event: eventId,
                score: rating,
                comment: comment.trim()
            });

            setSuccess(true);
            setRating(0);
            setComment('');

            // Refresh existing ratings
            if (showExistingRatings) {
                await fetchExistingRatings();
            }

            // Auto-close after success
            setTimeout(() => {
                if (onClose) {
                    onClose();
                }
            }, 2000);

        } catch (err) {
            setError('Failed to submit rating. Please try again.');
        } finally {
            setSubmitting(false);
        }
    };

    const handleStarHover = (star: number): void => {
        setHoverRating(star);
    };

    const handleStarLeave = (): void => {
        setHoverRating(0);
    };

    const handleStarClick = (star: number): void => {
        setRating(star);
    };

    const getStarClassName = (star: number): string => {
        const baseClass = 'star';
        const isActive = star <= (hoverRating || rating);
        return isActive ? `${baseClass} active` : baseClass;
    };

    const displayedRatings = showAllRatings ? existingRatings : existingRatings.slice(0, 3);

    if (!user) {
        return (
            <div className="rating-form">
                <p>Please log in to rate events.</p>
            </div>
        );
    }

    if (success) {
        return (
            <div className="rating-form">
                <div className="rating-success">
                    <div className="rating-success-icon">⭐</div>
                    <h4>Rating Submitted!</h4>
                    <p>Thank you for your feedback.</p>
                </div>
            </div>
        );
    }

    return (
        <div className="rating-form">
            <div className="rating-header">
                <h4>Rate this Event</h4>
                {onClose && (
                    <button
                        type="button"
                        onClick={onClose}
                        className="close-rating"
                        aria-label="Close rating form"
                    >
                        ×
                    </button>
                )}
            </div>

            {error && <div className="rating-error">{error}</div>}

            <form onSubmit={handleSubmit}>
                <div className="rating-stars">
                    {[1, 2, 3, 4, 5].map(star => (
                        <button
                            key={star}
                            type="button"
                            className={getStarClassName(star)}
                            onClick={() => handleStarClick(star)}
                            onMouseEnter={() => handleStarHover(star)}
                            onMouseLeave={handleStarLeave}
                            data-tooltip={starLabels[star - 1]}
                            aria-label={`Rate ${star} out of 5 stars - ${starLabels[star - 1]}`}
                        >
                            ★
                        </button>
                    ))}
                </div>

                <div className="rating-labels">
                    <span>Poor</span>
                    <span>Excellent</span>
                </div>

                {rating > 0 && (
                    <div className="rating-score">
                        You selected: <strong>{rating}/5</strong> - {starLabels[rating - 1]}
                    </div>
                )}

                <div className="comment-section">
                    <label htmlFor={`comment-${eventId}`} className="comment-label">
                        Your Review (Optional)
                    </label>
                    <textarea
                        id={`comment-${eventId}`}
                        value={comment}
                        onChange={(e: React.ChangeEvent<HTMLTextAreaElement>) => setComment(e.target.value)}
                        placeholder="Share your experience with this event..."
                        className="comment-input"
                        rows={4}
                        maxLength={500}
                    />
                    <div className={`char-count ${comment.length > 400 ? 'warning' : ''}`}>
                        {comment.length}/500
                    </div>
                </div>

                <div className="rating-actions">
                    {onClose && (
                        <button
                            type="button"
                            onClick={onClose}
                            className="cancel-rating"
                        >
                            Cancel
                        </button>
                    )}
                    <button
                        type="submit"
                        disabled={rating === 0 || submitting}
                        className="submit-rating"
                    >
                        {submitting ? (
                            <div className="rating-loading">
                                <div className="loading-spinner"></div>
                                Submitting...
                            </div>
                        ) : (
                            'Submit Rating'
                        )}
                    </button>
                </div>
            </form>

            {showExistingRatings && existingRatings.length > 0 && (
                <div className="existing-ratings">
                    <h5>Recent Reviews ({existingRatings.length})</h5>
                    {displayedRatings.map(ratingItem => (
                        <div key={ratingItem.id} className="rating-item">
                            <div className="rating-item-header">
                                <span className="rating-item-user">{ratingItem.user.username}</span>
                                <span className="rating-item-stars">
                                    {'★'.repeat(ratingItem.score)}{'☆'.repeat(5 - ratingItem.score)}
                                </span>
                            </div>
                            {ratingItem.comment && (
                                <p className="rating-item-comment">"{ratingItem.comment}"</p>
                            )}
                            <div className="rating-item-date">
                                {new Date(ratingItem.created_at).toLocaleDateString()}
                            </div>
                        </div>
                    ))}

                    {existingRatings.length > 3 && (
                        <button
                            type="button"
                            onClick={() => setShowAllRatings(!showAllRatings)}
                            className="show-more-ratings"
                            style={{
                                background: 'none',
                                border: 'none',
                                color: '#3498db',
                                cursor: 'pointer',
                                fontSize: '0.9rem',
                                marginTop: '0.5rem',
                                padding: '0.5rem',
                                borderRadius: '4px',
                                transition: 'background-color 0.3s ease'
                            }}
                            onMouseEnter={(e) => {
                                e.currentTarget.style.backgroundColor = '#f8f9fa';
                            }}
                            onMouseLeave={(e) => {
                                e.currentTarget.style.backgroundColor = 'transparent';
                            }}
                        >
                            {showAllRatings ? 'Show Less' : `Show All ${existingRatings.length} Reviews`}
                        </button>
                    )}
                </div>
            )}

            {showExistingRatings && existingRatings.length === 0 && (
                <div className="no-ratings">
                    No reviews yet. Be the first to rate this event!
                </div>
            )}
        </div>
    );
};

export default RatingComponent;