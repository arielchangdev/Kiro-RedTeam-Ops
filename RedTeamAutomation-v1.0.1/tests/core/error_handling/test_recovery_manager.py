"""
Unit tests for the recovery manager.
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, MagicMock

from src.core.error_handling.recovery_manager import (
    RecoveryManager, RecoveryStrategy, RetryRecoveryStrategy,
    FallbackRecoveryStrategy, SkipRecoveryStrategy
)
from src.core.error_handling.error_types import (
    RedTeamError, NetworkError, ToolError, SecurityError, ErrorSeverity, ErrorCategory
)
from src.core.error_handling.error_context import ErrorContext, RecoveryAction
from src.core.error_handling.retry_manager import RetryManager


class TestRecoveryStrategy:
    """Test cases for recovery strategy base class."""
    
    def test_recovery_strategy_interface(self):
        """Test that RecoveryStrategy is properly abstract."""
        with pytest.raises(TypeError):
            RecoveryStrategy()


class TestRetryRecoveryStrategy:
    """Test cases for retry recovery strategy."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.retry_manager = Mock(spec=RetryManager)
        self.strategy = RetryRecoveryStrategy(self.retry_manager)
        self.error = NetworkError("Connection failed", host="example.com")
        self.context = Mock(spec=ErrorContext)
    
    def test_can_handle_recoverable_error(self):
        """Test that strategy can handle recoverable errors."""
        self.error.recoverable = True
        self.context.should_retry.return_value = True
        
        result = self.strategy.can_handle(self.error, self.context)
        assert result is True
    
    def test_cannot_handle_non_recoverable_error(self):
        """Test that strategy cannot handle non-recoverable errors."""
        self.error.recoverable = False
        self.context.should_retry.return_value = True
        
        result = self.strategy.can_handle(self.error, self.context)
        assert result is False
    
    def test_cannot_handle_when_should_not_retry(self):
        """Test that strategy cannot handle when should not retry."""
        self.error.recoverable = True
        self.context.should_retry.return_value = False
        
        result = self.strategy.can_handle(self.error, self.context)
        assert result is False
    
    def test_execute_recovery_success(self):
        """Test successful retry recovery."""
        self.retry_manager.get_retry_policy.return_value = Mock()
        self.retry_manager.retry_sync.return_value = "retry_success"
        self.context.execution_context = {"test": "context"}
        
        def test_function():
            return "original_result"
        
        result = self.strategy.execute_recovery(
            self.error, self.context, test_function
        )
        
        assert result == "retry_success"
        self.retry_manager.retry_sync.assert_called_once()
        self.context.add_recovery_attempt.assert_called_once()
        
        # Check that recovery attempt was recorded as successful
        call_args = self.context.add_recovery_attempt.call_args
        assert call_args[0][0] == RecoveryAction.RETRY
        assert call_args[1]["success"] is True
    
    def test_execute_recovery_failure(self):
        """Test failed retry recovery."""
        self.retry_manager.get_retry_policy.return_value = Mock()
        self.retry_manager.retry_sync.side_effect = Exception("Retry failed")
        
        def test_function():
            return "original_result"
        
        with pytest.raises(Exception, match="Retry failed"):
            self.strategy.execute_recovery(
                self.error, self.context, test_function
            )
        
        # Check that recovery attempt was recorded as failed
        call_args = self.context.add_recovery_attempt.call_args
        assert call_args[0][0] == RecoveryAction.RETRY
        assert call_args[1]["success"] is False
    
    @pytest.mark.asyncio
    async def test_execute_recovery_async_success(self):
        """Test successful async retry recovery."""
        self.retry_manager.get_retry_policy.return_value = Mock()
        self.retry_manager.retry_async.return_value = asyncio.coroutine(lambda: "async_retry_success")()
        
        async def async_test_function():
            return "async_original_result"
        
        result = await self.strategy.execute_recovery_async(
            self.error, self.context, async_test_function
        )
        
        assert result == "async_retry_success"
        self.retry_manager.retry_async.assert_called_once()
        self.context.add_recovery_attempt.assert_called_once()


