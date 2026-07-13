"""
WebSocket connection manager for real-time communication.
Handles WebSocket connections, authentication, and message broadcasting.
"""
import json
import logging
from typing import Dict, List, Set, Optional, Any
from datetime import datetime
import asyncio
from enum import Enum

from fastapi import WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

from src.services.security.auth_service import AuthService
from src.core.interfaces.auth_models import User


logger = logging.getLogger(__name__)


class MessageType(str, Enum):
    """WebSocket message types."""
    EXERCISE_STATUS = "exercise_status"
    EXERCISE_PROGRESS = "exercise_progress"
    EXERCISE_FINDING = "exercise_finding"
    EXERCISE_COMPLETED = "exercise_completed"
    EXERCISE_ERROR = "exercise_error"
    SYSTEM_NOTIFICATION = "system_notification"
    HEARTBEAT = "heartbeat"
    AUTH_REQUIRED = "auth_required"
    AUTH_SUCCESS = "auth_success"
    AUTH_FAILED = "auth_failed"


class WebSocketMessage(BaseModel):
    """WebSocket message structure."""
    type: MessageType
    timestamp: datetime = Field(default_factory=datetime.now)
    data: Dict[str, Any] = Field(default_factory=dict)
    exercise_id: Optional[str] = None
    user_id: Optional[str] = None


class ConnectionInfo(BaseModel):
    """Information about a WebSocket connection."""
    model_config = {"arbitrary_types_allowed": True}
    
    websocket: WebSocket
    user: Optional[User] = None
    connected_at: datetime = Field(default_factory=datetime.now)
    last_heartbeat: datetime = Field(default_factory=datetime.now)
    subscribed_exercises: Set[str] = Field(default_factory=set)
    is_authenticated: bool = False


