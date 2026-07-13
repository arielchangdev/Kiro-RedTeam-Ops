"""
Unit tests for the unified error handler.
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta

from src.core.error_handling.error_handler import (
    ErrorHandler, get_error_handler
)
from src.core.error_handling.error_types import (
    RedTeamError, SecurityError, NetworkError, ToolError, ErrorSeverity, ErrorCategory
)
from src.core.error_handling.error_context import ErrorContext, RecoveryAction


class TestErrorHandler:
    """Test cases for ErrorHandler class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.error_handler = ErrorHandler()
        self.mock_callback = Mock()
        self.mock_critical_callback = Mock()
    
    def test_initialization(self):
        """Test error handler initialization."""
        assert self.error_handler.context_manager is not None
        assert self.error_handler.recovery_manager is not None
        assert self.error_handler.retry_manager is not None
        assert len(self.error_handler.error_callbacks) == 0
        assert len(self.error_handler.critical_error_callbacks) == 0
        assert self.error_handler.error_stats["total_errors"] == 0
    
    def test_register_callbacks(self):
        """Test callback registration."""
        self.error_handler.register_error_callback(self.mock_callback)
        self.error_handler.register_critical_error_callback(self.mock_critical_callback)
        
        assert self.mock_callback in self.error_handler.error_callbacks
        assert self.mock_critical_callback in self.error_handler.critical_error_callbacks
    
    def test_handle_error_with_redteam_error(self):
        """Test handling RedTeam errors."""
        error = NetworkError("Connection failed", host="example.com", port=80)
        
        with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
            mock_recovery.return_value = "recovered_result"
            
            result = self.error_handler.handle_error(
                error=error,
                exercise_id="test_exercise",
                module_name="test_module",
                operation="test_operation"
            )
            
            assert result == "recovered_result"
            assert self.error_handler.error_stats["total_errors"] == 1
            assert self.error_handler.error_stats["handled_errors"] == 1
            mock_recovery.assert_called_once()
    
    def test_handle_error_with_standard_exception(self):
        """Test handling standard Python exceptions."""
        error = ConnectionError("Network connection failed")
        
        with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
            mock_recovery.return_value = "recovered_result"
            
            result = self.error_handler.handle_error(
                error=error,
                exercise_id="test_exercise",
                module_name="test_module",
                operation="test_operation"
            )
            
            assert result == "recovered_result"
            assert self.error_handler.error_stats["total_errors"] == 1
            mock_recovery.assert_called_once()
            
            # Check that error was wrapped
            call_args = mock_recovery.call_args[0]
            wrapped_error = call_args[0]
            assert isinstance(wrapped_error, NetworkError)
    
    def test_handle_critical_error(self):
        """Test handling critical errors."""
        self.error_handler.register_critical_error_callback(self.mock_critical_callback)
        
        critical_error = SecurityError("Unauthorized access detected", violation_type="access")
        
        with pytest.raises(SecurityError):
            self.error_handler.handle_error(
                error=critical_error,
                exercise_id="test_exercise",
                module_name="security_module",
                operation="check_authorization"
            )
        
        assert self.error_handler.error_stats["total_errors"] == 1
        assert self.error_handler.error_stats["unhandled_errors"] == 1
        self.mock_critical_callback.assert_called_once()
    
    def test_handle_error_with_recovery_failure(self):
        """Test handling errors when recovery fails."""
        error = ToolError("Tool execution failed", tool_name="nmap")
        
        with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
            mock_recovery.side_effect = Exception("Recovery failed")
            
            with pytest.raises(ToolError):
                self.error_handler.handle_error(
                    error=error,
                    exercise_id="test_exercise",
                    module_name="recon_module",
                    operation="port_scan"
                )
            
            assert self.error_handler.error_stats["total_errors"] == 1
            assert self.error_handler.error_stats["unhandled_errors"] == 1
            assert self.error_handler.error_stats["recovery_attempts"] == 1
    
    def test_handle_error_with_callbacks(self):
        """Test error callbacks are called."""
        self.error_handler.register_error_callback(self.mock_callback)
        
        error = NetworkError("Connection timeout")
        
        with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
            mock_recovery.return_value = "recovered"
            
            self.error_handler.handle_error(error=error)
            
            self.mock_callback.assert_called_once()
            call_args = self.mock_callback.call_args[0]
            assert isinstance(call_args[0], NetworkError)
            assert isinstance(call_args[1], ErrorContext)
    
    def test_handle_error_with_context(self):
        """Test handling errors with additional context."""
        error = ToolError("Command failed")
        context = {"target": "192.168.1.1", "command": "nmap -sS"}
        
        with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
            mock_recovery.return_value = "recovered"
            
            self.error_handler.handle_error(
                error=error,
                context=context,
                exercise_id="test_exercise"
            )
            
            # Verify context was passed to recovery manager
            call_args = mock_recovery.call_args[0]
            error_context = call_args[1]
            assert error_context.execution_context == context
            assert error_context.exercise_id == "test_exercise"
    
    @pytest.mark.asyncio
    async def test_handle_error_async(self):
        """Test async error handling."""
        error = NetworkError("Async connection failed")
        
        with patch.object(self.error_handler.recovery_manager, 'handle_error_async') as mock_recovery:
            mock_recovery.return_value = asyncio.coroutine(lambda: "async_recovered")()
            
            result = await self.error_handler.handle_error_async(
                error=error,
                exercise_id="async_exercise",
                module_name="async_module",
                operation="async_operation"
            )
            
            assert result == "async_recovered"
            assert self.error_handler.error_stats["total_errors"] == 1
            assert self.error_handler.error_stats["handled_errors"] == 1
    
    @pytest.mark.asyncio
    async def test_handle_critical_error_async(self):
        """Test async critical error handling."""
        async def async_critical_callback(error, context):
            self.mock_critical_callback(error, context)
        
        self.error_handler.register_critical_error_callback(async_critical_callback)
        
        critical_error = SecurityError("Async security violation")
        
        with pytest.raises(SecurityError):
            await self.error_handler.handle_error_async(
                error=critical_error,
                exercise_id="async_exercise"
            )
        
        assert self.error_handler.error_stats["total_errors"] == 1
        assert self.error_handler.error_stats["unhandled_errors"] == 1
        self.mock_critical_callback.assert_called_once()
    
    def test_register_fallback(self):
        """Test fallback registration."""
        def fallback_func():
            return "fallback_result"
        
        with patch.object(self.error_handler.recovery_manager, 'register_fallback') as mock_register:
            self.error_handler.register_fallback("test_operation", fallback_func)
            mock_register.assert_called_once_with("test_operation", fallback_func)
    
    def test_get_error_statistics(self):
        """Test error statistics retrieval."""
        # Mock the managers' statistics methods
        with patch.object(self.error_handler.context_manager, 'get_error_statistics') as mock_context_stats:
            with patch.object(self.error_handler.recovery_manager, 'get_recovery_statistics') as mock_recovery_stats:
                mock_context_stats.return_value = {"context_stat": 1}
                mock_recovery_stats.return_value = {"recovery_stat": 2}
                
                stats = self.error_handler.get_error_statistics("test_exercise")
                
                assert "context_stat" in stats
                assert "recovery_stat" in stats
                assert "error_rate" in stats
                assert "recovery_success_rate" in stats
                mock_context_stats.assert_called_once_with("test_exercise")
                mock_recovery_stats.assert_called_once_with("test_exercise")
    
    def test_get_unresolved_errors(self):
        """Test getting unresolved errors."""
        with patch.object(self.error_handler.context_manager, 'get_unresolved_contexts') as mock_unresolved:
            mock_context = Mock()
            mock_unresolved.return_value = [mock_context]
            
            result = self.error_handler.get_unresolved_errors("test_exercise")
            
            assert result == [mock_context]
            mock_unresolved.assert_called_once_with("test_exercise")
    
    def test_get_critical_errors(self):
        """Test getting critical errors."""
        with patch.object(self.error_handler.context_manager, 'get_contexts_requiring_intervention') as mock_critical:
            mock_context = Mock()
            mock_critical.return_value = [mock_context]
            
            result = self.error_handler.get_critical_errors()
            
            assert result == [mock_context]
            mock_critical.assert_called_once()
    
    def test_cleanup_old_errors(self):
        """Test cleaning up old errors."""
        with patch.object(self.error_handler.context_manager, 'cleanup_resolved_contexts') as mock_cleanup:
            mock_cleanup.return_value = 5
            
            result = self.error_handler.cleanup_old_errors(48)
            
            assert result == 5
            mock_cleanup.assert_called_once_with(48)


