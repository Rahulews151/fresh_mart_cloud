from datetime import datetime, timedelta
from database import db, Sale, Store, Inventory
import pandas as pd
from collections import defaultdict

class AnalyticsEngine:
    """Big Data analytics engine for Fresh Mart cloud platform"""
    
    def __init__(self):
        self.cache = {}
        self.cache_timeout = 300  # 5 minutes
    
    def _get_cached_or_compute(self, cache_key, compute_func, *args, **kwargs):
        """Cache mechanism for expensive computations"""
        now = datetime.utcnow()
        
        if cache_key in self.cache:
            cached_data, timestamp = self.cache[cache_key]
            if (now - timestamp).seconds < self.cache_timeout:
                return cached_data
        
        # Compute new data
        result = compute_func(*args, **kwargs)
        self.cache[cache_key] = (result, now)
        return result
    
    def get_daily_sales_trend(self, days=30, start_date=None, end_date=None):
        """Get daily sales trend for specified period"""
        cache_key = f"daily_sales_{days}_{start_date}_{end_date}"
        
        def compute_trend():
            if start_date and end_date:
                sales_data = Sale.query.filter(
                    Sale.sale_date >= start_date,
                    Sale.sale_date <= end_date
                ).all()
            else:
                sales_data = Sale.query.filter(
                    Sale.sale_date >= datetime.utcnow() - timedelta(days=days)
                ).all()
            
            # Group by date
            daily_totals = defaultdict(float)
            daily_counts = defaultdict(int)
            
            for sale in sales_data:
                date_key = sale.sale_date.strftime('%Y-%m-%d')
                daily_totals[date_key] += sale.total_amount
                daily_counts[date_key] += 1
            
            # Convert to list format for charts
            trend_data = []
            for date_str in sorted(daily_totals.keys()):
                trend_data.append({
                    'date': date_str,
                    'total_sales': round(daily_totals[date_str], 2),
                    'transaction_count': daily_counts[date_str],
                    'average_transaction': round(daily_totals[date_str] / max(daily_counts[date_str], 1), 2)
                })
            
            return trend_data
        
        return self._get_cached_or_compute(cache_key, compute_trend)
    
    def get_store_performance(self):
        """Get performance comparison across all stores"""
        cache_key = "store_performance"
        
        def compute_performance():
            stores = Store.query.all()
            performance_data = []
            
            # Get last 30 days of data
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            
            for store in stores:
                # Calculate metrics
                total_sales = db.session.query(db.func.sum(Sale.total_amount)).filter(
                    Sale.store_id == store.id,
                    Sale.sale_date >= thirty_days_ago
                ).scalar() or 0
                
                transaction_count = Sale.query.filter(
                    Sale.store_id == store.id,
                    Sale.sale_date >= thirty_days_ago
                ).count()
                
                inventory_value = db.session.query(
                    db.func.sum(Inventory.quantity * Inventory.unit_price)
                ).filter(Inventory.store_id == store.id).scalar() or 0
                
                avg_transaction = total_sales / max(transaction_count, 1)
                
                performance_data.append({
                    'store_id': store.id,
                    'store_name': store.name,
                    'location': store.location,
                    'total_sales': round(total_sales, 2),
                    'transaction_count': transaction_count,
                    'average_transaction': round(avg_transaction, 2),
                    'inventory_value': round(inventory_value, 2),
                    'sales_per_day': round(total_sales / 30, 2)
                })
            
            # Sort by total sales
            performance_data.sort(key=lambda x: x['total_sales'], reverse=True)
            return performance_data
        
        return self._get_cached_or_compute(cache_key, compute_performance)
    
    def get_top_selling_products(self, limit=10):
        """Get top selling products across all stores"""
        cache_key = f"top_products_{limit}"
        
        def compute_top_products():
            # This is a simplified version - in reality, you'd need a product-sales relationship
            # For now, we'll use inventory data as a proxy
            top_products = []
            
            # Get all inventory items and simulate sales data
            inventory_items = Inventory.query.all()
            product_sales = defaultdict(lambda: {'total_revenue': 0, 'units_sold': 0, 'stores': set()})
            
            for item in inventory_items:
                # Simulate sales based on inventory turnover
                simulated_units_sold = max(0, 100 - item.quantity)  # Assuming starting stock was 100
                simulated_revenue = simulated_units_sold * item.unit_price
                
                key = item.product_name
                product_sales[key]['total_revenue'] += simulated_revenue
                product_sales[key]['units_sold'] += simulated_units_sold
                product_sales[key]['stores'].add(item.store.name)
                product_sales[key]['category'] = item.category
                product_sales[key]['avg_price'] = item.unit_price
            
            # Convert to list and sort
            for product_name, data in product_sales.items():
                if data['units_sold'] > 0:
                    top_products.append({
                        'product_name': product_name,
                        'category': data['category'],
                        'total_revenue': round(data['total_revenue'], 2),
                        'units_sold': data['units_sold'],
                        'avg_price': round(data['avg_price'], 2),
                        'stores_count': len(data['stores'])
                    })
            
            top_products.sort(key=lambda x: x['total_revenue'], reverse=True)
            return top_products[:limit]
        
        return self._get_cached_or_compute(cache_key, compute_top_products)
    
    def get_sales_by_payment_method(self):
        """Get sales breakdown by payment method"""
        cache_key = "sales_by_payment"
        
        def compute_payment_breakdown():
            # Get last 30 days
            thirty_days_ago = datetime.utcnow() - timedelta(days=30)
            
            payment_data = db.session.query(
                Sale.payment_method,
                db.func.sum(Sale.total_amount).label('total'),
                db.func.count(Sale.id).label('count')
            ).filter(
                Sale.sale_date >= thirty_days_ago
            ).group_by(Sale.payment_method).all()
            
            breakdown = []
            total_amount = sum([row.total for row in payment_data])
            
            for row in payment_data:
                percentage = (row.total / total_amount * 100) if total_amount > 0 else 0
                breakdown.append({
                    'payment_method': row.payment_method.replace('_', ' ').title(),
                    'total_amount': round(row.total, 2),
                    'transaction_count': row.count,
                    'percentage': round(percentage, 1),
                    'avg_transaction': round(row.total / max(row.count, 1), 2)
                })
            
            breakdown.sort(key=lambda x: x['total_amount'], reverse=True)
            return breakdown
        
        return self._get_cached_or_compute(cache_key, compute_payment_breakdown)
    
    def get_inventory_insights(self):
        """Get inventory analytics and insights"""
        cache_key = "inventory_insights"
        
        def compute_insights():
            insights = {}
            
            # Low stock analysis
            low_stock_items = Inventory.query.filter(
                Inventory.quantity <= Inventory.low_stock_threshold
            ).all()
            
            insights['low_stock'] = {
                'count': len(low_stock_items),
                'critical_items': [
                    {
                        'product': item.product_name,
                        'store': item.store.name,
                        'current_stock': item.quantity,
                        'threshold': item.low_stock_threshold
                    }
                    for item in low_stock_items[:10]  # Top 10 critical items
                ]
            }
            
            # Category analysis
            category_data = db.session.query(
                Inventory.category,
                db.func.sum(Inventory.quantity * Inventory.unit_price).label('total_value'),
                db.func.count(Inventory.id).label('item_count')
            ).group_by(Inventory.category).all()
            
            insights['categories'] = [
                {
                    'category': row.category,
                    'total_value': round(row.total_value, 2),
                    'item_count': row.item_count
                }
                for row in category_data
            ]
            
            # Expiry alerts (items expiring in next 7 days)
            upcoming_expiry = Inventory.query.filter(
                Inventory.expiry_date <= (datetime.utcnow() + timedelta(days=7)).date(),
                Inventory.expiry_date >= datetime.utcnow().date()
            ).all()
            
            insights['expiring_soon'] = [
                {
                    'product': item.product_name,
                    'store': item.store.name,
                    'expiry_date': item.expiry_date.strftime('%Y-%m-%d'),
                    'quantity': item.quantity,
                    'value_at_risk': round(item.quantity * item.unit_price, 2)
                }
                for item in upcoming_expiry
            ]
            
            return insights
        
        return self._get_cached_or_compute(cache_key, compute_insights)
    
    def get_predictive_analytics(self):
        """Get predictive analytics for sales and inventory"""
        cache_key = "predictive_analytics"
        
        def compute_predictions():
            # Simple trend-based predictions
            # In a real system, you'd use machine learning models
            
            # Get last 7 days of sales data
            recent_sales = self.get_daily_sales_trend(days=7)
            
            if len(recent_sales) >= 3:
                # Calculate simple moving average for prediction
                recent_totals = [day['total_sales'] for day in recent_sales[-3:]]
                predicted_tomorrow = sum(recent_totals) / len(recent_totals)
                
                # Calculate trend
                if len(recent_sales) >= 2:
                    trend = recent_sales[-1]['total_sales'] - recent_sales[-2]['total_sales']
                else:
                    trend = 0
            else:
                predicted_tomorrow = 0
                trend = 0
            
            predictions = {
                'tomorrow_sales_prediction': round(predicted_tomorrow, 2),
                'trend': 'increasing' if trend > 0 else 'decreasing' if trend < 0 else 'stable',
                'confidence': 'medium',  # Simplified confidence level
                'recommendations': []
            }
            
            # Add recommendations based on data
            if trend < -100:
                predictions['recommendations'].append('Consider promotional activities to boost sales')
            
            if self.get_inventory_insights()['low_stock']['count'] > 10:
                predictions['recommendations'].append('Multiple items running low - schedule restocking')
            
            return predictions
        
        return self._get_cached_or_compute(cache_key, compute_predictions)
    
    def clear_cache(self):
        """Clear analytics cache"""
        self.cache.clear()