from flask_sqlalchemy import SQLAlchemy

db=SQLAlchemy()

# This will import all models for easy access
from .user import User
from .volunteer import Volunteer
from .organization import Organization
from .skill import Skill
from .category import Category
from .opportunity import Opportunity
from .signup import Signup
from .review import Review

# List all models for auto-discovery
__all__ = [
    'User',
    'Volunteer', 
    'Organization',
    'Skill',
    'Category',
    'Opportunity',
    'Signup',
    'Review'
]