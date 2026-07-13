"""
Role-Based Access Control (RBAC) service.
Handles permission checking, role management, and authorization logic.
"""
from typing import List, Dict, Set, Optional, Any
from src.core.interfaces.auth_models import (
    User, UserRole, Permission, get_role_permissions
)


class RBACService:
    """Role-Based Access Control service."""
    
    def __init__(self):
        """Initialize RBAC service."""
        # In a real implementation, this would be loaded from database
        self.role_hierarchy = self._build_role_hierarchy()
        self.resource_permissions = self._build_resource_permissions()
    
    def _build_role_hierarchy(self) -> Dict[UserRole, Set[UserRole]]:
        """Build role hierarchy for inheritance."""
        return {
            UserRole.ADMIN: {
                UserRole.ADMIN, UserRole.SECURITY_ANALYST, 
                UserRole.PENETRATION_TESTER, UserRole.VIEWER, UserRole.GUEST
            },
            UserRole.SECURITY_ANALYST: {
                UserRole.SECURITY_ANALYST, UserRole.PENETRATION_TESTER, 
                UserRole.VIEWER, UserRole.GUEST
            },
            UserRole.PENETRATION_TESTER: {
                UserRole.PENETRATION_TESTER, UserRole.VIEWER, UserRole.GUEST
            },
            UserRole.VIEWER: {UserRole.VIEWER, UserRole.GUEST},
            UserRole.GUEST: {UserRole.GUEST}
        }
    
    def _build_resource_permissions(self) -> Dict[str, Dict[str, Set[Permission]]]:
        """Build resource-based permission mapping."""
        return {
            "exercise": {
                "create": {Permission.CREATE_EXERCISE},
                "read": {Permission.VIEW_EXERCISE},
                "update": {Permission.CREATE_EXERCISE, Permission.EXECUTE_EXERCISE},
                "delete": {Permission.DELETE_EXERCISE},
                "execute": {Permission.EXECUTE_EXERCISE}
            },
            "target": {
                "create": {Permission.CREATE_TARGET},
                "read": {Permission.VIEW_TARGET},
                "update": {Permission.MODIFY_TARGET},
                "delete": {Permission.DELETE_TARGET}
            },
            "report": {
                "read": {Permission.VIEW_REPORT},
                "create": {Permission.GENERATE_REPORT},
                "export": {Permission.EXPORT_REPORT}
            },
            "user": {
                "create": {Permission.CREATE_USER},
                "read": {Permission.VIEW_USER},
                "update": {Permission.MODIFY_USER},
                "delete": {Permission.DELETE_USER}
            },
            "system": {
                "read_logs": {Permission.VIEW_SYSTEM_LOGS},
                "modify_config": {Permission.MODIFY_SYSTEM_CONFIG},
                "read_audit": {Permission.VIEW_AUDIT_LOGS}
            }
        }
    
    def check_permission(self, user: User, permission: Permission) -> bool:
        """Check if user has specific permission."""
        user_permissions = get_role_permissions(user.role)
        return permission in user_permissions
    
    def check_permissions(self, user: User, permissions: List[Permission]) -> bool:
        """Check if user has all specified permissions."""
        user_permissions = get_role_permissions(user.role)
        return all(perm in user_permissions for perm in permissions)
    
    def check_any_permission(self, user: User, permissions: List[Permission]) -> bool:
        """Check if user has any of the specified permissions."""
        user_permissions = get_role_permissions(user.role)
        return any(perm in user_permissions for perm in permissions)
    
    def check_resource_access(
        self, 
        user: User, 
        resource_type: str, 
        action: str,
        resource_id: Optional[str] = None,
        resource_data: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Check if user can perform action on resource type."""
        # Get required permissions for resource action
        if resource_type not in self.resource_permissions:
            return False
        
        resource_actions = self.resource_permissions[resource_type]
        if action not in resource_actions:
            return False
        
        required_permissions = resource_actions[action]
        
        # Check if user has any of the required permissions
        if not self.check_any_permission(user, list(required_permissions)):
            return False
        
        # Additional resource-specific checks
        return self._check_resource_specific_access(
            user, resource_type, action, resource_id, resource_data
        )
    
    def _check_resource_specific_access(
        self,
        user: User,
        resource_type: str,
        action: str,
        resource_id: Optional[str] = None,
        resource_data: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Check resource-specific access rules."""
        # Exercise-specific rules
        if resource_type == "exercise":
            return self._check_exercise_access(user, action, resource_id, resource_data)
        
        # Target-specific rules
        elif resource_type == "target":
            return self._check_target_access(user, action, resource_id, resource_data)
        
        # User management rules
        elif resource_type == "user":
            return self._check_user_management_access(user, action, resource_id, resource_data)
        
        # Default: allow if basic permission check passed
        return True
    
    def _check_exercise_access(
        self,
        user: User,
        action: str,
        resource_id: Optional[str] = None,
        resource_data: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Check exercise-specific access rules."""
        # Admins can do everything
        if user.role == UserRole.ADMIN:
            return True
        
        # Security analysts can create and manage exercises
        if user.role == UserRole.SECURITY_ANALYST:
            return action in ["create", "read", "update", "execute"]
        
        # Penetration testers can view and execute
        if user.role == UserRole.PENETRATION_TESTER:
            return action in ["read", "execute"]
        
        # Viewers can only read
        if user.role == UserRole.VIEWER:
            return action == "read"
        
        return False
    
    def _check_target_access(
        self,
        user: User,
        action: str,
        resource_id: Optional[str] = None,
        resource_data: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Check target-specific access rules."""
        # Admins can do everything
        if user.role == UserRole.ADMIN:
            return True
        
        # Security analysts can manage targets
        if user.role == UserRole.SECURITY_ANALYST:
            return action in ["create", "read", "update"]
        
        # Others can only read
        if user.role in [UserRole.PENETRATION_TESTER, UserRole.VIEWER]:
            return action == "read"
        
        return False
    
    def _check_user_management_access(
        self,
        user: User,
        action: str,
        resource_id: Optional[str] = None,
        resource_data: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Check user management access rules."""
        # Only admins can manage users
        if user.role != UserRole.ADMIN:
            return False
        
        # Admins cannot delete themselves
        if action == "delete" and resource_id == user.id:
            return False
        
        # Admins cannot modify their own role to non-admin
        if (action == "update" and resource_id == user.id and 
            resource_data and resource_data.get("role") != UserRole.ADMIN):
            return False
        
        return True
    
    def can_access_user_data(self, requesting_user: User, target_user_id: str) -> bool:
        """Check if user can access another user's data."""
        # Users can always access their own data
        if requesting_user.id == target_user_id:
            return True
        
        # Admins can access any user's data
        if requesting_user.role == UserRole.ADMIN:
            return True
        
        # Security analysts can view user data for audit purposes
        if requesting_user.role == UserRole.SECURITY_ANALYST:
            return True  # Security analysts have VIEW_USER permission by default
        
        return False
    
    def can_impersonate_user(self, requesting_user: User, target_user: User) -> bool:
        """Check if user can impersonate another user."""
        # Only admins can impersonate
        if requesting_user.role != UserRole.ADMIN:
            return False
        
        # Cannot impersonate other admins
        if target_user.role == UserRole.ADMIN:
            return False
        
        return True
    
    def get_accessible_resources(
        self, 
        user: User, 
        resource_type: str,
        action: str = "read"
    ) -> Dict[str, Any]:
        """Get list of resources user can access."""
        # This would typically query the database with appropriate filters
        # For now, return basic access info
        
        can_access = self.check_resource_access(user, resource_type, action)
        
        return {
            "can_access": can_access,
            "filters": self._get_resource_filters(user, resource_type, action),
            "permissions": list(get_role_permissions(user.role))
        }
    
    def _get_resource_filters(
        self, 
        user: User, 
        resource_type: str, 
        action: str
    ) -> Dict[str, Any]:
        """Get filters to apply when querying resources."""
        filters = {}
        
        # Non-admin users might have restricted access
        if user.role != UserRole.ADMIN:
            if resource_type == "exercise":
                # Users can only see exercises they have access to
                filters["accessible_to_role"] = user.role
            
            elif resource_type == "user":
                # Non-admins can only see basic user info
                filters["fields"] = ["id", "username", "full_name", "role"]
        
        return filters
    
    def validate_role_assignment(
        self, 
        assigning_user: User, 
        target_role: UserRole
    ) -> bool:
        """Validate if user can assign a specific role."""
        # Only admins can assign roles
        if assigning_user.role != UserRole.ADMIN:
            return False
        
        # Can assign any role except admin (admin assignment needs special approval)
        if target_role == UserRole.ADMIN:
            return False  # Would require additional approval process
        
        return True
    
    def get_role_capabilities(self, role: UserRole) -> Dict[str, Any]:
        """Get capabilities and limitations for a role."""
        permissions = get_role_permissions(role)
        
        capabilities = {
            "permissions": [perm.value for perm in permissions],
            "can_create_exercise": Permission.CREATE_EXERCISE in permissions,
            "can_execute_exercise": Permission.EXECUTE_EXERCISE in permissions,
            "can_manage_targets": Permission.CREATE_TARGET in permissions,
            "can_generate_reports": Permission.GENERATE_REPORT in permissions,
            "can_manage_users": Permission.CREATE_USER in permissions,
            "can_view_system_logs": Permission.VIEW_SYSTEM_LOGS in permissions,
            "can_modify_system": Permission.MODIFY_SYSTEM_CONFIG in permissions
        }
        
        # Role-specific limitations
        limitations = []
        
        if role == UserRole.GUEST:
            limitations.append("Read-only access to reports")
            limitations.append("Cannot create or modify resources")
        
        elif role == UserRole.VIEWER:
            limitations.append("Cannot execute exercises")
            limitations.append("Cannot modify system configuration")
        
        elif role == UserRole.PENETRATION_TESTER:
            limitations.append("Cannot create new exercises")
            limitations.append("Cannot manage user accounts")
        
        elif role == UserRole.SECURITY_ANALYST:
            limitations.append("Cannot manage user accounts")
            limitations.append("Cannot modify system configuration")
        
        capabilities["limitations"] = limitations
        
        return capabilities
    
    def audit_permission_check(
        self,
        user: User,
        permission: Permission,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        granted: bool = False
    ) -> Dict[str, Any]:
        """Create audit log entry for permission check."""
        return {
            "user_id": user.id,
            "user_role": user.role.value,
            "permission": permission.value,
            "resource_type": resource_type,
            "resource_id": resource_id,
            "granted": granted,
            "timestamp": "2025-09-18T13:40:00Z"  # Would use actual timestamp
        }


class AuthorizationMiddleware:
    """Middleware for checking authorization in API requests."""
    
    def __init__(self, rbac_service: RBACService):
        """Initialize authorization middleware."""
        self.rbac_service = rbac_service
    
    def require_permission(self, permission: Permission):
        """Decorator to require specific permission."""
        def decorator(func):
            def wrapper(*args, **kwargs):
                # In a real implementation, this would extract user from request context
                # For now, we'll assume user is passed as first argument
                if args and hasattr(args[0], 'current_user'):
                    user = args[0].current_user
                    if not self.rbac_service.check_permission(user, permission):
                        raise PermissionError(f"Permission {permission.value} required")
                return func(*args, **kwargs)
            return wrapper
        return decorator
    
    def require_any_permission(self, permissions: List[Permission]):
        """Decorator to require any of the specified permissions."""
        def decorator(func):
            def wrapper(*args, **kwargs):
                if args and hasattr(args[0], 'current_user'):
                    user = args[0].current_user
                    if not self.rbac_service.check_any_permission(user, permissions):
                        perm_names = [p.value for p in permissions]
                        raise PermissionError(f"One of permissions {perm_names} required")
                return func(*args, **kwargs)
            return wrapper
        return decorator
    
    def require_resource_access(self, resource_type: str, action: str):
        """Decorator to require resource access."""
        def decorator(func):
            def wrapper(*args, **kwargs):
                if args and hasattr(args[0], 'current_user'):
                    user = args[0].current_user
                    resource_id = kwargs.get('resource_id')
                    resource_data = kwargs.get('resource_data')
                    
                    if not self.rbac_service.check_resource_access(
                        user, resource_type, action, resource_id, resource_data
                    ):
                        raise PermissionError(
                            f"Access denied for {action} on {resource_type}"
                        )
                return func(*args, **kwargs)
            return wrapper
        return decorator
    
    def require_role(self, required_role: UserRole):
        """Decorator to require specific role or higher."""
        def decorator(func):
            def wrapper(*args, **kwargs):
                if args and hasattr(args[0], 'current_user'):
                    user = args[0].current_user
                    role_hierarchy = self.rbac_service.role_hierarchy
                    
                    if (required_role not in role_hierarchy.get(user.role, set()) and 
                        user.role != required_role):
                        raise PermissionError(f"Role {required_role.value} or higher required")
                return func(*args, **kwargs)
            return wrapper
        return decorator
    
    def check_user_access(self, target_user_id: str):
        """Decorator to check if user can access target user's data."""
        def decorator(func):
            def wrapper(*args, **kwargs):
                if args and hasattr(args[0], 'current_user'):
                    user = args[0].current_user
                    if not self.rbac_service.can_access_user_data(user, target_user_id):
                        raise PermissionError("Access denied to user data")
                return func(*args, **kwargs)
            return wrapper
        return decorator


# Convenience functions for common permission checks
def require_admin(func):
    """Decorator to require admin role."""
    def wrapper(*args, **kwargs):
        if args and hasattr(args[0], 'current_user'):
            user = args[0].current_user
            if user.role != UserRole.ADMIN:
                raise PermissionError("Admin role required")
        return func(*args, **kwargs)
    return wrapper


def require_authenticated(func):
    """Decorator to require authenticated user."""
    def wrapper(*args, **kwargs):
        if args and hasattr(args[0], 'current_user'):
            user = args[0].current_user
            if not user or not user.is_active:
                raise PermissionError("Authentication required")
        return func(*args, **kwargs)
    return wrapper