"""
Unit tests for authentication service.
Tests user authentication, registration, and account management functionality.
"""
import pytest
from datetime import datetime, timedelta
from src.services.security.auth_service import (
    AuthService, AuthenticationError, AccountLockedException, MFARequiredException
)
from src.services.security.jwt_service import JWTService, MFAService, SessionService
from src.core.interfaces.auth_models import (
    User, UserRole, LoginRequest, PasswordChangeRequest, 
    MFASetupRequest, MFAMethod
)
from src.core.config.security import SecuritySettings


@pytest.fixture
def security_settings():
    """Create security settings for testing."""
    return SecuritySettings(
        SECRET_KEY="test-secret-key-for-testing-only",
        ACCESS_TOKEN_EXPIRE_MINUTES=15,
        REFRESH_TOKEN_EXPIRE_DAYS=7,
        MAX_LOGIN_ATTEMPTS=3,
        ACCOUNT_LOCKOUT_DURATION_MINUTES=30
    )


@pytest.fixture
def jwt_service(security_settings):
    """Create JWT service instance."""
    return JWTService(security_settings)


@pytest.fixture
def mfa_service():
    """Create MFA service instance."""
    return MFAService()


@pytest.fixture
def session_service(jwt_service):
    """Create session service instance."""
    return SessionService(jwt_service)


@pytest.fixture
def auth_service(jwt_service, mfa_service, session_service, security_settings):
    """Create authentication service instance."""
    return AuthService(jwt_service, mfa_service, session_service, security_settings)


@pytest.fixture
def test_user_data():
    """Test user registration data."""
    return {
        "username": "testuser",
        "email": "test@example.com",
        "password": "TestPassword123!",
        "full_name": "Test User"
    }


