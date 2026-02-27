from datetime import datetime

from . import Opportunity
from . import Volunteer
from . import db

class Signup(db.Model):
    """Volunteer signup/registration model"""
    __tablename__ = 'signups'
    
    id = db.Column(db.Integer, primary_key=True)
    volunteer_id = db.Column(db.Integer, db.ForeignKey('volunteers.id', ondelete='CASCADE'), nullable=False, index=True)
    opportunity_id = db.Column(db.Integer, db.ForeignKey('opportunities.id', ondelete='CASCADE'), nullable=False, index=True)
    
    # Status
    status = db.Column(db.String(20), default='pending', index=True)  # 'pending', 'confirmed', 'attended', 'cancelled', 'no_show'
    
    # Attendance tracking
    check_in_time = db.Column(db.DateTime)
    check_out_time = db.Column(db.DateTime)
    hours_volunteered = db.Column(db.Float)
    
    # Feedback
    notes = db.Column(db.Text)
    
    # Timestamps
    signup_date = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    created_at = db.Column(db.DateTime)
    # Constraints
    __table_args__ = (
        db.UniqueConstraint('volunteer_id', 'opportunity_id', name='unique_signup'),
        db.CheckConstraint("status IN ('pending', 'confirmed', 'attended', 'cancelled', 'no_show')", name='valid_signup_status'),
        db.CheckConstraint("check_out_time IS NULL OR check_out_time > check_in_time", name='valid_checkout_time'),
        db.CheckConstraint("hours_volunteered >= 0 OR hours_volunteered IS NULL", name='valid_hours'),
    )
    
    def __init__(self, volunteer_id, opportunity_id, **kwargs):
        self.volunteer_id = volunteer_id
        self.opportunity_id = opportunity_id
        
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    def confirm(self):
        """Confirm the signup"""
        if self.status == 'pending':
            self.status = 'confirmed'
            self.confirmed_at = datetime.utcnow()
            
            # Register volunteer with opportunity
            opportunity = db.session.get(Opportunity, self.opportunity_id)
            if opportunity:
                opportunity.register_volunteer()
            
            db.session.commit()
            return True
        return False
    
    def cancel(self):
        """Cancel the signup"""
        if self.status in ['pending', 'confirmed']:
            old_status = self.status
            self.status = 'cancelled'
            self.cancelled_at = datetime.utcnow()
            
            # Unregister volunteer if was confirmed
            if old_status == 'confirmed':
                opportunity = db.session.get(Opportunity, self.opportunity_id)
                if opportunity:
                    opportunity.unregister_volunteer()
            
            db.session.commit()
            return True
        return False
    
    def mark_attended(self, hours=None):
        """Mark volunteer as attended"""
        if self.status == 'confirmed':
            self.status = 'attended'
            self.check_in_time = self.check_in_time or datetime.utcnow()
            
            if hours:
                self.hours_volunteered = hours
                # Update volunteer's total hours
                volunteer = db.session.get(Volunteer, self.volunteer_id)
                if volunteer:
                    volunteer.add_hours(hours)
            
            db.session.commit()
            return True
        return False
    
    def check_in(self):
        """Record check-in time"""
        self.check_in_time = datetime.utcnow()
        db.session.commit()
    
    def check_out(self, hours=None):
        """Record check-out time and calculate hours"""
        if self.check_in_time:
            self.check_out_time = datetime.utcnow()
            
            # Calculate hours if not provided
            if not hours:
                time_diff = self.check_out_time - self.check_in_time
                hours = round(time_diff.total_seconds() / 3600, 2)
            
            self.hours_volunteered = hours
            
            # Update volunteer's total hours
            volunteer = db.session.get(Volunteer, self.volunteer_id)
            if volunteer:
                volunteer.add_hours(hours)
            
            db.session.commit()
            return True
        return False
    
    @property
    def is_active(self):
        return self.status in ['pending', 'confirmed']
    
    def to_dict(self):
        """Convert to dictionary for API responses"""
        from .volunteer import Volunteer
        from .opportunity import Opportunity
        
        volunteer = db.session.get(Volunteer, self.volunteer_id)
        opportunity = db.session.get(Opportunity, self.opportunity_id)
        
        return {
            'id': self.id,
            'volunteer_id': self.volunteer_id,
            'volunteer_name': volunteer.full_name if volunteer else None,
            'opportunity_id': self.opportunity_id,
            'opportunity_title': opportunity.title if opportunity else None,
            'status': self.status,
            'signup_date': self.signup_date.isoformat() if self.signup_date else None,
            'created_at': self.confirmed_at.isoformat() if self.confirmed_at else None,
            'check_in_time': self.check_in_time.isoformat() if self.check_in_time else None,
            'check_out_time': self.check_out_time.isoformat() if self.check_out_time else None,
            'hours_volunteered': self.hours_volunteered,
            'notes': self.notes,
            'is_active': self.is_active
        }
    
    def __repr__(self):
        return f'<Signup Volunteer:{self.volunteer_id} Opportunity:{self.opportunity_id}>'