from datetime import datetime, timedelta
from database import db, Store, DataSync, SecurityLog
import json
import random
import time

class DataProcessor:
    """Cloud-based data processing engine for Fresh Mart"""
    
    def __init__(self):
        self.processing_queue = []
        self.batch_size = 1000
        self.max_concurrent_jobs = 5
        
    def sync_all_stores(self):
        """Synchronize data across all stores"""
        stores = Store.query.all()
        sync_results = {
            'timestamp': datetime.utcnow().isoformat(),
            'total_stores': len(stores),
            'successful_syncs': 0,
            'failed_syncs': 0,
            'sync_details': []
        }
        
        for store in stores:
            try:
                # Create sync record
                sync_record = DataSync(
                    store_id=store.id,
                    sync_type='full',
                    status='pending'
                )
                db.session.add(sync_record)
                db.session.commit()
                
                # Simulate sync process
                sync_result = self._simulate_store_sync(store, sync_record)
                
                if sync_result['status'] == 'completed':
                    sync_results['successful_syncs'] += 1
                else:
                    sync_results['failed_syncs'] += 1
                
                sync_results['sync_details'].append(sync_result)
                
            except Exception as e:
                sync_results['failed_syncs'] += 1
                sync_results['sync_details'].append({
                    'store_id': store.id,
                    'store_name': store.name,
                    'status': 'failed',
                    'error': str(e)
                })
        
        return sync_results
    
    def _simulate_store_sync(self, store, sync_record):
        """Simulate the synchronization process for a store"""
        try:
            # Simulate processing time
            processing_time = random.uniform(0.5, 2.0)
            time.sleep(processing_time)
            
            # Simulate different sync scenarios
            success_rate = 0.9  # 90% success rate
            
            if random.random() < success_rate:
                # Successful sync
                records_synced = random.randint(50, 500)
                
                sync_record.status = 'completed'
                sync_record.records_synced = records_synced
                sync_record.sync_completed = datetime.utcnow()
                
                db.session.commit()
                
                return {
                    'store_id': store.id,
                    'store_name': store.name,
                    'status': 'completed',
                    'records_synced': records_synced,
                    'processing_time': round(processing_time, 2)
                }
            else:
                # Failed sync
                error_messages = [
                    'Connection timeout',
                    'Data validation error',
                    'Network connectivity issue',
                    'Database lock timeout'
                ]
                
                error_message = random.choice(error_messages)
                
                sync_record.status = 'failed'
                sync_record.error_message = error_message
                sync_record.sync_completed = datetime.utcnow()
                
                db.session.commit()
                
                return {
                    'store_id': store.id,
                    'store_name': store.name,
                    'status': 'failed',
                    'error': error_message,
                    'processing_time': round(processing_time, 2)
                }
                
        except Exception as e:
            sync_record.status = 'failed'
            sync_record.error_message = str(e)
            db.session.commit()
            
            return {
                'store_id': store.id,
                'store_name': store.name,
                'status': 'failed',
                'error': str(e)
            }
    
    def process_real_time_data(self, data_stream):
        """Process real-time data streams"""
        processed_records = []
        
        for record in data_stream:
            try:
                # Validate data
                if self._validate_record(record):
                    # Transform data
                    transformed_record = self._transform_record(record)
                    
                    # Apply business rules
                    enriched_record = self._apply_business_rules(transformed_record)
                    
                    processed_records.append(enriched_record)
                else:
                    # Log validation error
                    self._log_processing_error('validation_failed', record)
                    
            except Exception as e:
                self._log_processing_error('processing_error', record, str(e))
        
        return processed_records
    
    def _validate_record(self, record):
        """Validate incoming data records"""
        required_fields = ['timestamp', 'store_id', 'data_type']
        
        for field in required_fields:
            if field not in record:
                return False
        
        # Additional validation rules
        if record.get('store_id') and not Store.query.get(record['store_id']):
            return False
        
        return True
    
    def _transform_record(self, record):
        """Transform data records to standard format"""
        transformed = {
            'id': record.get('id'),
            'store_id': record.get('store_id'),
            'timestamp': datetime.fromisoformat(record['timestamp']) if isinstance(record['timestamp'], str) else record['timestamp'],
            'data_type': record.get('data_type'),
            'payload': record.get('payload', {}),
            'processed_at': datetime.utcnow()
        }
        
        # Type-specific transformations
        if record.get('data_type') == 'sale':
            transformed['amount'] = float(record.get('amount', 0))
            transformed['payment_method'] = record.get('payment_method', 'unknown')
        
        elif record.get('data_type') == 'inventory':
            transformed['product_id'] = record.get('product_id')
            transformed['quantity_change'] = int(record.get('quantity_change', 0))
        
        return transformed
    
    def _apply_business_rules(self, record):
        """Apply business rules and enrichment"""
        enriched = record.copy()
        
        # Add store information
        if record.get('store_id'):
            store = Store.query.get(record['store_id'])
            if store:
                enriched['store_name'] = store.name
                enriched['store_location'] = store.location
        
        # Apply business rules based on data type
        if record.get('data_type') == 'sale':
            # Flag large transactions
            if record.get('amount', 0) > 500:
                enriched['flags'] = enriched.get('flags', []) + ['large_transaction']
            
            # Add time-based analysis
            hour = record['timestamp'].hour
            if hour < 6 or hour > 22:
                enriched['flags'] = enriched.get('flags', []) + ['unusual_hours']
        
        elif record.get('data_type') == 'inventory':
            # Flag negative inventory
            if record.get('quantity_change', 0) < 0:
                enriched['flags'] = enriched.get('flags', []) + ['stock_reduction']
        
        return enriched
    
    def _log_processing_error(self, error_type, record, error_message=None):
        """Log data processing errors"""
        try:
            security_log = SecurityLog(
                event_type=f'data_processing_{error_type}',
                severity='warning',
                description=f'Data processing error: {error_message or error_type}',
                ip_address='system'
            )
            db.session.add(security_log)
            db.session.commit()
        except Exception as e:
            print(f"Failed to log processing error: {e}")
    
    def batch_process_historical_data(self, start_date, end_date):
        """Process historical data in batches"""
        processing_results = {
            'start_date': start_date.isoformat(),
            'end_date': end_date.isoformat(),
            'batches_processed': 0,
            'total_records': 0,
            'errors': 0,
            'processing_time': 0
        }
        
        start_time = time.time()
        
        try:
            # Simulate batch processing
            current_date = start_date
            
            while current_date <= end_date:
                batch_start = time.time()
                
                # Simulate processing a day's worth of data
                batch_size = random.randint(100, 1000)
                
                # Simulate processing time
                time.sleep(random.uniform(0.1, 0.3))
                
                processing_results['batches_processed'] += 1
                processing_results['total_records'] += batch_size
                
                # Simulate occasional errors
                if random.random() < 0.05:  # 5% error rate
                    processing_results['errors'] += random.randint(1, 10)
                
                current_date += timedelta(days=1)
            
            processing_results['processing_time'] = round(time.time() - start_time, 2)
            processing_results['status'] = 'completed'
            
        except Exception as e:
            processing_results['status'] = 'failed'
            processing_results['error'] = str(e)
            processing_results['processing_time'] = round(time.time() - start_time, 2)
        
        return processing_results
    
    def get_data_quality_report(self):
        """Generate data quality assessment report"""
        report = {
            'timestamp': datetime.utcnow().isoformat(),
            'overall_score': 0,
            'dimensions': {},
            'issues': [],
            'recommendations': []
        }
        
        # Completeness check
        total_stores = Store.query.count()
        stores_with_recent_data = db.session.query(DataSync.store_id).filter(
            DataSync.sync_completed >= datetime.utcnow() - timedelta(hours=24)
        ).distinct().count()
        
        completeness_score = (stores_with_recent_data / max(total_stores, 1)) * 100
        
        report['dimensions']['completeness'] = {
            'score': round(completeness_score, 1),
            'stores_reporting': stores_with_recent_data,
            'total_stores': total_stores
        }
        
        # Timeliness check
        recent_syncs = DataSync.query.filter(
            DataSync.sync_completed >= datetime.utcnow() - timedelta(hours=1)
        ).count()
        
        timeliness_score = min(100, (recent_syncs / max(total_stores, 1)) * 100)
        
        report['dimensions']['timeliness'] = {
            'score': round(timeliness_score, 1),
            'recent_syncs': recent_syncs,
            'target_frequency': 'hourly'
        }
        
        # Accuracy check (simulated)
        accuracy_score = random.uniform(85, 98)  # Simulate high accuracy
        
        report['dimensions']['accuracy'] = {
            'score': round(accuracy_score, 1),
            'validation_passes': random.randint(950, 999),
            'total_validations': 1000
        }
        
        # Consistency check
        failed_syncs = DataSync.query.filter(
            DataSync.status == 'failed',
            DataSync.sync_started >= datetime.utcnow() - timedelta(days=1)
        ).count()
        
        consistency_score = max(0, 100 - (failed_syncs * 10))
        
        report['dimensions']['consistency'] = {
            'score': round(consistency_score, 1),
            'failed_syncs': failed_syncs,
            'sync_success_rate': round((1 - failed_syncs / max(total_stores, 1)) * 100, 1)
        }
        
        # Calculate overall score
        scores = [
            completeness_score,
            timeliness_score,
            accuracy_score,
            consistency_score
        ]
        report['overall_score'] = round(sum(scores) / len(scores), 1)
        
        # Generate issues and recommendations
        if completeness_score < 90:
            report['issues'].append('Some stores not reporting data regularly')
            report['recommendations'].append('Check network connectivity for non-reporting stores')
        
        if timeliness_score < 80:
            report['issues'].append('Data synchronization delays detected')
            report['recommendations'].append('Increase sync frequency or investigate performance issues')
        
        if failed_syncs > 0:
            report['issues'].append(f'{failed_syncs} failed synchronizations in last 24 hours')
            report['recommendations'].append('Review error logs and fix sync failures')
        
        return report
    
    def optimize_data_storage(self):
        """Optimize data storage and archiving"""
        optimization_results = {
            'timestamp': datetime.utcnow().isoformat(),
            'actions_taken': [],
            'space_saved': 0,
            'performance_improvement': 0
        }
        
        # Simulate data archiving
        old_records = DataSync.query.filter(
            DataSync.sync_completed < datetime.utcnow() - timedelta(days=90)
        ).count()
        
        if old_records > 0:
            # In a real system, you would archive these records
            optimization_results['actions_taken'].append(f'Archived {old_records} old sync records')
            optimization_results['space_saved'] += old_records * 0.1  # KB
        
        # Simulate index optimization
        optimization_results['actions_taken'].append('Optimized database indexes')
        optimization_results['performance_improvement'] = random.uniform(5, 15)  # % improvement
        
        # Simulate cache optimization
        optimization_results['actions_taken'].append('Cleared stale cache entries')
        
        return optimization_results
    
    def get_processing_statistics(self):
        """Get data processing statistics"""
        stats = {
            'timestamp': datetime.utcnow().isoformat(),
            'last_24_hours': {},
            'last_week': {},
            'performance_metrics': {}
        }
        
        # Last 24 hours
        day_ago = datetime.utcnow() - timedelta(hours=24)
        recent_syncs = DataSync.query.filter(DataSync.sync_started >= day_ago).all()
        
        stats['last_24_hours'] = {
            'total_syncs': len(recent_syncs),
            'successful_syncs': len([s for s in recent_syncs if s.status == 'completed']),
            'failed_syncs': len([s for s in recent_syncs if s.status == 'failed']),
            'total_records_processed': sum([s.records_synced or 0 for s in recent_syncs])
        }
        
        # Last week
        week_ago = datetime.utcnow() - timedelta(days=7)
        weekly_syncs = DataSync.query.filter(DataSync.sync_started >= week_ago).all()
        
        stats['last_week'] = {
            'total_syncs': len(weekly_syncs),
            'average_daily_syncs': round(len(weekly_syncs) / 7, 1),
            'total_records_processed': sum([s.records_synced or 0 for s in weekly_syncs])
        }
        
        # Performance metrics
        if recent_syncs:
            processing_times = []
            for sync in recent_syncs:
                if sync.sync_completed and sync.sync_started:
                    duration = (sync.sync_completed - sync.sync_started).total_seconds()
                    processing_times.append(duration)
            
            if processing_times:
                stats['performance_metrics'] = {
                    'average_processing_time': round(sum(processing_times) / len(processing_times), 2),
                    'fastest_sync': round(min(processing_times), 2),
                    'slowest_sync': round(max(processing_times), 2)
                }
        
        return stats