class TestFallbackRecoveryStrategy:
    """Test cases for fallback recovery strategy."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.strategy = FallbackRecoveryStrategy()
        self.error = ToolError("Tool failed", tool_name="nmap")
        self.context = Mock(spec=ErrorContext)
        self.context.operation = "port_scan"
    
    def test_register_fallback(self):
        """Test fallback function registration."""
        def fallback_func():
            return "fallback_result"
        
        self.strategy.register_fallback("port_scan", fallback_func)
        
        assert "port_scan" in self.strategy.fallback_registry
        assert fallback_func in self.strategy.fallback_registry["port_scan"]
    
    def test_can_handle_with_registered_fallback(self):
        """Test that strategy can handle errors with registered fallbacks."""
        def fallback_func():
            return "fallback_result"
        
        self.strategy.register_fallback("port_scan", fallback_func)
        
        result = self.strategy.can_handle(self.error, self.context)
        assert result is True
    
    def test_cannot_handle_without_fallback(self):
        """Test that strategy cannot handle errors without fallbacks."""
        result = self.strategy.can_handle(self.error, self.context)
        assert result is False
    
    def test_execute_recovery_success(self):
        """Test successful fallback recovery."""
        def fallback_func(*args, **kwargs):
            return "fallback_success"
        
        self.strategy.register_fallback("port_scan", fallback_func)
        
        def original_function():
            return "original_result"
        
        result = self.strategy.execute_recovery(
            self.error, self.context, original_function, "arg1", kwarg1="value1"
        )
        
        assert result == "fallback_success"
        self.context.add_recovery_attempt.assert_called_once()
        
        # Check that recovery attempt was recorded as successful
        call_args = self.context.add_recovery_attempt.call_args
        assert call_args[0][0] == RecoveryAction.FALLBACK
        assert call_args[1]["success"] is True
    
    def test_execute_recovery_multiple_fallbacks(self):
        """Test fallback recovery with multiple fallback functions."""
        def failing_fallback(*args, **kwargs):
            raise Exception("First fallback failed")
        
        def successful_fallback(*args, **kwargs):
            return "second_fallback_success"
        
        self.strategy.register_fallback("port_scan", failing_fallback)
        self.strategy.register_fallback("port_scan", successful_fallback)
        
        def original_function():
            return "original_result"
        
        result = self.strategy.execute_recovery(
            self.error, self.context, original_function
        )
        
        assert result == "second_fallback_success"
        self.context.add_recovery_attempt.assert_called_once()
    
    def test_execute_recovery_all_fallbacks_fail(self):
        """Test fallback recovery when all fallbacks fail."""
        def failing_fallback1(*args, **kwargs):
            raise Exception("First fallback failed")
        
        def failing_fallback2(*args, **kwargs):
            raise Exception("Second fallback failed")
        
        self.strategy.register_fallback("port_scan", failing_fallback1)
        self.strategy.register_fallback("port_scan", failing_fallback2)
        
        def original_function():
            return "original_result"
        
        with pytest.raises(ToolError):
            self.strategy.execute_recovery(
                self.error, self.context, original_function
            )
        
        # Check that recovery attempt was recorded as failed
        call_args = self.context.add_recovery_attempt.call_args
        assert call_args[0][0] == RecoveryAction.FALLBACK
        assert call_args[1]["success"] is False
    
    @pytest.mark.asyncio
    async def test_execute_recovery_async_success(self):
        """Test successful async fallback recovery."""
        async def async_fallback(*args, **kwargs):
            return "async_fallback_success"
        
        self.strategy.register_fallback("port_scan", async_fallback)
        
        async def async_original_function():
            return "async_original_result"
        
        result = await self.strategy.execute_recovery_async(
            self.error, self.context, async_original_function
        )
        
        assert result == "async_fallback_success"
        self.context.add_recovery_attempt.assert_called_once()


class TestSkipRecoveryStrategy:
    """Test cases for skip recovery strategy."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.strategy = SkipRecoveryStrategy()
        self.context = Mock(spec=ErrorContext)
    
    def test_can_handle_low_severity_error(self):
        """Test that strategy can handle low severity errors."""
        error = ToolError("Minor tool issue", severity=ErrorSeverity.LOW)
        
        result = self.strategy.can_handle(error, self.context)
        assert result is True
    
    def test_can_handle_info_severity_error(self):
        """Test that strategy can handle info severity errors."""
        error = ToolError("Info message", severity=ErrorSeverity.INFO)
        
        result = self.strategy.can_handle(error, self.context)
        assert result is True
    
    def test_can_handle_tool_category_error(self):
        """Test that strategy can handle tool category errors."""
        error = ToolError("Tool failed", severity=ErrorSeverity.MEDIUM, category=ErrorCategory.TOOL)
        
        result = self.strategy.can_handle(error, self.context)
        assert result is True
    
    def test_cannot_handle_high_severity_error(self):
        """Test that strategy cannot handle high severity errors."""
        error = SecurityError("Security violation", severity=ErrorSeverity.HIGH)
        
        result = self.strategy.can_handle(error, self.context)
        assert result is False
    
    def test_execute_recovery_skip(self):
        """Test skip recovery execution."""
        error = ToolError("Minor issue", severity=ErrorSeverity.LOW)
        
        def original_function():
            return "original_result"
        
        result = self.strategy.execute_recovery(
            error, self.context, original_function
        )
        
        assert result is None
        self.context.add_recovery_attempt.assert_called_once()
        
        # Check that recovery attempt was recorded as successful
        call_args = self.context.add_recovery_attempt.call_args
        assert call_args[0][0] == RecoveryAction.SKIP
        assert call_args[1]["success"] is True
    
    @pytest.mark.asyncio
    async def test_execute_recovery_async_skip(self):
        """Test async skip recovery execution."""
        error = ToolError("Minor issue", severity=ErrorSeverity.LOW)
        
        async def async_original_function():
            return "async_original_result"
        
        result = await self.strategy.execute_recovery_async(
            error, self.context, async_original_function
        )
        
        assert result is None
        self.context.add_recovery_attempt.assert_called_once()


