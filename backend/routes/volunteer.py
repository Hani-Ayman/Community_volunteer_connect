import os
from flask import Blueprint, current_app, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from models import db
from models import Volunteer, Opportunity, Signup, Skill, Category
from datetime import datetime
import json
import os
from werkzeug.utils import secure_filename
from PIL import Image
import imghdr

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in current_app.config['ALLOWED_EXTENSIONS']

def validate_image(file_stream):
    """Validate that the file is actually an image"""
    header = file_stream.read(512)
    file_stream.seek(0)
    format = imghdr.what(None, header)
    if not format:
        return False
    return format in ['jpeg', 'png', 'gif']

def resize_image(image_path, max_size=(400, 400)):
    """Resize image to save space"""
    try:
        img = Image.open(image_path)
        img.thumbnail(max_size, Image.Resampling.LANCZOS)
        img.save(image_path, optimize=True, quality=85)
    except Exception as e:
        print(f"Error resizing image: {e}")

def save_profile_picture(file, volunteer_id):
    """Save profile picture and return filename"""
    if not file or file.filename == '':
        return None
    
    if not allowed_file(file.filename):
        raise ValueError('File type not allowed. Please upload JPG, PNG, or GIF.')
    
    # Validate it's actually an image
    if not validate_image(file.stream):
        raise ValueError('Invalid image file.')
    
    # Generate secure filename
    ext = file.filename.rsplit('.', 1)[1].lower()
    filename = f"volunteer_{volunteer_id}_{int(datetime.utcnow().timestamp())}.{ext}"
    filename = secure_filename(filename)
    
    # Save file
    file_path = os.path.join(current_app.config['PROFILE_PICTURES_FOLDER'], filename)
    file.save(file_path)
    
    # Resize image
    resize_image(file_path)
    
    return filename

volunteer_bp = Blueprint('volunteer', __name__)

@volunteer_bp.route('/dashboard')
@login_required
def dashboard():
    """Volunteer dashboard"""
    if not current_user.is_volunteer():
        flash('Access denied. Volunteer area only.', 'danger')
        return redirect(url_for('main.index'))
    
    volunteer = current_user.volunteer_profile
    
    # Get upcoming signups
    upcoming_signups = Signup.query.join(Opportunity).filter(
        Signup.volunteer_id == volunteer.id,
        Signup.status.in_(['confirmed', 'pending']),
        Opportunity.start_date > datetime.utcnow()
    ).order_by(Opportunity.start_date).all()
    
    # Get past signups
    past_signups = Signup.query.join(Opportunity).filter(
        Signup.volunteer_id == volunteer.id,
        Signup.status == 'attended'
    ).order_by(Opportunity.end_date.desc()).limit(10).all()
    
    # Get recommended opportunities
    recommended = Opportunity.query.filter(
        Opportunity.status == 'active',
        Opportunity.start_date > datetime.utcnow(),
        Opportunity.city == volunteer.city,
        Opportunity.volunteers_registered < Opportunity.volunteers_needed
    ).order_by(Opportunity.start_date).limit(5).all()
    
    return render_template('volunteer/dashboard.html',
                         volunteer=volunteer,
                         upcoming_signups=upcoming_signups,
                         past_signups=past_signups,
                         recommended=recommended)

@volunteer_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """Volunteer profile management"""
    if not current_user.is_volunteer():
        flash('Access denied. Volunteer area only.', 'danger')
        return redirect(url_for('main.index'))
    
    volunteer = current_user.volunteer_profile
    
    if request.method == 'POST':
        # Check which form was submitted
        action = request.form.get('action', '')
        
        if action == 'upload_picture' and 'profile_picture' in request.files:
            # Handle profile picture upload
            return handle_profile_picture_upload(volunteer)
        elif action == 'remove_picture':
            # Handle profile picture removal
            return remove_profile_picture(volunteer)
        else:
            # Handle regular profile update
            return handle_profile_update(volunteer)
    
    # GET request
    all_skills = Skill.query.filter_by(is_active=True).all()
    
    return render_template('volunteer/profile.html',
                         volunteer=volunteer,
                         all_skills=all_skills,
                         today=datetime.utcnow().date())


