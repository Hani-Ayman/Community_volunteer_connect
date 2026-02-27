from flask import Blueprint, render_template, request, jsonify
from models import db
from models import Opportunity, Category, Organization
from datetime import datetime

opportunity_bp = Blueprint('opportunity', __name__)



@opportunity_bp.route('/')
def search():
    """Public opportunity search"""
    # Get filter parameters
    category_id = request.args.get('category_id', type=int)
    location = request.args.get('location', '').strip()
    keyword = request.args.get('keyword', '').strip()
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    
    # Build query for active opportunities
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
    
    if keyword:
        query = query.filter(
            (Opportunity.title.ilike(f'%{keyword}%')) |
            (Opportunity.description.ilike(f'%{keyword}%')) |
            (Opportunity.required_skills.ilike(f'%{keyword}%'))
        )
    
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
    
    # Sort options
    sort = request.args.get('sort', 'date')
    if sort == 'date':
        query = query.order_by(Opportunity.start_date)
    elif sort == 'date_desc':
        query = query.order_by(Opportunity.start_date.desc())
    elif sort == 'popularity':
        query = query.order_by(
            (Opportunity.volunteers_needed - Opportunity.volunteers_registered).desc()
        )

    # Get statistics for the template
    stats = {
        'total_opportunities': Opportunity.query.filter_by(status='published').count(),
        'total_organizations': Organization.query.count(),
        'total_volunteers_needed': db.session.query(
            db.func.sum(Opportunity.volunteers_needed)
        ).filter_by(status='published').scalar() or 0
    }
    
    # Get categories for filter dropdown
    categories = Category.query.filter_by(is_active=True).all()
    
    # Pagination
    page = request.args.get('page', 1, type=int)
    per_page = 12
    
    opportunities = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return render_template('opportunity/search.html',
                         opportunities=opportunities,
                         categories=categories,
                         stats=stats,
                         filters={
                             'category_id': category_id,
                             'location': location,
                             'keyword': keyword,
                             'date_from': date_from,
                             'date_to': date_to,
                             'sort': sort
                         })

@opportunity_bp.route('/<int:opportunity_id>')
def view(opportunity_id):
    """View opportunity details (public)"""
    opportunity = Opportunity.query.get_or_404(opportunity_id)
    
    # Get similar opportunities
    similar_opportunities = Opportunity.query.filter(
        Opportunity.id != opportunity.id,
        Opportunity.status == 'active',
        Opportunity.start_date > datetime.utcnow(),
        Opportunity.city == opportunity.city
    ).order_by(Opportunity.start_date).limit(3).all()
    
    return render_template('opportunity/view.html',
                         opportunity=opportunity,
                         similar_opportunities=similar_opportunities)

@opportunity_bp.route('/api/search')
def api_search():
    """API endpoint for opportunity search"""
    # Similar logic to search() but returns JSON
    category_id = request.args.get('category_id', type=int)
    location = request.args.get('location', '').strip()
    keyword = request.args.get('keyword', '').strip()
    
    query = Opportunity.query.filter(
        Opportunity.status == 'active',
        Opportunity.start_date > datetime.utcnow(),
        Opportunity.volunteers_registered < Opportunity.volunteers_needed
    )
    
    if category_id:
        query = query.filter_by(category_id=category_id)
    
    if location:
        query = query.filter(
            (Opportunity.city.ilike(f'%{location}%')) |
            (Opportunity.state.ilike(f'%{location}%'))
        )
    
    if keyword:
        query = query.filter(
            (Opportunity.title.ilike(f'%{keyword}%')) |
            (Opportunity.description.ilike(f'%{keyword}%'))
        )
    
    # Sort and paginate
    sort = request.args.get('sort', 'date')
    if sort == 'date':
        query = query.order_by(Opportunity.start_date)
    elif sort == 'date_desc':
        query = query.order_by(Opportunity.start_date.desc())
    
    page = request.args.get('page', 1, type=int)
    per_page = request.args.get('per_page', 10, type=int)
    
    opportunities = query.paginate(page=page, per_page=per_page, error_out=False)
    
    return jsonify({
        'success': True,
        'opportunities': [opp.to_dict() for opp in opportunities.items],
        'total': opportunities.total,
        'pages': opportunities.pages,
        'current_page': opportunities.page
    })

@opportunity_bp.route('/api/categories')
def api_categories():
    """API endpoint for categories"""
    categories = Category.query.filter_by(is_active=True).all()
    
    return jsonify({
        'success': True,
        'categories': [cat.to_dict() for cat in categories]
    })

@opportunity_bp.route('/api/organizations')
def api_organizations():
    """API endpoint for organizations"""
    organizations = Organization.query.filter_by(verified=True).all()
    
    return jsonify({
        'success': True,
        'organizations': [org.to_dict() for org in organizations]
    })