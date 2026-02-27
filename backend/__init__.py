# backend/__init__.py
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_migrate import Migrate

# Initialize extensions
db = SQLAlchemy()
login_manager = LoginManager()
bcrypt = Bcrypt()
migrate = Migrate()

# Import models to register them with SQLAlchemy
from .models.user import User
from .models.volunteer import Volunteer
from .models.organization import Organization
from .models.skill import Skill
from .models.category import Category
from .models.opportunity import Opportunity
from .models.signup import Signup
from .models.review import Review

