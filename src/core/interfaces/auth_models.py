"""
Authentication and authorization data models.
Defines user, role, and permission structures for the system.
"""
from dataclasses import dataclass
from typing import List, Dict, Any, Optional, Set
from datetime import datetime, timedelta
from enum import Enum
from pydantic import BaseModel, Field, field_validator, ConfigDict
import re


class UserRole(str, Enum):
    """User roles in the system."""
    ADMIN = "admin"
    SECURITY_ANALYST = "security_analyst"
    PENETRATION_TESTER = "penetration_tester"
    VIEWER = "viewer"
    GUEST = "guest"


class Permission(str, Enum):
    """System permissions."""
    # Exercise permissions
    CREATE_EXERCISE = "create_exercise"
    VIEW_EXERCISE = "view_exercise"
    EXECUTE_EXERCISE = "execute_exercise"
    DELETE_EXERCISE = "delete_exercise"
    
    # Target permissions
    CREATE_TARGET = "create_target"
    VIEW_TARGET = "view_target"
    MODIFY_TARGET = "modify_target"
    DELETE_TARGET = "delete_target"
    
    # Report permissions
    VIEW_REPORT = "view_report"
    GENERATE_REPORT = "generate_report"
    EXPORT_REPORT = "export_report"
    
    # User management permissions
    CREATE_USER = "create_user"
    VIEW_USER = "view_user"
    MODIFY_USER = "modify_user"
    DELETE_USER = "delete_user"
    
    # System permissions
    VIEW_SYSTEM_LOGS = "view_system_logs"
    MODIFY_SYSTEM_CONFIG = "modify_system_config"
    VIEW_AUDIT_LOGS = "view_audit_logs"


class MFAMethod(str, Enum):
    """Multi-factor authentication methods."""
    TOTP = "totp"  # Time-based One-Time Password
    SMS = "sms"    # SMS verification
    EMAIL = "email"  # Email verification
    BACKUP_CODES = "backup_codes"  # Backup recovery codes


class SessionStatus(str, Enum):
    """User session status."""
    ACTIVE = "active"
    EXPIRED = "expired"
    REVOKED = "revoked"
    LOCKED = "locked"


