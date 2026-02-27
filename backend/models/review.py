from datetime import datetime
from . import db

class Review(db.Model):
    """Review/rating model"""
    __tablename__ = 'reviews'
    
    id = db.Column(db.Integer, primary_key=True)
    
    # Who is reviewing whom
    reviewer_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    reviewee_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    opportunity_id = db.Column(db.Integer, db.ForeignKey('opportunities.id', ondelete='SET NULL'))
    
    # Review content
    rating = db.Column(db.Integer, nullable=False)  # 1-5
    title = db.Column(db.String(200))
    comment = db.Column(db.Text)
    review_type = db.Column(db.String(30), nullable=False)  # 'volunteer_to_org', 'org_to_volunteer'
    
    # Moderation
    is_approved = db.Column(db.Boolean, default=True)
    is_edited = db.Column(db.Boolean, default=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Constraints
    __table_args__ = (
        db.UniqueConstraint('reviewer_id', 'opportunity_id', 'review_type', name='unique_review'),
        db.CheckConstraint("rating >= 1 AND rating <= 5", name='valid_rating'),
        db.CheckConstraint("review_type IN ('volunteer_to_org', 'org_to_volunteer')", name='valid_review_type'),
        db.CheckConstraint("reviewer_id != reviewee_id", name='different_reviewer_reviewee'),
    )
    
    def __init__(self, reviewer_id, reviewee_id, rating, review_type, **kwargs):
        self.reviewer_id = reviewer_id
        self.reviewee_id = reviewee_id
        self.rating = rating
        self.review_type = review_type
        
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    @property
    def is_volunteer_review(self):
        return self.review_type == 'volunteer_to_org'
    
    @property
    def is_organization_review(self):
        return self.review_type == 'org_to_volunteer'
    
    def edit_review(self, rating=None, title=None, comment=None):
        """Edit review content"""
        if rating is not None:
            self.rating = rating
        if title is not None:
            self.title = title
        if comment is not None:
            self.comment = comment
        
        self.is_edited = True
        self.updated_at = datetime.utcnow()
        db.session.commit()
    
    def to_dict(self):
        """Convert to dictionary for API responses"""
        from .user import User
        
        reviewer = db.session.get(User, self.reviewer_id)
        reviewee = db.session.get(User, self.reviewee_id)
        
        reviewer_profile = reviewer.get_profile() if reviewer else None
        reviewee_profile = reviewee.get_profile() if reviewee else None
        
        return {
            'id': self.id,
            'reviewer_id': self.reviewer_id,
            'reviewer_name': reviewer_profile.full_name if hasattr(reviewer_profile, 'full_name') else 
                             (reviewer_profile.org_name if hasattr(reviewer_profile, 'org_name') else None),
            'reviewee_id': self.reviewee_id,
            'reviewee_name': reviewee_profile.full_name if hasattr(reviewee_profile, 'full_name') else 
                             (reviewee_profile.org_name if hasattr(reviewee_profile, 'org_name') else None),
            'opportunity_id': self.opportunity_id,
            'rating': self.rating,
            'title': self.title,
            'comment': self.comment,
            'review_type': self.review_type,
            'is_volunteer_review': self.is_volunteer_review,
            'is_organization_review': self.is_organization_review,
            'is_approved': self.is_approved,
            'is_edited': self.is_edited,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }
    
    def __repr__(self):
        return f'<Review {self.review_type} Rating:{self.rating}>'