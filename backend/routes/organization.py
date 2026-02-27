from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from models import db
from models import Organization, Opportunity, Signup, Volunteer, Category
from datetime import datetime
import json

organization_bp = Blueprint('organization', __name__)

@organization_bp.route('/dashboard')
@login_required
def dashboard():
    """Organization dashboard"""
    if not current_user.is_organization():
        flash('Access denied. Organization area only.', 'danger')
        return redirect(url_for('main.index'))
    
    organization = current_user.organization_profile
    
    # # Update statistics
    # organization.update_statistics()
    
    # Get upcoming opportunities
    upcoming_opportunities = Opportunity.query.filter(
        Opportunity.organization_id == organization.id,
        Opportunity.status == 'active',
        Opportunity.start_date > datetime.utcnow()
    ).order_by(Opportunity.start_date).limit(5).all()
    
    # Get pending signups
    pending_signups = Signup.query.join(Opportunity).filter(
        Opportunity.organization_id == organization.id,
        Signup.status == 'pending'
    ).order_by(Signup.signup_date.desc()).limit(10).all()
    
    # Get recent volunteers
    recent_volunteers = []
    for signup in pending_signups[:5]:
        if signup.volunteer:
            recent_volunteers.append(signup.volunteer)
    
    return render_template('organization/dashboard.html',
                         organization=organization,
                         upcoming_opportunities=upcoming_opportunities,
                         pending_signups=pending_signups,
                         recent_volunteers=recent_volunteers)

@organization_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """Organization profile management"""
    if not current_user.is_organization():
        flash('Access denied. Organization area only.', 'danger')
        return redirect(url_for('main.index'))
    
    organization = current_user.organization_profile
    
    if request.method == 'POST':
        # Update profile
        organization.org_name = request.form.get('org_name', organization.org_name).strip()
        organization.description = request.form.get('description', organization.description).strip()
        organization.mission_statement = request.form.get('mission_statement', organization.mission_statement).strip()
        organization.website = request.form.get('website', organization.website).strip()
        organization.phone = request.form.get('phone', organization.phone).strip()
        organization.address = request.form.get('address', organization.address).strip()
        organization.city = request.form.get('city', organization.city).strip()
        organization.state = request.form.get('state', organization.state).strip()
        organization.zip_code = request.form.get('zip_code', organization.zip_code).strip()
        organization.tax_id = request.form.get('tax_id', organization.tax_id).strip()
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('organization.profile'))
    
    return render_template('organization/profile.html',
                         organization=organization)

@organization_bp.route('/opportunities')
@login_required
def opportunities():
    """Manage opportunities"""
    if not current_user.is_organization():
        flash('Access denied. Organization area only.', 'danger')
        return redirect(url_for('main.index'))
    
    organization = current_user.organization_profile
    
    # Get filter
    status = request.args.get('status', '')
    
    query = Opportunity.query.filter_by(organization_id=organization.id)
    
    if status:
        query = query.filter_by(status=status)
    
    opportunities_list = query.order_by(Opportunity.created_at.desc()).all()
    
    return render_template('organization/opportunities.html',
                         opportunities_list=opportunities_list,
                         status_filter=status)

