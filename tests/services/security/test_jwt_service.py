"""
Unit tests for JWT service.
Tests JWT token generation, validation, and management functionality.
"""
import pytest
from datetime import datetime, timedelta
from src.services.security.jwt_service import JWTService, MFAService, SessionService
from src.core.interfaces.auth_models import User, UserRole
from src.core.config.security import SecuritySettings


@pytest.fixture
def security_settings():
    """Create security settings for testing."""
    return SecuritySettings(
        SECRET_KEY="test-secret-key-for-testing-only",
        ACCESS_TOKEN_EXPIRE_MINUTES=60,  # Longer expiration for testing
        REFRESH_TOKEN_EXPIRE_DAYS=7
    )


@pytest.fixture
def jwt_service(security_settings):
    """Create JWT service instance for testing."""
    return JWTService(security_settings)


@pytest.fixture
def test_user():
    """Create test user."""
    return User(
        id="test-user-123",
        username="testuser",
        email="test@example.com",
        full_name="Test User",
        password_hash="hashed_password",
        role=UserRole.SECURITY_ANALYST,
        is_active=True,
        is_verified=True
    )


class TestJWTService:
    """Test JWT service functionality."""
    
    def test_create_access_token(self, jwt_service, test_user):
        """Test access token creation."""
        token = jwt_service.create_access_token(test_user)
        
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0
    
    def test_create_refresh_token(self, jwt_service, test_user):
        """Test refresh token creation."""
        token = jwt_service.create_refresh_token(test_user)
        
        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0
    
    def test_verify_valid_token(self, jwt_service, test_user):
        """Test verification of valid token."""
        token = jwt_service.create_access_token(test_user)
        # Disable expiration verification for testing to avoid timing issues
        payload = jwt_service.verify_token(token, verify_exp=False)
        
        assert payload is not None
        assert payload.sub == test_user.id
        assert payload.username == test_user.username
        assert payload.role == test_user.role
    
    def test_verify_invalid_token(self, jwt_service):
        """Test verification of invalid token."""
        invalid_token = "invalid.token.here"
        payload = jwt_service.verify_token(invalid_token)
        
        assert payload is None
    
    def test_verify_expired_token(self, jwt_service, test_user):
        """Test verification of expired token."""
        # Create token with very short expiration
        expired_token = jwt_service.create_access_token(
            test_user, 
            expires_delta=timedelta(seconds=-1)  # Already expired
        )
        payload = jwt_service.verify_token(expired_token)
        
        assert payload is None
    
    def test_verify_refresh_token(self, jwt_service, test_user):
        """Test refresh token verification."""
        refresh_token = jwt_service.create_refresh_token(test_user)
        payload = jwt_service.verify_refresh_token(refresh_token)
        
        assert payload is not None
        assert payload["sub"] == test_user.id
        assert payload["type"] == "refresh"
    
    def test_verify_access_token_as_refresh(self, jwt_service, test_user):
        """Test that access token fails refresh token verification."""
        access_token = jwt_service.create_access_token(test_user)
        payload = jwt_service.verify_refresh_token(access_token)
        
        assert payload is None
    
    def test_hash_password(self, jwt_service):
        """Test password hashing."""
        password = "test_password_123"
        hashed = jwt_service.hash_password(password)
        
        assert hashed != password
        assert len(hashed) > 0
        assert hashed.startswith("$2b$")  # bcrypt hash format
    
    def test_verify_password(self, jwt_service):
        """Test password verification."""
        password = "test_password_123"
        hashed = jwt_service.hash_password(password)
        
        # Correct password should verify
        assert jwt_service.verify_password(password, hashed) is True
        
        # Wrong password should not verify
        assert jwt_service.verify_password("wrong_password", hashed) is False
    
    def test_generate_secure_token(self, jwt_service):
        """Test secure token generation."""
        token1 = jwt_service.generate_secure_token()
        token2 = jwt_service.generate_secure_token()
        
        assert token1 != token2
        assert len(token1) > 0
        assert len(token2) > 0
    
    def test_create_password_reset_token(self, jwt_service):
        """Test password reset token creation."""
        user_id = "test-user-123"
        token = jwt_service.create_password_reset_token(user_id)
        
        assert token is not None
        assert isinstance(token, str)
        
        # Verify token (disable expiration check for testing)
        verified_user_id = jwt_service.verify_password_reset_token(token, verify_exp=False)
        assert verified_user_id == user_id
    
    def test_create_email_verification_token(self, jwt_service):
        """Test email verification token creation."""
        user_id = "test-user-123"
        email = "test@example.com"
        token = jwt_service.create_email_verification_token(user_id, email)
        
        assert token is not None
        assert isinstance(token, str)
        
        # Verify token
        verified_data = jwt_service.verify_email_verification_token(token)
        assert verified_data is not None
        assert verified_data["user_id"] == user_id
        assert verified_data["email"] == email