class TestGlobalErrorHandler:
    """Test cases for global error handler functions."""
    
    def test_get_error_handler_singleton(self):
        """Test global error handler singleton."""
        handler1 = get_error_handler()
        handler2 = get_error_handler()
        
        assert handler1 is handler2
        assert isinstance(handler1, ErrorHandler)
    
    def test_handle_errors_decorator_sync(self):
        """Test error handling decorator for sync functions."""
        @handle_errors(
            exercise_id="test_exercise",
            module_name="test_module",
            operation="test_operation"
        )
        def test_function():
            raise ValueError("Test error")
        
        with patch.object(get_error_handler(), 'handle_error') as mock_handle:
            mock_handle.return_value = "recovered"
            
            result = test_function()
            
            assert result == "recovered"
            mock_handle.assert_called_once()
            call_args = mock_handle.call_args
            assert isinstance(call_args[1]["error"], ValueError)
            assert call_args[1]["exercise_id"] == "test_exercise"
            assert call_args[1]["module_name"] == "test_module"
            assert call_args[1]["operation"] == "test_operation"
    
    @pytest.mark.asyncio
    async def test_handle_errors_decorator_async(self):
        """Test error handling decorator for async functions."""
        @handle_errors(
            exercise_id="async_exercise",
            module_name="async_module",
            operation="async_operation"
        )
        async def async_test_function():
            raise ValueError("Async test error")
        
        with patch.object(get_error_handler(), 'handle_error_async') as mock_handle:
            mock_handle.return_value = asyncio.coroutine(lambda: "async_recovered")()
            
            result = await async_test_function()
            
            assert result == "async_recovered"
            mock_handle.assert_called_once()
    
    def test_handle_errors_decorator_success(self):
        """Test error handling decorator when function succeeds."""
        @handle_errors(exercise_id="test_exercise")
        def successful_function():
            return "success"
        
        result = successful_function()
        assert result == "success"
    
    def test_handle_errors_with_fallback_decorator(self):
        """Test error handling decorator with fallback."""
        def fallback_function():
            return "fallback_result"
        
        @handle_errors_with_fallback(
            fallback_function=fallback_function,
            exercise_id="test_exercise",
            operation="test_operation"
        )
        def test_function():
            raise ValueError("Test error")
        
        with patch.object(get_error_handler(), 'register_fallback') as mock_register:
            with patch.object(get_error_handler(), 'handle_error') as mock_handle:
                mock_handle.return_value = "recovered"
                
                result = test_function()
                
                assert result == "recovered"
                mock_register.assert_called_once_with("test_operation", fallback_function)
                mock_handle.assert_called_once()


