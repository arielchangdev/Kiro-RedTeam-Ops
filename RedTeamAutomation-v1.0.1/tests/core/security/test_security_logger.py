"""
安全日誌記錄系統測試
"""

import pytest
import json
import uuid
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

from src.core.security.security_logger import (
    SecurityLogger, SecurityEvent, SecurityEventType, SecurityEventSeverity
)


class TestSecurityEvent:
    """SecurityEvent 測試"""
    
    def test_security_event_creation(self):
        """測試安全事件建立"""
        event = SecurityEvent(
            event_id=str(uuid.uuid4()),
            event_type=SecurityEventType.AUTHENTICATION_SUCCESS,
            severity=SecurityEventSeverity.LOW,
            timestamp=datetime.utcnow(),
            user_id="test_user",
            session_id="test_session",
            source_ip="192.168.1.1",
            user_agent="test_agent",
            resource="authentication",
            action="login",
            result="success",
            details={"method": "password"}
        )
        
        assert event.event_type == SecurityEventType.AUTHENTICATION_SUCCESS
        assert event.severity == SecurityEventSeverity.LOW
        assert event.user_id == "test_user"
        assert event.action == "login"
        assert event.result == "success"
        assert event.details["method"] == "password"
    
    def test_security_event_to_dict(self):
        """測試安全事件轉換為字典"""
        timestamp = datetime.utcnow()
        event = SecurityEvent(
            event_id="test_id",
            event_type=SecurityEventType.AUTHENTICATION_FAILURE,
            severity=SecurityEventSeverity.MEDIUM,
            timestamp=timestamp,
            user_id="test_user",
            session_id=None,
            source_ip="192.168.1.1",
            user_agent=None,
            resource="authentication",
            action="login",
            result="failure",
            details={"reason": "invalid_password"},
            risk_score=3.0
        )
        
        event_dict = event.to_dict()
        
        assert event_dict["event_id"] == "test_id"
        assert event_dict["event_type"] == "auth_failure"
        assert event_dict["severity"] == "medium"
        assert event_dict["timestamp"] == timestamp.isoformat()
        assert event_dict["user_id"] == "test_user"
        assert event_dict["source_ip"] == "192.168.1.1"
        assert event_dict["risk_score"] == 3.0