class WebSocketConnectionManager:
    """
    Manages WebSocket connections for real-time communication.
    
    Features:
    - Connection authentication
    - Exercise-specific subscriptions
    - Message broadcasting
    - Connection health monitoring
    """
    
    def __init__(self, auth_service: Optional[AuthService] = None):
        self.connections: Dict[str, ConnectionInfo] = {}
        self.exercise_subscribers: Dict[str, Set[str]] = {}
        self.auth_service = auth_service
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._cleanup_task: Optional[asyncio.Task] = None
        
    async def start_background_tasks(self):
        """Start background tasks for connection management."""
        if not self._heartbeat_task:
            self._heartbeat_task = asyncio.create_task(self._heartbeat_monitor())
        if not self._cleanup_task:
            self._cleanup_task = asyncio.create_task(self._cleanup_stale_connections())
    
    async def stop_background_tasks(self):
        """Stop background tasks."""
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
            try:
                await self._heartbeat_task
            except asyncio.CancelledError:
                pass
            self._heartbeat_task = None
            
        if self._cleanup_task:
            self._cleanup_task.cancel()
            try:
                await self._cleanup_task
            except asyncio.CancelledError:
                pass
            self._cleanup_task = None
    
    async def connect(self, websocket: WebSocket, connection_id: str) -> bool:
        """
        Accept a new WebSocket connection.
        
        Args:
            websocket: WebSocket instance
            connection_id: Unique connection identifier
            
        Returns:
            bool: True if connection accepted successfully
        """
        try:
            await websocket.accept()
            
            connection_info = ConnectionInfo(websocket=websocket)
            self.connections[connection_id] = connection_info
            
            logger.info(f"WebSocket connection established: {connection_id}")
            
            # Send authentication required message
            await self._send_to_connection(
                connection_id,
                WebSocketMessage(
                    type=MessageType.AUTH_REQUIRED,
                    data={"message": "Authentication required"}
                )
            )
            
            # Start background tasks if not already running
            await self.start_background_tasks()
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to establish WebSocket connection {connection_id}: {str(e)}")
            return False
    
    async def disconnect(self, connection_id: str):
        """
        Disconnect a WebSocket connection.
        
        Args:
            connection_id: Connection identifier to disconnect
        """
        if connection_id not in self.connections:
            return
            
        connection_info = self.connections[connection_id]
        
        # Remove from exercise subscriptions
        for exercise_id in connection_info.subscribed_exercises.copy():
            await self.unsubscribe_from_exercise(connection_id, exercise_id)
        
        # Close WebSocket connection
        try:
            await connection_info.websocket.close()
        except Exception as e:
            logger.warning(f"Error closing WebSocket {connection_id}: {str(e)}")
        
        # Remove from connections
        del self.connections[connection_id]
        
        logger.info(f"WebSocket connection disconnected: {connection_id}")
    
    async def authenticate_connection(self, connection_id: str, token: str) -> bool:
        """
        Authenticate a WebSocket connection.
        
        Args:
            connection_id: Connection identifier
            token: Authentication token
            
        Returns:
            bool: True if authentication successful
        """
        if connection_id not in self.connections:
            return False
            
        try:
            user = await self.auth_service.verify_token(token)
            if not user:
                await self._send_to_connection(
                    connection_id,
                    WebSocketMessage(
                        type=MessageType.AUTH_FAILED,
                        data={"message": "Invalid authentication token"}
                    )
                )
                return False
            
            # Update connection info
            connection_info = self.connections[connection_id]
            connection_info.user = user
            connection_info.is_authenticated = True
            
            # Send success message
            await self._send_to_connection(
                connection_id,
                WebSocketMessage(
                    type=MessageType.AUTH_SUCCESS,
                    data={
                        "message": "Authentication successful",
                        "user_id": user.id,
                        "username": user.username
                    },
                    user_id=user.id
                )
            )
            
            logger.info(f"WebSocket connection authenticated: {connection_id} (user: {user.username})")
            return True
            
        except Exception as e:
            logger.error(f"Authentication failed for connection {connection_id}: {str(e)}")
            await self._send_to_connection(
                connection_id,
                WebSocketMessage(
                    type=MessageType.AUTH_FAILED,
                    data={"message": "Authentication failed"}
                )
            )
            return False
    
    async def subscribe_to_exercise(self, connection_id: str, exercise_id: str) -> bool:
        """
        Subscribe a connection to exercise updates.
        
        Args:
            connection_id: Connection identifier
            exercise_id: Exercise ID to subscribe to
            
        Returns:
            bool: True if subscription successful
        """
        if connection_id not in self.connections:
            return False
            
        connection_info = self.connections[connection_id]
        
        # Check authentication
        if not connection_info.is_authenticated:
            return False
        
        # Add to exercise subscribers
        if exercise_id not in self.exercise_subscribers:
            self.exercise_subscribers[exercise_id] = set()
        
        self.exercise_subscribers[exercise_id].add(connection_id)
        connection_info.subscribed_exercises.add(exercise_id)
        
        logger.info(f"Connection {connection_id} subscribed to exercise {exercise_id}")
        return True
    
    async def unsubscribe_from_exercise(self, connection_id: str, exercise_id: str):
        """
        Unsubscribe a connection from exercise updates.
        
        Args:
            connection_id: Connection identifier
            exercise_id: Exercise ID to unsubscribe from
        """
        if connection_id in self.connections:
            self.connections[connection_id].subscribed_exercises.discard(exercise_id)
        
        if exercise_id in self.exercise_subscribers:
            self.exercise_subscribers[exercise_id].discard(connection_id)
            
            # Clean up empty exercise subscriber sets
            if not self.exercise_subscribers[exercise_id]:
                del self.exercise_subscribers[exercise_id]
        
        logger.info(f"Connection {connection_id} unsubscribed from exercise {exercise_id}")
    
    async def broadcast_exercise_update(self, exercise_id: str, message: WebSocketMessage):
        """
        Broadcast an update to all subscribers of an exercise.
        
        Args:
            exercise_id: Exercise ID
            message: Message to broadcast
        """
        if exercise_id not in self.exercise_subscribers:
            return
        
        message.exercise_id = exercise_id
        
        # Send to all subscribers
        disconnected_connections = []
        for connection_id in self.exercise_subscribers[exercise_id].copy():
            success = await self._send_to_connection(connection_id, message)
            if not success:
                disconnected_connections.append(connection_id)
        
        # Clean up disconnected connections
        for connection_id in disconnected_connections:
            await self.unsubscribe_from_exercise(connection_id, exercise_id)
    
    async def broadcast_system_notification(self, message: WebSocketMessage):
        """
        Broadcast a system notification to all authenticated connections.
        
        Args:
            message: Message to broadcast
        """
        message.type = MessageType.SYSTEM_NOTIFICATION
        
        disconnected_connections = []
        for connection_id, connection_info in self.connections.items():
            if connection_info.is_authenticated:
                success = await self._send_to_connection(connection_id, message)
                if not success:
                    disconnected_connections.append(connection_id)
        
        # Clean up disconnected connections
        for connection_id in disconnected_connections:
            await self.disconnect(connection_id)
    
    async def send_to_user(self, user_id: str, message: WebSocketMessage) -> bool:
        """
        Send a message to a specific user.
        
        Args:
            user_id: Target user ID
            message: Message to send
            
        Returns:
            bool: True if message sent successfully
        """
        message.user_id = user_id
        
        # Find connections for the user
        user_connections = [
            connection_id for connection_id, connection_info in self.connections.items()
            if connection_info.is_authenticated and connection_info.user and connection_info.user.id == user_id
        ]
        
        if not user_connections:
            return False
        
        # Send to all user connections
        success_count = 0
        for connection_id in user_connections:
            if await self._send_to_connection(connection_id, message):
                success_count += 1
        
        return success_count > 0
    
    async def handle_message(self, connection_id: str, message_data: dict):
        """
        Handle incoming WebSocket message.
        
        Args:
            connection_id: Connection identifier
            message_data: Raw message data
        """
        try:
            message_type = message_data.get("type")
            
            if message_type == "authenticate":
                token = message_data.get("token")
                if token:
                    await self.authenticate_connection(connection_id, token)
            
            elif message_type == "subscribe_exercise":
                exercise_id = message_data.get("exercise_id")
                if exercise_id:
                    await self.subscribe_to_exercise(connection_id, exercise_id)
            
            elif message_type == "unsubscribe_exercise":
                exercise_id = message_data.get("exercise_id")
                if exercise_id:
                    await self.unsubscribe_from_exercise(connection_id, exercise_id)
            
            elif message_type == "heartbeat":
                await self._handle_heartbeat(connection_id)
            
            else:
                logger.warning(f"Unknown message type from {connection_id}: {message_type}")
                
        except Exception as e:
            logger.error(f"Error handling message from {connection_id}: {str(e)}")
    
    async def get_connection_stats(self) -> Dict[str, Any]:
        """
        Get connection statistics.
        
        Returns:
            Dict containing connection statistics
        """
        authenticated_count = sum(
            1 for conn in self.connections.values() if conn.is_authenticated
        )
        
        return {
            "total_connections": len(self.connections),
            "authenticated_connections": authenticated_count,
            "exercise_subscriptions": len(self.exercise_subscribers),
            "active_exercises": list(self.exercise_subscribers.keys())
        }
    
    async def _send_to_connection(self, connection_id: str, message: WebSocketMessage) -> bool:
        """
        Send a message to a specific connection.
        
        Args:
            connection_id: Connection identifier
            message: Message to send
            
        Returns:
            bool: True if message sent successfully
        """
        if connection_id not in self.connections:
            return False
        
        try:
            connection_info = self.connections[connection_id]
            message_json = message.model_dump_json()
            await connection_info.websocket.send_text(message_json)
            return True
            
        except WebSocketDisconnect:
            logger.info(f"WebSocket disconnected during send: {connection_id}")
            await self.disconnect(connection_id)
            return False
        except Exception as e:
            logger.error(f"Error sending message to {connection_id}: {str(e)}")
            await self.disconnect(connection_id)
            return False
    
    async def _handle_heartbeat(self, connection_id: str):
        """Handle heartbeat message from connection."""
        if connection_id in self.connections:
            self.connections[connection_id].last_heartbeat = datetime.now()
            
            # Send heartbeat response
            await self._send_to_connection(
                connection_id,
                WebSocketMessage(
                    type=MessageType.HEARTBEAT,
                    data={"status": "alive"}
                )
            )
    
    async def _heartbeat_monitor(self):
        """Monitor connection heartbeats."""
        while True:
            try:
                await asyncio.sleep(30)  # Check every 30 seconds
                
                current_time = datetime.now()
                stale_connections = []
                
                for connection_id, connection_info in self.connections.items():
                    # Check if connection is stale (no heartbeat for 2 minutes)
                    if (current_time - connection_info.last_heartbeat).total_seconds() > 120:
                        stale_connections.append(connection_id)
                
                # Disconnect stale connections
                for connection_id in stale_connections:
                    logger.info(f"Disconnecting stale connection: {connection_id}")
                    await self.disconnect(connection_id)
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in heartbeat monitor: {str(e)}")
    
    async def _cleanup_stale_connections(self):
        """Clean up stale connections and subscriptions."""
        while True:
            try:
                await asyncio.sleep(300)  # Clean up every 5 minutes
                
                # Clean up empty exercise subscriber sets
                empty_exercises = [
                    exercise_id for exercise_id, subscribers in self.exercise_subscribers.items()
                    if not subscribers
                ]
                
                for exercise_id in empty_exercises:
                    del self.exercise_subscribers[exercise_id]
                
                if empty_exercises:
                    logger.info(f"Cleaned up {len(empty_exercises)} empty exercise subscriptions")
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cleanup task: {str(e)}")


# Global connection manager instance - will be initialized with proper dependencies
connection_manager: Optional[WebSocketConnectionManager] = None

def get_connection_manager() -> WebSocketConnectionManager:
    """Get or create the global connection manager instance."""
    global connection_manager
    if connection_manager is None:
        connection_manager = WebSocketConnectionManager()
    return connection_manager