class TestErrorHandlerCircuitBreaker:
    """Test cases for circuit breaker functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.error_handler = ErrorHandler()
        # Configure circuit breaker for testing
        self.error_handler.configure_circuit_breaker(
            failure_threshold=3,
            timeout_seconds=1,
            success_threshold=2
        )
    
    def test_circuit_breaker_opens_after_failures(self):
        """Test that circuit breaker opens after threshold failures."""
        error = NetworkError("Connection failed")
        
        # Simulate failures to trigger circuit breaker
        for i in range(3):
            with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
                mock_recovery.side_effect = Exception("Recovery failed")
                
                with pytest.raises(NetworkError):
                    self.error_handler.handle_error(error=error)
        
        # Circuit breaker should now be open
        status = self.error_handler.get_circuit_breaker_status()
        assert status["is_open"] is True
        assert status["failure_count"] == 3
    
    def test_circuit_breaker_blocks_requests_when_open(self):
        """Test that circuit breaker blocks requests when open."""
        # Manually open circuit breaker
        self.error_handler.circuit_breaker_state["is_open"] = True
        
        error = NetworkError("Connection failed")
        
        with pytest.raises(NetworkError):
            self.error_handler.handle_error(error=error)
        
        # Should not have attempted recovery
        assert self.error_handler.error_stats["recovery_attempts"] == 0
    
    def test_circuit_breaker_closes_after_timeout(self):
        """Test that circuit breaker closes after timeout."""
        import time
        
        # Open circuit breaker
        self.error_handler.circuit_breaker_state["is_open"] = True
        self.error_handler.circuit_breaker_state["last_failure_time"] = datetime.now() - timedelta(seconds=2)
        
        error = NetworkError("Connection failed")
        
        with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
            mock_recovery.return_value = "recovered"
            
            result = self.error_handler.handle_error(error=error)
            
            assert result == "recovered"
            # Circuit breaker should be closed
            status = self.error_handler.get_circuit_breaker_status()
            assert status["is_open"] is False
    
    def test_circuit_breaker_reset(self):
        """Test manual circuit breaker reset."""
        # Open circuit breaker
        self.error_handler.circuit_breaker_state["is_open"] = True
        self.error_handler.circuit_breaker_state["failure_count"] = 5
        
        self.error_handler.reset_circuit_breaker()
        
        status = self.error_handler.get_circuit_breaker_status()
        assert status["is_open"] is False
        assert status["failure_count"] == 0


class TestErrorHandlerRateLimiting:
    """Test cases for rate limiting functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.error_handler = ErrorHandler()
        # Configure rate limiter for testing
        self.error_handler.configure_rate_limiter(max_errors_per_minute=3)
    
    def test_rate_limiter_allows_within_limit(self):
        """Test that rate limiter allows requests within limit."""
        error = NetworkError("Connection failed")
        
        with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
            mock_recovery.return_value = "recovered"
            
            # Should allow first few requests
            for i in range(3):
                result = self.error_handler.handle_error(error=error)
                assert result == "recovered"
    
    def test_rate_limiter_blocks_when_exceeded(self):
        """Test that rate limiter blocks requests when limit exceeded."""
        error = NetworkError("Connection failed")
        
        # Fill up the rate limiter
        for i in range(3):
            self.error_handler._check_rate_limit()
        
        # Next request should be blocked
        with pytest.raises(NetworkError):
            self.error_handler.handle_error(error=error)
        
        # Should not have attempted recovery
        assert self.error_handler.error_stats["recovery_attempts"] == 0