class TestSecurityLogger:
    """SecurityLogger 測試"""
    
    @pytest.fixture
    def security_logger(self):
        """建立測試用安全日誌記錄器"""
        with patch('logging.FileHandler'), patch('logging.StreamHandler'):
            logger = SecurityLogger()
            logger.logger = Mock()
            return logger
    
    def test_log_security_event_critical(self, security_logger):
        """測試記錄嚴重安全事件"""
        event = SecurityEvent(
            event_id="test_id",
            event_type=SecurityEventType.SECURITY_VIOLATION,
            severity=SecurityEventSeverity.CRITICAL,
            timestamp=datetime.utcnow(),
            user_id="test_user",
            session_id=None,
            source_ip="192.168.1.1",
            user_agent=None,
            resource="system",
            action="violation",
            result="detected",
            details={"type": "unauthorized_access"}
        )
        
        security_logger.log_security_event(event)
        
        security_logger.logger.critical.assert_called_once()
        call_args = security_logger.logger.critical.call_args[0][0]
        assert "SECURITY_EVENT:" in call_args
        assert "security_violation" in call_args
    
    def test_log_security_event_high(self, security_logger):
        """測試記錄高危安全事件"""
        event = SecurityEvent(
            event_id="test_id",
            event_type=SecurityEventType.UNAUTHORIZED_ACCESS_ATTEMPT,
            severity=SecurityEventSeverity.HIGH,
            timestamp=datetime.utcnow(),
            user_id=None,
            session_id=None,
            source_ip="192.168.1.1",
            user_agent=None,
            resource="api",
            action="access_attempt",
            result="blocked",
            details={}
        )
        
        security_logger.log_security_event(event)
        
        security_logger.logger.error.assert_called_once()
    
    def test_log_security_event_medium(self, security_logger):
        """測試記錄中等安全事件"""
        event = SecurityEvent(
            event_id="test_id",
            event_type=SecurityEventType.AUTHENTICATION_FAILURE,
            severity=SecurityEventSeverity.MEDIUM,
            timestamp=datetime.utcnow(),
            user_id=None,
            session_id=None,
            source_ip="192.168.1.1",
            user_agent=None,
            resource="auth",
            action="login",
            result="failure",
            details={}
        )
        
        security_logger.log_security_event(event)
        
        security_logger.logger.warning.assert_called_once()
    
    def test_log_security_event_low(self, security_logger):
        """測試記錄低危安全事件"""
        event = SecurityEvent(
            event_id="test_id",
            event_type=SecurityEventType.AUTHENTICATION_SUCCESS,
            severity=SecurityEventSeverity.LOW,
            timestamp=datetime.utcnow(),
            user_id="test_user",
            session_id="session_123",
            source_ip="192.168.1.1",
            user_agent="browser",
            resource="auth",
            action="login",
            result="success",
            details={}
        )
        
        security_logger.log_security_event(event)
        
        security_logger.logger.info.assert_called_once()
    
    def test_log_authentication_success(self, security_logger):
        """測試記錄認證成功"""
        security_logger.log_authentication_success(
            user_id="test_user",
            session_id="session_123",
            source_ip="192.168.1.1",
            user_agent="test_browser"
        )
        
        security_logger.logger.info.assert_called_once()
        call_args = security_logger.logger.info.call_args[0][0]
        assert "auth_success" in call_args
        assert "test_user" in call_args
    
    def test_log_authentication_failure(self, security_logger):
        """測試記錄認證失敗"""
        security_logger.log_authentication_failure(
            username="test_user",
            source_ip="192.168.1.1",
            user_agent="test_browser",
            reason="invalid_password"
        )
        
        security_logger.logger.warning.assert_called_once()
        call_args = security_logger.logger.warning.call_args[0][0]
        assert "auth_failure" in call_args
        assert "invalid_password" in call_args
    
    def test_log_authorization_denied(self, security_logger):
        """測試記錄授權拒絕"""
        security_logger.log_authorization_denied(
            user_id="test_user",
            resource="sensitive_data",
            action="read",
            reason="insufficient_permissions"
        )
        
        security_logger.logger.warning.assert_called_once()
        call_args = security_logger.logger.warning.call_args[0][0]
        assert "auth_denied" in call_args
        assert "insufficient_permissions" in call_args
    
    def test_log_exercise_event_started(self, security_logger):
        """測試記錄演練開始事件"""
        security_logger.log_exercise_event(
            event_type=SecurityEventType.EXERCISE_STARTED,
            user_id="test_user",
            exercise_id="exercise_123",
            details={"target": "test.example.com"}
        )
        
        security_logger.logger.info.assert_called_once()
        call_args = security_logger.logger.info.call_args[0][0]
        assert "exercise_started" in call_args
        assert "exercise_123" in call_args
    
    def test_log_exercise_event_failed(self, security_logger):
        """測試記錄演練失敗事件"""
        security_logger.log_exercise_event(
            event_type=SecurityEventType.EXERCISE_FAILED,
            user_id="test_user",
            exercise_id="exercise_123",
            details={"error": "connection_timeout"}
        )
        
        security_logger.logger.warning.assert_called_once()
        call_args = security_logger.logger.warning.call_args[0][0]
        assert "exercise_failed" in call_args
        assert "connection_timeout" in call_args
    
    def test_log_security_violation(self, security_logger):
        """測試記錄安全違規"""
        security_logger.log_security_violation(
            user_id="test_user",
            violation_type="unauthorized_access",
            description="Attempted to access restricted resource",
            source_ip="192.168.1.1"
        )
        
        security_logger.logger.error.assert_called_once()
        call_args = security_logger.logger.error.call_args[0][0]
        assert "security_violation" in call_args
        assert "unauthorized_access" in call_args
    
    def test_log_data_access(self, security_logger):
        """測試記錄資料存取"""
        security_logger.log_data_access(
            user_id="test_user",
            resource="user_data",
            action="read",
            result="success",
            details={"record_count": 10}
        )
        
        security_logger.logger.info.assert_called_once()
        call_args = security_logger.logger.info.call_args[0][0]
        assert "data_access" in call_args
        assert "record_count" in call_args
    
    def test_log_security_event_exception_handling(self, security_logger):
        """測試日誌記錄異常處理"""
        # 模擬 JSON 序列化失敗
        event = SecurityEvent(
            event_id="test_id",
            event_type=SecurityEventType.AUTHENTICATION_SUCCESS,
            severity=SecurityEventSeverity.LOW,
            timestamp=datetime.utcnow(),
            user_id="test_user",
            session_id=None,
            source_ip=None,
            user_agent=None,
            resource="auth",
            action="login",
            result="success",
            details={"invalid": object()}  # 無法序列化的物件
        )
        
        security_logger.log_security_event(event)
        
        # 應該記錄錯誤
        security_logger.logger.error.assert_called_once()
        call_args = security_logger.logger.error.call_args[0][0]
        assert "Failed to log security event" in call_args


if __name__ == "__main__":
    pytest.main([__file__])