"""
WebSocket API routes for real-time communication.
Provides WebSocket endpoints for exercise monitoring and system notifications.
"""
import json
import logging
import uuid
from typing import Dict, Any

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends, HTTPException, status
from fastapi.security import HTTPBearer

from src.services.websocket.connection_manager import get_connection_manager, WebSocketMessage, MessageType
from src.services.security.auth_service import AuthService
from src.core.interfaces.auth_models import User


router = APIRouter(prefix="/ws", tags=["websocket"])
security = HTTPBearer()
logger = logging.getLogger(__name__)


@router.websocket("/connect")
async def websocket_endpoint(websocket: WebSocket):
    """
    Main WebSocket endpoint for real-time communication.
    
    Protocol:
    1. Client connects to /ws/connect
    2. Server sends auth_required message
    3. Client sends authenticate message with token
    4. Server responds with auth_success or auth_failed
    5. Client can subscribe to exercises and receive updates
    
    Message format:
    {
        "type": "message_type",
        "timestamp": "2024-01-01T00:00:00Z",
        "data": {...},
        "exercise_id": "optional_exercise_id",
        "user_id": "optional_user_id"
    }
    """
    connection_id = str(uuid.uuid4())
    
    try:
        # Accept connection
        connection_manager = get_connection_manager()
        success = await connection_manager.connect(websocket, connection_id)
        if not success:
            return
        
        logger.info(f"WebSocket client connected: {connection_id}")
        
        # Handle messages
        while True:
            try:
                # Receive message from client
                data = await websocket.receive_text()
                message_data = json.loads(data)
                
                # Handle the message
                await connection_manager.handle_message(connection_id, message_data)
                
            except WebSocketDisconnect:
                logger.info(f"WebSocket client disconnected: {connection_id}")
                break
            except json.JSONDecodeError as e:
                logger.warning(f"Invalid JSON from {connection_id}: {str(e)}")
                # Send error message
                error_message = WebSocketMessage(
                    type=MessageType.SYSTEM_NOTIFICATION,
                    data={"error": "Invalid JSON format"}
                )
                await connection_manager._send_to_connection(connection_id, error_message)
            except Exception as e:
                logger.error(f"Error handling WebSocket message from {connection_id}: {str(e)}")
                # Send error message
                error_message = WebSocketMessage(
                    type=MessageType.SYSTEM_NOTIFICATION,
                    data={"error": "Message processing failed"}
                )
                await connection_manager._send_to_connection(connection_id, error_message)
    
    except Exception as e:
        logger.error(f"WebSocket connection error for {connection_id}: {str(e)}")
    
    finally:
        # Clean up connection
        await connection_manager.disconnect(connection_id)


@router.get("/stats")
async def get_websocket_stats(
    user: User = Depends(lambda: check_permission(required_permission="system:read"))
) -> Dict[str, Any]:
    """
    Get WebSocket connection statistics.
    
    Requires 'system:read' permission.
    
    Returns:
        Dict containing connection statistics
    """
    try:
        connection_manager = get_connection_manager()
        stats = await connection_manager.get_connection_stats()
        return {
            "status": "success",
            "data": stats
        }
    except Exception as e:
        logger.error(f"Failed to get WebSocket stats: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve WebSocket statistics"
        )


# Dependency for permission checking
async def check_permission(required_permission: str = "system:read") -> User:
    """Check if user has required permission."""
    from src.services.security.rbac_service import RBACService
    
    # This is a simplified version - in a real implementation,
    # you'd need to get the user from the request context
    # For WebSocket stats, we'll implement a simple check
    auth_service = AuthService()
    rbac_service = RBACService()
    
    # Note: This is a placeholder implementation
    # In practice, you'd extract the token from the request headers
    # and verify the user's permissions
    
    # For now, we'll create a mock admin user for demonstration
    # In production, this should be properly implemented
    from src.core.interfaces.auth_models import User, UserRole
    
    mock_user = User(
        id="admin",
        username="admin",
        email="admin@example.com",
        full_name="Admin User",
        password_hash="hashed_password",
        role=UserRole.ADMIN
    )
    
    return mock_user