@organization_bp.route('/opportunity/create', methods=['GET', 'POST'])
@login_required
def create_opportunity():
    """Create new opportunity"""
    if not current_user.is_organization():
        flash('Access denied. Organization area only.', 'danger')
        return redirect(url_for('main.index'))
    
    organization = current_user.organization_profile
    
    if request.method == 'POST':
        # Get form data
        title = request.form.get('title', '').strip()
        description = request.form.get('description', '').strip()
        category_id = request.form.get('category_id', type=int)
        required_skills = request.form.get('required_skills', '').strip()
        address = request.form.get('address', '').strip()
        city = request.form.get('city', '').strip()
        state = request.form.get('state', '').strip()
        
        # Parse dates
        start_date_str = request.form.get('start_date', '')
        end_date_str = request.form.get('end_date', '')
        application_deadline_str = request.form.get('application_deadline', '')
        volunteers_needed = request.form.get('volunteers_needed', type=int, default=1)
        
        # Validate input
        errors = []
        
        if not all([title, description, category_id, address, city, state, start_date_str, end_date_str]):
            errors.append('Please fill in all required fields')
        
        if volunteers_needed < 1:
            errors.append('Volunteers needed must be at least 1')
        
        
        try:
            start_date = datetime.strptime(start_date_str, '%Y-%m-%dT%H:%M')
            end_date = datetime.strptime(end_date_str, '%Y-%m-%dT%H:%M')
            
            if end_date <= start_date:
                errors.append('End date must be after start date')
            
            if start_date < datetime.utcnow():
                errors.append('Start date cannot be in the past')
                
        except ValueError:
            errors.append('Invalid date format')
        
        application_deadline = None
        if application_deadline_str:
            try:
                application_deadline = datetime.strptime(application_deadline_str, '%Y-%m-%dT%H:%M')
                if application_deadline > start_date:
                    errors.append('Application deadline must be before start date')
            except ValueError:
                errors.append('Invalid application deadline format')
        
        if errors:
            for error in errors:
                flash(error, 'danger')
            
            # Get categories for dropdown
            categories = Category.query.filter_by(is_active=True).all()
            
            return render_template('organization/create_opportunity.html',
                                 categories=categories,
                                 form_data=request.form)
        
        try:
            # Create opportunity
            opportunity = Opportunity(
                organization_id=organization.id,
                title=title,
                description=description,
                category_id=category_id,
                required_skills=required_skills,
                address=address,
                city=city,
                state=state,
                start_date=start_date,
                end_date=end_date,
                application_deadline=application_deadline,
                volunteers_needed=volunteers_needed,
            )
            
            db.session.add(opportunity)
            db.session.commit()
            
            # Publish if requested
            if request.form.get('publish_immediately') == 'on':
                opportunity.publish()
                flash('Opportunity created and published successfully!', 'success')
            else:
                flash('Opportunity created successfully! You can publish it later.', 'success')
            
            return redirect(url_for('organization.view_opportunity', opportunity_id=opportunity.id))
            
        except Exception as e:
            db.session.rollback()
            flash('An error occurred while creating the opportunity. Please try again.', 'danger')
    
    # Get categories for dropdown
    categories = Category.query.filter_by(is_active=True).all()
    
    return render_template('organization/create_opportunity.html',
                         categories=categories)



@organization_bp.route('/opportunity/<int:opportunity_id>')
@login_required
def view_opportunity(opportunity_id):
    """View opportunity details"""
    if not current_user.is_organization():
        flash('Access denied. Organization area only.', 'danger')
        return redirect(url_for('main.index'))
    
    opportunity = Opportunity.query.get_or_404(opportunity_id)
    
    # Check ownership
    if opportunity.organization_id != current_user.organization_profile.id:
        flash('Access denied. This opportunity belongs to another organization.', 'danger')
        return redirect(url_for('organization.opportunities'))
    
    # Get signups for this opportunity
    signups = Signup.query.filter_by(opportunity_id=opportunity.id).all()
    
    return render_template('organization/view_opportunity.html',
                         opportunity=opportunity,
                         signups=signups)

