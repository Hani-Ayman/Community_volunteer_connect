from datetime import datetime
from . import db

class Opportunity(db.Model):
    """Volunteering opportunity model"""
    __tablename__ = 'opportunities'
    
    id = db.Column(db.Integer, primary_key=True)
    organization_id = db.Column(db.Integer, db.ForeignKey('organizations.id', ondelete='CASCADE'), nullable=False, index=True)
    title = db.Column(db.String(255), nullable=False, index=True)
    description = db.Column(db.Text, nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.id'), index=True)
    required_skills = db.Column(db.Text)
    address = db.Column(db.Text, nullable=False)
    city = db.Column(db.String(100), nullable=False, index=True)
    state = db.Column(db.String(100), nullable=False, index=True)
    start_date = db.Column(db.DateTime, nullable=False, index=True)
    end_date = db.Column(db.DateTime, nullable=False)
    application_deadline = db.Column(db.DateTime)
    volunteers_needed = db.Column(db.Integer, nullable=False)
    volunteers_registered = db.Column(db.Integer, default=0)
    status = db.Column(db.String(20), default='draft', index=True)  # 'draft', 'active', 'filled', 'completed', 'cancelled'
    
   
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    signups = db.relationship('Signup', backref='opportunity', cascade='all, delete-orphan')
    reviews = db.relationship('Review', backref='opportunity', lazy='dynamic')
    
    # Constraints
    __table_args__ = (
        db.CheckConstraint("end_date > start_date", name='valid_dates'),
        db.CheckConstraint("volunteers_needed > 0", name='positive_capacity'),
        db.CheckConstraint("volunteers_registered <= volunteers_needed", name='valid_registration_count'),
        db.CheckConstraint("status IN ('draft', 'active', 'filled', 'completed', 'cancelled')", name='valid_status'),
        db.CheckConstraint("min_age >= 16", name='minimum_age_requirement'),
    )
    
    def __init__(self, organization_id, title, description, address, city, state, start_date, end_date, volunteers_needed, **kwargs):
        self.organization_id = organization_id
        self.title = title.strip()
        self.description = description.strip()
        self.address = address.strip()
        self.city = city.strip()
        self.state = state.strip()
        self.start_date = start_date
        self.end_date = end_date
        self.volunteers_needed = volunteers_needed
        
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    @property
    def is_active(self):
        return self.status == 'active' and datetime.utcnow() < self.start_date
    
    @property
    def is_past(self):
        return datetime.utcnow() > self.end_date
    
    @property
    def slots_available(self):
        return self.volunteers_needed - self.volunteers_registered
    
    @property
    def is_full(self):
        return self.volunteers_registered >= self.volunteers_needed
    
    def publish(self):
        """Publish the opportunity"""
        if self.status == 'draft':
            self.status = 'active'
            self.published_at = datetime.utcnow()
            db.session.commit()
            return True
        return False
    
    def complete(self):
        """Mark opportunity as completed"""
        self.status = 'completed'
        db.session.commit()
    
    def cancel(self):
        """Cancel the opportunity"""
        self.status = 'cancelled'
        db.session.commit()
    
    def register_volunteer(self):
        """Register a volunteer (increment count)"""
        if self.volunteers_registered < self.volunteers_needed:
            self.volunteers_registered += 1
            
            # Auto-update status if full
            if self.volunteers_registered >= self.volunteers_needed:
                self.status = 'filled'
            
            db.session.commit()
            return True
        return False
    
    def unregister_volunteer(self):
        """Unregister a volunteer (decrement count)"""
        if self.volunteers_registered > 0:
            self.volunteers_registered -= 1
            
            # Re-activate if slots available
            if self.status == 'filled' and self.volunteers_registered < self.volunteers_needed:
                self.status = 'active'
            
            db.session.commit()
            return True
        return False
    
    def get_required_skills_list(self):
        """Parse required skills string to list"""
        if self.required_skills:
            return [skill.strip() for skill in self.required_skills.split(',')]
        return []
    
    def to_dict(self):
        """Convert to dictionary for API responses"""
        return {
            'id': self.id,
            'organization_id': self.organization_id,
            'organization_name': self.organization.org_name if self.organization else None,
            'title': self.title,
            'description': self.description,
            'category_id': self.category_id,
            'category_name': self.category.name if self.category else None,
            'required_skills': self.get_required_skills_list(),
            'min_age': self.min_age,
            'max_age': self.max_age,
            'background_check_required': self.background_check_required,
            'address': self.address,
            'city': self.city,
            'state': self.state,
            'zip_code': self.zip_code,
            'start_date': self.start_date.isoformat() if self.start_date else None,
            'end_date': self.end_date.isoformat() if self.end_date else None,
            'application_deadline': self.application_deadline.isoformat() if self.application_deadline else None,
            'volunteers_needed': self.volunteers_needed,
            'volunteers_registered': self.volunteers_registered,
            'slots_available': self.slots_available,
            'status': self.status,
            'is_active': self.is_active,
            'is_full': self.is_full,
            'is_past': self.is_past,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
    
    def __repr__(self):
        return f'<Opportunity {self.title}>'