"""
Unit tests for error monitoring and alerting system.
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock, patch

from src.core.error_handling.error_monitoring import (
    ErrorMonitor, ErrorPattern, Alert, AlertLevel, AlertHandler,
    LogAlertHandler, EmailAlertHandler, WebhookAlertHandler
)
from src.core.error_handling.error_types import (
    RedTeamError, SecurityError, NetworkError, ToolError, ErrorSeverity, ErrorCategory
)
from src.core.error_handling.error_context import ErrorContext


class TestErrorPattern:
    """Test cases for ErrorPattern class."""
    
    def test_error_pattern_creation(self):
        """Test error pattern creation."""
        pattern = ErrorPattern(
            name="test_pattern",
            description="Test pattern description",
            conditions={"severity": ErrorSeverity.HIGH},
            alert_level=AlertLevel.WARNING,
            threshold_count=5,
            time_window_minutes=10
        )
        
        assert pattern.name == "test_pattern"
        assert pattern.description == "Test pattern description"
        assert pattern.conditions["severity"] == ErrorSeverity.HIGH
        assert pattern.alert_level == AlertLevel.WARNING
        assert pattern.threshold_count == 5
        assert pattern.time_window_minutes == 10
        assert pattern.enabled is True


class TestAlert:
    """Test cases for Alert class."""
    
    def test_alert_creation(self):
        """Test alert creation."""
        alert = Alert(
            id="test_alert_123",
            pattern_name="test_pattern",
            alert_level=AlertLevel.ERROR,
            message="Test alert message",
            error_count=3,
            first_occurrence=datetime.now(),
            last_occurrence=datetime.now()
        )
        
        assert alert.id == "test_alert_123"
        assert alert.pattern_name == "test_pattern"
        assert alert.alert_level == AlertLevel.ERROR
        assert alert.message == "Test alert message"
        assert alert.error_count == 3
        assert alert.acknowledged is False
        assert alert.resolved is False


class TestLogAlertHandler:
    """Test cases for LogAlertHandler class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.handler = LogAlertHandler()
    
    def test_send_alert(self):
        """Test sending alert to log."""
        alert = Alert(
            id="log_test_alert",
            pattern_name="test_pattern",
            alert_level=AlertLevel.WARNING,
            message="Test log alert",
            error_count=1,
            first_occurrence=datetime.now(),
            last_occurrence=datetime.now()
        )
        
        with patch.object(self.handler.logger, 'log') as mock_log:
            self.handler.send_alert(alert)
            
            mock_log.assert_called_once()
            call_args = mock_log.call_args
            assert "ALERT [WARNING]" in call_args[0][1]
            assert "test_pattern" in call_args[0][1]
    
    @pytest.mark.asyncio
    async def test_send_alert_async(self):
        """Test sending alert to log asynchronously."""
        alert = Alert(
            id="async_log_test_alert",
            pattern_name="async_test_pattern",
            alert_level=AlertLevel.ERROR,
            message="Test async log alert",
            error_count=1,
            first_occurrence=datetime.now(),
            last_occurrence=datetime.now()
        )
        
        with patch.object(self.handler.logger, 'log') as mock_log:
            await self.handler.send_alert_async(alert)
            
            mock_log.assert_called_once()


