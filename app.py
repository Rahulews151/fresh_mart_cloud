from flask import Flask, render_template, request, jsonify, redirect, url_for, flash, session
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from datetime import datetime, timedelta, timezone
import json
from config import Config
from database import db, User, Store, Inventory, Sale, SecurityLog, DataSync
from security import SecurityManager, ThreatDetector
from data_generator import DataGenerator
from cloud_services.analytics import AnalyticsEngine
from cloud_services.data_processor import DataProcessor
import sqlite3

# Initialize Flask app
app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
db.init_app(app)
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Please log in to access Fresh Mart Cloud Dashboard'

# Initialize security
security = SecurityManager(app)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Authentication Routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.query.filter_by(username=username).first()
        
        if user and security.verify_password(password, user.password_hash):
            # Check for suspicious activity
            if security.detect_suspicious_activity(user.id):
                security.log_security_event(
                    'login_blocked', 
                    f'Login blocked due to suspicious activity: {username}',
                    user.id,
                    'warning'
                )
                flash('Account temporarily locked due to suspicious activity. Contact administrator.', 'error')
                return render_template('login.html')
            
            login_user(user)
            user.last_login = datetime.now(timezone.utc)
            db.session.commit()
            
            security.log_security_event(
                'login_success',
                f'User {username} logged in successfully',
                user.id
            )
            
            return redirect(url_for('dashboard'))
        else:
            security.log_security_event(
                'login_failed',
                f'Failed login attempt for username: {username}',
                user.id if user else None,
                'warning'
            )
            flash('Invalid username or password', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    security.log_security_event(
        'logout',
        f'User {current_user.username} logged out',
        current_user.id
    )
    logout_user()
    flash('You have been logged out successfully', 'info')
    return redirect(url_for('login'))

# Main Dashboard Routes
@app.route('/')
@login_required
def dashboard():
    # Get overview statistics
    total_stores = Store.query.count()
    total_sales_today = db.session.query(db.func.sum(Sale.total_amount)).filter(
        Sale.sale_date >= datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    ).scalar() or 0
    
    low_stock_count = Inventory.query.filter(
        Inventory.quantity <= Inventory.low_stock_threshold
    ).count()
    
    recent_sales = Sale.query.filter(
        Sale.sale_date >= datetime.now(timezone.utc) - timedelta(hours=1)
    ).count()
    
    # Get sales data for chart
    analytics = AnalyticsEngine()
    sales_trend = analytics.get_daily_sales_trend(days=7)
    store_performance = analytics.get_store_performance()
    
    # Get inventory data for charts
    inventory_insights = analytics.get_inventory_insights()
    
    # Calculate inventory by category
    inventory_categories = db.session.query(
        Inventory.category,
        db.func.sum(Inventory.quantity * Inventory.unit_price).label('total_value'),
        db.func.count(Inventory.id).label('item_count')
    ).group_by(Inventory.category).all()
    
    # Calculate stock status
    in_stock = Inventory.query.filter(Inventory.quantity > Inventory.low_stock_threshold).count()
    low_stock = Inventory.query.filter(
        Inventory.quantity <= Inventory.low_stock_threshold,
        Inventory.quantity > 0
    ).count()
    out_of_stock = Inventory.query.filter(Inventory.quantity == 0).count()
    
    return render_template('index.html',
                         total_stores=total_stores,
                         total_sales_today=round(total_sales_today, 2),
                         low_stock_count=low_stock_count,
                         recent_sales=recent_sales,
                         sales_trend=sales_trend,
                         store_performance=store_performance,
                         inventory_insights=inventory_insights,
                         inventory_categories=inventory_categories,
                         stock_status={
                             'in_stock': in_stock,
                             'low_stock': low_stock,
                             'out_of_stock': out_of_stock
                         })

@app.route('/stores')
@login_required
def stores():
    stores_list = Store.query.all()
    store_stats = []
    
    for store in stores_list:
        # Calculate store statistics
        today_sales = db.session.query(db.func.sum(Sale.total_amount)).filter(
            Sale.store_id == store.id,
            Sale.sale_date >= datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        ).scalar() or 0
        
        inventory_count = Inventory.query.filter_by(store_id=store.id).count()
        low_stock = Inventory.query.filter(
            Inventory.store_id == store.id,
            Inventory.quantity <= Inventory.low_stock_threshold
        ).count()
        
        store_stats.append({
            'store': store,
            'today_sales': round(today_sales, 2),
            'inventory_count': inventory_count,
            'low_stock_items': low_stock
        })
    
    return render_template('stores.html', store_stats=store_stats)

@app.route('/inventory')
@login_required
def inventory():
    # Get inventory data with filtering options
    store_id = request.args.get('store_id', type=int)
    category = request.args.get('category')
    low_stock_only = request.args.get('low_stock') == 'true'
    
    query = Inventory.query
    
    if store_id:
        query = query.filter_by(store_id=store_id)
    
    if category:
        query = query.filter_by(category=category)
    
    if low_stock_only:
        query = query.filter(Inventory.quantity <= Inventory.low_stock_threshold)
    
    inventory_items = query.all()
    stores_list = Store.query.all()
    categories = db.session.query(Inventory.category).distinct().all()
    categories = [cat[0] for cat in categories if cat[0]]
    
    # Calculate low stock count
    low_stock_count = Inventory.query.filter(
        Inventory.quantity <= Inventory.low_stock_threshold
    ).count()
    
    return render_template('inventory.html',
                         inventory_items=inventory_items,
                         stores=stores_list,
                         categories=categories,
                         selected_store=store_id,
                         selected_category=category,
                         low_stock_only=low_stock_only,
                         low_stock_count=low_stock_count)

@app.route('/sales')
@login_required
def sales():
    # Get sales analytics
    analytics = AnalyticsEngine()
    
    # Get date range from request
    start_date = request.args.get('start_date')
    end_date = request.args.get('end_date')
    
    if not start_date:
        start_date = (datetime.now(timezone.utc) - timedelta(days=30)).strftime('%Y-%m-%d')
    if not end_date:
        end_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    
    # Get analytics data
    daily_sales = analytics.get_daily_sales_trend(
        start_date=datetime.strptime(start_date, '%Y-%m-%d'),
        end_date=datetime.strptime(end_date, '%Y-%m-%d')
    )
    
    top_products = analytics.get_top_selling_products()
    sales_by_method = analytics.get_sales_by_payment_method()
    store_comparison = analytics.get_store_performance()
    
    return render_template('sales.html',
                         daily_sales=daily_sales,
                         top_products=top_products,
                         sales_by_method=sales_by_method,
                         store_comparison=store_comparison,
                         start_date=start_date,
                         end_date=end_date)

@app.route('/security')
@login_required
def security_dashboard():
    if current_user.role != 'admin':
        flash('Access denied. Admin privileges required.', 'error')
        return redirect(url_for('dashboard'))
    
    # Get security events
    recent_events = SecurityLog.query.order_by(SecurityLog.timestamp.desc()).limit(50).all()
    
    # Get threat analysis
    threats = ThreatDetector.analyze_network_traffic()
    integrity_status = ThreatDetector.check_data_integrity()
    
    # Count events by severity
    critical_count = SecurityLog.query.filter_by(severity='critical').count()
    warning_count = SecurityLog.query.filter_by(severity='warning').count()
    
    return render_template('security.html',
                         recent_events=recent_events,
                         threats=threats,
                         integrity_status=integrity_status,
                         critical_count=critical_count,
                         warning_count=warning_count)

# API Routes for Real-time Data
@app.route('/api/realtime-data')
@login_required
def get_realtime_data():
    """Get real-time data for dashboard updates"""
    data_gen = DataGenerator(app)
    real_time_data = data_gen.generate_real_time_data()
    
    # Add current timestamp
    real_time_data['timestamp'] = datetime.now(timezone.utc).isoformat()
    
    return jsonify(real_time_data)

@app.route('/api/store/<int:store_id>/stats')
@login_required
def get_store_stats(store_id):
    """Get detailed statistics for a specific store"""
    store = Store.query.get_or_404(store_id)
    
    # Calculate various metrics
    today = datetime.utcnow().replace(hour=0, minute=0, second=0)
    
    today_sales = db.session.query(db.func.sum(Sale.total_amount)).filter(
        Sale.store_id == store_id,
        Sale.sale_date >= today
    ).scalar() or 0
    
    yesterday_sales = db.session.query(db.func.sum(Sale.total_amount)).filter(
        Sale.store_id == store_id,
        Sale.sale_date >= today - timedelta(days=1),
        Sale.sale_date < today
    ).scalar() or 0
    
    total_inventory_value = db.session.query(
        db.func.sum(Inventory.quantity * Inventory.unit_price)
    ).filter(Inventory.store_id == store_id).scalar() or 0
    
    stats = {
        'store_name': store.name,
        'today_sales': round(today_sales, 2),
        'yesterday_sales': round(yesterday_sales, 2),
        'sales_change': round(((today_sales - yesterday_sales) / max(yesterday_sales, 1)) * 100, 1),
        'total_inventory_value': round(total_inventory_value, 2),
        'low_stock_items': Inventory.query.filter(
            Inventory.store_id == store_id,
            Inventory.quantity <= Inventory.low_stock_threshold
        ).count()
    }
    
    return jsonify(stats)

@app.route('/api/sync-data')
@login_required
def sync_data():
    """Trigger data synchronization across all stores"""
    if current_user.role != 'admin':
        return jsonify({'error': 'Unauthorized'}), 403
    
    processor = DataProcessor()
    sync_results = processor.sync_all_stores()
    
    return jsonify(sync_results)

@app.route('/favicon.ico')
def favicon():
    return '', 204  # No content

@app.route('/refresh-css')
def refresh_css():
    """Force CSS refresh by clearing browser cache"""
    return redirect(url_for('dashboard'))

# Initialize Sample Data Route
@app.route('/init-data')
def init_sample_data():
    """Initialize sample data for demonstration"""
    data_gen = DataGenerator(app)
    result = data_gen.initialize_sample_data()
    
    if isinstance(result, str):
        flash(result, 'info')
    else:
        flash(f'Sample data generated: {result["stores"]} stores, {result["users"]} users, {result["inventory"]} inventory items, {result["sales"]} sales', 'success')
    
    return redirect(url_for('login'))

# Error Handlers
@app.errorhandler(404)
def not_found_error(error):
    return '<h1>404 - Page Not Found</h1><p>The page you are looking for does not exist.</p>', 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return '<h1>500 - Internal Server Error</h1><p>Something went wrong on our end.</p>', 500

@app.before_request
def before_request():
    """Check session timeout and log access"""
    if current_user.is_authenticated:
        if security.check_session_timeout():
            logout_user()
            flash('Session expired. Please log in again.', 'warning')
            return redirect(url_for('login'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    
    app.run(debug=True, host='0.0.0.0', port=5000)