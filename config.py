import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # Flask configuration
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'fresh-mart-cloud-secret-key-2024'
    
    # Database configuration
    SQLALCHEMY_DATABASE_URI = os.environ.get('DATABASE_URL') or 'sqlite:///fresh_mart_cloud.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Cloud configuration (simulated)
    CLOUD_REGION = os.environ.get('CLOUD_REGION') or 'uk-west-1'
    CLOUD_STORAGE_BUCKET = os.environ.get('CLOUD_STORAGE_BUCKET') or 'fresh-mart-data-lake'
    
    # Security configuration
    SECURITY_ENCRYPTION_KEY = os.environ.get('SECURITY_ENCRYPTION_KEY') or 'security-key-fresh-mart-2024'
    SESSION_TIMEOUT = 3600  # 1 hour
    
    # Big Data configuration
    BATCH_PROCESSING_INTERVAL = 300  # 5 minutes
    REAL_TIME_SYNC_ENABLED = True
    MAX_CONCURRENT_CONNECTIONS = 100
    
    # Store configuration
    TOTAL_STORES = 14
    STORE_LOCATIONS = [
        'Westville', 'Manchester', 'Birmingham', 'Liverpool', 'Leeds', 
        'Sheffield', 'Bristol', 'Newcastle', 'Nottingham', 'Leicester',
        'Coventry', 'Bradford', 'Cardiff', 'Edinburgh'
    ]