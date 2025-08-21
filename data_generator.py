import random
import json
from datetime import datetime, timedelta
from database import db, Store, Inventory, Sale, User
from security import SecurityManager
import uuid

class DataGenerator:
    def __init__(self, app):
        self.app = app
        self.security = SecurityManager()
        
        # Sample data for generation
        self.products = [
            {'name': 'Organic Tomatoes', 'category': 'Vegetables', 'price': 2.99},
            {'name': 'Free-Range Eggs', 'category': 'Dairy', 'price': 3.50},
            {'name': 'Whole Grain Bread', 'category': 'Bakery', 'price': 2.25},
            {'name': 'Organic Milk', 'category': 'Dairy', 'price': 4.15},
            {'name': 'Local Honey', 'category': 'Pantry', 'price': 6.99},
            {'name': 'Fresh Salmon', 'category': 'Fish', 'price': 12.99},
            {'name': 'Organic Apples', 'category': 'Fruits', 'price': 3.75},
            {'name': 'Premium Olive Oil', 'category': 'Pantry', 'price': 8.50},
            {'name': 'Grass-Fed Beef', 'category': 'Meat', 'price': 15.99},
            {'name': 'Organic Spinach', 'category': 'Vegetables', 'price': 2.49},
            {'name': 'Artisan Cheese', 'category': 'Dairy', 'price': 7.25},
            {'name': 'Wild Rice', 'category': 'Grains', 'price': 4.99},
            {'name': 'Organic Bananas', 'category': 'Fruits', 'price': 1.89},
            {'name': 'Fresh Herbs', 'category': 'Vegetables', 'price': 1.99},
            {'name': 'Local Yogurt', 'category': 'Dairy', 'price': 5.49}
        ]
        
        self.suppliers = [
            'Green Valley Farms', 'Organic Solutions Ltd', 'Farm Fresh Co',
            'Natural Harvest', 'Local Produce Ltd', 'Fresh Direct UK',
            'Organic Choice', 'Valley Fresh', 'Pure Food Co', 'Farm to Table Ltd'
        ]
        
        self.payment_methods = ['card', 'cash', 'contactless', 'mobile_pay']
        self.order_types = ['in-store', 'online', 'delivery']
    
    def generate_stores(self):
        """Generate sample store data"""
        stores_data = []
        
        for i, location in enumerate(self.app.config['STORE_LOCATIONS'], 1):
            store = Store(
                name=f'Fresh Mart {location}',
                location=location,
                manager_name=f'Manager {i}',
                phone=f'0{random.randint(100,999)}-{random.randint(100,999)}-{random.randint(1000,9999)}',
                address=f'{random.randint(1,999)} {location} Street, {location}, UK',
                opened_date=datetime.utcnow() - timedelta(days=random.randint(365, 1825))
            )
            
            db.session.add(store)
            stores_data.append({
                'id': i,
                'name': store.name,
                'location': store.location,
                'manager': store.manager_name
            })
        
        db.session.commit()
        return stores_data
    
    def generate_users(self):
        """Generate sample users"""
        users_data = []
        
        # Create admin user
        admin_user = User(
            username='admin',
            email='admin@freshmart.com',
            password_hash=self.security.hash_password('admin123'),
            role='admin'
        )
        db.session.add(admin_user)
        
        # Create store managers
        stores = Store.query.all()
        for i, store in enumerate(stores, 1):
            manager = User(
                username=f'manager{i}',
                email=f'manager{i}@freshmart.com',
                password_hash=self.security.hash_password('password123'),
                role='manager',
                store_id=store.id
            )
            db.session.add(manager)
            users_data.append({
                'username': manager.username,
                'role': manager.role,
                'store': store.name
            })
        
        db.session.commit()
        return users_data
    
    def generate_inventory(self):
        """Generate sample inventory data"""
        stores = Store.query.all()
        inventory_data = []
        
        for store in stores:
            for product in self.products:
                inventory = Inventory(
                    store_id=store.id,
                    product_name=product['name'],
                    category=product['category'],
                    quantity=random.randint(0, 200),
                    unit_price=product['price'],
                    supplier=random.choice(self.suppliers),
                    last_restocked=datetime.utcnow() - timedelta(days=random.randint(0, 30)),
                    expiry_date=(datetime.utcnow() + timedelta(days=random.randint(7, 365))).date(),
                    low_stock_threshold=random.randint(5, 25)
                )
                
                db.session.add(inventory)
                inventory_data.append({
                    'store_id': store.id,
                    'product': product['name'],
                    'quantity': inventory.quantity,
                    'price': inventory.unit_price
                })
        
        db.session.commit()
        return inventory_data
    
    def generate_sales(self, days=30):
        """Generate sample sales data"""
        stores = Store.query.all()
        sales_data = []
        
        for store in stores:
            # Generate sales for the last 30 days
            for day in range(days):
                sale_date = datetime.utcnow() - timedelta(days=day)
                daily_sales = random.randint(10, 50)  # Sales per day per store
                
                for _ in range(daily_sales):
                    transaction_id = str(uuid.uuid4())[:8].upper()
                    
                    sale = Sale(
                        store_id=store.id,
                        transaction_id=f'TX{transaction_id}',
                        customer_id=f'CUST{random.randint(1000, 9999)}',
                        total_amount=round(random.uniform(5.0, 150.0), 2),
                        items_count=random.randint(1, 15),
                        payment_method=random.choice(self.payment_methods),
                        sale_date=sale_date - timedelta(hours=random.randint(0, 23), 
                                                      minutes=random.randint(0, 59)),
                        order_type=random.choice(self.order_types)
                    )
                    
                    db.session.add(sale)
                    sales_data.append({
                        'store_id': store.id,
                        'amount': sale.total_amount,
                        'date': sale.sale_date.isoformat()
                    })
        
        db.session.commit()
        return sales_data
    
    def generate_real_time_data(self):
        """Generate real-time data for demonstration"""
        stores = Store.query.all()
        real_time_data = {
            'sales': [],
            'inventory_updates': [],
            'alerts': []
        }
        
        # Generate recent sales (last hour)
        for store in stores[:3]:  # Just first 3 stores for demo
            if random.random() < 0.7:  # 70% chance of recent sale
                sale_data = {
                    'store_id': store.id,
                    'store_name': store.name,
                    'amount': round(random.uniform(10.0, 75.0), 2),
                    'timestamp': datetime.utcnow() - timedelta(minutes=random.randint(1, 60)),
                    'items': random.randint(2, 8)
                }
                real_time_data['sales'].append(sale_data)
        
        # Generate inventory alerts
        low_stock_items = Inventory.query.filter(
            Inventory.quantity <= Inventory.low_stock_threshold
        ).limit(5).all()
        
        for item in low_stock_items:
            alert = {
                'type': 'low_stock',
                'store_id': item.store_id,
                'store_name': item.store.name,
                'product': item.product_name,
                'current_stock': item.quantity,
                'threshold': item.low_stock_threshold,
                'timestamp': datetime.utcnow()
            }
            real_time_data['alerts'].append(alert)
        
        return real_time_data
    
    def initialize_sample_data(self):
        """Initialize all sample data"""
        with self.app.app_context():
            # Create tables
            db.create_all()
            
            # Check if data already exists
            if Store.query.count() > 0:
                return "Sample data already exists"
            
            print("Generating sample data...")
            
            # Generate data in order
            stores = self.generate_stores()
            print(f"Generated {len(stores)} stores")
            
            users = self.generate_users()
            print(f"Generated {len(users)} users")
            
            inventory = self.generate_inventory()
            print(f"Generated {len(inventory)} inventory items")
            
            sales = self.generate_sales()
            print(f"Generated {len(sales)} sales records")
            
            print("Sample data generation completed!")
            
            return {
                'stores': len(stores),
                'users': len(users),
                'inventory': len(inventory),
                'sales': len(sales)
            }