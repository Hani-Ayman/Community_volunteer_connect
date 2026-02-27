from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash


from models.organization import Organization
from models.user import User
from models.volunteer import Volunteer
from models import db
from app import bcrypt

from datetime import datetime
import re

auth_bp = Blueprint('auth', __name__)

# Email validation regex
EMAIL_REGEX = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'

def validate_email(email):
    """Validate email format"""
    return re.match(EMAIL_REGEX, email) is not None

def validate_password(password):
    """Validate password strength"""
    if len(password) < 8:
        return False, "Password must be at least 8 characters long"
    if not any(char.isdigit() for char in password):
        return False, "Password must contain at least one number"
    if not any(char.isupper() for char in password):
        return False, "Password must contain at least one uppercase letter"
    if not any(char.islower() for char in password):
        return False, "Password must contain at least one lowercase letter"
    return True, "Password is valid"

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':



        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        remember = request.form.get('remember', False)
        
        # Validate input
        if not email or not password:
            flash('Please fill in all fields', 'danger')
            return render_template('auth/login.html')
        
        if not validate_email(email):
            flash('Please enter a valid email address', 'danger')
            return render_template('auth/login.html')
        
        # Find user
        user = User.query.filter_by(email=email).first()
        
        if user is None:
            flash('Invalid email or password', 'danger')
            return render_template('auth/login.html')
        
        if not user.is_active:
            flash('Account is disabled. Please contact support.', 'warning')
            return render_template('auth/login.html')
        
        # Check password
        if user.check_password(password):
            login_user(user, remember=remember)
            
            flash('Login successful!', 'success')
            
            # Redirect based on user type
            if user.is_volunteer():
                return redirect(url_for('volunteer.dashboard'))
            elif user.is_organization():
                return redirect(url_for('organization.dashboard'))
            elif user.is_admin():
                return redirect(url_for('admin.dashboard'))
            else:
                return redirect(url_for('main.index'))
        else:
            flash('Invalid email or password', 'danger')
    
    return render_template('auth/login.html')

@auth_bp.route('/logout')
@login_required
def logout():
    """User logout"""
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('main.index'))

