from datetime import datetime
from . import db

# Association table for volunteer-skills many-to-many
volunteer_skills = db.Table('volunteer_skills',
    db.Column('volunteer_id', db.Integer, db.ForeignKey('volunteers.id', ondelete='CASCADE'), primary_key=True),
    db.Column('skill_id', db.Integer, db.ForeignKey('skills.id', ondelete='CASCADE'), primary_key=True),
    db.Column('proficiency_level', db.String(20), default='intermediate'),
    db.Column('years_experience', db.Integer),
    db.Column('created_at', db.DateTime, default=datetime.utcnow),
    
    db.CheckConstraint("proficiency_level IN ('beginner', 'intermediate', 'advanced', 'expert')", name='valid_proficiency'),
    db.CheckConstraint("years_experience >= 0 OR years_experience IS NULL", name='valid_experience')
)

class Skill(db.Model):
    """Skill catalog model"""
    __tablename__ = 'skills'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    description = db.Column(db.Text)
    category = db.Column(db.String(50), index=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def __init__(self, name, **kwargs):
        self.name = name.strip()
        
        for key, value in kwargs.items():
            if hasattr(self, key):
                setattr(self, key, value)
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'description': self.description,
            'category': self.category,
            'is_active': self.is_active
        }
    
    def __repr__(self):
        return f'<Skill {self.name}>'