class TestAuthService:
    """Test authentication service functionality."""
    
    @pytest.mark.asyncio
    async def test_register_user_success(self, auth_service, test_user_data):
        """Test successful user registration."""
        user = await auth_service.register_user(**test_user_data)
        
        assert user.username == test_user_data["username"]
        assert user.email == test_user_data["email"]
        assert user.full_name == test_user_data["full_name"]
        assert user.is_active is True
        assert user.is_verified is False  # Should require email verification
        assert user.password_hash != test_user_data["password"]  # Should be hashed
    
    @pytest.mark.asyncio
    async def test_register_user_duplicate_username(self, auth_service, test_user_data):
        """Test registration with duplicate username."""
        # Register first user
        await auth_service.register_user(**test_user_data)
        
        # Try to register with same username
        with pytest.raises(AuthenticationError, match="Username already exists"):
            await auth_service.register_user(**test_user_data)
    
    @pytest.mark.asyncio
    async def test_register_user_duplicate_email(self, auth_service, test_user_data):
        """Test registration with duplicate email."""
        # Register first user
        await auth_service.register_user(**test_user_data)
        
        # Try to register with same email but different username
        test_user_data["username"] = "different_user"
        with pytest.raises(AuthenticationError, match="Email already exists"):
            await auth_service.register_user(**test_user_data)
    
    @pytest.mark.asyncio
    async def test_authenticate_user_success(self, auth_service, test_user_data):
        """Test successful user authentication."""
        # Register user first
        user = await auth_service.register_user(**test_user_data)
        user.is_verified = True  # Mark as verified for login
        
        # Authenticate
        login_request = LoginRequest(
            username=test_user_data["username"],
            password=test_user_data["password"]
        )
        
        response = await auth_service.authenticate_user(login_request)
        
        assert response.access_token is not None
        assert response.refresh_token is not None
        assert response.user.id == user.id
        assert response.requires_mfa is False
    
    @pytest.mark.asyncio
    async def test_authenticate_user_invalid_credentials(self, auth_service, test_user_data):
        """Test authentication with invalid credentials."""
        # Register user first
        await auth_service.register_user(**test_user_data)
        
        # Try to authenticate with wrong password
        login_request = LoginRequest(
            username=test_user_data["username"],
            password="wrong_password"
        )
        
        with pytest.raises(AuthenticationError, match="Invalid credentials"):
            await auth_service.authenticate_user(login_request)
    
    @pytest.mark.asyncio
    async def test_authenticate_user_not_found(self, auth_service):
        """Test authentication with non-existent user."""
        login_request = LoginRequest(
            username="nonexistent",
            password="password"
        )
        
        with pytest.raises(AuthenticationError, match="Invalid credentials"):
            await auth_service.authenticate_user(login_request)
    
    @pytest.mark.asyncio
    async def test_authenticate_user_account_locked(self, auth_service, test_user_data):
        """Test authentication with locked account."""
        # Register user
        user = await auth_service.register_user(**test_user_data)
        user.is_verified = True
        
        # Lock the account
        user.locked_until = datetime.now() + timedelta(minutes=30)
        
        login_request = LoginRequest(
            username=test_user_data["username"],
            password=test_user_data["password"]
        )
        
        with pytest.raises(AccountLockedException, match="Account is locked"):
            await auth_service.authenticate_user(login_request)
    
    @pytest.mark.asyncio
    async def test_authenticate_user_inactive_account(self, auth_service, test_user_data):
        """Test authentication with inactive account."""
        # Register user
        user = await auth_service.register_user(**test_user_data)
        user.is_active = False
        
        login_request = LoginRequest(
            username=test_user_data["username"],
            password=test_user_data["password"]
        )
        
        with pytest.raises(AuthenticationError, match="Account is not active"):
            await auth_service.authenticate_user(login_request)
    
    @pytest.mark.asyncio
    async def test_authenticate_user_mfa_required(self, auth_service, test_user_data):
        """Test authentication when MFA is required."""
        # Register user
        user = await auth_service.register_user(**test_user_data)
        user.is_verified = True
        user.mfa_enabled = True
        
        login_request = LoginRequest(
            username=test_user_data["username"],
            password=test_user_data["password"]
        )
        
        with pytest.raises(MFARequiredException, match="MFA verification required"):
            await auth_service.authenticate_user(login_request)
    
    @pytest.mark.asyncio
    async def test_account_lockout_after_failed_attempts(self, auth_service, test_user_data):
        """Test account lockout after multiple failed login attempts."""
        # Register user
        user = await auth_service.register_user(**test_user_data)
        user.is_verified = True
        
        login_request = LoginRequest(
            username=test_user_data["username"],
            password="wrong_password"
        )
        
        # Make failed attempts up to the limit
        for i in range(auth_service.settings.MAX_LOGIN_ATTEMPTS):
            with pytest.raises(AuthenticationError):
                await auth_service.authenticate_user(login_request)
        
        # Next attempt should result in account locked error
        with pytest.raises(AccountLockedException):
            await auth_service.authenticate_user(login_request)
        
        # Verify account is locked
        assert user.is_account_locked() is True
    
    @pytest.mark.asyncio
    async def test_refresh_token_success(self, auth_service, test_user_data):
        """Test successful token refresh."""
        # Register and authenticate user
        user = await auth_service.register_user(**test_user_data)
        user.is_verified = True
        
        login_request = LoginRequest(
            username=test_user_data["username"],
            password=test_user_data["password"]
        )
        
        response = await auth_service.authenticate_user(login_request)
        
        # Refresh token
        refresh_response = await auth_service.refresh_token(response.refresh_token)
        
        assert "access_token" in refresh_response
        assert "expires_in" in refresh_response
        assert refresh_response["access_token"] != response.access_token
    
    @pytest.mark.asyncio
    async def test_refresh_token_invalid(self, auth_service):
        """Test token refresh with invalid token."""
        with pytest.raises(AuthenticationError, match="Invalid refresh token"):
            await auth_service.refresh_token("invalid_token")
    
    @pytest.mark.asyncio
    async def test_change_password_success(self, auth_service, test_user_data):
        """Test successful password change."""
        # Register user
        user = await auth_service.register_user(**test_user_data)
        
        password_request = PasswordChangeRequest(
            current_password=test_user_data["password"],
            new_password="NewPassword123!",
            confirm_password="NewPassword123!"
        )
        
        success = await auth_service.change_password(user.id, password_request)
        assert success is True
        
        # Verify old password no longer works
        assert auth_service.jwt_service.verify_password(
            test_user_data["password"], user.password_hash
        ) is False
        
        # Verify new password works
        assert auth_service.jwt_service.verify_password(
            "NewPassword123!", user.password_hash
        ) is True
    
    @pytest.mark.asyncio
    async def test_change_password_wrong_current(self, auth_service, test_user_data):
        """Test password change with wrong current password."""
        # Register user
        user = await auth_service.register_user(**test_user_data)
        
        password_request = PasswordChangeRequest(
            current_password="wrong_password",
            new_password="NewPassword123!",
            confirm_password="NewPassword123!"
        )
        
        with pytest.raises(AuthenticationError, match="Current password is incorrect"):
            await auth_service.change_password(user.id, password_request)
    
    @pytest.mark.asyncio
    async def test_setup_mfa_totp(self, auth_service, test_user_data):
        """Test MFA setup with TOTP."""
        # Register user
        user = await auth_service.register_user(**test_user_data)
        
        mfa_request = MFASetupRequest(method=MFAMethod.TOTP)
        
        response = await auth_service.setup_mfa(user.id, mfa_request)
        
        assert response["method"] == MFAMethod.TOTP.value
        assert "secret" in response
        assert "qr_code_url" in response
        assert len(response["secret"]) == 32  # Base32 secret
    
    @pytest.mark.asyncio
    async def test_verify_mfa_setup_totp(self, auth_service, test_user_data):
        """Test MFA setup verification with TOTP."""
        # Register user and setup MFA
        user = await auth_service.register_user(**test_user_data)
        
        mfa_request = MFASetupRequest(method=MFAMethod.TOTP)
        setup_response = await auth_service.setup_mfa(user.id, mfa_request)
        
        # For testing, we'll use a mock verification code
        # In real implementation, this would be generated by TOTP app
        verification_code = "123456"  # Mock code
        
        # Mock the TOTP verification to return True for testing
        auth_service.mfa_service.verify_totp_code = lambda secret, code: code == "123456"
        
        response = await auth_service.verify_mfa_setup(
            user.id, verification_code, MFAMethod.TOTP
        )
        
        assert response["enabled"] is True
        assert "backup_codes" in response
        assert len(response["backup_codes"]) == 10
        assert user.mfa_enabled is True
    
    @pytest.mark.asyncio
    async def test_disable_mfa(self, auth_service, test_user_data):
        """Test MFA disable."""
        # Register user and enable MFA
        user = await auth_service.register_user(**test_user_data)
        user.mfa_enabled = True
        user.mfa_methods = [MFAMethod.TOTP]
        user.mfa_secret = "test_secret"
        
        success = await auth_service.disable_mfa(user.id, test_user_data["password"])
        
        assert success is True
        assert user.mfa_enabled is False
        assert user.mfa_methods == []
        assert user.mfa_secret is None
    
    @pytest.mark.asyncio
    async def test_get_user_by_id(self, auth_service, test_user_data):
        """Test getting user by ID."""
        # Register user
        user = await auth_service.register_user(**test_user_data)
        
        # Get user by ID
        retrieved_user = await auth_service.get_user_by_id(user.id)
        
        assert retrieved_user is not None
        assert retrieved_user.id == user.id
        assert retrieved_user.username == user.username
    
    @pytest.mark.asyncio
    async def test_get_user_by_id_not_found(self, auth_service):
        """Test getting non-existent user by ID."""
        retrieved_user = await auth_service.get_user_by_id("non-existent-id")
        assert retrieved_user is None
    
    @pytest.mark.asyncio
    async def test_update_user_profile(self, auth_service, test_user_data):
        """Test updating user profile."""
        # Register user
        user = await auth_service.register_user(**test_user_data)
        
        updates = {
            "full_name": "Updated Name",
            "email": "updated@example.com"
        }
        
        updated_user = await auth_service.update_user_profile(user.id, updates)
        
        assert updated_user.full_name == "Updated Name"
        assert updated_user.email == "updated@example.com"
    
    @pytest.mark.asyncio
    async def test_logout_user(self, auth_service, test_user_data):
        """Test user logout."""
        # Register and authenticate user
        user = await auth_service.register_user(**test_user_data)
        user.is_verified = True
        
        login_request = LoginRequest(
            username=test_user_data["username"],
            password=test_user_data["password"]
        )
        
        response = await auth_service.authenticate_user(login_request)
        
        # Extract session ID from session service (in real implementation, this would be tracked)
        user_sessions = auth_service.session_service.get_user_sessions(user.id)
        session_id = user_sessions[0]["session_id"] if user_sessions else "test-session"
        
        # Logout
        success = await auth_service.logout_user(session_id, user.id)
        assert success is True
    
    @pytest.mark.asyncio
    async def test_audit_logs(self, auth_service, test_user_data):
        """Test audit log creation and retrieval."""
        # Register user (this should create audit logs)
        user = await auth_service.register_user(**test_user_data)
        
        # Get audit logs
        logs = await auth_service.get_audit_logs(user_id=user.id)
        
        assert len(logs) > 0
        assert any(log.action == "user_registered" for log in logs)
        
        # Test filtering by action
        register_logs = await auth_service.get_audit_logs(action="user_registered")
        assert len(register_logs) > 0
        assert all(log.action == "user_registered" for log in register_logs)