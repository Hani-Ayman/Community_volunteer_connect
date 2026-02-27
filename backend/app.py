import os
import sys

# Add the current directory to Python path
current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

from flask import Flask
from flask_login import LoginManager
from flask_bcrypt import Bcrypt
from flask_migrate import Migrate

# IMPORTANT: Import the 'db' that your models are ALREADY using
from models import db

# Initialize other extensions here
login_manager = LoginManager()
bcrypt = Bcrypt()
migrate = Migrate()

def create_app(config_name='development'):
    """Application factory function."""
    
    app = Flask(__name__, 
                template_folder='templates',
                static_folder='static')
    # 1. Load configuration
    try:
        from config import config
        app.config.from_object(config[config_name])
    except (ImportError, KeyError):
        # Fallback configuration
        app.config['SECRET_KEY'] = 'dev-secret-key'
        app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://volunteer_admin:password@localhost:5432/community_volunteer_connect'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    # 2. Initialize extensions with the app
    # This 'registers' the app with the SQLAlchemy instance from your models
    db.init_app(app)
    login_manager.init_app(app)
    bcrypt.init_app(app)
    migrate.init_app(app, db)
    
    # 3. Configure Flask-Login
    login_manager.login_view = 'auth.login'
    login_manager.login_message_category = 'info'

    from models.user import User  # Import here to avoid circular dependencies

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    # 4. Register Blueprints
    # We do this inside the factory to avoid circular imports
    from routes.auth import auth_bp
    from routes.volunteer import volunteer_bp
    from routes.organization import organization_bp
    from routes.opportunity import opportunity_bp
    from routes.main import main_bp
    
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(volunteer_bp, url_prefix='/volunteer')
    app.register_blueprint(organization_bp, url_prefix='/organization')
    app.register_blueprint(opportunity_bp, url_prefix='/opportunity')
    app.register_blueprint(main_bp)
    
    return app

from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

@app.route('/')
def home():
    return render_template('index.html')

# NEW: Route for volunteer registration
@app.route('/volunteer', methods=['GET', 'POST'])
def volunteer():
    if request.method == 'POST':
        # Handle form submission
        name = request.form.get('name')
        email = request.form.get('email')
        # Process the data (save to database, etc.)
        return redirect(url_for('home'))  # Redirect back to home after submission
    return render_template('volunteer.html')  # You need to create this template

# NEW: Route for organization registration
@app.route('/organization', methods=['GET', 'POST'])
def organization():
    if request.method == 'POST':
        # Handle form submission
        org_name = request.form.get('org_name')
        contact_email = request.form.get('contact_email')
        # Process the data
        return redirect(url_for('home'))
    return render_template('organization.html')  # You need to create this template


if __name__ == '__main__':
    app = create_app('development')
    app.run(debug=True, host='0.0.0.0', port=5000)