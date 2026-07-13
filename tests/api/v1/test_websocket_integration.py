"""
Integration tests for WebSocket real-time communication.
Tests WebSocket connection, authentication, and message broadcasting.
"""
import pytest
import asyncio
import json
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient
from fastapi.websockets import WebSocket

from src.services.websocket.connection_manager import (
    WebSocketConnectionManager, WebSocketMessage, MessageType, ConnectionInfo
)
from src.services.websocket.exercise_notifier import ExerciseNotifier
from src.services.websocket.auth_handler import WebSocketAuthHandler
from src.core.interfaces.auth_models import User, UserRole
from src.core.interfaces.data_models import SecurityFinding, Severity, ExerciseStatus, FindingType


class TestWebSocketConnectionManager:
    """Test WebSocket connection management."""
    
    @pytest.fixture
    def connection_manager(self):
        """Create connection manager for testing."""
        mock_auth_service = MagicMock()
        return WebSocketConnectionManager(auth_service=mock_auth_service)
    
    @pytest.fixture
    def mock_websocket(self):
        """Create mock WebSocket."""
        websocket = MagicMock(spec=WebSocket)
        websocket.accept = AsyncMock()
        websocket.send_text = AsyncMock()
        websocket.close = AsyncMock()
        return websocket
    
    @pytest.fixture
    def mock_user(self):
        """Create mock user for testing."""
        return User(
            id="test_user_1",
            username="testuser",
            email="test@example.com",
            full_name="Test User",
            password_hash="hashed_password",
            role=UserRole.SECURITY_ANALYST
        )
    
    @pytest.mark.asyncio
    async def test_connect_websocket(self, connection_manager, mock_websocket):
        """Test WebSocket connection establishment."""
        connection_id = "test_conn_1"
        
        # Test connection
        result = await connection_manager.connect(mock_websocket, connection_id)
        
        assert result is True
        assert connection_id in connection_manager.connections
        mock_websocket.accept.assert_called_once()
        mock_websocket.send_text.assert_called_once()
        
        # Verify auth required message was sent
        sent_message = json.loads(mock_websocket.send_text.call_args[0][0])
        assert sent_message["type"] == MessageType.AUTH_REQUIRED.value
    
    @pytest.mark.asyncio
    async def test_disconnect_websocket(self, connection_manager, mock_websocket):
        """Test WebSocket disconnection."""
        connection_id = "test_conn_1"
        
        # Connect first
        await connection_manager.connect(mock_websocket, connection_id)
        assert connection_id in connection_manager.connections
        
        # Disconnect
        await connection_manager.disconnect(connection_id)
        
        assert connection_id not in connection_manager.connections
        mock_websocket.close.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_authenticate_connection(self, connection_manager, mock_websocket, mock_user):
        """Test WebSocket authentication."""
        connection_id = "test_conn_1"
        token = "valid_token"
        
        # Connect first
        await connection_manager.connect(mock_websocket, connection_id)
        
        # Mock auth service
        connection_manager.auth_service.verify_token = AsyncMock(return_value=mock_user)
        result = await connection_manager.authenticate_connection(connection_id, token)
        
        assert result is True
        connection_info = connection_manager.connections[connection_id]
        assert connection_info.is_authenticated is True
        assert connection_info.user == mock_user
        
        # Verify success message was sent
        assert mock_websocket.send_text.call_count >= 2  # Auth required + auth success
    
    @pytest.mark.asyncio
    async def test_authenticate_connection_invalid_token(self, connection_manager, mock_websocket):
        """Test WebSocket authentication with invalid token."""
        connection_id = "test_conn_1"
        token = "invalid_token"
        
        # Connect first
        await connection_manager.connect(mock_websocket, connection_id)
        
        # Mock auth service to return None (invalid token)
        connection_manager.auth_service.verify_token = AsyncMock(return_value=None)
        result = await connection_manager.authenticate_connection(connection_id, token)
        
        assert result is False
        connection_info = connection_manager.connections[connection_id]
        assert connection_info.is_authenticated is False
        assert connection_info.user is None
    
    @pytest.mark.asyncio
    async def test_subscribe_to_exercise(self, connection_manager, mock_websocket, mock_user):
        """Test subscribing to exercise updates."""
        connection_id = "test_conn_1"
        exercise_id = "test_exercise_1"
        
        # Connect and authenticate
        await connection_manager.connect(mock_websocket, connection_id)
        connection_manager.connections[connection_id].user = mock_user
        connection_manager.connections[connection_id].is_authenticated = True
        
        # Subscribe to exercise
        result = await connection_manager.subscribe_to_exercise(connection_id, exercise_id)
        
        assert result is True
        assert exercise_id in connection_manager.exercise_subscribers
        assert connection_id in connection_manager.exercise_subscribers[exercise_id]
        assert exercise_id in connection_manager.connections[connection_id].subscribed_exercises
    
    @pytest.mark.asyncio
    async def test_subscribe_unauthenticated(self, connection_manager, mock_websocket):
        """Test subscribing without authentication."""
        connection_id = "test_conn_1"
        exercise_id = "test_exercise_1"
        
        # Connect but don't authenticate
        await connection_manager.connect(mock_websocket, connection_id)
        
        # Try to subscribe
        result = await connection_manager.subscribe_to_exercise(connection_id, exercise_id)
        
        assert result is False
        assert exercise_id not in connection_manager.exercise_subscribers
    
    @pytest.mark.asyncio
    async def test_broadcast_exercise_update(self, connection_manager, mock_websocket, mock_user):
        """Test broadcasting exercise updates."""
        connection_id = "test_conn_1"
        exercise_id = "test_exercise_1"
        
        # Connect, authenticate, and subscribe
        await connection_manager.connect(mock_websocket, connection_id)
        connection_manager.connections[connection_id].user = mock_user
        connection_manager.connections[connection_id].is_authenticated = True
        await connection_manager.subscribe_to_exercise(connection_id, exercise_id)
        
        # Broadcast update
        message = WebSocketMessage(
            type=MessageType.EXERCISE_STATUS,
            data={"status": "running", "message": "Test update"}
        )
        
        await connection_manager.broadcast_exercise_update(exercise_id, message)
        
        # Verify message was sent
        assert mock_websocket.send_text.call_count >= 2  # Auth required + broadcast message
        
        # Check the broadcast message
        broadcast_calls = [call for call in mock_websocket.send_text.call_args_list 
                          if "exercise_status" in str(call)]
        assert len(broadcast_calls) > 0
    
    @pytest.mark.asyncio
    async def test_handle_message_authenticate(self, connection_manager, mock_websocket, mock_user):
        """Test handling authenticate message."""
        connection_id = "test_conn_1"
        
        # Connect first
        await connection_manager.connect(mock_websocket, connection_id)
        
        # Handle authenticate message
        message_data = {
            "type": "authenticate",
            "token": "valid_token"
        }
        
        connection_manager.auth_service.verify_token = AsyncMock(return_value=mock_user)
        await connection_manager.handle_message(connection_id, message_data)
        
        # Verify authentication
        connection_info = connection_manager.connections[connection_id]
        assert connection_info.is_authenticated is True
        assert connection_info.user == mock_user
    
    @pytest.mark.asyncio
    async def test_handle_message_subscribe(self, connection_manager, mock_websocket, mock_user):
        """Test handling subscribe message."""
        connection_id = "test_conn_1"
        exercise_id = "test_exercise_1"
        
        # Connect and authenticate
        await connection_manager.connect(mock_websocket, connection_id)
        connection_manager.connections[connection_id].user = mock_user
        connection_manager.connections[connection_id].is_authenticated = True
        
        # Handle subscribe message
        message_data = {
            "type": "subscribe_exercise",
            "exercise_id": exercise_id
        }
        
        await connection_manager.handle_message(connection_id, message_data)
        
        # Verify subscription
        assert exercise_id in connection_manager.exercise_subscribers
        assert connection_id in connection_manager.exercise_subscribers[exercise_id]
    
    @pytest.mark.asyncio
    async def test_handle_message_heartbeat(self, connection_manager, mock_websocket):
        """Test handling heartbeat message."""
        connection_id = "test_conn_1"
        
        # Connect first
        await connection_manager.connect(mock_websocket, connection_id)
        original_heartbeat = connection_manager.connections[connection_id].last_heartbeat
        
        # Wait a bit to ensure timestamp difference
        await asyncio.sleep(0.1)
        
        # Handle heartbeat message
        message_data = {"type": "heartbeat"}
        await connection_manager.handle_message(connection_id, message_data)
        
        # Verify heartbeat was updated
        new_heartbeat = connection_manager.connections[connection_id].last_heartbeat
        assert new_heartbeat > original_heartbeat
        
        # Verify heartbeat response was sent
        heartbeat_calls = [call for call in mock_websocket.send_text.call_args_list 
                          if "heartbeat" in str(call)]
        assert len(heartbeat_calls) > 0