def handle_profile_picture_upload(volunteer):
    """Handle profile picture upload"""
    try:
        file = request.files['profile_picture']
        
        if file.filename == '':
            flash('No file selected', 'danger')
            return redirect(url_for('volunteer.profile'))
        
        # Check file extension
        allowed_extensions = {'png', 'jpg', 'jpeg', 'gif'}
        if not ('.' in file.filename and 
                file.filename.rsplit('.', 1)[1].lower() in allowed_extensions):
            flash('Invalid file type. Please upload JPG, PNG, or GIF.', 'danger')
            return redirect(url_for('volunteer.profile'))
        
        # Check file size (5MB max)
        file.seek(0, 2)  # Seek to end
        file_size = file.tell()
        file.seek(0)  # Reset to beginning
        
        if file_size > 5 * 1024 * 1024:  # 5MB
            flash('File too large. Maximum size is 5MB.', 'danger')
            return redirect(url_for('volunteer.profile'))
        
        # Generate unique filename
        import uuid
        from werkzeug.utils import secure_filename
        
        # Get file extension
        ext = file.filename.rsplit('.', 1)[1].lower()
        
        # Create unique filename
        filename = f"{uuid.uuid4().hex}.{ext}"
        
        # Make sure uploads directory exists
        import os
        upload_dir = os.path.join(current_app.root_path, 'static', 'uploads', 'profiles')
        os.makedirs(upload_dir, exist_ok=True)
        
        # Save file
        file_path = os.path.join(upload_dir, filename)
        file.save(file_path)
        
        # Delete old picture if exists
        if volunteer.profile_picture_url:
            old_filepath = os.path.join(upload_dir, volunteer.profile_picture_url)
            if os.path.exists(old_filepath):
                try:
                    os.remove(old_filepath)
                except:
                    pass  # Don't fail if can't delete old file
        
        # Update volunteer record - USE THE CORRECT FIELD NAME
        volunteer.profile_picture_url = filename  # Changed from profile_picture to profile_picture_url
        db.session.commit()
        
        flash('Profile picture updated successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error uploading profile picture: {str(e)}', 'danger')
    
    return redirect(url_for('volunteer.profile'))


def remove_profile_picture(volunteer):
    """Remove profile picture"""
    try:
        if volunteer.profile_picture_url:
            # Delete file
            upload_dir = os.path.join(current_app.root_path, 'static', 'uploads', 'profiles')
            filepath = os.path.join(upload_dir, volunteer.profile_picture_url)
            
            if os.path.exists(filepath):
                try:
                    os.remove(filepath)
                except:
                    pass  # Don't fail if can't delete file
            
            # Update database
            volunteer.profile_picture_url = None  # Changed from profile_picture to profile_picture_url
            db.session.commit()
            
            flash('Profile picture removed successfully!', 'success')
        else:
            flash('No profile picture to remove', 'warning')
            
    except Exception as e:
        db.session.rollback()
        flash(f'Error removing profile picture: {str(e)}', 'danger')
    
    return redirect(url_for('volunteer.profile'))


def handle_profile_update(volunteer):
    """Handle regular profile form submission"""
    try:
        # Update basic profile fields
        volunteer.first_name = request.form.get('first_name', volunteer.first_name).strip()
        volunteer.last_name = request.form.get('last_name', volunteer.last_name).strip()
        volunteer.phone = request.form.get('phone', volunteer.phone).strip()
        volunteer.bio = request.form.get('bio', volunteer.bio).strip()
        volunteer.city = request.form.get('city', volunteer.city).strip()
        volunteer.state = request.form.get('state', volunteer.state).strip()
        volunteer.zip_code = request.form.get('zip_code', volunteer.zip_code).strip()
        volunteer.availability = request.form.get('availability', volunteer.availability)
        
        # Handle date of birth
        dob_str = request.form.get('date_of_birth', '')
        if dob_str:
            try:
                volunteer.date_of_birth = datetime.strptime(dob_str, '%Y-%m-%d').date()
            except ValueError:
                flash('Invalid date format for birth date', 'warning')
        
        # Handle skills
        final_skills = []
        
        # 1. Add regular skills
        skills_input = request.form.get('skills', '[]')
        try:
            skill_ids = json.loads(skills_input)
            if skill_ids:
                skills = Skill.query.filter(Skill.id.in_(skill_ids)).all()
                final_skills.extend(skills)
        except:
            pass
        
        # 2. Add custom skills
        custom_skills_json = request.form.get('custom_skills', '[]')
        try:
            custom_skills = json.loads(custom_skills_json)
            for custom_skill in custom_skills:
                skill_name = custom_skill.get('name', '').strip()
                skill_category = custom_skill.get('category', 'Other').strip()
                
                if skill_name and skill_category:
                    skill = find_or_create_skill(skill_name, skill_category)
                    if skill and skill not in final_skills:
                        final_skills.append(skill)
        except:
            pass
        
        # 3. Set the skills
        volunteer.skills = final_skills
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        
    except Exception as e:
        db.session.rollback()
        flash(f'Error updating profile: {str(e)}', 'danger')
    
    return redirect(url_for('volunteer.profile'))