class TestErrorHandlerMonitoring:
    """Test cases for error monitoring functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.error_handler = ErrorHandler()
    
    def test_error_monitoring_records_errors(self):
        """Test that error monitoring records errors."""
        error = NetworkError("Connection failed")
        
        with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
            mock_recovery.return_value = "recovered"
            
            self.error_handler.handle_error(
                error=error,
                exercise_id="test_exercise",
                module_name="test_module"
            )
        
        # Check that error was recorded in monitor
        monitor = self.error_handler.get_error_monitor()
        assert len(monitor.error_history) == 1
        
        error_record = monitor.error_history[0]
        assert error_record["exercise_id"] == "test_exercise"
        assert error_record["module_name"] == "test_module"
        assert error_record["recovery_successful"] is True
    
    def test_get_active_alerts(self):
        """Test getting active alerts."""
        # Trigger a critical error to generate alert
        critical_error = SecurityError("Security violation")
        
        with pytest.raises(SecurityError):
            self.error_handler.handle_error(
                error=critical_error,
                exercise_id="security_test"
            )
        
        alerts = self.error_handler.get_active_alerts()
        assert len(alerts) > 0
        
        # Should have a critical alert
        critical_alerts = [a for a in alerts if a.alert_level.value == "critical"]
        assert len(critical_alerts) > 0
    
    def test_get_error_trends(self):
        """Test getting error trends."""
        # Generate some errors
        for i in range(5):
            error = NetworkError(f"Error {i}")
            with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
                mock_recovery.return_value = "recovered"
                self.error_handler.handle_error(error=error)
        
        trends = self.error_handler.get_error_trends(hours=1)
        assert trends["total_errors"] == 5
        assert "network" in trends["errors_by_category"]
        assert trends["recovery_success_rate"] == 1.0


class TestErrorHandlerIntegration:
    """Integration tests for error handler with other components."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.error_handler = ErrorHandler()
    
    def test_full_error_handling_flow(self):
        """Test complete error handling flow."""
        # Create a function that fails initially but succeeds on retry
        call_count = 0
        
        def failing_function():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise NetworkError("Network temporarily unavailable")
            return "success_after_retry"
        
        # Mock the recovery manager to use retry strategy
        with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
            mock_recovery.return_value = "success_after_retry"
            
            result = self.error_handler.handle_error(
                error=NetworkError("Initial failure"),
                exercise_id="integration_test",
                module_name="network_module",
                operation="connect",
                original_function=failing_function
            )
            
            assert result == "success_after_retry"
            assert self.error_handler.error_stats["total_errors"] == 1
            assert self.error_handler.error_stats["handled_errors"] == 1
    
    def test_error_context_creation_and_tracking(self):
        """Test error context creation and tracking."""
        error = ToolError("Tool failed", tool_name="nmap", exit_code=1)
        
        with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
            mock_recovery.return_value = "recovered"
            
            self.error_handler.handle_error(
                error=error,
                exercise_id="context_test",
                module_name="recon_module",
                operation="port_scan",
                context={"target": "192.168.1.1"}
            )
            
            # Verify context was created and stored
            contexts = self.error_handler.context_manager.get_exercise_contexts("context_test")
            assert len(contexts) == 1
            
            context = contexts[0]
            assert context.exercise_id == "context_test"
            assert context.module_name == "recon_module"
            assert context.operation == "port_scan"
            assert context.execution_context == {"target": "192.168.1.1"}
            assert context.error == error
    
    def test_callback_execution_order(self):
        """Test that callbacks are executed in correct order."""
        callback_order = []
        
        def error_callback(error, context):
            callback_order.append("error_callback")
        
        def critical_callback(error, context):
            callback_order.append("critical_callback")
        
        self.error_handler.register_error_callback(error_callback)
        self.error_handler.register_critical_error_callback(critical_callback)
        
        # Test with critical error
        critical_error = SecurityError("Critical security issue")
        
        with pytest.raises(SecurityError):
            self.error_handler.handle_error(error=critical_error)
        
        assert "error_callback" in callback_order
        assert "critical_callback" in callback_order
    
    def test_statistics_accuracy(self):
        """Test that error statistics are accurately maintained."""
        # Handle successful recovery
        with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
            mock_recovery.return_value = "recovered"
            
            self.error_handler.handle_error(NetworkError("Network error 1"))
            self.error_handler.handle_error(ToolError("Tool error 1"))
        
        # Handle failed recovery
        with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
            mock_recovery.side_effect = Exception("Recovery failed")
            
            with pytest.raises(NetworkError):
                self.error_handler.handle_error(NetworkError("Network error 2"))
        
        # Handle critical error
        with pytest.raises(SecurityError):
            self.error_handler.handle_error(SecurityError("Security violation"))
        
        stats = self.error_handler.error_stats
        assert stats["total_errors"] == 4
        assert stats["handled_errors"] == 2
        assert stats["unhandled_errors"] == 2
        assert stats["recovery_attempts"] == 3
        assert stats["successful_recoveries"] == 2