class TestExerciseNotifier:
    """Test exercise notification service."""
    
    @pytest.fixture
    def exercise_notifier(self):
        """Create exercise notifier for testing."""
        return ExerciseNotifier()
    
    @pytest.fixture
    def mock_connection_manager(self):
        """Create mock connection manager."""
        manager = MagicMock()
        manager.broadcast_exercise_update = AsyncMock()
        manager.broadcast_system_notification = AsyncMock()
        return manager
    
    @pytest.mark.asyncio
    async def test_notify_exercise_started(self, exercise_notifier, mock_connection_manager):
        """Test exercise started notification."""
        exercise_notifier.connection_manager = mock_connection_manager
        
        exercise_id = "test_exercise_1"
        target_config = {"domain": "example.com"}
        
        await exercise_notifier.notify_exercise_started(exercise_id, target_config)
        
        # Verify broadcast was called
        mock_connection_manager.broadcast_exercise_update.assert_called_once()
        call_args = mock_connection_manager.broadcast_exercise_update.call_args
        
        assert call_args[0][0] == exercise_id  # exercise_id
        message = call_args[0][1]  # message
        assert message.type == MessageType.EXERCISE_STATUS
        assert message.data["status"] == ExerciseStatus.RUNNING.value
    
    @pytest.mark.asyncio
    async def test_notify_exercise_progress(self, exercise_notifier, mock_connection_manager):
        """Test exercise progress notification."""
        exercise_notifier.connection_manager = mock_connection_manager
        
        exercise_id = "test_exercise_1"
        current_step = "Reconnaissance"
        progress = 25.0
        
        await exercise_notifier.notify_exercise_progress(exercise_id, current_step, progress)
        
        # Verify broadcast was called
        mock_connection_manager.broadcast_exercise_update.assert_called_once()
        call_args = mock_connection_manager.broadcast_exercise_update.call_args
        
        assert call_args[0][0] == exercise_id
        message = call_args[0][1]
        assert message.type == MessageType.EXERCISE_PROGRESS
        assert message.data["current_step"] == current_step
        assert message.data["progress"] == progress
    
    @pytest.mark.asyncio
    async def test_notify_security_finding(self, exercise_notifier, mock_connection_manager):
        """Test security finding notification."""
        exercise_notifier.connection_manager = mock_connection_manager
        
        exercise_id = "test_exercise_1"
        finding = SecurityFinding(
            id="finding_1",
            title="SQL Injection",
            description="SQL injection vulnerability found",
            severity=Severity.HIGH,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=8.5,
            affected_assets=["web-server-1"],
            remediation="Use parameterized queries",
            module_source="vulnerability_scanner"
        )
        
        await exercise_notifier.notify_security_finding(exercise_id, finding)
        
        # Verify broadcast was called
        mock_connection_manager.broadcast_exercise_update.assert_called_once()
        call_args = mock_connection_manager.broadcast_exercise_update.call_args
        
        assert call_args[0][0] == exercise_id
        message = call_args[0][1]
        assert message.type == MessageType.EXERCISE_FINDING
        assert message.data["finding"]["title"] == finding.title
        assert message.data["finding"]["severity"] == finding.severity
    
    @pytest.mark.asyncio
    async def test_notify_exercise_completed(self, exercise_notifier, mock_connection_manager):
        """Test exercise completed notification."""
        exercise_notifier.connection_manager = mock_connection_manager
        
        exercise_id = "test_exercise_1"
        status = ExerciseStatus.COMPLETED
        summary = {"findings_count": 5, "high_risk_count": 2}
        
        await exercise_notifier.notify_exercise_completed(exercise_id, status, summary)
        
        # Verify broadcast was called
        mock_connection_manager.broadcast_exercise_update.assert_called_once()
        call_args = mock_connection_manager.broadcast_exercise_update.call_args
        
        assert call_args[0][0] == exercise_id
        message = call_args[0][1]
        assert message.type == MessageType.EXERCISE_COMPLETED
        assert message.data["status"] == status.value
        assert message.data["summary"] == summary
    
    @pytest.mark.asyncio
    async def test_notify_system_alert(self, exercise_notifier, mock_connection_manager):
        """Test system alert notification."""
        exercise_notifier.connection_manager = mock_connection_manager
        
        alert_message = "System maintenance scheduled"
        level = "warning"
        
        await exercise_notifier.notify_system_alert(alert_message, level)
        
        # Verify broadcast was called
        mock_connection_manager.broadcast_system_notification.assert_called_once()
        call_args = mock_connection_manager.broadcast_system_notification.call_args
        
        message = call_args[0][0]
        assert message.type == MessageType.SYSTEM_NOTIFICATION
        assert message.data["message"] == alert_message
        assert message.data["level"] == level