class TestRecoveryManager:
    """Test cases for RecoveryManager class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.recovery_manager = RecoveryManager()
        self.mock_recovery_callback = Mock()
        self.mock_escalation_callback = Mock()
    
    def test_initialization(self):
        """Test recovery manager initialization."""
        assert self.recovery_manager.context_manager is not None
        assert self.recovery_manager.retry_manager is not None
        assert len(self.recovery_manager.strategies) == 3  # Retry, Fallback, Skip
        assert len(self.recovery_manager.recovery_callbacks) == 0
        assert len(self.recovery_manager.escalation_callbacks) == 0
    
    def test_register_callbacks(self):
        """Test callback registration."""
        self.recovery_manager.register_recovery_callback(self.mock_recovery_callback)
        self.recovery_manager.register_escalation_callback(self.mock_escalation_callback)
        
        assert self.mock_recovery_callback in self.recovery_manager.recovery_callbacks
        assert self.mock_escalation_callback in self.recovery_manager.escalation_callbacks
    
    def test_register_fallback(self):
        """Test fallback registration."""
        def fallback_func():
            return "fallback_result"
        
        self.recovery_manager.register_fallback("test_operation", fallback_func)
        
        # Find the fallback strategy and verify registration
        fallback_strategy = None
        for strategy in self.recovery_manager.strategies:
            if isinstance(strategy, FallbackRecoveryStrategy):
                fallback_strategy = strategy
                break
        
        assert fallback_strategy is not None
        assert "test_operation" in fallback_strategy.fallback_registry
    
    def test_handle_error_successful_recovery(self):
        """Test successful error recovery."""
        error = NetworkError("Connection failed")
        
        # Mock the first strategy to handle the error successfully
        mock_strategy = Mock(spec=RecoveryStrategy)
        mock_strategy.can_handle.return_value = True
        mock_strategy.execute_recovery.return_value = "recovery_success"
        
        self.recovery_manager.strategies = [mock_strategy]
        self.recovery_manager.register_recovery_callback(self.mock_recovery_callback)
        
        def original_function():
            return "original_result"
        
        result = self.recovery_manager.handle_error(
            error, None, original_function
        )
        
        assert result == "recovery_success"
        mock_strategy.can_handle.assert_called_once()
        mock_strategy.execute_recovery.assert_called_once()
        self.mock_recovery_callback.assert_called_once()
        
        # Check callback was called with success=True
        call_args = self.mock_recovery_callback.call_args[0]
        assert call_args[2] is True  # success parameter
    
    def test_handle_error_no_suitable_strategy(self):
        """Test error handling when no strategy can handle the error."""
        error = SecurityError("Security violation")
        
        # Mock all strategies to not handle the error
        mock_strategy = Mock(spec=RecoveryStrategy)
        mock_strategy.can_handle.return_value = False
        
        self.recovery_manager.strategies = [mock_strategy]
        self.recovery_manager.register_recovery_callback(self.mock_recovery_callback)
        
        with pytest.raises(SecurityError):
            self.recovery_manager.handle_error(error)
        
        # Check callback was called with success=False
        call_args = self.mock_recovery_callback.call_args[0]
        assert call_args[2] is False  # success parameter
    
    def test_handle_error_strategy_failure(self):
        """Test error handling when recovery strategy fails."""
        error = NetworkError("Connection failed")
        
        # Mock strategy to handle but fail during execution
        mock_strategy = Mock(spec=RecoveryStrategy)
        mock_strategy.can_handle.return_value = True
        mock_strategy.execute_recovery.side_effect = Exception("Strategy failed")
        
        self.recovery_manager.strategies = [mock_strategy]
        
        with pytest.raises(NetworkError):
            self.recovery_manager.handle_error(error)
    
    def test_handle_error_with_escalation(self):
        """Test error handling with escalation."""
        error = NetworkError("Connection failed")
        context = Mock(spec=ErrorContext)
        context.should_escalate.return_value = True
        
        # Mock all strategies to not handle the error
        mock_strategy = Mock(spec=RecoveryStrategy)
        mock_strategy.can_handle.return_value = False
        
        self.recovery_manager.strategies = [mock_strategy]
        self.recovery_manager.register_escalation_callback(self.mock_escalation_callback)
        
        with pytest.raises(NetworkError):
            self.recovery_manager.handle_error(error, context)
        
        self.mock_escalation_callback.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_handle_error_async_successful_recovery(self):
        """Test successful async error recovery."""
        error = NetworkError("Async connection failed")
        
        # Mock the first strategy to handle the error successfully
        mock_strategy = Mock(spec=RecoveryStrategy)
        mock_strategy.can_handle.return_value = True
        mock_strategy.execute_recovery_async.return_value = asyncio.coroutine(lambda: "async_recovery_success")()
        
        self.recovery_manager.strategies = [mock_strategy]
        
        async def async_original_function():
            return "async_original_result"
        
        result = await self.recovery_manager.handle_error_async(
            error, None, async_original_function
        )
        
        assert result == "async_recovery_success"
        mock_strategy.can_handle.assert_called_once()
        mock_strategy.execute_recovery_async.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_handle_error_async_with_escalation(self):
        """Test async error handling with escalation."""
        error = NetworkError("Async connection failed")
        context = Mock(spec=ErrorContext)
        context.should_escalate.return_value = True
        
        # Mock escalation callback as async
        async def async_escalation_callback(error, context):
            self.mock_escalation_callback(error, context)
        
        # Mock all strategies to not handle the error
        mock_strategy = Mock(spec=RecoveryStrategy)
        mock_strategy.can_handle.return_value = False
        
        self.recovery_manager.strategies = [mock_strategy]
        self.recovery_manager.register_escalation_callback(async_escalation_callback)
        
        with pytest.raises(NetworkError):
            await self.recovery_manager.handle_error_async(error, context)
        
        self.mock_escalation_callback.assert_called_once()
    
    def test_get_recovery_statistics(self):
        """Test recovery statistics retrieval."""
        # Mock context manager to return test contexts
        mock_context1 = Mock(spec=ErrorContext)
        mock_context1.is_resolved = True
        mock_context1.escalated = False
        mock_context1.recovery_attempts = [
            {"details": {"strategy": "retry"}, "success": True}
        ]
        
        mock_context2 = Mock(spec=ErrorContext)
        mock_context2.is_resolved = False
        mock_context2.escalated = True
        mock_context2.recovery_attempts = [
            {"details": {"strategy": "fallback"}, "success": False}
        ]
        
        with patch.object(self.recovery_manager.context_manager, 'get_exercise_contexts') as mock_get_contexts:
            mock_get_contexts.return_value = [mock_context1, mock_context2]
            
            stats = self.recovery_manager.get_recovery_statistics("test_exercise")
            
            assert stats["total_errors"] == 2
            assert stats["recovered_errors"] == 1
            assert stats["escalated_errors"] == 1
            assert stats["recovery_rate"] == 0.5
            assert stats["escalation_rate"] == 0.5
            assert "retry" in stats["strategy_usage"]
            assert "fallback" in stats["strategy_usage"]
    
    def test_get_recovery_statistics_no_exercise(self):
        """Test recovery statistics without specific exercise."""
        with patch.object(self.recovery_manager.context_manager, 'contexts') as mock_contexts:
            mock_contexts.values.return_value = []
            
            stats = self.recovery_manager.get_recovery_statistics()
            
            assert stats["total_errors"] == 0
            assert stats["recovery_rate"] == 0
            assert stats["escalation_rate"] == 0


class TestGracefulDegradationStrategy:
    """Test cases for graceful degradation recovery strategy."""
    
    def setup_method(self):
        """Set up test fixtures."""
        from src.core.error_handling.recovery_manager import GracefulDegradationStrategy
        self.strategy = GracefulDegradationStrategy()
        self.context = Mock(spec=ErrorContext)
        self.context.escalated = False
    
    def test_can_handle_network_error(self):
        """Test that strategy can handle network errors."""
        error = NetworkError("Network failure", severity=ErrorSeverity.MEDIUM)
        
        result = self.strategy.can_handle(error, self.context)
        assert result is True
    
    def test_cannot_handle_escalated_error(self):
        """Test that strategy cannot handle escalated errors."""
        error = NetworkError("Network failure", severity=ErrorSeverity.MEDIUM)
        self.context.escalated = True
        
        result = self.strategy.can_handle(error, self.context)
        assert result is False
    
    def test_cannot_handle_low_severity_error(self):
        """Test that strategy cannot handle low severity errors."""
        error = NetworkError("Minor network issue", severity=ErrorSeverity.LOW)
        
        result = self.strategy.can_handle(error, self.context)
        assert result is False
    
    def test_execute_recovery_network_degradation(self):
        """Test graceful degradation for network errors."""
        error = NetworkError("Network timeout")
        
        def test_function(timeout=60, **kwargs):
            if timeout <= 30:
                return "degraded_success"
            raise NetworkError("Still failing")
        
        result = self.strategy.execute_recovery(error, self.context, test_function, timeout=60)
        
        assert result == "degraded_success"
        self.context.add_recovery_attempt.assert_called_once()
        
        # Check that recovery was recorded as successful
        call_args = self.context.add_recovery_attempt.call_args
        assert call_args[1]["success"] is True
        assert "graceful_degradation" in call_args[0][1]["strategy"]
    
    def test_execute_recovery_tool_degradation(self):
        """Test graceful degradation for tool errors."""
        error = ToolError("Tool scan failed", severity=ErrorSeverity.MEDIUM)
        
        def test_function(depth=10, max_ports=1000, **kwargs):
            if depth <= 5 and max_ports <= 100:
                return "tool_degraded_success"
            raise ToolError("Tool still failing")
        
        result = self.strategy.execute_recovery(error, self.context, test_function, depth=10, max_ports=1000)
        
        assert result == "tool_degraded_success"
        self.context.add_recovery_attempt.assert_called_once()
    
    def test_execute_recovery_all_levels_fail(self):
        """Test graceful degradation when all levels fail."""
        error = NetworkError("Persistent network failure", severity=ErrorSeverity.MEDIUM)
        
        def always_failing_function(**kwargs):
            raise NetworkError("Always fails")
        
        with pytest.raises(NetworkError):
            self.strategy.execute_recovery(error, self.context, always_failing_function)
        
        # Should have recorded failed recovery
        call_args = self.context.add_recovery_attempt.call_args
        assert call_args[1]["success"] is False
        assert call_args[0][1]["all_failed"] is True
    
    @pytest.mark.asyncio
    async def test_execute_recovery_async(self):
        """Test async graceful degradation."""
        error = NetworkError("Async network failure", severity=ErrorSeverity.MEDIUM)
        
        async def async_test_function(timeout=60, **kwargs):
            if timeout <= 30:
                return "async_degraded_success"
            raise NetworkError("Async still failing")
        
        result = await self.strategy.execute_recovery_async(error, self.context, async_test_function, timeout=60)
        
        assert result == "async_degraded_success"
        self.context.add_recovery_attempt.assert_called_once()


class TestCircuitBreakerRecoveryStrategy:
    """Test cases for circuit breaker recovery strategy."""
    
    def setup_method(self):
        """Set up test fixtures."""
        from src.core.error_handling.recovery_manager import CircuitBreakerRecoveryStrategy
        self.strategy = CircuitBreakerRecoveryStrategy()
        self.context = Mock(spec=ErrorContext)
        self.context.operation = "test_operation"
    
    def test_can_handle_network_error(self):
        """Test that strategy can handle network errors."""
        error = NetworkError("Network failure")
        error.recoverable = True
        
        result = self.strategy.can_handle(error, self.context)
        assert result is True
    
    def test_cannot_handle_without_operation(self):
        """Test that strategy cannot handle errors without operation context."""
        error = NetworkError("Network failure")
        error.recoverable = True
        self.context.operation = None
        
        result = self.strategy.can_handle(error, self.context)
        assert result is False
    
    def test_cannot_handle_non_recoverable_error(self):
        """Test that strategy cannot handle non-recoverable errors."""
        error = NetworkError("Network failure")
        error.recoverable = False
        
        result = self.strategy.can_handle(error, self.context)
        assert result is False
    
    def test_execute_recovery_success(self):
        """Test successful circuit breaker recovery."""
        error = NetworkError("Network failure")
        
        def test_function():
            return "circuit_success"
        
        result = self.strategy.execute_recovery(error, self.context, test_function)
        
        assert result == "circuit_success"
        self.context.add_recovery_attempt.assert_called_once()
        
        # Check that circuit was created
        assert "test_operation" in self.strategy.operation_circuits
        circuit = self.strategy.operation_circuits["test_operation"]
        assert circuit["failure_count"] == 0
        assert circuit["success_count"] == 1
    
    def test_execute_recovery_failure_opens_circuit(self):
        """Test that failures open the circuit breaker."""
        error = NetworkError("Network failure")
        
        def failing_function():
            raise NetworkError("Function always fails")
        
        # Fail enough times to open circuit
        for i in range(6):  # Above default threshold of 5
            with pytest.raises(NetworkError):
                self.strategy.execute_recovery(error, self.context, failing_function)
        
        # Circuit should now be open
        circuit = self.strategy.operation_circuits["test_operation"]
        assert circuit["is_open"] is True
        assert circuit["failure_count"] >= 5
    
    def test_circuit_breaker_uses_cache_when_open(self):
        """Test that circuit breaker uses cache when open."""
        error = NetworkError("Network failure")
        
        # First, cache a successful result
        def successful_function():
            return "cached_result"
        
        result = self.strategy.execute_recovery(error, self.context, successful_function)
        assert result == "cached_result"
        
        # Manually open the circuit
        circuit = self.strategy.operation_circuits["test_operation"]
        circuit["is_open"] = True
        
        # Now try to execute again - should use cache
        def should_not_be_called():
            raise Exception("This should not be called")
        
        result = self.strategy.execute_recovery(error, self.context, should_not_be_called)
        assert result == "cached_result"
    
    def test_circuit_breaker_blocks_when_open_no_cache(self):
        """Test that circuit breaker blocks requests when open and no cache."""
        error = NetworkError("Network failure")
        
        # Manually open the circuit without cache
        circuit = self.strategy._get_or_create_circuit("test_operation")
        circuit["is_open"] = True
        
        def should_not_be_called():
            raise Exception("This should not be called")
        
        with pytest.raises(NetworkError):
            self.strategy.execute_recovery(error, self.context, should_not_be_called)
        
        # Should have recorded failed recovery
        call_args = self.context.add_recovery_attempt.call_args
        assert call_args[1]["success"] is False
        assert call_args[0][1]["circuit_open"] is True
    
    @pytest.mark.asyncio
    async def test_execute_recovery_async_success(self):
        """Test successful async circuit breaker recovery."""
        error = NetworkError("Async network failure")
        
        async def async_test_function():
            return "async_circuit_success"
        
        result = await self.strategy.execute_recovery_async(error, self.context, async_test_function)
        
        assert result == "async_circuit_success"
        self.context.add_recovery_attempt.assert_called_once()


class TestRecoveryManagerEnhancements:
    """Test cases for enhanced recovery manager functionality."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.recovery_manager = RecoveryManager()
    
    def test_enhanced_strategies_initialization(self):
        """Test that enhanced strategies are initialized."""
        strategy_types = [type(strategy).__name__ for strategy in self.recovery_manager.strategies]
        
        assert "RetryRecoveryStrategy" in strategy_types
        assert "CircuitBreakerRecoveryStrategy" in strategy_types
        assert "GracefulDegradationStrategy" in strategy_types
        assert "FallbackRecoveryStrategy" in strategy_types
        assert "SkipRecoveryStrategy" in strategy_types
    
    def test_recovery_statistics_tracking(self):
        """Test that recovery statistics are properly tracked."""
        error = NetworkError("Test error")
        
        # Mock a strategy to succeed
        mock_strategy = Mock(spec=RecoveryStrategy)
        mock_strategy.can_handle.return_value = True
        mock_strategy.execute_recovery.return_value = "success"
        
        self.recovery_manager.strategies = [mock_strategy]
        
        result = self.recovery_manager.handle_error(error)
        
        assert result == "success"
        assert self.recovery_manager.recovery_stats["total_recovery_attempts"] == 1
        assert self.recovery_manager.recovery_stats["successful_recoveries"] == 1
        assert self.recovery_manager.recovery_stats["average_recovery_time"] >= 0
    
    def test_strategy_performance_report(self):
        """Test strategy performance reporting."""
        # Create some test contexts with recovery attempts
        context1 = self.recovery_manager.context_manager.create_context("error1")
        context1.add_recovery_attempt(
            RecoveryAction.RETRY,
            {"strategy": "retry", "attempts": 1},
            success=True
        )
        
        context2 = self.recovery_manager.context_manager.create_context("error2")
        context2.add_recovery_attempt(
            RecoveryAction.FALLBACK,
            {"strategy": "fallback", "attempts": 1},
            success=False
        )
        
        report = self.recovery_manager.get_strategy_performance_report()
        
        assert "retry" in report
        assert "fallback" in report
        assert report["retry"]["total_attempts"] == 1
        assert report["retry"]["successful_attempts"] == 1
        assert report["retry"]["success_rate"] == 1.0
        assert report["fallback"]["success_rate"] == 0.0
    
    def test_strategy_order_optimization(self):
        """Test strategy order optimization based on performance."""
        # Create performance data
        context1 = self.recovery_manager.context_manager.create_context("error1")
        context1.add_recovery_attempt(
            RecoveryAction.RETRY,
            {"strategy": "retry", "attempts": 1},
            success=True
        )
        
        # Multiple successful retries
        for i in range(5):
            context = self.recovery_manager.context_manager.create_context(f"error_retry_{i}")
            context.add_recovery_attempt(
                RecoveryAction.RETRY,
                {"strategy": "retry", "attempts": 1},
                success=True
            )
        
        # One failed fallback
        context2 = self.recovery_manager.context_manager.create_context("error2")
        context2.add_recovery_attempt(
            RecoveryAction.FALLBACK,
            {"strategy": "fallback", "attempts": 1},
            success=False
        )
        
        # Get original order
        original_order = [s.__class__.__name__ for s in self.recovery_manager.strategies]
        
        # Optimize order
        self.recovery_manager.optimize_strategy_order()
        
        # Get new order
        new_order = [s.__class__.__name__ for s in self.recovery_manager.strategies]
        
        # Order should have changed (retry strategy should be prioritized)
        # Note: This test might be fragile depending on exact scoring algorithm
        assert new_order != original_order or len(set(original_order)) == 1
    
    def test_circuit_breaker_status(self):
        """Test circuit breaker status reporting."""
        # Create a circuit breaker strategy and add some circuits
        from src.core.error_handling.recovery_manager import CircuitBreakerRecoveryStrategy
        cb_strategy = None
        for strategy in self.recovery_manager.strategies:
            if isinstance(strategy, CircuitBreakerRecoveryStrategy):
                cb_strategy = strategy
                break
        
        assert cb_strategy is not None
        
        # Create a test circuit
        circuit = cb_strategy._get_or_create_circuit("test_op")
        circuit["failure_count"] = 3
        circuit["is_open"] = False
        
        status = self.recovery_manager.get_circuit_breaker_status()
        
        assert "circuit_breakers" in status
        assert "total_circuits" in status
        assert status["total_circuits"] == 1
        assert "test_op" in status["circuit_breakers"]
        assert status["circuit_breakers"]["test_op"]["failure_count"] == 3
    
    def test_statistics_reset(self):
        """Test statistics reset functionality."""
        # Generate some statistics
        self.recovery_manager.recovery_stats["total_recovery_attempts"] = 10
        self.recovery_manager.recovery_stats["successful_recoveries"] = 7
        
        # Reset statistics
        self.recovery_manager.reset_statistics()
        
        assert self.recovery_manager.recovery_stats["total_recovery_attempts"] == 0
        assert self.recovery_manager.recovery_stats["successful_recoveries"] == 0
        assert self.recovery_manager.recovery_stats["failed_recoveries"] == 0


