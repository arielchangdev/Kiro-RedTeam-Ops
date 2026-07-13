"""
Unit tests for RBAC service.
Tests role-based access control functionality and authorization logic.
"""
import pytest
from src.services.security.rbac_service import (
    RBACService, AuthorizationMiddleware, require_admin, require_authenticated
)
from src.core.interfaces.auth_models import User, UserRole, Permission


@pytest.fixture
def rbac_service():
    """Create RBAC service instance."""
    return RBACService()


@pytest.fixture
def admin_user():
    """Create admin user for testing."""
    return User(
        id="admin-123",
        username="admin",
        email="admin@example.com",
        full_name="Admin User",
        password_hash="hashed_password",
        role=UserRole.ADMIN,
        is_active=True,
        is_verified=True
    )


@pytest.fixture
def security_analyst_user():
    """Create security analyst user for testing."""
    return User(
        id="analyst-123",
        username="analyst",
        email="analyst@example.com",
        full_name="Security Analyst",
        password_hash="hashed_password",
        role=UserRole.SECURITY_ANALYST,
        is_active=True,
        is_verified=True
    )


@pytest.fixture
def penetration_tester_user():
    """Create penetration tester user for testing."""
    return User(
        id="pentester-123",
        username="pentester",
        email="pentester@example.com",
        full_name="Penetration Tester",
        password_hash="hashed_password",
        role=UserRole.PENETRATION_TESTER,
        is_active=True,
        is_verified=True
    )


@pytest.fixture
def viewer_user():
    """Create viewer user for testing."""
    return User(
        id="viewer-123",
        username="viewer",
        email="viewer@example.com",
        full_name="Viewer User",
        password_hash="hashed_password",
        role=UserRole.VIEWER,
        is_active=True,
        is_verified=True
    )


@pytest.fixture
def guest_user():
    """Create guest user for testing."""
    return User(
        id="guest-123",
        username="guest",
        email="guest@example.com",
        full_name="Guest User",
        password_hash="hashed_password",
        role=UserRole.GUEST,
        is_active=True,
        is_verified=True
    )


