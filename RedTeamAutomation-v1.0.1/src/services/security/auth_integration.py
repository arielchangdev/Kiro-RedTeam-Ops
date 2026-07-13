"""
Authentication and authorization integration example.
Shows how to use JWT, Auth, and RBAC services together.
"""
from typing import Optional
from src.services.security.jwt_service import JWTService, MFAService, SessionService
from src.services.security.auth_service import AuthService
from src.services.security.rbac_service import RBACService, AuthorizationMiddleware
from src.core.interfaces.auth_models import User, LoginRequest, Permission
from src.core.config.security import SecuritySettings


class AuthenticationManager:
    """Integrated authentication and authorization manager."""
    
    def __init__(self):
        """Initialize authentication manager with all services."""
        # Initialize security settings
        self.settings = SecuritySettings()
        
        # Initialize core services
        self.jwt_service = JWTService(self.settings)
        self.mfa_service = MFAService()
        self.session_service = SessionService(self.jwt_service)
        
        # Initialize auth and RBAC services
        self.auth_service = AuthService(
            self.jwt_service,
            self.mfa_service, 
            self.session_service,
            self.settings
        )
        self.rbac_service = RBACService()
        
        # Initialize middleware
        self.auth_middleware = AuthorizationMiddleware(self.rbac_service)
    
    async def authenticate_and_authorize(
        self,
        login_request: LoginRequest,
        required_permission: Optional[Permission] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None
    ) -> dict:
        """
        Complete authentication and authorization flow.
        
        Args:
            login_request: User login credentials
            required_permission: Optional permission to check
            ip_address: Client IP address
            user_agent: Client user agent
            
        Returns:
            dict: Authentication result with tokens and permissions
        """
        try:
            # Step 1: Authenticate user
            login_response = await self.auth_service.authenticate_user(
                login_request, ip_address, user_agent
            )
            
            # Step 2: Check authorization if required
            if required_permission:
                has_permission = self.rbac_service.check_permission(
                    login_response.user, required_permission
                )
                if not has_permission:
                    return {
                        "success": False,
                        "error": f"Permission {required_permission.value} required",
                        "error_code": "INSUFFICIENT_PERMISSIONS"
                    }
            
            # Step 3: Get user capabilities
            capabilities = self.rbac_service.get_role_capabilities(
                login_response.user.role
            )
            
            return {
                "success": True,
                "access_token": login_response.access_token,
                "refresh_token": login_response.refresh_token,
                "expires_in": login_response.expires_in,
                "user": {
                    "id": login_response.user.id,
                    "username": login_response.user.username,
                    "email": login_response.user.email,
                    "full_name": login_response.user.full_name,
                    "role": login_response.user.role,
                    "is_verified": login_response.user.is_verified,
                    "mfa_enabled": login_response.user.mfa_enabled
                },
                "capabilities": capabilities,
                "requires_mfa": login_response.requires_mfa
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "error_code": "AUTHENTICATION_FAILED"
            }
    
    def verify_token_and_permissions(
        self, 
        token: str, 
        required_permission: Optional[Permission] = None
    ) -> dict:
        """
        Verify JWT token and check permissions.
        
        Args:
            token: JWT access token
            required_permission: Optional permission to check
            
        Returns:
            dict: Verification result with user info and permissions
        """
        try:
            # Step 1: Verify JWT token
            payload = self.jwt_service.verify_token(token)
            if not payload:
                return {
                    "success": False,
                    "error": "Invalid or expired token",
                    "error_code": "INVALID_TOKEN"
                }
            
            # Step 2: Get user from payload
            user = self.auth_service.users.get(payload.sub)
            if not user or not user.can_login():
                return {
                    "success": False,
                    "error": "User not found or inactive",
                    "error_code": "USER_INACTIVE"
                }
            
            # Step 3: Check permission if required
            if required_permission:
                has_permission = self.rbac_service.check_permission(
                    user, required_permission
                )
                if not has_permission:
                    return {
                        "success": False,
                        "error": f"Permission {required_permission.value} required",
                        "error_code": "INSUFFICIENT_PERMISSIONS"
                    }
            
            return {
                "success": True,
                "user": user,
                "permissions": list(payload.permissions),
                "token_valid": True
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "error_code": "TOKEN_VERIFICATION_FAILED"
            }
    
    def check_resource_access(
        self,
        user: User,
        resource_type: str,
        action: str,
        resource_id: Optional[str] = None
    ) -> dict:
        """
        Check if user can access specific resource.
        
        Args:
            user: User object
            resource_type: Type of resource (exercise, target, etc.)
            action: Action to perform (create, read, update, delete)
            resource_id: Optional resource ID
            
        Returns:
            dict: Access check result
        """
        try:
            can_access = self.rbac_service.check_resource_access(
                user, resource_type, action, resource_id
            )
            
            return {
                "success": True,
                "can_access": can_access,
                "resource_type": resource_type,
                "action": action,
                "user_role": user.role
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "error_code": "ACCESS_CHECK_FAILED"
            }
    
    async def create_secure_session(
        self,
        user: User,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        remember_me: bool = False
    ) -> dict:
        """
        Create secure session with proper logging.
        
        Args:
            user: User object
            ip_address: Client IP address
            user_agent: Client user agent
            remember_me: Whether to create long-lived session
            
        Returns:
            dict: Session creation result
        """
        try:
            # Create session
            session_data = self.session_service.create_session(
                user, ip_address, user_agent, remember_me
            )
            
            # Log session creation
            await self.auth_service._log_audit_event(
                user_id=user.id,
                action="session_created",
                resource_type="session",
                resource_id=session_data["session_id"],
                ip_address=ip_address,
                user_agent=user_agent,
                details={
                    "remember_me": remember_me,
                    "session_duration": "long" if remember_me else "standard"
                }
            )
            
            return {
                "success": True,
                "session_id": session_data["session_id"],
                "access_token": session_data["access_token"],
                "refresh_token": session_data["refresh_token"],
                "expires_in": session_data["expires_in"]
            }
            
        except Exception as e:
            return {
                "success": False,
                "error": str(e),
                "error_code": "SESSION_CREATION_FAILED"
            }
    
    def get_user_permissions_summary(self, user: User) -> dict:
        """
        Get comprehensive permissions summary for user.
        
        Args:
            user: User object
            
        Returns:
            dict: Permissions summary
        """
        capabilities = self.rbac_service.get_role_capabilities(user.role)
        
        # Check access to different resource types
        resource_access = {}
        resources = ["exercise", "target", "report", "user", "system"]
        actions = ["create", "read", "update", "delete"]
        
        for resource in resources:
            resource_access[resource] = {}
            for action in actions:
                try:
                    can_access = self.rbac_service.check_resource_access(
                        user, resource, action
                    )
                    resource_access[resource][action] = can_access
                except:
                    resource_access[resource][action] = False
        
        return {
            "user_id": user.id,
            "username": user.username,
            "role": user.role,
            "capabilities": capabilities,
            "resource_access": resource_access,
            "account_status": {
                "is_active": user.is_active,
                "is_verified": user.is_verified,
                "mfa_enabled": user.mfa_enabled,
                "is_locked": user.is_account_locked()
            }
        }