class TestErrorHandlerEnhancements:
    """Test cases for enhanced error handler functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.error_handler = ErrorHandler()
    
    def test_system_health_status(self):
        """Test system health status calculation."""
        # Generate some errors to affect health
        with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
            mock_recovery.return_value = "recovered"
            
            # Generate successful recoveries
            for i in range(3):
                self.error_handler.handle_error(NetworkError(f"Network error {i}"))
        
        health_status = self.error_handler.get_system_health_status()
        
        assert "health_status" in health_status
        assert "health_score" in health_status
        assert "error_statistics" in health_status
        assert "circuit_breaker" in health_status
        assert "recommendations" in health_status
        assert health_status["health_score"] >= 0
        assert health_status["health_score"] <= 100
    
    def test_health_check(self):
        """Test comprehensive health check."""
        health_check = self.error_handler.perform_health_check()
        
        assert "health_checks" in health_check
        assert "health_check_score" in health_check
        assert "checks_passed" in health_check
        assert "total_checks" in health_check
        
        # Should have multiple health checks
        assert health_check["total_checks"] >= 5
        assert health_check["checks_passed"] <= health_check["total_checks"]
    
    def test_maintenance_mode(self):
        """Test maintenance mode functionality."""
        # Get original thresholds
        original_failure_threshold = self.error_handler.circuit_breaker_thresholds["failure_threshold"]
        original_rate_limit = self.error_handler.rate_limiter["max_errors_per_minute"]
        
        # Enable maintenance mode
        self.error_handler.enable_maintenance_mode()
        
        # Check that thresholds were increased
        assert self.error_handler.circuit_breaker_thresholds["failure_threshold"] > original_failure_threshold
        assert self.error_handler.rate_limiter["max_errors_per_minute"] > original_rate_limit
        
        # Disable maintenance mode
        self.error_handler.disable_maintenance_mode()
        
        # Check that thresholds were reset
        assert self.error_handler.circuit_breaker_thresholds["failure_threshold"] == 10  # Default
        assert self.error_handler.rate_limiter["max_errors_per_minute"] == 50  # Default
    
    def test_error_report_export(self):
        """Test error report export functionality."""
        # Generate some test data
        with patch.object(self.error_handler.recovery_manager, 'handle_error') as mock_recovery:
            mock_recovery.return_value = "recovered"
            
            self.error_handler.handle_error(
                NetworkError("Test error"),
                exercise_id="report_test",
                module_name="test_module"
            )
        
        report = self.error_handler.export_error_report(exercise_id="report_test", hours=1)
        
        assert "report_metadata" in report
        assert "summary" in report
        assert "statistics" in report
        assert "trends" in report
        assert "recommendations" in report
        
        assert report["report_metadata"]["exercise_id"] == "report_test"
        assert report["summary"]["total_errors"] >= 1
    
    def test_health_recommendations(self):
        """Test health recommendation generation."""
        # Create unhealthy conditions
        self.error_handler.circuit_breaker_state["is_open"] = True
        
        # Generate critical error to create alert
        with pytest.raises(SecurityError):
            self.error_handler.handle_error(SecurityError("Critical security issue"))
        
        health_status = self.error_handler.get_system_health_status()
        recommendations = health_status["recommendations"]
        
        assert len(recommendations) > 0
        assert any("circuit breaker" in rec.lower() for rec in recommendations)
    
    def test_error_report_recommendations(self):
        """Test error report recommendation generation."""
        # Create test statistics
        stats = {
            "recovery_success_rate": 0.3,  # Low success rate
            "handler_stats": {"total_errors": 10}
        }
        trends = {
            "total_errors": 10,
            "errors_by_category": {"network": 8, "tool": 2},
            "errors_by_module": {"failing_module": 7, "other_module": 3}
        }
        active_alerts = [Mock(alert_level=Mock(value="critical"))]
        critical_errors = [Mock(), Mock(), Mock()]  # 3 critical errors
        
        recommendations = self.error_handler._generate_error_report_recommendations(
            stats, trends, active_alerts, critical_errors
        )
        
        assert len(recommendations) > 0
        assert any("network category" in rec for rec in recommendations)
        assert any("failing_module" in rec for rec in recommendations)
        assert any("recovery success rate" in rec for rec in recommendations)