@volunteer_bp.route('/profile/remove-picture', methods=['POST'])
@login_required
def remove_profile_picture():
    """Remove profile picture"""
    if not current_user.is_volunteer():
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    volunteer = current_user.volunteer_profile
    
    try:
        if volunteer.profile_picture_url:
            # Delete file
            filepath = os.path.join(
                current_app.config['PROFILE_PICTURES_FOLDER'], 
                volunteer.profile_picture_url
            )
            if os.path.exists(filepath):
                os.remove(filepath)
            
            # Update database
            volunteer.profile_picture_url = None
            db.session.commit()
            
            return jsonify({'success': True})
        
        return jsonify({'success': False, 'message': 'No profile picture to remove'})
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

def find_or_create_skill(name, category):
    """Helper to find existing skill or create new one"""
    # Check if skill exists (case-insensitive)
    existing = Skill.query.filter(
        db.func.lower(Skill.name) == db.func.lower(name),
        Skill.category == category
    ).first()
    
    if existing:
        return existing
    
    # Create new skill
    new_skill = Skill(
        name=name,
        category=category,
        is_active=True
    )
    db.session.add(new_skill)
    return new_skill

@volunteer_bp.route('/opportunities')
@login_required
def opportunities():
    """View and search for opportunities"""
    if not current_user.is_volunteer():
        flash('Access denied. Volunteer area only.', 'danger')
        return redirect(url_for('main.index'))
    
    volunteer = current_user.volunteer_profile
    
    # Get filter parameters
    category_id = request.args.get('category_id', type=int)
    location = request.args.get('location', '').strip()
    skill = request.args.get('skill', '').strip()
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    
    # Build query
    query = Opportunity.query.filter(
        Opportunity.status == 'active',
        Opportunity.start_date > datetime.utcnow(),
        Opportunity.volunteers_registered < Opportunity.volunteers_needed
    )
    
    # Apply filters
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    if location:
        query = query.filter(
            (Opportunity.city.ilike(f'%{location}%')) |
            (Opportunity.state.ilike(f'%{location}%'))
        )
    
    if skill:
        query = query.filter(Opportunity.required_skills.ilike(f'%{skill}%'))
    
    if date_from:
        try:
            date_from_dt = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(Opportunity.start_date >= date_from_dt)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to_dt = datetime.strptime(date_to, '%Y-%m-%d')
            query = query.filter(Opportunity.end_date <= date_to_dt)
        except ValueError:
            pass
    
    # Get categories for filter dropdown
    categories = Category.query.filter_by(is_active=True).all()
    
    # Get opportunities
    opportunities = query.order_by(Opportunity.start_date).all()
    
    return render_template('volunteer/opportunities.html',
                         opportunities=opportunities,
                         categories=categories,
                         filters={
                             'category_id': category_id,
                             'location': location,
                             'skill': skill,
                             'date_from': date_from,
                             'date_to': date_to
                         })

@volunteer_bp.route('/opportunity/<int:opportunity_id>/view')
@login_required
def view_opportunity(opportunity_id):
    """View opportunity details"""
    if not current_user.is_volunteer():
        flash('Access denied. Volunteer area only.', 'danger')
        return redirect(url_for('main.index'))
    
    opportunity = Opportunity.query.get_or_404(opportunity_id)
    volunteer = current_user.volunteer_profile
    
    # Check if already signed up
    existing_signup = Signup.query.filter_by(
        volunteer_id=volunteer.id,
        opportunity_id=opportunity.id
    ).first()

    # Get similar opportunities (same city or category)
    similar_opportunities = Opportunity.query.filter(
        Opportunity.id != opportunity.id,
        Opportunity.status == 'active',
        Opportunity.start_date > datetime.utcnow(),
        Opportunity.volunteers_registered < Opportunity.volunteers_needed,
        # Match by city or same category
        (Opportunity.city == opportunity.city) | 
        (Opportunity.category_id == opportunity.category_id)
    ).order_by(Opportunity.start_date).limit(3).all()
    
    # Check age requirement
    can_apply = True
    if volunteer.age and opportunity.min_age:
        if volunteer.age < opportunity.min_age:
            can_apply = False
            flash(f'You must be at least {opportunity.min_age} years old to apply for this opportunity.', 'warning')
    
    return render_template('volunteer/view_opportunity.html',
                         opportunity=opportunity,
                         existing_signup=existing_signup,
                         similar_opportunities=similar_opportunities,
                         can_apply=can_apply)

