import bcrypt
import secrets
from cryptography.fernet import Fernet
from datetime import datetime, timedelta
from flask import request, session
from database import SecurityLog, db
import re

class SecurityManager:
    def __init__(self, app=None):
        self.app = app
        self.encryption_key = None
        if app is not None:
            self.init_app(app)
    
    def init_app(self, app):
        self.app = app
        # Generate or load encryption key
        key = app.config.get('SECURITY_ENCRYPTION_KEY', '').encode()
        if len(key) != 32:
            key = Fernet.generate_key()
        else:
            key = key[:32].ljust(32, b'0')
        self.encryption_key = Fernet(Fernet.generate_key())
    
    def hash_password(self, password):
        """Hash a password using bcrypt"""
        salt = bcrypt.gensalt()
        return bcrypt.hashpw(password.encode('utf-8'), salt)
    
    def verify_password(self, password, hashed):
        """Verify a password against its hash"""
        try:
            return bcrypt.checkpw(password.encode('utf-8'), hashed)
        except:
            return False
    
    def encrypt_data(self, data):
        """Encrypt sensitive data"""
        if isinstance(data, str):
            data = data.encode('utf-8')
        return self.encryption_key.encrypt(data)
    
    def decrypt_data(self, encrypted_data):
        """Decrypt sensitive data"""
        try:
            return self.encryption_key.decrypt(encrypted_data).decode('utf-8')
        except:
            return None
    
    def generate_secure_token(self, length=32):
        """Generate a secure random token"""
        return secrets.token_urlsafe(length)
    
    def validate_password_strength(self, password):
        """Validate password strength"""
        if len(password) < 8:
            return False, "Password must be at least 8 characters long"
        
        if not re.search(r"[A-Z]", password):
            return False, "Password must contain at least one uppercase letter"
        
        if not re.search(r"[a-z]", password):
            return False, "Password must contain at least one lowercase letter"
        
        if not re.search(r"\d", password):
            return False, "Password must contain at least one number"
        
        return True, "Password is strong"
    
    def log_security_event(self, event_type, description, user_id=None, severity='info'):
        """Log security events"""
        try:
            security_log = SecurityLog(
                event_type=event_type,
                severity=severity,
                description=description,
                user_id=user_id,
                ip_address=request.remote_addr if request else 'system'
            )
            db.session.add(security_log)
            db.session.commit()
        except Exception as e:
            print(f"Failed to log security event: {e}")
    
    def detect_suspicious_activity(self, user_id):
        """Detect suspicious activity patterns"""
        # Check for multiple failed login attempts
        recent_failures = SecurityLog.query.filter(
            SecurityLog.event_type == 'login_failed',
            SecurityLog.user_id == user_id,
            SecurityLog.timestamp > datetime.utcnow() - timedelta(minutes=15)
        ).count()
        
        if recent_failures >= 5:
            self.log_security_event(
                'suspicious_activity',
                f'Multiple failed login attempts detected for user {user_id}',
                user_id,
                'warning'
            )
            return True
        
        return False
    
    def check_session_timeout(self):
        """Check if session has expired"""
        if 'last_activity' in session:
            last_activity = datetime.fromisoformat(session['last_activity'])
            timeout = timedelta(seconds=self.app.config.get('SESSION_TIMEOUT', 3600))
            
            if datetime.utcnow() - last_activity > timeout:
                return True
        
        session['last_activity'] = datetime.utcnow().isoformat()
        return False
    
    def sanitize_input(self, input_data):
        """Basic input sanitization"""
        if isinstance(input_data, str):
            # Remove potential SQL injection patterns
            dangerous_patterns = ['--', ';', 'DROP', 'DELETE', 'INSERT', 'UPDATE', 'EXEC']
            for pattern in dangerous_patterns:
                input_data = input_data.replace(pattern, '')
            
            # Basic XSS protection
            input_data = input_data.replace('<script>', '').replace('</script>', '')
            input_data = input_data.replace('<', '&lt;').replace('>', '&gt;')
        
        return input_data

# Security utilities
def require_security_check(f):
    """Decorator to require security checks"""
    def decorated_function(*args, **kwargs):
        security = SecurityManager()
        if security.check_session_timeout():
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function

class ThreatDetector:
    """Simulated threat detection system"""
    
    @staticmethod
    def analyze_network_traffic():
        """Simulate network traffic analysis"""
        import random
        threats = []
        
        # Simulate various threat types
        threat_types = [
            'DDoS attempt',
            'SQL injection attempt',
            'Unauthorized access attempt',
            'Data exfiltration attempt',
            'Malware detection'
        ]
        
        # Generate random threats for demonstration
        if random.random() < 0.1:  # 10% chance of threat
            threat = {
                'type': random.choice(threat_types),
                'severity': random.choice(['low', 'medium', 'high', 'critical']),
                'source_ip': f"{random.randint(1,255)}.{random.randint(1,255)}.{random.randint(1,255)}.{random.randint(1,255)}",
                'timestamp': datetime.utcnow(),
                'blocked': True
            }
            threats.append(threat)
        
        return threats
    
    @staticmethod
    def check_data_integrity():
        """Check data integrity across stores"""
        # Simulate data integrity checks
        integrity_status = {
            'total_checks': 1000,
            'passed': 995,
            'failed': 5,
            'corruption_detected': False,
            'last_check': datetime.utcnow()
        }
        
        return integrity_status