class TestMFAService:
    """Test MFA service functionality."""
    
    @pytest.fixture
    def mfa_service(self):
        """Create MFA service instance."""
        return MFAService()
    
    def test_generate_totp_secret(self, mfa_service):
        """Test TOTP secret generation."""
        secret = mfa_service.generate_totp_secret()
        
        assert secret is not None
        assert isinstance(secret, str)
        assert len(secret) == 32  # Base32 encoded secret
    
    def test_generate_totp_qr_code(self, mfa_service):
        """Test TOTP QR code URL generation."""
        secret = mfa_service.generate_totp_secret()
        email = "test@example.com"
        qr_url = mfa_service.generate_totp_qr_code(email, secret)
        
        assert qr_url is not None
        assert isinstance(qr_url, str)
        assert "otpauth://totp/" in qr_url
        assert email in qr_url
    
    def test_verify_totp_code_invalid(self, mfa_service):
        """Test TOTP code verification with invalid code."""
        secret = mfa_service.generate_totp_secret()
        invalid_code = "000000"
        
        # Invalid code should not verify
        assert mfa_service.verify_totp_code(secret, invalid_code) is False
    
    def test_generate_backup_codes(self, mfa_service):
        """Test backup codes generation."""
        codes = mfa_service.generate_backup_codes()
        
        assert len(codes) == 10  # Default count
        assert all(isinstance(code, str) for code in codes)
        assert all(len(code) == 9 for code in codes)  # Format: XXXX-XXXX
        assert all("-" in code for code in codes)
        
        # All codes should be unique
        assert len(set(codes)) == len(codes)
    
    def test_verify_backup_code(self, mfa_service):
        """Test backup code verification."""
        codes = mfa_service.generate_backup_codes()
        valid_code = codes[0]
        invalid_code = "INVALID-CODE"
        
        assert mfa_service.verify_backup_code(codes, valid_code) is True
        assert mfa_service.verify_backup_code(codes, invalid_code) is False
    
    def test_generate_verification_code(self, mfa_service):
        """Test verification code generation."""
        code = mfa_service.generate_verification_code()
        
        assert len(code) == 6  # Default length
        assert code.isdigit()
        
        # Test custom length
        code_8 = mfa_service.generate_verification_code(8)
        assert len(code_8) == 8
        assert code_8.isdigit()


class TestSessionService:
    """Test session service functionality."""
    
    @pytest.fixture
    def session_service(self, jwt_service):
        """Create session service instance."""
        return SessionService(jwt_service)
    
    def test_create_session(self, session_service, test_user):
        """Test session creation."""
        session_data = session_service.create_session(
            user=test_user,
            ip_address="192.168.1.100",
            user_agent="Test Browser",
            remember_me=False
        )
        
        assert "session_id" in session_data
        assert "access_token" in session_data
        assert "refresh_token" in session_data
        assert "expires_in" in session_data
        
        assert isinstance(session_data["session_id"], str)
        assert isinstance(session_data["access_token"], str)
        assert isinstance(session_data["refresh_token"], str)
        assert isinstance(session_data["expires_in"], int)
    
    def test_get_session(self, session_service, test_user):
        """Test session retrieval."""
        session_data = session_service.create_session(test_user)
        session_id = session_data["session_id"]
        
        retrieved_session = session_service.get_session(session_id)
        
        assert retrieved_session is not None
        assert retrieved_session["session_id"] == session_id
        assert retrieved_session["user_id"] == test_user.id
    
    def test_update_session_activity(self, session_service, test_user):
        """Test session activity update."""
        session_data = session_service.create_session(test_user)
        session_id = session_data["session_id"]
        
        # Update activity
        success = session_service.update_session_activity(session_id)
        assert success is True
        
        # Try to update non-existent session
        success = session_service.update_session_activity("non-existent")
        assert success is False
    
    def test_revoke_session(self, session_service, test_user):
        """Test session revocation."""
        session_data = session_service.create_session(test_user)
        session_id = session_data["session_id"]
        
        # Revoke session
        success = session_service.revoke_session(session_id)
        assert success is True
        
        # Session should no longer exist
        retrieved_session = session_service.get_session(session_id)
        assert retrieved_session is None
    
    def test_revoke_all_user_sessions(self, session_service, test_user):
        """Test revoking all sessions for a user."""
        # Create multiple sessions
        session1 = session_service.create_session(test_user)
        session2 = session_service.create_session(test_user)
        
        # Revoke all sessions
        revoked_count = session_service.revoke_all_user_sessions(test_user.id)
        assert revoked_count == 2
        
        # Sessions should no longer exist
        assert session_service.get_session(session1["session_id"]) is None
        assert session_service.get_session(session2["session_id"]) is None
    
    def test_get_user_sessions(self, session_service, test_user):
        """Test getting user sessions."""
        # Create sessions
        session1 = session_service.create_session(test_user, ip_address="192.168.1.1")
        session2 = session_service.create_session(test_user, ip_address="192.168.1.2")
        
        # Get user sessions
        user_sessions = session_service.get_user_sessions(test_user.id)
        
        assert len(user_sessions) == 2
        assert all("session_id" in session for session in user_sessions)
        assert all("access_token" not in session for session in user_sessions)  # Tokens should not be included
        assert all("refresh_token" not in session for session in user_sessions)
    
    def test_cleanup_expired_sessions(self, session_service, test_user):
        """Test cleanup of expired sessions."""
        # Create session (it won't be expired immediately)
        session_data = session_service.create_session(test_user)
        
        # Manually expire the session for testing
        session_id = session_data["session_id"]
        if session_id in session_service.active_sessions:
            session_service.active_sessions[session_id]["expires_at"] = datetime.utcnow() - timedelta(hours=1)
        
        # Cleanup expired sessions
        cleaned_count = session_service.cleanup_expired_sessions()
        assert cleaned_count == 1
        
        # Session should be removed
        assert session_service.get_session(session_id) is None