@organization_bp.route('/opportunity/<int:opportunity_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_opportunity(opportunity_id):
    """Edit opportunity"""
    if not current_user.is_organization():
        flash('Access denied. Organization area only.', 'danger')
        return redirect(url_for('main.index'))
    
    opportunity = Opportunity.query.get_or_404(opportunity_id)
    
    # Check ownership
    if opportunity.organization_id != current_user.organization_profile.id:
        flash('Access denied. This opportunity belongs to another organization.', 'danger')
        return redirect(url_for('organization.opportunities'))
    
    if request.method == 'POST':
        # Update opportunity
        opportunity.title = request.form.get('title', opportunity.title).strip()
        opportunity.description = request.form.get('description', opportunity.description).strip()
        opportunity.category_id = request.form.get('category_id', type=int) or opportunity.category_id
        opportunity.required_skills = request.form.get('required_skills', opportunity.required_skills).strip()
        opportunity.address = request.form.get('address', opportunity.address).strip()
        opportunity.city = request.form.get('city', opportunity.city).strip()
        opportunity.state = request.form.get('state', opportunity.state).strip()
        
        # Update dates
        start_date_str = request.form.get('start_date', '')
        end_date_str = request.form.get('end_date', '')
        
        if start_date_str:
            try:
                opportunity.start_date = datetime.strptime(start_date_str, '%Y-%m-%dT%H:%M')
            except ValueError:
                flash('Invalid start date format', 'danger')
        
        if end_date_str:
            try:
                opportunity.end_date = datetime.strptime(end_date_str, '%Y-%m-%dT%H:%M')
            except ValueError:
                flash('Invalid end date format', 'danger')
        
        # Update other fields
        volunteers_needed = request.form.get('volunteers_needed', type=int)
        if volunteers_needed and volunteers_needed >= opportunity.volunteers_registered:
            opportunity.volunteers_needed = volunteers_needed
        
        
        db.session.commit()
        flash('Opportunity updated successfully!', 'success')
        return redirect(url_for('organization.view_opportunity', opportunity_id=opportunity.id))
    
    # Get categories for dropdown
    categories = Category.query.filter_by(is_active=True).all()
    
    return render_template('organization/edit_opportunity.html',
                         opportunity=opportunity,
                         categories=categories)

@organization_bp.route('/opportunity/<int:opportunity_id>/cancel', methods=['POST'])
@login_required
def cancel_opportunity(opportunity_id):
    """Cancel an opportunity"""
    if not current_user.is_organization():
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    opportunity = Opportunity.query.get_or_404(opportunity_id)
    
    # Verify ownership
    if opportunity.organization_id != current_user.organization_profile.id:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    try:
        opportunity.status = 'cancelled'
        db.session.commit()
        
        # TODO: Send email notifications to volunteers
        # TODO: Log the cancellation
        
        return jsonify({
            'success': True, 
            'message': 'Opportunity cancelled successfully'
        })
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False, 
            'message': f'Error cancelling opportunity: {str(e)}'
        }), 500



@organization_bp.route('/opportunity/<int:opportunity_id>/publish', methods=['POST'])
@login_required
def publish_opportunity(opportunity_id):
    """Publish an opportunity"""
    if not current_user.is_organization():
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    opportunity = Opportunity.query.get_or_404(opportunity_id)
    
    # Check ownership
    if opportunity.organization_id != current_user.organization_profile.id:
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        success = opportunity.publish()
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Opportunity published successfully!'
            })
        else:
            return jsonify({
                'success': False,
                'message': f'Cannot publish opportunity with status: {opportunity.status}'
            }), 400
            
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': 'An error occurred. Please try again.'
        }), 500

@organization_bp.route('/opportunity/<int:opportunity_id>/complete', methods=['POST'])
@login_required
def complete_opportunity(opportunity_id):
    """Mark opportunity as completed"""
    if not current_user.is_organization():
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    opportunity = Opportunity.query.get_or_404(opportunity_id)
    
    # Check ownership
    if opportunity.organization_id != current_user.organization_profile.id:
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        opportunity.complete()
        
        return jsonify({
            'success': True,
            'message': 'Opportunity marked as completed!'
        })
            
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': 'An error occurred. Please try again.'
        }), 500