class User(BaseModel):
    """User account model."""
    id: str = Field(..., min_length=1, description="Unique user identifier")
    username: str = Field(..., min_length=3, max_length=50, description="Username")
    email: str = Field(..., description="User email address")
    full_name: str = Field(..., min_length=1, max_length=200, description="Full name")
    password_hash: str = Field(..., description="Hashed password")
    role: UserRole = Field(default=UserRole.VIEWER, description="User role")
    is_active: bool = Field(default=True, description="Account active status")
    is_verified: bool = Field(default=False, description="Email verification status")
    mfa_enabled: bool = Field(default=False, description="MFA enabled status")
    mfa_methods: List[MFAMethod] = Field(default_factory=list, description="Enabled MFA methods")
    mfa_secret: Optional[str] = Field(None, description="MFA secret key")
    backup_codes: List[str] = Field(default_factory=list, description="MFA backup codes")
    last_login: Optional[datetime] = Field(None, description="Last login timestamp")
    login_attempts: int = Field(default=0, description="Failed login attempts")
    locked_until: Optional[datetime] = Field(None, description="Account locked until")
    password_changed_at: datetime = Field(default_factory=datetime.now, description="Password change timestamp")
    created_at: datetime = Field(default_factory=datetime.now, description="Account creation timestamp")
    updated_at: datetime = Field(default_factory=datetime.now, description="Last update timestamp")
    
    @field_validator('username')
    @classmethod
    def validate_username(cls, v):
        if not re.match(r'^[a-zA-Z0-9_-]+$', v):
            raise ValueError('Username can only contain letters, numbers, underscores, and hyphens')
        return v
    
    @field_validator('email')
    @classmethod
    def validate_email(cls, v):
        email_pattern = re.compile(r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$')
        if not email_pattern.match(v):
            raise ValueError('Invalid email format')
        return v
    
    def has_permission(self, permission: Permission) -> bool:
        """Check if user has specific permission."""
        role_permissions = get_role_permissions(self.role)
        return permission in role_permissions
    
    def is_account_locked(self) -> bool:
        """Check if account is currently locked."""
        if self.locked_until is None:
            return False
        return datetime.now() < self.locked_until
    
    def can_login(self) -> bool:
        """Check if user can login."""
        return self.is_active and not self.is_account_locked()
    
    def needs_password_change(self, max_age_days: int = 90) -> bool:
        """Check if password needs to be changed."""
        if not self.password_changed_at:
            return True
        age = datetime.now() - self.password_changed_at
        return age.days > max_age_days
    
    model_config = ConfigDict(use_enum_values=True)


class UserSession(BaseModel):
    """User session model."""
    session_id: str = Field(..., min_length=1, description="Unique session identifier")
    user_id: str = Field(..., min_length=1, description="User identifier")
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    status: SessionStatus = Field(default=SessionStatus.ACTIVE, description="Session status")
    created_at: datetime = Field(default_factory=datetime.now, description="Session creation time")
    expires_at: datetime = Field(..., description="Session expiration time")
    last_activity: datetime = Field(default_factory=datetime.now, description="Last activity timestamp")
    ip_address: Optional[str] = Field(None, description="Client IP address")
    user_agent: Optional[str] = Field(None, description="Client user agent")
    
    def is_expired(self) -> bool:
        """Check if session is expired."""
        return datetime.now() > self.expires_at
    
    def is_active(self) -> bool:
        """Check if session is active."""
        return self.status == SessionStatus.ACTIVE and not self.is_expired()
    
    def update_activity(self) -> None:
        """Update last activity timestamp."""
        self.last_activity = datetime.now()
    
    model_config = ConfigDict(use_enum_values=True)


class LoginRequest(BaseModel):
    """Login request model."""
    username: str = Field(..., min_length=1, description="Username or email")
    password: str = Field(..., min_length=1, description="Password")
    mfa_code: Optional[str] = Field(None, description="MFA verification code")
    remember_me: bool = Field(default=False, description="Remember login")


class LoginResponse(BaseModel):
    """Login response model."""
    access_token: str = Field(..., description="JWT access token")
    refresh_token: str = Field(..., description="JWT refresh token")
    token_type: str = Field(default="bearer", description="Token type")
    expires_in: int = Field(..., description="Token expiration in seconds")
    user: User = Field(..., description="User information")
    requires_mfa: bool = Field(default=False, description="MFA required")


class TokenPayload(BaseModel):
    """JWT token payload model."""
    sub: str = Field(..., description="Subject (user ID)")
    username: str = Field(..., description="Username")
    role: UserRole = Field(..., description="User role")
    permissions: List[Permission] = Field(default_factory=list, description="User permissions")
    exp: int = Field(..., description="Expiration timestamp")
    iat: int = Field(..., description="Issued at timestamp")
    jti: str = Field(..., description="JWT ID")
    
    model_config = ConfigDict(use_enum_values=True)


class PasswordChangeRequest(BaseModel):
    """Password change request model."""
    current_password: str = Field(..., min_length=1, description="Current password")
    new_password: str = Field(..., min_length=8, description="New password")
    confirm_password: str = Field(..., min_length=8, description="Confirm new password")
    
    @field_validator('new_password')
    @classmethod
    def validate_password_strength(cls, v):
        """Validate password strength."""
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        
        if not re.search(r'\d', v):
            raise ValueError('Password must contain at least one digit')
        
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError('Password must contain at least one special character')
        
        return v
    
    def validate_passwords_match(self) -> bool:
        """Validate that passwords match."""
        return self.new_password == self.confirm_password


class MFASetupRequest(BaseModel):
    """MFA setup request model."""
    method: MFAMethod = Field(..., description="MFA method to setup")
    phone_number: Optional[str] = Field(None, description="Phone number for SMS")
    
    @field_validator('phone_number')
    @classmethod
    def validate_phone_number(cls, v, info):
        if info.data.get('method') == MFAMethod.SMS and not v:
            raise ValueError('Phone number required for SMS MFA')
        if v and not re.match(r'^\+?1?\d{9,15}$', v):
            raise ValueError('Invalid phone number format')
        return v


class MFAVerificationRequest(BaseModel):
    """MFA verification request model."""
    code: str = Field(..., min_length=6, max_length=8, description="MFA verification code")
    method: MFAMethod = Field(..., description="MFA method used")


class AuditLog(BaseModel):
    """Audit log entry model."""
    id: str = Field(..., min_length=1, description="Unique log identifier")
    user_id: Optional[str] = Field(None, description="User who performed the action")
    action: str = Field(..., min_length=1, description="Action performed")
    resource_type: str = Field(..., description="Type of resource affected")
    resource_id: Optional[str] = Field(None, description="ID of affected resource")
    ip_address: Optional[str] = Field(None, description="Client IP address")
    user_agent: Optional[str] = Field(None, description="Client user agent")
    timestamp: datetime = Field(default_factory=datetime.now, description="Action timestamp")
    details: Dict[str, Any] = Field(default_factory=dict, description="Additional details")
    success: bool = Field(default=True, description="Action success status")
    error_message: Optional[str] = Field(None, description="Error message if failed")


def get_role_permissions(role: UserRole) -> Set[Permission]:
    """Get permissions for a specific role."""
    role_permissions = {
        UserRole.ADMIN: {
            # All permissions
            Permission.CREATE_EXERCISE, Permission.VIEW_EXERCISE, 
            Permission.EXECUTE_EXERCISE, Permission.DELETE_EXERCISE,
            Permission.CREATE_TARGET, Permission.VIEW_TARGET,
            Permission.MODIFY_TARGET, Permission.DELETE_TARGET,
            Permission.VIEW_REPORT, Permission.GENERATE_REPORT, Permission.EXPORT_REPORT,
            Permission.CREATE_USER, Permission.VIEW_USER,
            Permission.MODIFY_USER, Permission.DELETE_USER,
            Permission.VIEW_SYSTEM_LOGS, Permission.MODIFY_SYSTEM_CONFIG,
            Permission.VIEW_AUDIT_LOGS
        },
        UserRole.SECURITY_ANALYST: {
            Permission.CREATE_EXERCISE, Permission.VIEW_EXERCISE,
            Permission.EXECUTE_EXERCISE,
            Permission.CREATE_TARGET, Permission.VIEW_TARGET, Permission.MODIFY_TARGET,
            Permission.VIEW_REPORT, Permission.GENERATE_REPORT, Permission.EXPORT_REPORT,
            Permission.VIEW_SYSTEM_LOGS
        },
        UserRole.PENETRATION_TESTER: {
            Permission.VIEW_EXERCISE, Permission.EXECUTE_EXERCISE,
            Permission.VIEW_TARGET,
            Permission.VIEW_REPORT, Permission.GENERATE_REPORT
        },
        UserRole.VIEWER: {
            Permission.VIEW_EXERCISE, Permission.VIEW_TARGET, Permission.VIEW_REPORT
        },
        UserRole.GUEST: {
            Permission.VIEW_REPORT
        }
    }
    
    return role_permissions.get(role, set())


def get_default_role_for_user() -> UserRole:
    """Get default role for new users."""
    return UserRole.VIEWER