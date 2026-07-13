"""
Authentication service for user login, registration, and account management.
Handles user authentication, MFA, password management, and account security.
"""
import uuid
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List, Tuple
from src.core.interfaces.auth_models import (
    User, UserRole, LoginRequest, LoginResponse, PasswordChangeRequest,
    MFASetupRequest, MFAVerificationRequest, MFAMethod, AuditLog,
    get_default_role_for_user
)
from src.services.security.jwt_service import JWTService, MFAService, SessionService
from src.core.config.security import SecuritySettings


class AuthenticationError(Exception):
    """Authentication related errors."""
    pass


class AuthorizationError(Exception):
    """Authorization related errors."""
    pass


class AccountLockedException(AuthenticationError):
    """Account is locked due to too many failed attempts."""
    pass


class MFARequiredException(AuthenticationError):
    """MFA verification is required."""
    pass


class AuthService:
    """Authentication service for user management."""
    
    def __init__(
        self, 
        jwt_service: JWTService,
        mfa_service: MFAService,
        session_service: SessionService,
        settings: SecuritySettings
    ):
        """Initialize authentication service."""
        self.jwt_service = jwt_service
        self.mfa_service = mfa_service
        self.session_service = session_service
        self.settings = settings
        
        # In a real implementation, these would be repositories
        self.users: Dict[str, User] = {}
        self.audit_logs: List[AuditLog] = []
    
    async def register_user(
        self,
        username: str,
        email: str,
        password: str,
        full_name: str,
        role: Optional[UserRole] = None,
        created_by: Optional[str] = None
    ) -> User:
        """Register a new user."""
        # Check if username or email already exists
        if self._get_user_by_username(username):
            raise AuthenticationError("Username already exists")
        
        if self._get_user_by_email(email):
            raise AuthenticationError("Email already exists")
        
        # Validate password strength
        self._validate_password_strength(password)
        
        # Create user
        user_id = str(uuid.uuid4())
        user = User(
            id=user_id,
            username=username,
            email=email,
            full_name=full_name,
            password_hash=self.jwt_service.hash_password(password),
            role=role or get_default_role_for_user(),
            is_active=True,
            is_verified=False,  # Require email verification
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        # Store user
        self.users[user_id] = user
        
        # Log registration
        await self._log_audit_event(
            user_id=created_by,
            action="user_registered",
            resource_type="user",
            resource_id=user_id,
            details={
                "username": username,
                "email": email,
                "role": user.role
            }
        )
        
        return user
    
    async def authenticate_user(
        self,
        login_request: LoginRequest,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> LoginResponse:
        """Authenticate user and create session."""
        # Get user by username or email
        user = (self._get_user_by_username(login_request.username) or 
                self._get_user_by_email(login_request.username))
        
        if not user:
            await self._log_audit_event(
                action="login_failed",
                resource_type="user",
                details={"username": login_request.username, "reason": "user_not_found"},
                ip_address=ip_address,
                user_agent=user_agent,
                success=False
            )
            raise AuthenticationError("Invalid credentials")
        
        # Check if account is locked
        if user.is_account_locked():
            await self._log_audit_event(
                user_id=user.id,
                action="login_failed",
                resource_type="user",
                resource_id=user.id,
                details={"reason": "account_locked"},
                ip_address=ip_address,
                user_agent=user_agent,
                success=False
            )
            raise AccountLockedException("Account is locked")
        
        # Check if account is active
        if not user.can_login():
            await self._log_audit_event(
                user_id=user.id,
                action="login_failed",
                resource_type="user",
                resource_id=user.id,
                details={"reason": "account_inactive"},
                ip_address=ip_address,
                user_agent=user_agent,
                success=False
            )
            raise AuthenticationError("Account is not active")
        
        # Verify password
        if not self.jwt_service.verify_password(login_request.password, user.password_hash):
            # Increment failed login attempts
            user.login_attempts += 1
            
            # Lock account if too many failed attempts
            if user.login_attempts >= self.settings.MAX_LOGIN_ATTEMPTS:
                user.locked_until = datetime.now() + timedelta(
                    minutes=self.settings.ACCOUNT_LOCKOUT_DURATION_MINUTES
                )
                await self._log_audit_event(
                    user_id=user.id,
                    action="account_locked",
                    resource_type="user",
                    resource_id=user.id,
                    details={"reason": "too_many_failed_attempts"},
                    ip_address=ip_address,
                    user_agent=user_agent
                )
            
            await self._log_audit_event(
                user_id=user.id,
                action="login_failed",
                resource_type="user",
                resource_id=user.id,
                details={"reason": "invalid_password", "attempts": user.login_attempts},
                ip_address=ip_address,
                user_agent=user_agent,
                success=False
            )
            raise AuthenticationError("Invalid credentials")
        
        # Check if MFA is required
        if user.mfa_enabled and not login_request.mfa_code:
            await self._log_audit_event(
                user_id=user.id,
                action="mfa_required",
                resource_type="user",
                resource_id=user.id,
                ip_address=ip_address,
                user_agent=user_agent
            )
            raise MFARequiredException("MFA verification required")
        
        # Verify MFA if provided
        if user.mfa_enabled and login_request.mfa_code:
            if not await self._verify_mfa_code(user, login_request.mfa_code):
                await self._log_audit_event(
                    user_id=user.id,
                    action="login_failed",
                    resource_type="user",
                    resource_id=user.id,
                    details={"reason": "invalid_mfa_code"},
                    ip_address=ip_address,
                    user_agent=user_agent,
                    success=False
                )
                raise AuthenticationError("Invalid MFA code")
        
        # Reset failed login attempts on successful authentication
        user.login_attempts = 0
        user.locked_until = None
        user.last_login = datetime.now()
        
        # Create session
        session_data = self.session_service.create_session(
            user=user,
            ip_address=ip_address,
            user_agent=user_agent,
            remember_me=login_request.remember_me
        )
        
        # Log successful login
        await self._log_audit_event(
            user_id=user.id,
            action="login_success",
            resource_type="user",
            resource_id=user.id,
            details={"session_id": session_data["session_id"]},
            ip_address=ip_address,
            user_agent=user_agent
        )
        
        return LoginResponse(
            access_token=session_data["access_token"],
            refresh_token=session_data["refresh_token"],
            token_type="bearer",
            expires_in=session_data["expires_in"],
            user=user,
            requires_mfa=False
        )
    
    async def refresh_token(self, refresh_token: str) -> Dict[str, Any]:
        """Refresh access token using refresh token."""
        # Verify refresh token
        payload = self.jwt_service.verify_refresh_token(refresh_token)
        if not payload:
            raise AuthenticationError("Invalid refresh token")
        
        # Get user
        user = self.users.get(payload["sub"])
        if not user or not user.can_login():
            raise AuthenticationError("User not found or inactive")
        
        # Create new access token
        access_token = self.jwt_service.create_access_token(user)
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": self.settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
        }
    
    async def logout_user(self, session_id: str, user_id: str) -> bool:
        """Logout user and revoke session."""
        success = self.session_service.revoke_session(session_id)
        
        if success:
            await self._log_audit_event(
                user_id=user_id,
                action="logout",
                resource_type="user",
                resource_id=user_id,
                details={"session_id": session_id}
            )
        
        return success
    
    async def change_password(
        self,
        user_id: str,
        password_request: PasswordChangeRequest
    ) -> bool:
        """Change user password."""
        user = self.users.get(user_id)
        if not user:
            raise AuthenticationError("User not found")
        
        # Verify current password
        if not self.jwt_service.verify_password(
            password_request.current_password, 
            user.password_hash
        ):
            await self._log_audit_event(
                user_id=user_id,
                action="password_change_failed",
                resource_type="user",
                resource_id=user_id,
                details={"reason": "invalid_current_password"},
                success=False
            )
            raise AuthenticationError("Current password is incorrect")
        
        # Validate new password
        if not password_request.validate_passwords_match():
            raise AuthenticationError("New passwords do not match")
        
        self._validate_password_strength(password_request.new_password)
        
        # Update password
        user.password_hash = self.jwt_service.hash_password(password_request.new_password)
        user.password_changed_at = datetime.now()
        user.updated_at = datetime.now()
        
        # Revoke all existing sessions to force re-login
        self.session_service.revoke_all_user_sessions(user_id)
        
        await self._log_audit_event(
            user_id=user_id,
            action="password_changed",
            resource_type="user",
            resource_id=user_id
        )
        
        return True
    
    async def setup_mfa(
        self,
        user_id: str,
        mfa_request: MFASetupRequest
    ) -> Dict[str, Any]:
        """Setup MFA for user."""
        user = self.users.get(user_id)
        if not user:
            raise AuthenticationError("User not found")
        
        if mfa_request.method == MFAMethod.TOTP:
            # Generate TOTP secret
            secret = self.mfa_service.generate_totp_secret()
            qr_code_url = self.mfa_service.generate_totp_qr_code(user.email, secret)
            
            # Store secret (temporarily until verified)
            user.mfa_secret = secret
            
            await self._log_audit_event(
                user_id=user_id,
                action="mfa_setup_initiated",
                resource_type="user",
                resource_id=user_id,
                details={"method": mfa_request.method.value}
            )
            
            return {
                "method": mfa_request.method.value,
                "secret": secret,
                "qr_code_url": qr_code_url,
                "backup_codes": []  # Will be generated after verification
            }
        
        elif mfa_request.method == MFAMethod.SMS:
            # Store phone number and send verification code
            verification_code = self.mfa_service.generate_verification_code()
            
            # In real implementation, store verification code temporarily
            # and send SMS
            self.mfa_service.send_sms_code(mfa_request.phone_number, verification_code)
            
            return {
                "method": mfa_request.method.value,
                "message": "Verification code sent to your phone"
            }
        
        else:
            raise AuthenticationError("Unsupported MFA method")
    
    async def verify_mfa_setup(
        self,
        user_id: str,
        verification_code: str,
        method: MFAMethod
    ) -> Dict[str, Any]:
        """Verify MFA setup and enable MFA."""
        user = self.users.get(user_id)
        if not user:
            raise AuthenticationError("User not found")
        
        if method == MFAMethod.TOTP:
            if not user.mfa_secret:
                raise AuthenticationError("MFA setup not initiated")
            
            # Verify TOTP code
            if not self.mfa_service.verify_totp_code(user.mfa_secret, verification_code):
                raise AuthenticationError("Invalid verification code")
            
            # Enable MFA and generate backup codes
            user.mfa_enabled = True
            user.mfa_methods = [MFAMethod.TOTP]
            user.backup_codes = self.mfa_service.generate_backup_codes()
            
            await self._log_audit_event(
                user_id=user_id,
                action="mfa_enabled",
                resource_type="user",
                resource_id=user_id,
                details={"method": method.value}
            )
            
            return {
                "enabled": True,
                "backup_codes": user.backup_codes
            }
        
        else:
            raise AuthenticationError("Unsupported MFA method")
    
    async def disable_mfa(self, user_id: str, password: str) -> bool:
        """Disable MFA for user."""
        user = self.users.get(user_id)
        if not user:
            raise AuthenticationError("User not found")
        
        # Verify password
        if not self.jwt_service.verify_password(password, user.password_hash):
            raise AuthenticationError("Invalid password")
        
        # Disable MFA
        user.mfa_enabled = False
        user.mfa_methods = []
        user.mfa_secret = None
        user.backup_codes = []
        
        await self._log_audit_event(
            user_id=user_id,
            action="mfa_disabled",
            resource_type="user",
            resource_id=user_id
        )
        
        return True
    
    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID."""
        return self.users.get(user_id)
    
    async def update_user_profile(
        self,
        user_id: str,
        updates: Dict[str, Any],
        updated_by: Optional[str] = None
    ) -> User:
        """Update user profile."""
        user = self.users.get(user_id)
        if not user:
            raise AuthenticationError("User not found")
        
        # Update allowed fields
        allowed_fields = ["full_name", "email"]
        for field, value in updates.items():
            if field in allowed_fields and hasattr(user, field):
                setattr(user, field, value)
        
        user.updated_at = datetime.now()
        
        await self._log_audit_event(
            user_id=updated_by or user_id,
            action="user_profile_updated",
            resource_type="user",
            resource_id=user_id,
            details={"updated_fields": list(updates.keys())}
        )
        
        return user
    
    def _get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        for user in self.users.values():
            if user.username == username:
                return user
        return None
    
    def _get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        for user in self.users.values():
            if user.email == email:
                return user
        return None
    
    def _validate_password_strength(self, password: str) -> None:
        """Validate password strength."""
        if len(password) < 8:
            raise AuthenticationError("Password must be at least 8 characters long")
        
        # Additional password strength checks would go here
        # For now, we'll use the validation from PasswordChangeRequest model
    
    async def _verify_mfa_code(self, user: User, code: str) -> bool:
        """Verify MFA code for user."""
        if MFAMethod.TOTP in user.mfa_methods and user.mfa_secret:
            if self.mfa_service.verify_totp_code(user.mfa_secret, code):
                return True
        
        # Check backup codes
        if self.mfa_service.verify_backup_code(user.backup_codes, code):
            # Remove used backup code
            user.backup_codes = [c for c in user.backup_codes if c.upper() != code.upper()]
            return True
        
        return False
    
    async def _log_audit_event(
        self,
        action: str,
        resource_type: str,
        user_id: Optional[str] = None,
        resource_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        success: bool = True,
        error_message: Optional[str] = None
    ) -> None:
        """Log audit event."""
        audit_log = AuditLog(
            id=str(uuid.uuid4()),
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            user_agent=user_agent,
            timestamp=datetime.now(),
            details=details or {},
            success=success,
            error_message=error_message
        )
        
        self.audit_logs.append(audit_log)
    
    async def get_audit_logs(
        self,
        user_id: Optional[str] = None,
        action: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 100
    ) -> List[AuditLog]:
        """Get audit logs with filtering."""
        filtered_logs = self.audit_logs
        
        if user_id:
            filtered_logs = [log for log in filtered_logs if log.user_id == user_id]
        
        if action:
            filtered_logs = [log for log in filtered_logs if log.action == action]
        
        if start_date:
            filtered_logs = [log for log in filtered_logs if log.timestamp >= start_date]
        
        if end_date:
            filtered_logs = [log for log in filtered_logs if log.timestamp <= end_date]
        
        # Sort by timestamp (newest first) and limit
        filtered_logs.sort(key=lambda x: x.timestamp, reverse=True)
        return filtered_logs[:limit]