class TestRBACService:
    """Test RBAC service functionality."""
    
    def test_admin_has_all_permissions(self, rbac_service, admin_user):
        """Test that admin has all permissions."""
        # Test various permissions
        assert rbac_service.check_permission(admin_user, Permission.CREATE_EXERCISE)
        assert rbac_service.check_permission(admin_user, Permission.DELETE_EXERCISE)
        assert rbac_service.check_permission(admin_user, Permission.CREATE_USER)
        assert rbac_service.check_permission(admin_user, Permission.MODIFY_SYSTEM_CONFIG)
        assert rbac_service.check_permission(admin_user, Permission.VIEW_AUDIT_LOGS)
    
    def test_security_analyst_permissions(self, rbac_service, security_analyst_user):
        """Test security analyst permissions."""
        # Should have exercise and target permissions
        assert rbac_service.check_permission(security_analyst_user, Permission.CREATE_EXERCISE)
        assert rbac_service.check_permission(security_analyst_user, Permission.EXECUTE_EXERCISE)
        assert rbac_service.check_permission(security_analyst_user, Permission.CREATE_TARGET)
        assert rbac_service.check_permission(security_analyst_user, Permission.GENERATE_REPORT)
        
        # Should not have user management or system config permissions
        assert not rbac_service.check_permission(security_analyst_user, Permission.CREATE_USER)
        assert not rbac_service.check_permission(security_analyst_user, Permission.MODIFY_SYSTEM_CONFIG)
    
    def test_penetration_tester_permissions(self, rbac_service, penetration_tester_user):
        """Test penetration tester permissions."""
        # Should have execution and viewing permissions
        assert rbac_service.check_permission(penetration_tester_user, Permission.VIEW_EXERCISE)
        assert rbac_service.check_permission(penetration_tester_user, Permission.EXECUTE_EXERCISE)
        assert rbac_service.check_permission(penetration_tester_user, Permission.VIEW_TARGET)
        assert rbac_service.check_permission(penetration_tester_user, Permission.GENERATE_REPORT)
        
        # Should not have creation or management permissions
        assert not rbac_service.check_permission(penetration_tester_user, Permission.CREATE_EXERCISE)
        assert not rbac_service.check_permission(penetration_tester_user, Permission.CREATE_TARGET)
        assert not rbac_service.check_permission(penetration_tester_user, Permission.CREATE_USER)
    
    def test_viewer_permissions(self, rbac_service, viewer_user):
        """Test viewer permissions."""
        # Should have read-only permissions
        assert rbac_service.check_permission(viewer_user, Permission.VIEW_EXERCISE)
        assert rbac_service.check_permission(viewer_user, Permission.VIEW_TARGET)
        assert rbac_service.check_permission(viewer_user, Permission.VIEW_REPORT)
        
        # Should not have any creation or execution permissions
        assert not rbac_service.check_permission(viewer_user, Permission.CREATE_EXERCISE)
        assert not rbac_service.check_permission(viewer_user, Permission.EXECUTE_EXERCISE)
        assert not rbac_service.check_permission(viewer_user, Permission.GENERATE_REPORT)
    
    def test_guest_permissions(self, rbac_service, guest_user):
        """Test guest permissions."""
        # Should only have report viewing permission
        assert rbac_service.check_permission(guest_user, Permission.VIEW_REPORT)
        
        # Should not have any other permissions
        assert not rbac_service.check_permission(guest_user, Permission.VIEW_EXERCISE)
        assert not rbac_service.check_permission(guest_user, Permission.VIEW_TARGET)
        assert not rbac_service.check_permission(guest_user, Permission.CREATE_EXERCISE)
    
    def test_check_multiple_permissions(self, rbac_service, security_analyst_user):
        """Test checking multiple permissions at once."""
        # Should have all these permissions
        permissions = [
            Permission.CREATE_EXERCISE,
            Permission.VIEW_EXERCISE,
            Permission.EXECUTE_EXERCISE
        ]
        assert rbac_service.check_permissions(security_analyst_user, permissions)
        
        # Should not have all these permissions
        permissions_with_admin = permissions + [Permission.CREATE_USER]
        assert not rbac_service.check_permissions(security_analyst_user, permissions_with_admin)
    
    def test_check_any_permission(self, rbac_service, penetration_tester_user):
        """Test checking if user has any of specified permissions."""
        # Should have at least one of these
        permissions = [
            Permission.EXECUTE_EXERCISE,
            Permission.CREATE_USER  # Don't have this one
        ]
        assert rbac_service.check_any_permission(penetration_tester_user, permissions)
        
        # Should not have any of these
        admin_permissions = [
            Permission.CREATE_USER,
            Permission.MODIFY_SYSTEM_CONFIG
        ]
        assert not rbac_service.check_any_permission(penetration_tester_user, admin_permissions)
    
    def test_exercise_resource_access(self, rbac_service, security_analyst_user, viewer_user):
        """Test exercise resource access control."""
        # Security analyst should be able to create exercises
        assert rbac_service.check_resource_access(
            security_analyst_user, "exercise", "create"
        )
        
        # Viewer should be able to read but not create
        assert rbac_service.check_resource_access(viewer_user, "exercise", "read")
        assert not rbac_service.check_resource_access(viewer_user, "exercise", "create")
    
    def test_target_resource_access(self, rbac_service, security_analyst_user, penetration_tester_user):
        """Test target resource access control."""
        # Security analyst should be able to create and modify targets
        assert rbac_service.check_resource_access(
            security_analyst_user, "target", "create"
        )
        assert rbac_service.check_resource_access(
            security_analyst_user, "target", "update"
        )
        
        # Penetration tester should only be able to read
        assert rbac_service.check_resource_access(
            penetration_tester_user, "target", "read"
        )
        assert not rbac_service.check_resource_access(
            penetration_tester_user, "target", "create"
        )
    
    def test_user_management_access(self, rbac_service, admin_user, security_analyst_user):
        """Test user management access control."""
        # Admin should be able to manage users
        assert rbac_service.check_resource_access(admin_user, "user", "create")
        assert rbac_service.check_resource_access(admin_user, "user", "update")
        assert rbac_service.check_resource_access(admin_user, "user", "delete")
        
        # Security analyst should not be able to manage users
        assert not rbac_service.check_resource_access(security_analyst_user, "user", "create")
        assert not rbac_service.check_resource_access(security_analyst_user, "user", "delete")
    
    def test_admin_self_protection(self, rbac_service, admin_user):
        """Test that admin cannot delete themselves."""
        # Admin cannot delete themselves
        assert not rbac_service.check_resource_access(
            admin_user, "user", "delete", resource_id=admin_user.id
        )
        
        # Admin cannot change their own role to non-admin
        assert not rbac_service.check_resource_access(
            admin_user, "user", "update", 
            resource_id=admin_user.id,
            resource_data={"role": UserRole.SECURITY_ANALYST}
        )
    
    def test_user_data_access(self, rbac_service, admin_user, security_analyst_user, viewer_user):
        """Test user data access control."""
        # Users can access their own data
        assert rbac_service.can_access_user_data(viewer_user, viewer_user.id)
        
        # Admin can access any user's data
        assert rbac_service.can_access_user_data(admin_user, viewer_user.id)
        
        # Security analyst can access user data (for audit purposes)
        assert rbac_service.can_access_user_data(security_analyst_user, viewer_user.id)
        
        # Viewer cannot access other user's data
        assert not rbac_service.can_access_user_data(viewer_user, admin_user.id)
    
    def test_user_impersonation(self, rbac_service, admin_user, security_analyst_user):
        """Test user impersonation rules."""
        # Admin can impersonate non-admin users
        assert rbac_service.can_impersonate_user(admin_user, security_analyst_user)
        
        # Admin cannot impersonate other admins
        other_admin = User(
            id="admin2", username="admin2", email="admin2@example.com",
            full_name="Other Admin", password_hash="hash", role=UserRole.ADMIN,
            is_active=True, is_verified=True
        )
        assert not rbac_service.can_impersonate_user(admin_user, other_admin)
        
        # Non-admin cannot impersonate anyone
        assert not rbac_service.can_impersonate_user(security_analyst_user, admin_user)
    
    def test_role_assignment_validation(self, rbac_service, admin_user, security_analyst_user):
        """Test role assignment validation."""
        # Admin can assign non-admin roles
        assert rbac_service.validate_role_assignment(admin_user, UserRole.SECURITY_ANALYST)
        assert rbac_service.validate_role_assignment(admin_user, UserRole.VIEWER)
        
        # Admin cannot assign admin role (needs special approval)
        assert not rbac_service.validate_role_assignment(admin_user, UserRole.ADMIN)
        
        # Non-admin cannot assign any roles
        assert not rbac_service.validate_role_assignment(
            security_analyst_user, UserRole.VIEWER
        )
    
    def test_get_role_capabilities(self, rbac_service):
        """Test getting role capabilities."""
        # Test admin capabilities
        admin_caps = rbac_service.get_role_capabilities(UserRole.ADMIN)
        assert admin_caps["can_create_exercise"] is True
        assert admin_caps["can_manage_users"] is True
        assert admin_caps["can_modify_system"] is True
        
        # Test viewer capabilities
        viewer_caps = rbac_service.get_role_capabilities(UserRole.VIEWER)
        assert viewer_caps["can_create_exercise"] is False
        assert viewer_caps["can_execute_exercise"] is False
        assert "Cannot execute exercises" in viewer_caps["limitations"]
    
    def test_get_accessible_resources(self, rbac_service, security_analyst_user, viewer_user):
        """Test getting accessible resources."""
        # Security analyst should have access to exercises
        analyst_access = rbac_service.get_accessible_resources(
            security_analyst_user, "exercise", "create"
        )
        assert analyst_access["can_access"] is True
        
        # Viewer should not have access to create exercises
        viewer_access = rbac_service.get_accessible_resources(
            viewer_user, "exercise", "create"
        )
        assert viewer_access["can_access"] is False