class TestWebSocketAuthHandler:
    """Test WebSocket authentication handler."""
    
    @pytest.fixture
    def auth_handler(self):
        """Create auth handler for testing."""
        mock_auth_service = MagicMock()
        mock_rbac_service = MagicMock()
        return WebSocketAuthHandler(auth_service=mock_auth_service, rbac_service=mock_rbac_service)
    
    @pytest.fixture
    def mock_user(self):
        """Create mock user for testing."""
        return User(
            id="test_user_1",
            username="testuser",
            email="test@example.com",
            full_name="Test User",
            password_hash="hashed_password",
            role=UserRole.SECURITY_ANALYST,
            is_active=True
        )
    
    @pytest.mark.asyncio
    async def test_authenticate_token_valid(self, auth_handler, mock_user):
        """Test token authentication with valid token."""
        token = "valid_token"
        connection_id = "test_conn_1"
        
        auth_handler.auth_service.verify_token = AsyncMock(return_value=mock_user)
        result = await auth_handler.authenticate_token(token, connection_id)
        
        assert result == mock_user
    
    @pytest.mark.asyncio
    async def test_authenticate_token_invalid(self, auth_handler):
        """Test token authentication with invalid token."""
        token = "invalid_token"
        connection_id = "test_conn_1"
        
        auth_handler.auth_service.verify_token = AsyncMock(return_value=None)
        result = await auth_handler.authenticate_token(token, connection_id)
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_authenticate_token_inactive_user(self, auth_handler, mock_user):
        """Test token authentication with inactive user."""
        token = "valid_token"
        connection_id = "test_conn_1"
        mock_user.is_active = False
        
        auth_handler.auth_service.verify_token = AsyncMock(return_value=mock_user)
        result = await auth_handler.authenticate_token(token, connection_id)
        
        assert result is None
    
    @pytest.mark.asyncio
    async def test_check_exercise_permission(self, auth_handler, mock_user):
        """Test exercise permission checking."""
        exercise_id = "test_exercise_1"
        
        auth_handler.rbac_service.check_permission = AsyncMock(return_value=True)
        result = await auth_handler.check_exercise_permission(mock_user, exercise_id, "read")
        
        assert result is True
        auth_handler.rbac_service.check_permission.assert_called_once_with(
            mock_user.id, "exercises:read"
        )
    
    @pytest.mark.asyncio
    async def test_check_system_permission(self, auth_handler, mock_user):
        """Test system permission checking."""
        auth_handler.rbac_service.check_permission = AsyncMock(return_value=True)
        result = await auth_handler.check_system_permission(mock_user, "admin")
        
        assert result is True
        auth_handler.rbac_service.check_permission.assert_called_once_with(
            mock_user.id, "system:admin"
        )
    
    def test_rate_limiting(self, auth_handler):
        """Test rate limiting functionality."""
        connection_id = "test_conn_1"
        
        # Should allow initial attempts
        for i in range(5):
            assert auth_handler._check_rate_limit(connection_id) is True
            auth_handler._record_attempt(connection_id, False)
        
        # Should block after max attempts
        assert auth_handler._check_rate_limit(connection_id) is False


