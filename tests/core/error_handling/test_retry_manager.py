"""
Unit tests for the retry manager.
"""
import pytest
import asyncio
import time
from unittest.mock import Mock, patch

from src.core.error_handling.retry_manager import (
    RetryManager, RetryPolicy, BackoffStrategy,
    retry, retry_network, retry_tool, retry_resource
)
from src.core.error_handling.error_types import (
    RedTeamError, NetworkError, ToolError, SecurityError, ErrorCategory, ErrorSeverity
)


class TestRetryPolicy:
    """Test cases for RetryPolicy class."""
    
    def test_default_initialization(self):
        """Test default retry policy initialization."""
        policy = RetryPolicy()
        
        assert policy.max_attempts == 3
        assert policy.base_delay == 1.0
        assert policy.max_delay == 60.0
        assert policy.backoff_strategy == BackoffStrategy.EXPONENTIAL
        assert policy.jitter is True
        assert policy.retry_on_exceptions == [RedTeamError]
        assert policy.stop_on_exceptions == []
    
    def test_custom_initialization(self):
        """Test custom retry policy initialization."""
        policy = RetryPolicy(
            max_attempts=5,
            base_delay=2.0,
            max_delay=120.0,
            backoff_strategy=BackoffStrategy.LINEAR,
            jitter=False,
            retry_on_exceptions=[NetworkError],
            stop_on_exceptions=[SecurityError]
        )
        
        assert policy.max_attempts == 5
        assert policy.base_delay == 2.0
        assert policy.max_delay == 120.0
        assert policy.backoff_strategy == BackoffStrategy.LINEAR
        assert policy.jitter is False
        assert policy.retry_on_exceptions == [NetworkError]
        assert policy.stop_on_exceptions == [SecurityError]