class TestAuthorizationMiddleware:
    """Test authorization middleware functionality."""
    
    @pytest.fixture
    def auth_middleware(self, rbac_service):
        """Create authorization middleware instance."""
        return AuthorizationMiddleware(rbac_service)
    
    def test_require_permission_decorator(self, auth_middleware, admin_user, viewer_user):
        """Test permission requirement decorator."""
        
        class MockController:
            def __init__(self, user):
                self.current_user = user
            
            @auth_middleware.require_permission(Permission.CREATE_EXERCISE)
            def create_exercise(self):
                return "Exercise created"
        
        # Admin should be able to create exercise
        admin_controller = MockController(admin_user)
        result = admin_controller.create_exercise()
        assert result == "Exercise created"
        
        # Viewer should not be able to create exercise
        viewer_controller = MockController(viewer_user)
        with pytest.raises(PermissionError, match="Permission create_exercise required"):
            viewer_controller.create_exercise()
    
    def test_require_any_permission_decorator(self, auth_middleware, security_analyst_user, guest_user):
        """Test any permission requirement decorator."""
        
        class MockController:
            def __init__(self, user):
                self.current_user = user
            
            @auth_middleware.require_any_permission([
                Permission.CREATE_EXERCISE, 
                Permission.EXECUTE_EXERCISE
            ])
            def manage_exercise(self):
                return "Exercise managed"
        
        # Security analyst should be able to manage (has both permissions)
        analyst_controller = MockController(security_analyst_user)
        result = analyst_controller.manage_exercise()
        assert result == "Exercise managed"
        
        # Guest should not be able to manage (has neither permission)
        guest_controller = MockController(guest_user)
        with pytest.raises(PermissionError):
            guest_controller.manage_exercise()
    
    def test_require_resource_access_decorator(self, auth_middleware, admin_user, viewer_user):
        """Test resource access requirement decorator."""
        
        class MockController:
            def __init__(self, user):
                self.current_user = user
            
            @auth_middleware.require_resource_access("exercise", "create")
            def create_exercise(self):
                return "Exercise created"
        
        # Admin should be able to create
        admin_controller = MockController(admin_user)
        result = admin_controller.create_exercise()
        assert result == "Exercise created"
        
        # Viewer should not be able to create
        viewer_controller = MockController(viewer_user)
        with pytest.raises(PermissionError, match="Access denied for create on exercise"):
            viewer_controller.create_exercise()
    
    def test_require_role_decorator(self, auth_middleware, admin_user, viewer_user):
        """Test role requirement decorator."""
        
        class MockController:
            def __init__(self, user):
                self.current_user = user
            
            @auth_middleware.require_role(UserRole.ADMIN)
            def admin_function(self):
                return "Admin function executed"
        
        # Admin should be able to execute
        admin_controller = MockController(admin_user)
        result = admin_controller.admin_function()
        assert result == "Admin function executed"
        
        # Viewer should not be able to execute
        viewer_controller = MockController(viewer_user)
        with pytest.raises(PermissionError, match="Role admin or higher required"):
            viewer_controller.admin_function()