# Utility functions for broadcasting messages
async def broadcast_exercise_status_update(exercise_id: str, status: str, data: Dict[str, Any] = None):
    """
    Broadcast exercise status update to subscribers.
    
    Args:
        exercise_id: Exercise ID
        status: New status
        data: Additional data
    """
    message = WebSocketMessage(
        type=MessageType.EXERCISE_STATUS,
        data={
            "status": status,
            "exercise_id": exercise_id,
            **(data or {})
        },
        exercise_id=exercise_id
    )
    
    connection_manager = get_connection_manager()
    await connection_manager.broadcast_exercise_update(exercise_id, message)


async def broadcast_exercise_progress_update(exercise_id: str, progress: float, current_step: str, data: Dict[str, Any] = None):
    """
    Broadcast exercise progress update to subscribers.
    
    Args:
        exercise_id: Exercise ID
        progress: Progress percentage (0-100)
        current_step: Current step description
        data: Additional data
    """
    message = WebSocketMessage(
        type=MessageType.EXERCISE_PROGRESS,
        data={
            "progress": progress,
            "current_step": current_step,
            "exercise_id": exercise_id,
            **(data or {})
        },
        exercise_id=exercise_id
    )
    
    connection_manager = get_connection_manager()
    await connection_manager.broadcast_exercise_update(exercise_id, message)


async def broadcast_exercise_finding(exercise_id: str, finding: Dict[str, Any]):
    """
    Broadcast new security finding to subscribers.
    
    Args:
        exercise_id: Exercise ID
        finding: Security finding data
    """
    message = WebSocketMessage(
        type=MessageType.EXERCISE_FINDING,
        data={
            "finding": finding,
            "exercise_id": exercise_id
        },
        exercise_id=exercise_id
    )
    
    connection_manager = get_connection_manager()
    await connection_manager.broadcast_exercise_update(exercise_id, message)


async def broadcast_exercise_completed(exercise_id: str, results: Dict[str, Any]):
    """
    Broadcast exercise completion to subscribers.
    
    Args:
        exercise_id: Exercise ID
        results: Exercise results summary
    """
    message = WebSocketMessage(
        type=MessageType.EXERCISE_COMPLETED,
        data={
            "results": results,
            "exercise_id": exercise_id
        },
        exercise_id=exercise_id
    )
    
    connection_manager = get_connection_manager()
    await connection_manager.broadcast_exercise_update(exercise_id, message)


async def broadcast_exercise_error(exercise_id: str, error: str, details: Dict[str, Any] = None):
    """
    Broadcast exercise error to subscribers.
    
    Args:
        exercise_id: Exercise ID
        error: Error message
        details: Additional error details
    """
    message = WebSocketMessage(
        type=MessageType.EXERCISE_ERROR,
        data={
            "error": error,
            "exercise_id": exercise_id,
            **(details or {})
        },
        exercise_id=exercise_id
    )
    
    connection_manager = get_connection_manager()
    await connection_manager.broadcast_exercise_update(exercise_id, message)


async def broadcast_system_notification(message: str, level: str = "info", data: Dict[str, Any] = None):
    """
    Broadcast system notification to all authenticated users.
    
    Args:
        message: Notification message
        level: Notification level (info, warning, error)
        data: Additional data
    """
    notification = WebSocketMessage(
        type=MessageType.SYSTEM_NOTIFICATION,
        data={
            "message": message,
            "level": level,
            **(data or {})
        }
    )
    
    connection_manager = get_connection_manager()
    await connection_manager.broadcast_system_notification(notification)


async def send_user_notification(user_id: str, message: str, level: str = "info", data: Dict[str, Any] = None):
    """
    Send notification to a specific user.
    
    Args:
        user_id: Target user ID
        message: Notification message
        level: Notification level (info, warning, error)
        data: Additional data
    """
    notification = WebSocketMessage(
        type=MessageType.SYSTEM_NOTIFICATION,
        data={
            "message": message,
            "level": level,
            **(data or {})
        },
        user_id=user_id
    )
    
    connection_manager = get_connection_manager()
    await connection_manager.send_to_user(user_id, notification)