class TestEmailAlertHandler:
    """Test cases for EmailAlertHandler class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        smtp_config = {
            "host": "smtp.example.com",
            "port": 587,
            "username": "test@example.com",
            "password": "password"
        }
        self.handler = EmailAlertHandler(smtp_config)
    
    def test_send_alert(self):
        """Test sending alert via email."""
        alert = Alert(
            id="email_test_alert",
            pattern_name="email_test_pattern",
            alert_level=AlertLevel.CRITICAL,
            message="Test email alert",
            error_count=1,
            first_occurrence=datetime.now(),
            last_occurrence=datetime.now()
        )
        
        with patch.object(self.handler.logger, 'info') as mock_log:
            self.handler.send_alert(alert)
            
            mock_log.assert_called_once()
            assert "Would send email alert" in mock_log.call_args[0][0]


class TestWebhookAlertHandler:
    """Test cases for WebhookAlertHandler class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.handler = WebhookAlertHandler(
            webhook_url="https://hooks.example.com/webhook",
            headers={"Authorization": "Bearer token123"}
        )
    
    def test_send_alert(self):
        """Test sending alert via webhook."""
        alert = Alert(
            id="webhook_test_alert",
            pattern_name="webhook_test_pattern",
            alert_level=AlertLevel.INFO,
            message="Test webhook alert",
            error_count=1,
            first_occurrence=datetime.now(),
            last_occurrence=datetime.now()
        )
        
        with patch.object(self.handler.logger, 'info') as mock_log:
            self.handler.send_alert(alert)
            
            mock_log.assert_called_once()
            assert "Would send webhook alert" in mock_log.call_args[0][0]