class TestWebSocketIntegration:
    """Integration tests for complete WebSocket functionality."""
    
    @pytest.mark.asyncio
    async def test_full_websocket_flow(self):
        """Test complete WebSocket flow from connection to notification."""
        # This would be a more complex integration test
        # that tests the entire flow in a real FastAPI test environment
        
        # For now, we'll test the key components work together
        mock_auth_service = MagicMock()
        connection_manager = WebSocketConnectionManager(auth_service=mock_auth_service)
        exercise_notifier = ExerciseNotifier()
        
        # Mock WebSocket
        mock_websocket = MagicMock(spec=WebSocket)
        mock_websocket.accept = AsyncMock()
        mock_websocket.send_text = AsyncMock()
        
        # Mock user
        mock_user = User(
            id="test_user_1",
            username="testuser",
            email="test@example.com",
            full_name="Test User",
            password_hash="hashed_password",
            role=UserRole.SECURITY_ANALYST
        )
        
        connection_id = "test_conn_1"
        exercise_id = "test_exercise_1"
        
        # Connect
        await connection_manager.connect(mock_websocket, connection_id)
        
        # Authenticate
        connection_manager.auth_service.verify_token = AsyncMock(return_value=mock_user)
        await connection_manager.authenticate_connection(connection_id, "valid_token")
        
        # Subscribe to exercise
        await connection_manager.subscribe_to_exercise(connection_id, exercise_id)
        
        # Send notification through exercise notifier
        exercise_notifier.connection_manager = connection_manager
        await exercise_notifier.notify_exercise_started(exercise_id, {"domain": "example.com"})
        
        # Verify the flow worked
        assert connection_id in connection_manager.connections
        assert connection_manager.connections[connection_id].is_authenticated
        assert exercise_id in connection_manager.exercise_subscribers
        assert connection_id in connection_manager.exercise_subscribers[exercise_id]
        
        # Verify messages were sent
        assert mock_websocket.send_text.call_count >= 3  # Auth required + auth success + notification


if __name__ == "__main__":
    pytest.main([__file__])