class TestRecoveryManagerIntegrationEnhanced:
    """Enhanced integration tests for recovery manager."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.recovery_manager = RecoveryManager()
    
    def test_full_recovery_flow_with_degradation(self):
        """Test complete recovery flow with graceful degradation."""
        error = NetworkError("Network timeout", severity=ErrorSeverity.MEDIUM)
        
        call_count = 0
        def degradable_function(timeout=60, max_retries=3):
            nonlocal call_count
            call_count += 1
            
            # Succeed with reduced timeout
            if timeout <= 30:
                return f"degraded_success_attempt_{call_count}"
            
            raise NetworkError("Network still failing")
        
        result = self.recovery_manager.handle_error(
            error, 
            original_function=degradable_function,
            timeout=60,
            max_retries=3
        )
        
        assert "degraded_success" in result
        assert self.recovery_manager.recovery_stats["successful_recoveries"] >= 1
    
    def test_circuit_breaker_integration(self):
        """Test circuit breaker integration with recovery flow."""
        error = NetworkError("Network failure")
        error.recoverable = True
        
        # Create context with operation
        context = self.recovery_manager.context_manager.create_context(
            error_id=error.error_id,
            operation="network_request"
        )
        
        def network_function():
            return "network_success"
        
        result = self.recovery_manager.handle_error(
            error,
            context=context,
            original_function=network_function
        )
        
        assert result == "network_success"
        
        # Check that circuit breaker was used
        cb_status = self.recovery_manager.get_circuit_breaker_status()
        assert cb_status["total_circuits"] >= 1
    
    def test_strategy_fallback_chain(self):
        """Test that strategies are tried in order until one succeeds."""
        error = ToolError("Tool failure", severity=ErrorSeverity.MEDIUM)
        
        # Mock strategies to fail in order except the last one
        mock_strategies = []
        for i in range(3):
            mock_strategy = Mock(spec=RecoveryStrategy)
            mock_strategy.can_handle.return_value = True
            if i < 2:
                mock_strategy.execute_recovery.side_effect = Exception(f"Strategy {i} failed")
            else:
                mock_strategy.execute_recovery.return_value = f"strategy_{i}_success"
            mock_strategies.append(mock_strategy)
        
        self.recovery_manager.strategies = mock_strategies
        
        result = self.recovery_manager.handle_error(error)
        
        assert result == "strategy_2_success"
        
        # All strategies should have been tried
        for i, strategy in enumerate(mock_strategies):
            strategy.can_handle.assert_called()
            if i <= 2:  # The successful strategy and those before it
                strategy.execute_recovery.assert_called()
    
    @pytest.mark.asyncio
    async def test_async_recovery_with_timing(self):
        """Test async recovery with timing measurement."""
        import time
        error = NetworkError("Async network failure")
        
        async def slow_async_function():
            await asyncio.sleep(0.1)  # Simulate slow operation
            return "async_success"
        
        start_time = time.time()
        result = await self.recovery_manager.handle_error_async(
            error,
            original_function=slow_async_function
        )
        end_time = time.time()
        
        assert result == "async_success"
        assert end_time - start_time >= 0.1  # Should have taken at least 0.1 seconds
        assert self.recovery_manager.recovery_stats["average_recovery_time"] > 0