# Example usage functions
async def example_complete_auth_flow():
    """Example of complete authentication flow."""
    auth_manager = AuthenticationManager()
    
    # Register a test user
    user = await auth_manager.auth_service.register_user(
        username="testuser",
        email="test@example.com", 
        password="SecurePassword123!",
        full_name="Test User"
    )
    user.is_verified = True  # Skip email verification for example
    
    # Login
    login_request = LoginRequest(
        username="testuser",
        password="SecurePassword123!"
    )
    
    # Authenticate with permission check
    result = await auth_manager.authenticate_and_authorize(
        login_request,
        required_permission=Permission.VIEW_EXERCISE,
        ip_address="192.168.1.100"
    )
    
    print("Authentication result:", result)
    
    if result["success"]:
        # Verify token
        token_result = auth_manager.verify_token_and_permissions(
            result["access_token"],
            Permission.CREATE_EXERCISE
        )
        print("Token verification:", token_result)
        
        # Check resource access
        access_result = auth_manager.check_resource_access(
            user, "exercise", "create"
        )
        print("Resource access:", access_result)
        
        # Get permissions summary
        permissions = auth_manager.get_user_permissions_summary(user)
        print("Permissions summary:", permissions)


if __name__ == "__main__":
    import asyncio
    asyncio.run(example_complete_auth_flow())