"""
WebSocket services for real-time communication.

This package provides WebSocket functionality for the Red Team Automation System,
including connection management, authentication, and real-time notifications.
"""

from .connection_manager import get_connection_manager, WebSocketConnectionManager, WebSocketMessage, MessageType
from .exercise_notifier import get_exercise_notifier, ExerciseNotifier
from .auth_handler import get_websocket_auth_handler, get_websocket_permission_checker

__all__ = [
    'get_connection_manager',
    'WebSocketConnectionManager',
    'WebSocketMessage',
    'MessageType',
    'get_exercise_notifier',
    'ExerciseNotifier',
    'get_websocket_auth_handler',
    'get_websocket_permission_checker'
]