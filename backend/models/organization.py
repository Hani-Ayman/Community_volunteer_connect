from datetime import datetime
from . import db

class Organization(db.Model):
    __tablename__ = 'organizations'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, unique=True)
    org_name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    mission_statement = db.Column(db.Text)
    website = db.Column(db.String(500))
    phone = db.Column(db.String(20))
    address = db.Column(db.Text, nullable=False)
    city = db.Column(db.String(100), nullable=False)
    state = db.Column(db.String(100), nullable=False)
    zip_code = db.Column(db.String(20))
    logo_url = db.Column(db.String(500))
    tax_id = db.Column(db.String(100))
    verified = db.Column(db.Boolean, default=False)
    total_volunteers_hosted = db.Column(db.Integer, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    opportunities = db.relationship('Opportunity', backref='organization', lazy=True, cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Organization {self.org_name}>'