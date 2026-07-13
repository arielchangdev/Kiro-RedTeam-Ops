"""
WebSocket authentication handler.
Provides authentication and authorization for WebSocket connections.
"""
import logging
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

from typing import Optional
from src.services.security.auth_service import AuthService
from src.services.security.rbac_service import RBACService
from src.core.interfaces.auth_models import User


logger = logging.getLogger(__name__)


class WebSocketAuthHandler:
    """
    Handles authentication and authorization for WebSocket connections.
    
    Features:
    - Token-based authentication
    - Permission checking
    - Session management
    - Rate limiting
    """
    
    def __init__(self, auth_service: Optional[AuthService] = None, rbac_service: Optional[RBACService] = None):
        self.auth_service = auth_service
        self.rbac_service = rbac_service
        self.connection_attempts: Dict[str, list] = {}
        self.max_attempts_per_minute = 5
    
    async def authenticate_token(self, token: str, connection_id: str) -> Optional[User]:
        """
        Authenticate a WebSocket connection using JWT token.
        
        Args:
            token: JWT authentication token
            connection_id: WebSocket connection ID
            
        Returns:
            User object if authentication successful, None otherwise
        """
        try:
            # Check rate limiting
            if not self._check_rate_limit(connection_id):
                logger.warning(f"Rate limit exceeded for connection {connection_id}")
                return None
            
            # Verify token
            user = await self.auth_service.verify_token(token)
            if not user:
                self._record_attempt(connection_id, False)
                return None
            
            # Check if user is active
            if not user.is_active:
                logger.warning(f"Inactive user attempted WebSocket connection: {user.username}")
                self._record_attempt(connection_id, False)
                return None
            
            self._record_attempt(connection_id, True)
            logger.info(f"WebSocket authentication successful for user: {user.username}")
            return user
            
        except Exception as e:
            logger.error(f"WebSocket authentication error: {str(e)}")
            self._record_attempt(connection_id, False)
            return None
    
    async def check_exercise_permission(self, user: User, exercise_id: str, action: str = "read") -> bool:
        """
        Check if user has permission to access an exercise.
        
        Args:
            user: User object
            exercise_id: Exercise ID
            action: Action type (read, write, execute)
            
        Returns:
            True if user has permission
        """
        try:
            # Check basic exercise permission
            permission = f"exercises:{action}"
            if not await self.rbac_service.check_permission(user.id, permission):
                return False
            
            # Additional checks for specific exercises could be added here
            # For example, checking if user owns the exercise or is in the same organization
            
            return True
            
        except Exception as e:
            logger.error(f"Error checking exercise permission: {str(e)}")
            return False
    
    async def check_system_permission(self, user: User, action: str = "read") -> bool:
        """
        Check if user has system-level permissions.
        
        Args:
            user: User object
            action: Action type (read, write, admin)
            
        Returns:
            True if user has permission
        """
        try:
            permission = f"system:{action}"
            return await self.rbac_service.check_permission(user.id, permission)
            
        except Exception as e:
            logger.error(f"Error checking system permission: {str(e)}")
            return False
    
    def _check_rate_limit(self, connection_id: str) -> bool:
        """
        Check if connection is within rate limits.
        
        Args:
            connection_id: Connection ID
            
        Returns:
            True if within limits
        """
        current_time = datetime.now()
        cutoff_time = current_time - timedelta(minutes=1)
        
        # Clean old attempts
        if connection_id in self.connection_attempts:
            self.connection_attempts[connection_id] = [
                attempt_time for attempt_time in self.connection_attempts[connection_id]
                if attempt_time > cutoff_time
            ]
        else:
            self.connection_attempts[connection_id] = []
        
        # Check if under limit
        return len(self.connection_attempts[connection_id]) < self.max_attempts_per_minute
    
    def _record_attempt(self, connection_id: str, success: bool):
        """
        Record authentication attempt.
        
        Args:
            connection_id: Connection ID
            success: Whether attempt was successful
        """
        current_time = datetime.now()
        
        if connection_id not in self.connection_attempts:
            self.connection_attempts[connection_id] = []
        
        self.connection_attempts[connection_id].append(current_time)
        
        # Log failed attempts
        if not success:
            logger.warning(f"Failed authentication attempt from connection {connection_id}")
    
    def cleanup_old_attempts(self):
        """Clean up old authentication attempts."""
        current_time = datetime.now()
        cutoff_time = current_time - timedelta(hours=1)
        
        connections_to_remove = []
        for connection_id, attempts in self.connection_attempts.items():
            # Remove old attempts
            self.connection_attempts[connection_id] = [
                attempt_time for attempt_time in attempts
                if attempt_time > cutoff_time
            ]
            
            # Mark empty lists for removal
            if not self.connection_attempts[connection_id]:
                connections_to_remove.append(connection_id)
        
        # Remove empty entries
        for connection_id in connections_to_remove:
            del self.connection_attempts[connection_id]


class WebSocketPermissionChecker:
    """
    Helper class for checking WebSocket-specific permissions.
    """
    
    def __init__(self, auth_handler: WebSocketAuthHandler):
        self.auth_handler = auth_handler
    
    async def can_subscribe_to_exercise(self, user: User, exercise_id: str) -> bool:
        """
        Check if user can subscribe to exercise updates.
        
        Args:
            user: User object
            exercise_id: Exercise ID
            
        Returns:
            True if user can subscribe
        """
        return await self.auth_handler.check_exercise_permission(user, exercise_id, "read")
    
    async def can_receive_system_notifications(self, user: User) -> bool:
        """
        Check if user can receive system notifications.
        
        Args:
            user: User object
            
        Returns:
            True if user can receive notifications
        """
        return await self.auth_handler.check_system_permission(user, "read")
    
    async def can_view_connection_stats(self, user: User) -> bool:
        """
        Check if user can view WebSocket connection statistics.
        
        Args:
            user: User object
            
        Returns:
            True if user can view stats
        """
        return await self.auth_handler.check_system_permission(user, "admin")


# Global auth handler instances - will be initialized with proper dependencies
websocket_auth_handler: Optional[WebSocketAuthHandler] = None
websocket_permission_checker: Optional[WebSocketPermissionChecker] = None

def get_websocket_auth_handler() -> WebSocketAuthHandler:
    """Get or create the global WebSocket auth handler instance."""
    global websocket_auth_handler
    if websocket_auth_handler is None:
        websocket_auth_handler = WebSocketAuthHandler()
    return websocket_auth_handler

def get_websocket_permission_checker() -> WebSocketPermissionChecker:
    """Get or create the global WebSocket permission checker instance."""
    global websocket_permission_checker
    if websocket_permission_checker is None:
        websocket_permission_checker = WebSocketPermissionChecker(get_websocket_auth_handler())
    return websocket_permission_checker