@auth_bp.route('/register/volunteer', methods=['GET', 'POST'])
def register_volunteer():
    """Volunteer registration"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        # Get form data
        email = request.form.get('email', '').strip().lower()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        phone = request.form.get('phone', '').strip()
        city = request.form.get('city', '').strip()
        state = request.form.get('state', '').strip()
        
        # Validate input
        errors = []
        
        if not all([email, password, confirm_password, first_name, last_name, city, state]):
            errors.append('Please fill in all required fields')
        
        # if not validate_email(email):
        #     errors.append('Please enter a valid email address')
        
        # is_valid, password_msg = validate_password(password)
        # if not is_valid:
        #     errors.append(password_msg)
        
        if password != confirm_password:
            errors.append('Passwords do not match')
        
        if User.query.filter_by(email=email).first():
            errors.append('Email already registered')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            return render_template('auth/register_volunteer.html',
                                 email=email,
                                 first_name=first_name,
                                 last_name=last_name,
                                 phone=phone,
                                 city=city,
                                 state=state)
        
        try:
            # Create user
            user = User(email=email, password=password, user_type='volunteer')
            db.session.add(user)
            db.session.commit()
            
            # Create volunteer profile
            volunteer = Volunteer(
                user_id=user.id,
                first_name=first_name,
                last_name=last_name,
                phone=phone,
                city=city,
                state=state
            )
            db.session.add(volunteer)
            db.session.commit()
            
            # Log in the user
            login_user(user)
            flash('Registration successful! Welcome to VolunteerConnect.', 'success')
            
            return redirect(url_for('volunteer.dashboard'))
            
        except Exception as e:
            db.session.rollback()
            current_app.logger.error(f'Registration error: {e}')
            flash('An error occurred during registration. Please try again.', 'danger')
    
    return render_template('auth/register_volunteer.html')

# backend/routes/auth.py
@auth_bp.route('/register/organization', methods=['GET', 'POST'])
def register_organization():
    if current_user.is_authenticated:
        return redirect(url_for('organization.dashboard'))
    
    if request.method == 'POST':
        try:
            # Get form data
            email = request.form.get('email', '').strip().lower()
            password = request.form.get('password', '')
            confirm_password = request.form.get('confirm_password', '')
            org_name = request.form.get('org_name', '').strip()
            phone = request.form.get('phone', '').strip()
            website = request.form.get('website', '').strip()
            description = request.form.get('description', '').strip()
            mission_statement = request.form.get('mission_statement', '').strip()
            address = request.form.get('address', '').strip()
            city = request.form.get('city', '').strip()
            state = request.form.get('state', '').strip()
            zip_code = request.form.get('zip_code', '').strip()
            tax_id = request.form.get('tax_id', '').strip()
            terms = request.form.get('terms')

            required_fields = [
                ('email', email),
                ('password', password),
                ('org_name', org_name),
                ('phone', phone),
                ('description', description),
                ('address', address),
                ('city', city),
                ('state', state)
            ]
            
            missing_fields = [field for field, value in required_fields if not value]
            if missing_fields:
                flash(f'Missing required fields: {", ".join(missing_fields)}', 'danger')
                return redirect(url_for('auth.register_organization'))
            
            if not terms:
                flash('You must agree to the Terms of Service and Privacy Policy', 'danger')
                return redirect(url_for('auth.register_organization'))
            
            if password != confirm_password:
                flash('Passwords do not match', 'danger')
                return redirect(url_for('auth.register_organization'))
            
            if len(password) < 8:
                flash('Password must be at least 8 characters long', 'danger')
                return redirect(url_for('auth.register_organization'))
            
            # Validate email format
            import re
            email_regex = r'^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$'
            if not re.match(email_regex, email):
                flash('Please enter a valid email address', 'danger')
                return redirect(url_for('auth.register_organization'))
            
            # Validate phone format (remove formatting)
            clean_phone = re.sub(r'[\(\)\-\s]', '', phone)
            phone_regex = r'^[0-9+]{10,15}$'
            if not re.match(phone_regex, clean_phone):
                flash('Please enter a valid phone number (10-15 digits)', 'danger')
                return redirect(url_for('auth.register_organization'))
            
            # Check if email already exists
            if User.query.filter_by(email=email).first():
                flash('Email already registered', 'danger')
                return redirect(url_for('auth.register_organization'))
            
            # Create user - WITHOUT is_active parameter
            # Check your User model's __init__ method to see what parameters it accepts
            user = User(
                email=email,
                password=password,  # This should trigger the password setter
                user_type='organization'
            )
            db.session.add(user)
            db.session.flush()  # Get user ID
            
            # Create organization
            organization = Organization(
                user_id=user.id,
                org_name=org_name,
                description=description,
                mission_statement=mission_statement if mission_statement else None,
                website=website if website else None,
                phone=phone,
                address=address,
                city=city,
                state=state,
                zip_code=zip_code if zip_code else None,
                tax_id=tax_id if tax_id else None,
                verified=False,  # Default to not verified
                total_volunteers_hosted=0  # Default
            )
            db.session.add(organization)
            
            # Commit everything
            db.session.commit()
            
            flash('Organization registered successfully! You can now log in.', 'success')
            return redirect(url_for('auth.login'))
            
        except Exception as e:
            db.session.rollback()
            flash(f'Registration failed: {str(e)}', 'danger')
            return redirect(url_for('auth.register_organization'))
    
    # GET request - render empty form
    return render_template('auth/register_organization.html')

@auth_bp.route('/forgot-password', methods=['GET', 'POST'])
def forgot_password():
    """Password reset request"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        
        if not email:
            flash('Please enter your email address', 'danger')
            return render_template('auth/forgot_password.html')
        
        if not validate_email(email):
            flash('Please enter a valid email address', 'danger')
            return render_template('auth/forgot_password.html')
        
        user = User.query.filter_by(email=email).first()
        
        if user:
            # In a real application, send password reset email here
            # For now, just show a message
            flash('If an account exists with that email, you will receive password reset instructions.', 'info')
        else:
            # Don't reveal whether email exists
            flash('If an account exists with that email, you will receive password reset instructions.', 'info')
        
        return redirect(url_for('auth.login'))
    
    return render_template('auth/forgot_password.html')

@auth_bp.route('/reset-password/<token>', methods=['GET', 'POST'])
def reset_password(token):
    """Password reset with token"""
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    # For now, just show a placeholder
    # In a real app, you would validate the token and reset password
    flash('Password reset functionality is not yet implemented.', 'warning')
    return redirect(url_for('auth.login'))