class TestErrorMonitor:
    """Test cases for ErrorMonitor class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.monitor = ErrorMonitor()
        self.mock_handler = Mock(spec=AlertHandler)
        self.monitor.add_alert_handler(self.mock_handler)
    
    def test_initialization(self):
        """Test error monitor initialization."""
        assert len(self.monitor.patterns) > 0  # Should have default patterns
        assert len(self.monitor.alert_handlers) > 0
        assert len(self.monitor.active_alerts) == 0
        assert len(self.monitor.error_history) == 0
    
    def test_add_pattern(self):
        """Test adding error monitoring pattern."""
        pattern = ErrorPattern(
            name="custom_pattern",
            description="Custom test pattern",
            conditions={"category": ErrorCategory.TOOL},
            alert_level=AlertLevel.WARNING
        )
        
        self.monitor.add_pattern(pattern)
        
        assert "custom_pattern" in self.monitor.patterns
        assert self.monitor.patterns["custom_pattern"] == pattern
    
    def test_remove_pattern(self):
        """Test removing error monitoring pattern."""
        pattern = ErrorPattern(
            name="removable_pattern",
            description="Pattern to be removed",
            conditions={},
            alert_level=AlertLevel.INFO
        )
        
        self.monitor.add_pattern(pattern)
        assert "removable_pattern" in self.monitor.patterns
        
        result = self.monitor.remove_pattern("removable_pattern")
        assert result is True
        assert "removable_pattern" not in self.monitor.patterns
        
        # Try to remove non-existent pattern
        result = self.monitor.remove_pattern("non_existent")
        assert result is False
    
    def test_record_error_creates_history(self):
        """Test that recording error creates history entry."""
        error = NetworkError("Test network error")
        context = ErrorContext(
            error_id=error.error_id,
            exercise_id="test_exercise",
            module_name="test_module",
            operation="test_operation"
        )
        
        self.monitor.record_error(error, context, recovery_successful=True)
        
        assert len(self.monitor.error_history) == 1
        
        error_record = self.monitor.error_history[0]
        assert error_record["error_id"] == error.error_id
        assert error_record["exercise_id"] == "test_exercise"
        assert error_record["module_name"] == "test_module"
        assert error_record["recovery_successful"] is True
    
    def test_critical_error_triggers_alert(self):
        """Test that critical errors trigger alerts."""
        critical_error = SecurityError("Critical security violation")
        context = ErrorContext(
            error_id=critical_error.error_id,
            exercise_id="security_test",
            module_name="security_module"
        )
        
        self.monitor.record_error(critical_error, context)
        
        # Should have created an alert
        assert len(self.monitor.active_alerts) > 0
        
        # Should have called alert handler
        self.mock_handler.send_alert.assert_called()
    
    def test_high_error_rate_triggers_alert(self):
        """Test that high error rate triggers alert."""
        # Generate multiple errors quickly
        for i in range(12):  # Above the default threshold of 10
            error = NetworkError(f"Network error {i}")
            context = ErrorContext(
                error_id=error.error_id,
                exercise_id="rate_test",
                module_name="network_module"
            )
            self.monitor.record_error(error, context)
        
        # Should have triggered high error rate alert
        high_rate_alerts = [
            alert for alert in self.monitor.active_alerts.values()
            if alert.pattern_name == "high_error_rate"
        ]
        assert len(high_rate_alerts) > 0
    
    def test_repeated_failures_in_same_module(self):
        """Test detection of repeated failures in same module."""
        # Generate multiple errors in same module
        for i in range(6):  # Above the default threshold of 5
            error = ToolError(f"Tool error {i}")
            context = ErrorContext(
                error_id=error.error_id,
                exercise_id="module_test",
                module_name="failing_module"
            )
            self.monitor.record_error(error, context, recovery_successful=False)
        
        # Should have triggered repeated failures alert
        repeated_failure_alerts = [
            alert for alert in self.monitor.active_alerts.values()
            if alert.pattern_name == "repeated_failures"
        ]
        assert len(repeated_failure_alerts) > 0
    
    def test_recovery_failure_pattern(self):
        """Test detection of recovery failure pattern."""
        # Generate multiple recovery failures
        for i in range(4):  # Above the default threshold of 3
            error = NetworkError(f"Recovery failure {i}")
            context = ErrorContext(
                error_id=error.error_id,
                exercise_id="recovery_test",
                module_name="network_module"
            )
            self.monitor.record_error(error, context, recovery_successful=False)
        
        # Should have triggered recovery failures alert
        recovery_failure_alerts = [
            alert for alert in self.monitor.active_alerts.values()
            if alert.pattern_name == "recovery_failures"
        ]
        assert len(recovery_failure_alerts) > 0
    
    def test_acknowledge_alert(self):
        """Test acknowledging alerts."""
        # Create an alert
        critical_error = SecurityError("Test security error")
        context = ErrorContext(error_id=critical_error.error_id, exercise_id="ack_test")
        self.monitor.record_error(critical_error, context)
        
        # Get the alert ID
        alert_id = list(self.monitor.active_alerts.keys())[0]
        
        # Acknowledge the alert
        result = self.monitor.acknowledge_alert(alert_id, "test_user")
        assert result is True
        
        alert = self.monitor.active_alerts[alert_id]
        assert alert.acknowledged is True
        
        # Try to acknowledge non-existent alert
        result = self.monitor.acknowledge_alert("non_existent", "test_user")
        assert result is False
    
    def test_resolve_alert(self):
        """Test resolving alerts."""
        # Create an alert
        critical_error = SecurityError("Test security error")
        context = ErrorContext(error_id=critical_error.error_id, exercise_id="resolve_test")
        self.monitor.record_error(critical_error, context)
        
        # Get the alert ID
        alert_id = list(self.monitor.active_alerts.keys())[0]
        
        # Resolve the alert
        result = self.monitor.resolve_alert(alert_id, "test_user")
        assert result is True
        
        alert = self.monitor.active_alerts[alert_id]
        assert alert.resolved is True
        assert alert.acknowledged is True
    
    def test_get_active_alerts(self):
        """Test getting active alerts."""
        # Create alerts of different levels
        critical_error = SecurityError("Critical error")
        warning_error = NetworkError("Warning error")
        
        context1 = ErrorContext(error_id=critical_error.error_id, exercise_id="alert_test1")
        context2 = ErrorContext(error_id=warning_error.error_id, exercise_id="alert_test2")
        
        self.monitor.record_error(critical_error, context1)
        
        # Generate enough network errors to trigger warning
        for i in range(12):
            error = NetworkError(f"Network error {i}")
            context = ErrorContext(error_id=error.error_id, exercise_id="alert_test2")
            self.monitor.record_error(error, context)
        
        # Get all active alerts
        all_alerts = self.monitor.get_active_alerts()
        assert len(all_alerts) > 0
        
        # Get only critical alerts
        critical_alerts = self.monitor.get_active_alerts(AlertLevel.CRITICAL)
        assert len(critical_alerts) > 0
        assert all(alert.alert_level == AlertLevel.CRITICAL for alert in critical_alerts)
    
    def test_get_alert_statistics(self):
        """Test getting alert statistics."""
        # Create some alerts
        critical_error = SecurityError("Critical error")
        context = ErrorContext(error_id=critical_error.error_id, exercise_id="stats_test")
        self.monitor.record_error(critical_error, context)
        
        stats = self.monitor.get_alert_statistics()
        
        assert "total_active_alerts" in stats
        assert "alerts_by_level" in stats
        assert "alerts_by_pattern" in stats
        assert "acknowledged_alerts" in stats
        assert "unacknowledged_alerts" in stats
        
        assert stats["total_active_alerts"] > 0
        assert stats["alerts_by_level"]["critical"] > 0
    
    def test_cleanup_resolved_alerts(self):
        """Test cleaning up old resolved alerts."""
        # Create and resolve an old alert
        old_error = SecurityError("Old error")
        context = ErrorContext(error_id=old_error.error_id, exercise_id="cleanup_test")
        self.monitor.record_error(old_error, context)
        
        alert_id = list(self.monitor.active_alerts.keys())[0]
        alert = self.monitor.active_alerts[alert_id]
        
        # Mark as resolved and old
        alert.resolved = True
        alert.last_occurrence = datetime.now() - timedelta(hours=25)
        
        # Create a recent resolved alert
        recent_error = SecurityError("Recent error")
        context2 = ErrorContext(error_id=recent_error.error_id, exercise_id="cleanup_test2")
        self.monitor.record_error(recent_error, context2)
        
        recent_alert_id = [aid for aid in self.monitor.active_alerts.keys() if aid != alert_id][0]
        recent_alert = self.monitor.active_alerts[recent_alert_id]
        recent_alert.resolved = True
        recent_alert.last_occurrence = datetime.now() - timedelta(hours=1)
        
        # Cleanup old alerts
        removed_count = self.monitor.cleanup_resolved_alerts(max_age_hours=24)
        
        assert removed_count == 1
        assert alert_id not in self.monitor.active_alerts
        assert recent_alert_id in self.monitor.active_alerts
    
    def test_get_error_trends(self):
        """Test getting error trends."""
        # Generate errors of different types
        for i in range(3):
            network_error = NetworkError(f"Network error {i}")
            context = ErrorContext(error_id=network_error.error_id, exercise_id="trends_test")
            self.monitor.record_error(network_error, context, recovery_successful=True)
        
        for i in range(2):
            tool_error = ToolError(f"Tool error {i}")
            context = ErrorContext(error_id=tool_error.error_id, exercise_id="trends_test")
            self.monitor.record_error(tool_error, context, recovery_successful=False)
        
        trends = self.monitor.get_error_trends(hours=1)
        
        assert trends["total_errors"] == 5
        assert "network" in trends["errors_by_category"]
        assert "tool" in trends["errors_by_category"]
        assert trends["errors_by_category"]["network"] == 3
        assert trends["errors_by_category"]["tool"] == 2
        assert trends["recovery_success_rate"] == 0.6  # 3 out of 5 successful
    
    def test_error_history_size_limit(self):
        """Test that error history respects size limit."""
        # Set a small limit for testing
        self.monitor.max_history_size = 5
        
        # Generate more errors than the limit
        for i in range(10):
            error = NetworkError(f"Error {i}")
            context = ErrorContext(error_id=error.error_id, exercise_id="limit_test")
            self.monitor.record_error(error, context)
        
        # Should only keep the most recent errors
        assert len(self.monitor.error_history) == 5
        
        # Should have the most recent errors (5-9)
        error_messages = [record["error_id"] for record in self.monitor.error_history]
        assert all("Error" in msg for msg in error_messages)
    
    def test_pattern_matching_time_window(self):
        """Test that pattern matching respects time windows."""
        # Create a pattern with short time window
        pattern = ErrorPattern(
            name="short_window_test",
            description="Short time window test",
            conditions={"min_errors": 3},
            alert_level=AlertLevel.WARNING,
            time_window_minutes=1
        )
        self.monitor.add_pattern(pattern)
        
        # Generate errors outside the time window
        old_time = datetime.now() - timedelta(minutes=5)
        for i in range(2):
            error = NetworkError(f"Old error {i}")
            context = ErrorContext(error_id=error.error_id, exercise_id="window_test")
            self.monitor.record_error(error, context)
            # Manually set old timestamp
            self.monitor.error_history[-1]["timestamp"] = old_time
        
        # Generate recent error (should not trigger alert yet)
        recent_error = NetworkError("Recent error")
        context = ErrorContext(error_id=recent_error.error_id, exercise_id="window_test")
        self.monitor.record_error(recent_error, context)
        
        # Should not have triggered the pattern (only 1 recent error, need 3)
        pattern_alerts = [
            alert for alert in self.monitor.active_alerts.values()
            if alert.pattern_name == "short_window_test"
        ]
        assert len(pattern_alerts) == 0


class TestErrorMonitoringIntegration:
    """Integration tests for error monitoring system."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.monitor = ErrorMonitor()
        self.log_handler = LogAlertHandler()
        self.monitor.add_alert_handler(self.log_handler)
    
    def test_end_to_end_monitoring_flow(self):
        """Test complete monitoring flow from error to alert."""
        # Generate a security violation
        security_error = SecurityError(
            "Unauthorized access attempt",
            violation_type="unauthorized_access",
            target="admin_panel"
        )
        context = ErrorContext(
            error_id=security_error.error_id,
            exercise_id="integration_test",
            module_name="auth_module",
            operation="check_permissions"
        )
        
        with patch.object(self.log_handler.logger, 'log') as mock_log:
            self.monitor.record_error(security_error, context, recovery_successful=False)
            
            # Should have generated alert and logged it
            mock_log.assert_called()
            
            # Check alert was created
            security_alerts = [
                alert for alert in self.monitor.active_alerts.values()
                if alert.pattern_name == "security_violations"
            ]
            assert len(security_alerts) == 1
            
            alert = security_alerts[0]
            assert alert.alert_level == AlertLevel.CRITICAL
            assert "integration_test" in alert.affected_exercises
            assert "auth_module" in alert.affected_modules
    
    def test_multiple_alert_handlers(self):
        """Test that multiple alert handlers receive alerts."""
        # Add multiple handlers
        email_handler = Mock(spec=EmailAlertHandler)
        webhook_handler = Mock(spec=WebhookAlertHandler)
        
        self.monitor.add_alert_handler(email_handler)
        self.monitor.add_alert_handler(webhook_handler)
        
        # Generate critical error
        critical_error = SecurityError("Critical system breach")
        context = ErrorContext(error_id=critical_error.error_id, exercise_id="multi_handler_test")
        
        self.monitor.record_error(critical_error, context)
        
        # All handlers should have been called
        email_handler.send_alert.assert_called_once()
        webhook_handler.send_alert.assert_called_once()
    
    def test_alert_handler_failure_resilience(self):
        """Test that alert handler failures don't break monitoring."""
        # Add a failing handler
        failing_handler = Mock(spec=AlertHandler)
        failing_handler.send_alert.side_effect = Exception("Handler failed")
        
        self.monitor.add_alert_handler(failing_handler)
        
        # Generate error that should trigger alert
        error = SecurityError("Test error")
        context = ErrorContext(error_id=error.error_id, exercise_id="resilience_test")
        
        # Should not raise exception despite handler failure
        self.monitor.record_error(error, context)
        
        # Alert should still be created
        assert len(self.monitor.active_alerts) > 0
        
        # Failing handler should have been called
        failing_handler.send_alert.assert_called_once()