class TestRetryManager:
    """Test cases for RetryManager class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.retry_manager = RetryManager()
    
    def test_initialization(self):
        """Test retry manager initialization."""
        assert self.retry_manager.default_policies is not None
        assert len(self.retry_manager.default_policies) > 0
        
        # Check that network errors have appropriate policy
        network_policy = self.retry_manager.default_policies[ErrorCategory.NETWORK]
        assert network_policy.max_attempts == 5
        assert network_policy.backoff_strategy == BackoffStrategy.EXPONENTIAL_JITTER
    
    def test_get_retry_policy_with_custom_policy(self):
        """Test getting retry policy with custom policy."""
        custom_policy = RetryPolicy(max_attempts=10)
        error = NetworkError("Connection failed")
        
        result = self.retry_manager.get_retry_policy(error, custom_policy)
        
        assert result is custom_policy
        assert result.max_attempts == 10
    
    def test_get_retry_policy_with_default_policy(self):
        """Test getting retry policy with default policy."""
        error = NetworkError("Connection failed")
        
        result = self.retry_manager.get_retry_policy(error)
        
        assert result.max_attempts == 5  # Default for network errors
        assert result.backoff_strategy == BackoffStrategy.EXPONENTIAL_JITTER
    
    def test_get_retry_policy_unknown_category(self):
        """Test getting retry policy for unknown error category."""
        error = RedTeamError("Unknown error", category=ErrorCategory.SYSTEM)
        
        result = self.retry_manager.get_retry_policy(error)
        
        assert result.max_attempts == 1  # Default minimal retry
    
    def test_calculate_delay_fixed(self):
        """Test delay calculation with fixed backoff strategy."""
        policy = RetryPolicy(
            base_delay=5.0,
            backoff_strategy=BackoffStrategy.FIXED,
            jitter=False
        )
        
        delay1 = self.retry_manager.calculate_delay(1, policy)
        delay2 = self.retry_manager.calculate_delay(3, policy)
        
        assert delay1 == 5.0
        assert delay2 == 5.0
    
    def test_calculate_delay_linear(self):
        """Test delay calculation with linear backoff strategy."""
        policy = RetryPolicy(
            base_delay=2.0,
            backoff_strategy=BackoffStrategy.LINEAR,
            jitter=False
        )
        
        delay1 = self.retry_manager.calculate_delay(1, policy)
        delay2 = self.retry_manager.calculate_delay(3, policy)
        
        assert delay1 == 2.0
        assert delay2 == 6.0
    
    def test_calculate_delay_exponential(self):
        """Test delay calculation with exponential backoff strategy."""
        policy = RetryPolicy(
            base_delay=1.0,
            backoff_strategy=BackoffStrategy.EXPONENTIAL,
            jitter=False
        )
        
        delay1 = self.retry_manager.calculate_delay(1, policy)
        delay2 = self.retry_manager.calculate_delay(2, policy)
        delay3 = self.retry_manager.calculate_delay(3, policy)
        
        assert delay1 == 1.0
        assert delay2 == 2.0
        assert delay3 == 4.0
    
    def test_calculate_delay_exponential_jitter(self):
        """Test delay calculation with exponential jitter backoff strategy."""
        policy = RetryPolicy(
            base_delay=1.0,
            backoff_strategy=BackoffStrategy.EXPONENTIAL_JITTER
        )
        
        delay1 = self.retry_manager.calculate_delay(1, policy)
        delay2 = self.retry_manager.calculate_delay(2, policy)
        
        # With jitter, delays should be different and within expected range
        assert 1.0 <= delay1 <= 2.0  # Base + jitter
        assert 2.0 <= delay2 <= 4.0  # Exponential + jitter
    
    def test_calculate_delay_fibonacci(self):
        """Test delay calculation with fibonacci backoff strategy."""
        policy = RetryPolicy(
            base_delay=1.0,
            backoff_strategy=BackoffStrategy.FIBONACCI,
            jitter=False
        )
        
        delay1 = self.retry_manager.calculate_delay(1, policy)
        delay2 = self.retry_manager.calculate_delay(2, policy)
        delay3 = self.retry_manager.calculate_delay(3, policy)
        delay4 = self.retry_manager.calculate_delay(4, policy)
        
        assert delay1 == 1.0  # 1 * 1
        assert delay2 == 1.0  # 1 * 1
        assert delay3 == 2.0  # 1 * 2
        assert delay4 == 3.0  # 1 * 3
    
    def test_calculate_delay_with_max_delay(self):
        """Test delay calculation respects max delay."""
        policy = RetryPolicy(
            base_delay=10.0,
            max_delay=15.0,
            backoff_strategy=BackoffStrategy.EXPONENTIAL,
            jitter=False
        )
        
        delay = self.retry_manager.calculate_delay(5, policy)  # Would be 160.0 without max
        
        assert delay == 15.0
    
    def test_calculate_delay_with_jitter(self):
        """Test delay calculation with jitter enabled."""
        policy = RetryPolicy(
            base_delay=5.0,
            backoff_strategy=BackoffStrategy.FIXED,
            jitter=True
        )
        
        delays = [self.retry_manager.calculate_delay(1, policy) for _ in range(10)]
        
        # All delays should be different due to jitter
        assert len(set(delays)) > 1
        # All delays should be within jitter range (0.8 to 1.2 * base_delay)
        for delay in delays:
            assert 4.0 <= delay <= 6.0
    
    def test_should_retry_within_limit(self):
        """Test should retry when within attempt limit."""
        policy = RetryPolicy(max_attempts=3, retry_on_exceptions=[NetworkError])
        error = NetworkError("Connection failed")
        
        result = self.retry_manager.should_retry(error, 2, policy)
        
        assert result is True
    
    def test_should_not_retry_exceeded_limit(self):
        """Test should not retry when attempt limit exceeded."""
        policy = RetryPolicy(max_attempts=3, retry_on_exceptions=[NetworkError])
        error = NetworkError("Connection failed")
        
        result = self.retry_manager.should_retry(error, 3, policy)
        
        assert result is False
    
    def test_should_not_retry_stop_exception(self):
        """Test should not retry for stop exceptions."""
        policy = RetryPolicy(
            max_attempts=3,
            retry_on_exceptions=[NetworkError],
            stop_on_exceptions=[SecurityError]
        )
        error = SecurityError("Security violation")
        
        result = self.retry_manager.should_retry(error, 1, policy)
        
        assert result is False
    
    def test_should_not_retry_wrong_exception_type(self):
        """Test should not retry for wrong exception type."""
        policy = RetryPolicy(
            max_attempts=3,
            retry_on_exceptions=[NetworkError]
        )
        error = ToolError("Tool failed")
        
        result = self.retry_manager.should_retry(error, 1, policy)
        
        assert result is False
    
    def test_should_not_retry_non_recoverable_error(self):
        """Test should not retry non-recoverable RedTeam errors."""
        policy = RetryPolicy(max_attempts=3, retry_on_exceptions=[RedTeamError])
        error = SecurityError("Security violation")  # Non-recoverable
        error.recoverable = False
        
        result = self.retry_manager.should_retry(error, 1, policy)
        
        assert result is False
    
    def test_retry_sync_success_first_attempt(self):
        """Test successful sync retry on first attempt."""
        def successful_function():
            return "success"
        
        result = self.retry_manager.retry_sync(successful_function)
        
        assert result == "success"
    
    def test_retry_sync_success_after_retries(self):
        """Test successful sync retry after failures."""
        call_count = 0
        
        def failing_then_success():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise NetworkError("Temporary failure")
            return "success_after_retry"
        
        result = self.retry_manager.retry_sync(failing_then_success)
        
        assert result == "success_after_retry"
        assert call_count == 3
    
    def test_retry_sync_failure_all_attempts(self):
        """Test sync retry failure after all attempts."""
        def always_failing():
            raise NetworkError("Persistent failure")
        
        with pytest.raises(NetworkError, match="Persistent failure"):
            self.retry_manager.retry_sync(always_failing)
    
    def test_retry_sync_with_custom_policy(self):
        """Test sync retry with custom policy."""
        custom_policy = RetryPolicy(max_attempts=1)
        
        def failing_function():
            raise NetworkError("Failure")
        
        with pytest.raises(NetworkError):
            self.retry_manager.retry_sync(
                failing_function,
                policy=custom_policy
            )
    
    def test_retry_sync_with_args_kwargs(self):
        """Test sync retry with function arguments."""
        def function_with_args(arg1, arg2, kwarg1=None):
            if kwarg1 == "fail":
                raise NetworkError("Failure")
            return f"{arg1}-{arg2}-{kwarg1}"
        
        result = self.retry_manager.retry_sync(
            function_with_args,
            "test1", "test2",
            kwarg1="success"
        )
        
        assert result == "test1-test2-success"
    
    @pytest.mark.asyncio
    async def test_retry_async_success_first_attempt(self):
        """Test successful async retry on first attempt."""
        async def successful_async_function():
            return "async_success"
        
        result = await self.retry_manager.retry_async(successful_async_function)
        
        assert result == "async_success"
    
    @pytest.mark.asyncio
    async def test_retry_async_success_after_retries(self):
        """Test successful async retry after failures."""
        call_count = 0
        
        async def failing_then_success_async():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise NetworkError("Async temporary failure")
            return "async_success_after_retry"
        
        result = await self.retry_manager.retry_async(failing_then_success_async)
        
        assert result == "async_success_after_retry"
        assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_retry_async_failure_all_attempts(self):
        """Test async retry failure after all attempts."""
        async def always_failing_async():
            raise NetworkError("Async persistent failure")
        
        with pytest.raises(NetworkError, match="Async persistent failure"):
            await self.retry_manager.retry_async(always_failing_async)
    
    @pytest.mark.asyncio
    async def test_retry_async_with_delay(self):
        """Test async retry respects delay."""
        call_count = 0
        start_time = time.time()
        
        async def failing_function():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise NetworkError("Failure")
            return "success"
        
        policy = RetryPolicy(base_delay=0.1, jitter=False)
        result = await self.retry_manager.retry_async(failing_function, policy=policy)
        
        elapsed_time = time.time() - start_time
        assert result == "success"
        assert elapsed_time >= 0.1  # Should have waited at least base_delay


class TestRetryDecorators:
    """Test cases for retry decorators."""
    
    def test_retry_decorator_sync_success(self):
        """Test retry decorator on successful sync function."""
        @retry(max_attempts=3)
        def successful_function():
            return "decorated_success"
        
        result = successful_function()
        assert result == "decorated_success"
    
    def test_retry_decorator_sync_with_retries(self):
        """Test retry decorator on sync function that needs retries."""
        call_count = 0
        
        @retry(max_attempts=3, base_delay=0.01)
        def failing_then_success():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise NetworkError("Decorated failure")
            return "decorated_success_after_retry"
        
        result = failing_then_success()
        assert result == "decorated_success_after_retry"
        assert call_count == 3
    
    @pytest.mark.asyncio
    async def test_retry_decorator_async_success(self):
        """Test retry decorator on successful async function."""
        @retry(max_attempts=3)
        async def successful_async_function():
            return "decorated_async_success"
        
        result = await successful_async_function()
        assert result == "decorated_async_success"
    
    @pytest.mark.asyncio
    async def test_retry_decorator_async_with_retries(self):
        """Test retry decorator on async function that needs retries."""
        call_count = 0
        
        @retry(max_attempts=3, base_delay=0.01)
        async def failing_then_success_async():
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise NetworkError("Decorated async failure")
            return "decorated_async_success_after_retry"
        
        result = await failing_then_success_async()
        assert result == "decorated_async_success_after_retry"
        assert call_count == 3
    
    def test_retry_network_decorator(self):
        """Test retry_network decorator."""
        call_count = 0
        
        @retry_network(max_attempts=2, base_delay=0.01)
        def network_function():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise NetworkError("Network failure")
            return "network_success"
        
        result = network_function()
        assert result == "network_success"
        assert call_count == 2
    
    def test_retry_tool_decorator(self):
        """Test retry_tool decorator."""
        call_count = 0
        
        @retry_tool(max_attempts=2, base_delay=0.01)
        def tool_function():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise ToolError("Tool failure")
            return "tool_success"
        
        result = tool_function()
        assert result == "tool_success"
        assert call_count == 2
    
    def test_retry_resource_decorator(self):
        """Test retry_resource decorator."""
        call_count = 0
        
        @retry_resource(max_attempts=2, base_delay=0.01)
        def resource_function():
            nonlocal call_count
            call_count += 1
            if call_count < 2:
                raise Exception("Resource failure")  # Will be wrapped as RedTeamError
            return "resource_success"
        
        result = resource_function()
        assert result == "resource_success"
        assert call_count == 2
    
    def test_retry_decorator_with_custom_exceptions(self):
        """Test retry decorator with custom exception handling."""
        @retry(
            max_attempts=2,
            base_delay=0.01,
            retry_on=[ValueError],
            stop_on=[TypeError]
        )
        def custom_exception_function(error_type):
            if error_type == "value":
                raise ValueError("Value error")
            elif error_type == "type":
                raise TypeError("Type error")
            return "success"
        
        # Should retry on ValueError
        with pytest.raises(ValueError):
            custom_exception_function("value")
        
        # Should not retry on TypeError
        with pytest.raises(TypeError):
            custom_exception_function("type")
        
        # Should succeed normally
        result = custom_exception_function("none")
        assert result == "success"


class TestRetryManagerIntegration:
    """Integration tests for retry manager."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.retry_manager = RetryManager()
    
    def test_integration_with_different_error_categories(self):
        """Test retry behavior with different error categories."""
        # Network errors should have more retries
        network_error = NetworkError("Network failure")
        network_policy = self.retry_manager.get_retry_policy(network_error)
        assert network_policy.max_attempts == 5
        
        # Security errors should not be retried
        security_error = SecurityError("Security violation")
        security_policy = self.retry_manager.get_retry_policy(security_error)
        assert security_policy.max_attempts == 0
        
        # Tool errors should have moderate retries
        tool_error = ToolError("Tool failure")
        tool_policy = self.retry_manager.get_retry_policy(tool_error)
        assert tool_policy.max_attempts == 3
    
    def test_integration_backoff_timing(self):
        """Test that backoff timing works correctly in practice."""
        call_times = []
        
        def time_tracking_function():
            call_times.append(time.time())
            if len(call_times) < 3:
                raise NetworkError("Timing test failure")
            return "timing_success"
        
        policy = RetryPolicy(
            max_attempts=3,
            base_delay=0.1,
            backoff_strategy=BackoffStrategy.EXPONENTIAL,
            jitter=False
        )
        
        result = self.retry_manager.retry_sync(time_tracking_function, policy=policy)
        
        assert result == "timing_success"
        assert len(call_times) == 3
        
        # Check that delays are approximately correct
        delay1 = call_times[1] - call_times[0]
        delay2 = call_times[2] - call_times[1]
        
        assert 0.09 <= delay1 <= 0.15  # ~0.1s with some tolerance
        assert 0.18 <= delay2 <= 0.25  # ~0.2s with some tolerance
    
    def test_integration_error_wrapping(self):
        """Test that standard exceptions are properly wrapped."""
        def standard_exception_function():
            raise ConnectionError("Standard connection error")
        
        # Should wrap ConnectionError as NetworkError and retry
        with pytest.raises(NetworkError):
            self.retry_manager.retry_sync(standard_exception_function)
    
    @pytest.mark.asyncio
    async def test_integration_async_context_preservation(self):
        """Test that async context is preserved during retries."""
        import contextvars
        
        test_var = contextvars.ContextVar('test_var')
        test_var.set('initial_value')
        
        call_count = 0
        
        async def context_preserving_function():
            nonlocal call_count
            call_count += 1
            
            # Check that context is preserved
            assert test_var.get() == 'initial_value'
            
            if call_count < 2:
                raise NetworkError("Context test failure")
            return "context_success"
        
        policy = RetryPolicy(max_attempts=2, base_delay=0.01)
        result = await self.retry_manager.retry_async(context_preserving_function, policy=policy)
        
        assert result == "context_success"
        assert call_count == 2