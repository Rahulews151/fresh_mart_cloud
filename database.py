from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime, timezone
import json

db = SQLAlchemy()

class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    role = db.Column(db.String(50), default='manager')
    store_id = db.Column(db.Integer, db.ForeignKey('store.id'), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    last_login = db.Column(db.DateTime)

class Store(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    manager_name = db.Column(db.String(100))
    phone = db.Column(db.String(20))
    address = db.Column(db.Text)
    opened_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    status = db.Column(db.String(20), default='active')
    
    # Relationships
    inventory_items = db.relationship('Inventory', backref='store', lazy=True)
    sales = db.relationship('Sale', backref='store', lazy=True)
    users = db.relationship('User', backref='store', lazy=True)

class Inventory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    store_id = db.Column(db.Integer, db.ForeignKey('store.id'), nullable=False)
    product_name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100))
    quantity = db.Column(db.Integer, default=0)
    unit_price = db.Column(db.Float, nullable=False)
    supplier = db.Column(db.String(150))
    last_restocked = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    expiry_date = db.Column(db.Date)
    low_stock_threshold = db.Column(db.Integer, default=10)

class Sale(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    store_id = db.Column(db.Integer, db.ForeignKey('store.id'), nullable=False)
    transaction_id = db.Column(db.String(100), unique=True, nullable=False)
    customer_id = db.Column(db.String(50))
    total_amount = db.Column(db.Float, nullable=False)
    items_count = db.Column(db.Integer, default=1)
    payment_method = db.Column(db.String(50))
    sale_date = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    order_type = db.Column(db.String(20), default='in-store')  # in-store, online, delivery

class SecurityLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    event_type = db.Column(db.String(100), nullable=False)
    severity = db.Column(db.String(20), default='info')  # info, warning, critical
    description = db.Column(db.Text)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=True)
    ip_address = db.Column(db.String(50))
    timestamp = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    resolved = db.Column(db.Boolean, default=False)

class DataSync(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    store_id = db.Column(db.Integer, db.ForeignKey('store.id'), nullable=False)
    sync_type = db.Column(db.String(50))  # inventory, sales, full
    status = db.Column(db.String(20), default='pending')  # pending, completed, failed
    records_synced = db.Column(db.Integer, default=0)
    sync_started = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    sync_completed = db.Column(db.DateTime)
    error_message = db.Column(db.Text)