class TestConvenienceDecorators:
    """Test convenience decorator functions."""
    
    def test_require_admin_decorator(self, admin_user, viewer_user):
        """Test require admin decorator."""
        
        class MockController:
            def __init__(self, user):
                self.current_user = user
            
            @require_admin
            def admin_only_function(self):
                return "Admin only"
        
        # Admin should be able to execute
        admin_controller = MockController(admin_user)
        result = admin_controller.admin_only_function()
        assert result == "Admin only"
        
        # Viewer should not be able to execute
        viewer_controller = MockController(viewer_user)
        with pytest.raises(PermissionError, match="Admin role required"):
            viewer_controller.admin_only_function()
    
    def test_require_authenticated_decorator(self, admin_user):
        """Test require authenticated decorator."""
        
        class MockController:
            def __init__(self, user):
                self.current_user = user
            
            @require_authenticated
            def protected_function(self):
                return "Protected content"
        
        # Active user should be able to access
        controller = MockController(admin_user)
        result = controller.protected_function()
        assert result == "Protected content"
        
        # Inactive user should not be able to access
        inactive_user = User(
            id="inactive", username="inactive", email="inactive@example.com",
            full_name="Inactive User", password_hash="hash", role=UserRole.VIEWER,
            is_active=False, is_verified=True
        )
        inactive_controller = MockController(inactive_user)
        with pytest.raises(PermissionError, match="Authentication required"):
            inactive_controller.protected_function()