@volunteer_bp.route('/opportunity/<int:opportunity_id>/signup', methods=['POST'])
@login_required
def signup_opportunity(opportunity_id):
    """Sign up for an opportunity"""
    if not current_user.is_volunteer():
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    opportunity = Opportunity.query.get_or_404(opportunity_id)
    volunteer = current_user.volunteer_profile
    
    # Check if already signed up
    existing_signup = Signup.query.filter_by(
        volunteer_id=volunteer.id,
        opportunity_id=opportunity.id
    ).first()
    
    if existing_signup:
        return jsonify({
            'success': False,
            'message': 'You have already signed up for this opportunity'
        }), 400
    
    # Check age requirement
    if volunteer.age and opportunity.min_age and volunteer.age < opportunity.min_age:
        return jsonify({
            'success': False,
            'message': f'You must be at least {opportunity.min_age} years old'
        }), 400
    
    # Check if opportunity is full
    if opportunity.is_full:
        return jsonify({
            'success': False,
            'message': 'This opportunity is already full'
        }), 400
    
    # Check if opportunity has passed
    if opportunity.is_past:
        return jsonify({
            'success': False,
            'message': 'This opportunity has already passed'
        }), 400
    
    # Create signup
    signup = Signup(
        volunteer_id=volunteer.id,
        opportunity_id=opportunity.id,
        status='pending'  # Will need to be confirmed by organization
    )
    
    try:
        db.session.add(signup)
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': 'Successfully signed up! The organization will review your application.',
            'signup_id': signup.id
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': 'An error occurred. Please try again.'
        }), 500

@volunteer_bp.route('/signup/<int:signup_id>/cancel', methods=['POST'])
@login_required
def cancel_signup(signup_id):
    """Cancel a signup"""
    if not current_user.is_volunteer():
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    signup = Signup.query.get_or_404(signup_id)
    
    # Check ownership
    if signup.volunteer_id != current_user.volunteer_profile.id:
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    # Check if can be cancelled
    if signup.status not in ['pending', 'confirmed']:
        return jsonify({
            'success': False,
            'message': f'Cannot cancel signup with status: {signup.status}'
        }), 400
    
    try:
        success = signup.cancel()
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Signup cancelled successfully'
            })
        else:
            return jsonify({
                'success': False,
                'message': 'Unable to cancel signup'
            }), 400
            
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': 'An error occurred. Please try again.'
        }), 500

@volunteer_bp.route('/signups')
@login_required
def signups():
    """View all signups"""
    if not current_user.is_volunteer():
        flash('Access denied. Volunteer area only.', 'danger')
        return redirect(url_for('main.index'))
    
    volunteer = current_user.volunteer_profile
    
    # Get filter
    status = request.args.get('status', '')
    
    query = Signup.query.filter_by(volunteer_id=volunteer.id)
    
    if status:
        query = query.filter_by(status=status)
    
    signups_list = query.join(Opportunity).order_by(Opportunity.start_date.desc()).all()
    
    return render_template('volunteer/signups.html',
                         signups=signups_list,
                         status_filter=status)

@volunteer_bp.route('/history')
@login_required
def history():
    """Volunteer history"""
    if not current_user.is_volunteer():
        flash('Access denied. Volunteer area only.', 'danger')
        return redirect(url_for('main.index'))
    
    volunteer = current_user.volunteer_profile
    
    # Get attended signups
    attended_signups = Signup.query.filter_by(
        volunteer_id=volunteer.id,
        status='attended'
    ).join(Opportunity).order_by(Opportunity.end_date.desc()).all()
    
    # Calculate statistics
    total_hours = sum(s.hours_volunteered or 0 for s in attended_signups)
    total_opportunities = len(attended_signups)
    
    # Get organizations volunteered for
    organizations = {}
    for signup in attended_signups:
        org = signup.opportunity.organization
        if org.id not in organizations:
            organizations[org.id] = {
                'org': org,
                'count': 0,
                'hours': 0
            }
        organizations[org.id]['count'] += 1
        organizations[org.id]['hours'] += signup.hours_volunteered or 0
    
    return render_template('volunteer/history.html',
                         volunteer=volunteer,
                         attended_signups=attended_signups,
                         total_hours=total_hours,
                         total_opportunities=total_opportunities,
                         organizations=list(organizations.values()))


