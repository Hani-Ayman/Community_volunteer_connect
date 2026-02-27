from datetime import datetime
from . import db

class Category(db.Model):
    """Category/Cause model"""
    __tablename__ = 'categories'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)
    description = db.Column(db.Text)
    icon_class = db.Column(db.String(100))
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    opportunities = db.relationship('Opportunity', backref='category', lazy='dynamic')
    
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
            'icon_class': self.icon_class,
            'color_code': self.color_code,
            'is_active': self.is_active,
            'opportunity_count': self.opportunities.count()
        }
    
    def __repr__(self):
        return f'<Category {self.name}>'