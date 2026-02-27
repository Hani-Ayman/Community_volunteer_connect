from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from . import db
from app import login_manager

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    user_type = db.Column(db.String(20), nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    last_login = db.Column(db.DateTime)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    volunteer_profile = db.relationship('Volunteer', backref='user', uselist=False, cascade='all, delete-orphan')
    organization_profile = db.relationship('Organization', backref='user', uselist=False, cascade='all, delete-orphan')
    
    def __init__(self, email, password, user_type):
        self.email = email.lower().strip()
        self.set_password(password)
        self.user_type = user_type
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def update_last_login(self):
        self.last_login = datetime.utcnow()
        db.session.commit()
    
    def is_volunteer(self):
        return self.user_type == 'volunteer'
    
    def is_organization(self):
        return self.user_type == 'organization'
    
    def is_admin(self):
        return self.user_type == 'admin'
    
    def __repr__(self):
        return f'<User {self.email}>'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))