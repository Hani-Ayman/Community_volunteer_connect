from flask import Blueprint, render_template, current_app
from flask_login import login_required, current_user
from models import User, Volunteer, Organization, Opportunity, Category

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    """Home page"""
    # Get some statistics for display
    stats = {
        'volunteer_count': Volunteer.query.count(),
        'organization_count': Organization.query.count(),
        'opportunity_count': Opportunity.query.filter_by(status='active').count(),
        'categories': Category.query.filter_by(is_active=True).all()
    }
    
    # Get featured opportunities
    featured_opportunities = Opportunity.query.filter_by(
        status='active'
    ).order_by(
        Opportunity.created_at.desc()
    ).limit(6).all()
    
    return render_template('index.html', 
                         stats=stats, 
                         featured_opportunities=featured_opportunities)

@main_bp.route('/about')
def about():
    """About page"""
    return render_template('about.html')

@main_bp.route('/contact')
def contact():
    """Contact page"""
    return render_template('contact.html')

@main_bp.route('/privacy')
def privacy():
    """Privacy policy page"""
    return render_template('privacy.html')

@main_bp.route('/terms')
def terms():
    """Terms of service page"""
    return render_template('terms.html')

@main_bp.route('/search')
def search():
    """Search page"""
    categories = Category.query.filter_by(is_active=True).all()
    return render_template('search.html', categories=categories)

@main_bp.route('/dashboard')
@login_required
def dashboard():
    """User dashboard (redirects based on user type)"""
    if current_user.is_volunteer():
        from .volunteer import dashboard as volunteer_dashboard
        return volunteer_dashboard()
    elif current_user.is_organization():
        from .organization import dashboard as organization_dashboard
        return organization_dashboard()
    elif current_user.is_admin():
        # Admin dashboard - to be implemented
        return "Admin Dashboard"
    else:
        return "Unknown user type"