@organization_bp.route('/signup/<int:signup_id>/approve', methods=['POST'])
@login_required
def approve_signup(signup_id):
    """Approve a volunteer signup"""
    if not current_user.is_organization():
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    signup = Signup.query.get_or_404(signup_id)
    
    # Check ownership
    if signup.opportunity.organization_id != current_user.organization_profile.id:
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        success = signup.confirm()
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Signup approved successfully!'
            })
        else:
            return jsonify({
                'success': False,
                'message': f'Cannot approve signup with status: {signup.status}'
            }), 400
            
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': 'An error occurred. Please try again.'
        }), 500

@organization_bp.route('/signup/<int:signup_id>/reject', methods=['POST'])
@login_required
def reject_signup(signup_id):
    """Reject a volunteer signup"""
    if not current_user.is_organization():
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    signup = Signup.query.get_or_404(signup_id)
    
    # Check ownership
    if signup.opportunity.organization_id != current_user.organization_profile.id:
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    try:
        success = signup.cancel()
        
        if success:
            return jsonify({
                'success': True,
                'message': 'Signup rejected successfully!'
            })
        else:
            return jsonify({
                'success': False,
                'message': f'Cannot reject signup with status: {signup.status}'
            }), 400
            
    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'message': 'An error occurred. Please try again.'
        }), 500

@organization_bp.route('/signup/<int:signup_id>/mark-attended', methods=['POST'])
@login_required
def mark_attended(signup_id):
    """Mark a volunteer as attended and record hours"""
    if not current_user.is_organization():
        return jsonify({'success': False, 'message': 'Access denied'}), 403
    
    signup = Signup.query.get_or_404(signup_id)
    opportunity = signup.opportunity
    
    # Verify ownership
    if opportunity.organization_id != current_user.organization_profile.id:
        return jsonify({'success': False, 'message': 'Unauthorized'}), 403
    
    try:
        # Get hours from request - FIXED THIS PART
        hours = request.json.get('hours')
        if not hours:
            return jsonify({'success': False, 'message': 'Hours are required'}), 400
        
        try:
            hours = float(hours)
            if hours <= 0:
                return jsonify({'success': False, 'message': 'Hours must be greater than 0'}), 400
        except (ValueError, TypeError):
            return jsonify({'success': False, 'message': 'Invalid hours format'}), 400
        
        # Update signup
        signup.status = 'attended'
        signup.hours_volunteered = hours
        signup.check_in_time = datetime.utcnow()  # or use the actual check-in time if you have it
        
        # Update volunteer's total hours
        volunteer = signup.volunteer
        if volunteer.total_hours_volunteered is None:
            volunteer.total_hours_volunteered = 0
        volunteer.total_hours_volunteered += hours
        
        # Update organization's total volunteers hosted (if not already counted)
        organization = opportunity.organization
        # You might want to check if this volunteer hasn't been counted before
        organization.total_volunteers_hosted += 1
        
        db.session.commit()
        
        return jsonify({
            'success': True,
            'message': f'Volunteer marked as attended with {hours} hours'
        })
        
    except Exception as e:
        db.session.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500

@organization_bp.route('/volunteers')
@login_required
def volunteers():
    """View volunteers who have signed up for organization's opportunities"""
    if not current_user.is_organization():
        flash('Access denied. Organization area only.', 'danger')
        return redirect(url_for('main.index'))
    
    organization = current_user.organization_profile
    
    # Get all signups for this organization
    signups = Signup.query.join(Opportunity).filter(
        Opportunity.organization_id == organization.id,
        Signup.status == 'attended'
    ).order_by(Signup.check_out_time.desc()).all()
    
    # Group by volunteer
    volunteers_dict = {}
    for signup in signups:
        volunteer = signup.volunteer
        if volunteer.id not in volunteers_dict:
            volunteers_dict[volunteer.id] = {
                'volunteer': volunteer,
                'signups': [],
                'total_hours': 0
            }
        volunteers_dict[volunteer.id]['signups'].append(signup)
        volunteers_dict[volunteer.id]['total_hours'] += signup.hours_volunteered or 0
    
    return render_template('organization/volunteers.html',
                         volunteers=list(volunteers_dict.values()))