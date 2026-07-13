"""
JWT token service for authentication and authorization.
Handles token generation, validation, and management.
"""
import secrets
import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from jose import JWTError, jwt
from passlib.context import CryptContext
from src.core.interfaces.auth_models import (
    User, TokenPayload, UserRole, Permission, get_role_permissions
)
from src.core.config.security import SecuritySettings


class JWTService:
    """JWT token service for authentication."""
    
    def __init__(self, settings: SecuritySettings):
        """Initialize JWT service with security settings."""
        self.settings = settings
        self.pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
        self.algorithm = "HS256"
    
    def create_access_token(
        self, 
        user: User, 
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create JWT access token for user."""
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                minutes=self.settings.ACCESS_TOKEN_EXPIRE_MINUTES
            )
        
        # Get user permissions based on role
        permissions = list(get_role_permissions(user.role))
        
        payload = TokenPayload(
            sub=user.id,
            username=user.username,
            role=user.role,
            permissions=permissions,
            exp=int(expire.timestamp()),
            iat=int(datetime.utcnow().timestamp()),
            jti=str(uuid.uuid4())
        )
        
        return jwt.encode(
            payload.model_dump(), 
            self.settings.SECRET_KEY, 
            algorithm=self.algorithm
        )
    
    def create_refresh_token(
        self, 
        user: User, 
        expires_delta: Optional[timedelta] = None
    ) -> str:
        """Create JWT refresh token for user."""
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(
                days=self.settings.REFRESH_TOKEN_EXPIRE_DAYS
            )
        
        payload = {
            "sub": user.id,
            "username": user.username,
            "type": "refresh",
            "exp": int(expire.timestamp()),
            "iat": int(datetime.utcnow().timestamp()),
            "jti": str(uuid.uuid4())
        }
        
        return jwt.encode(
            payload, 
            self.settings.SECRET_KEY, 
            algorithm=self.algorithm
        )
    
    def verify_token(self, token: str, verify_exp: bool = True) -> Optional[TokenPayload]:
        """Verify and decode JWT token."""
        try:
            options = {"verify_exp": verify_exp}
            payload = jwt.decode(
                token, 
                self.settings.SECRET_KEY, 
                algorithms=[self.algorithm],
                options=options
            )
            
            # Check if it's a refresh token
            if payload.get("type") == "refresh":
                return None
            
            return TokenPayload(**payload)
            
        except JWTError:
            return None
    
    def verify_refresh_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Verify refresh token."""
        try:
            payload = jwt.decode(
                token, 
                self.settings.SECRET_KEY, 
                algorithms=[self.algorithm]
            )
            
            # Check if token is expired
            exp = payload.get("exp")
            if exp and datetime.utcnow().timestamp() > exp:
                return None
            
            # Check if it's a refresh token
            if payload.get("type") != "refresh":
                return None
            
            return payload
            
        except JWTError:
            return None
    
    def get_token_payload(self, token: str) -> Optional[Dict[str, Any]]:
        """Get token payload without verification (for debugging)."""
        try:
            return jwt.get_unverified_claims(token)
        except JWTError:
            return None
    
    def hash_password(self, password: str) -> str:
        """Hash password using bcrypt."""
        return self.pwd_context.hash(password)
    
    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        """Verify password against hash."""
        return self.pwd_context.verify(plain_password, hashed_password)
    
    def generate_secure_token(self, length: int = 32) -> str:
        """Generate secure random token."""
        return secrets.token_urlsafe(length)
    
    def create_password_reset_token(self, user_id: str) -> str:
        """Create password reset token."""
        expire = datetime.utcnow() + timedelta(
            hours=self.settings.PASSWORD_RESET_TOKEN_EXPIRE_HOURS
        )
        
        payload = {
            "sub": user_id,
            "type": "password_reset",
            "exp": int(expire.timestamp()),
            "iat": int(datetime.utcnow().timestamp()),
            "jti": str(uuid.uuid4())
        }
        
        return jwt.encode(
            payload, 
            self.settings.SECRET_KEY, 
            algorithm=self.algorithm
        )
    
    def verify_password_reset_token(self, token: str, verify_exp: bool = True) -> Optional[str]:
        """Verify password reset token and return user ID."""
        try:
            options = {"verify_exp": verify_exp}
            payload = jwt.decode(
                token, 
                self.settings.SECRET_KEY, 
                algorithms=[self.algorithm],
                options=options
            )
            
            # Check if it's a password reset token
            if payload.get("type") != "password_reset":
                return None
            
            return payload.get("sub")
            
        except JWTError:
            return None
    
    def create_email_verification_token(self, user_id: str, email: str) -> str:
        """Create email verification token."""
        expire = datetime.utcnow() + timedelta(
            hours=self.settings.EMAIL_VERIFICATION_TOKEN_EXPIRE_HOURS
        )
        
        payload = {
            "sub": user_id,
            "email": email,
            "type": "email_verification",
            "exp": int(expire.timestamp()),
            "iat": int(datetime.utcnow().timestamp()),
            "jti": str(uuid.uuid4())
        }
        
        return jwt.encode(
            payload, 
            self.settings.SECRET_KEY, 
            algorithm=self.algorithm
        )
    
    def verify_email_verification_token(self, token: str) -> Optional[Dict[str, str]]:
        """Verify email verification token."""
        try:
            payload = jwt.decode(
                token, 
                self.settings.SECRET_KEY, 
                algorithms=[self.algorithm]
            )
            
            # Check if token is expired
            exp = payload.get("exp")
            if exp and datetime.utcnow().timestamp() > exp:
                return None
            
            # Check if it's an email verification token
            if payload.get("type") != "email_verification":
                return None
            
            return {
                "user_id": payload.get("sub"),
                "email": payload.get("email")
            }
            
        except JWTError:
            return None
    
    def blacklist_token(self, token: str) -> bool:
        """Add token to blacklist (implementation depends on storage)."""
        # This would typically store the token JTI in Redis or database
        # For now, we'll return True to indicate success
        # In a real implementation, you'd store the JTI with expiration
        payload = self.get_token_payload(token)
        if payload and "jti" in payload:
            # Store JTI in blacklist with expiration time
            # self.redis.setex(f"blacklist:{payload['jti']}", ttl, "1")
            return True
        return False
    
    def is_token_blacklisted(self, token: str) -> bool:
        """Check if token is blacklisted."""
        # This would check if the token JTI is in the blacklist
        # For now, we'll return False
        # In a real implementation:
        # payload = self.get_token_payload(token)
        # if payload and "jti" in payload:
        #     return self.redis.exists(f"blacklist:{payload['jti']}")
        return False


class MFAService:
    """Multi-factor authentication service."""
    
    def __init__(self):
        """Initialize MFA service."""
        pass
    
    def generate_totp_secret(self) -> str:
        """Generate TOTP secret key."""
        import pyotp
        return pyotp.random_base32()
    
    def generate_totp_qr_code(self, user_email: str, secret: str, issuer: str = "Red Team Automation") -> str:
        """Generate TOTP QR code URL."""
        import pyotp
        totp = pyotp.TOTP(secret)
        return totp.provisioning_uri(
            name=user_email,
            issuer_name=issuer
        )
    
    def verify_totp_code(self, secret: str, code: str, window: int = 1) -> bool:
        """Verify TOTP code."""
        try:
            import pyotp
            totp = pyotp.TOTP(secret)
            return totp.verify(code, valid_window=window)
        except Exception:
            return False
    
    def generate_backup_codes(self, count: int = 10) -> List[str]:
        """Generate backup recovery codes."""
        codes = []
        for _ in range(count):
            # Generate 8-character alphanumeric codes
            code = secrets.token_hex(4).upper()
            codes.append(f"{code[:4]}-{code[4:]}")
        return codes
    
    def verify_backup_code(self, user_backup_codes: List[str], code: str) -> bool:
        """Verify backup recovery code."""
        return code.upper() in [c.upper() for c in user_backup_codes]
    
    def send_sms_code(self, phone_number: str, code: str) -> bool:
        """Send SMS verification code."""
        # This would integrate with SMS service (Twilio, AWS SNS, etc.)
        # For now, we'll just log the code and return True
        print(f"SMS Code for {phone_number}: {code}")
        return True
    
    def send_email_code(self, email: str, code: str) -> bool:
        """Send email verification code."""
        # This would integrate with email service (SendGrid, AWS SES, etc.)
        # For now, we'll just log the code and return True
        print(f"Email Code for {email}: {code}")
        return True
    
    def generate_verification_code(self, length: int = 6) -> str:
        """Generate numeric verification code."""
        import random
        return ''.join([str(random.randint(0, 9)) for _ in range(length)])


class SessionService:
    """User session management service."""
    
    def __init__(self, jwt_service: JWTService):
        """Initialize session service."""
        self.jwt_service = jwt_service
        # In a real implementation, this would use Redis or database
        self.active_sessions: Dict[str, Dict[str, Any]] = {}
    
    def create_session(
        self, 
        user: User, 
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        remember_me: bool = False
    ) -> Dict[str, Any]:
        """Create new user session."""
        session_id = str(uuid.uuid4())
        
        # Set token expiration based on remember_me
        if remember_me:
            access_expires = timedelta(hours=24)
            refresh_expires = timedelta(days=30)
        else:
            access_expires = timedelta(minutes=15)
            refresh_expires = timedelta(days=7)
        
        access_token = self.jwt_service.create_access_token(user, access_expires)
        refresh_token = self.jwt_service.create_refresh_token(user, refresh_expires)
        
        session_data = {
            "session_id": session_id,
            "user_id": user.id,
            "access_token": access_token,
            "refresh_token": refresh_token,
            "created_at": datetime.utcnow(),
            "expires_at": datetime.utcnow() + refresh_expires,
            "last_activity": datetime.utcnow(),
            "ip_address": ip_address,
            "user_agent": user_agent,
            "remember_me": remember_me
        }
        
        # Store session (in real implementation, use Redis/database)
        self.active_sessions[session_id] = session_data
        
        return {
            "session_id": session_id,
            "access_token": access_token,
            "refresh_token": refresh_token,
            "expires_in": int(access_expires.total_seconds())
        }
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session by ID."""
        return self.active_sessions.get(session_id)
    
    def update_session_activity(self, session_id: str) -> bool:
        """Update session last activity."""
        if session_id in self.active_sessions:
            self.active_sessions[session_id]["last_activity"] = datetime.utcnow()
            return True
        return False
    
    def revoke_session(self, session_id: str) -> bool:
        """Revoke user session."""
        if session_id in self.active_sessions:
            session = self.active_sessions[session_id]
            # Blacklist tokens
            self.jwt_service.blacklist_token(session["access_token"])
            self.jwt_service.blacklist_token(session["refresh_token"])
            # Remove session
            del self.active_sessions[session_id]
            return True
        return False
    
    def revoke_all_user_sessions(self, user_id: str) -> int:
        """Revoke all sessions for a user."""
        revoked_count = 0
        sessions_to_remove = []
        
        for session_id, session in self.active_sessions.items():
            if session["user_id"] == user_id:
                # Blacklist tokens
                self.jwt_service.blacklist_token(session["access_token"])
                self.jwt_service.blacklist_token(session["refresh_token"])
                sessions_to_remove.append(session_id)
                revoked_count += 1
        
        # Remove sessions
        for session_id in sessions_to_remove:
            del self.active_sessions[session_id]
        
        return revoked_count
    
    def cleanup_expired_sessions(self) -> int:
        """Clean up expired sessions."""
        current_time = datetime.utcnow()
        expired_sessions = []
        
        for session_id, session in self.active_sessions.items():
            if current_time > session["expires_at"]:
                expired_sessions.append(session_id)
        
        # Remove expired sessions
        for session_id in expired_sessions:
            del self.active_sessions[session_id]
        
        return len(expired_sessions)
    
    def get_user_sessions(self, user_id: str) -> List[Dict[str, Any]]:
        """Get all active sessions for a user."""
        user_sessions = []
        for session_id, session in self.active_sessions.items():
            if session["user_id"] == user_id:
                # Don't include sensitive tokens in response
                safe_session = {
                    "session_id": session_id,
                    "created_at": session["created_at"],
                    "last_activity": session["last_activity"],
                    "ip_address": session["ip_address"],
                    "user_agent": session["user_agent"],
                    "remember_me": session["remember_me"]
                }
                user_sessions.append(safe_session)
        return user_sessions