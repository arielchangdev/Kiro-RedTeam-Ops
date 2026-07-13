"""
Retry management system with configurable retry policies and backoff strategies.
"""
import asyncio
import time
import random
import logging
from typing import Callable, Any, Optional, Dict, List, Union
from dataclasses import dataclass
from enum import Enum
from functools import wraps

from .error_types import RedTeamError, ErrorCategory, ErrorSeverity


class BackoffStrategy(str, Enum):
    """Backoff strategies for retry attempts."""
    FIXED = "fixed"
    LINEAR = "linear"
    EXPONENTIAL = "exponential"
    EXPONENTIAL_JITTER = "exponential_jitter"
    FIBONACCI = "fibonacci"


@dataclass
class RetryPolicy:
    """Configuration for retry behavior."""
    max_attempts: int = 3
    base_delay: float = 1.0  # seconds
    max_delay: float = 60.0  # seconds
    backoff_strategy: BackoffStrategy = BackoffStrategy.EXPONENTIAL
    jitter: bool = True
    retry_on_exceptions: List[type] = None
    stop_on_exceptions: List[type] = None
    
    def __post_init__(self):
        if self.retry_on_exceptions is None:
            self.retry_on_exceptions = [RedTeamError]
        if self.stop_on_exceptions is None:
            self.stop_on_exceptions = []


class RetryManager:
    """Manages retry logic with configurable policies."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.default_policies = self._create_default_policies()
    
    def _create_default_policies(self) -> Dict[ErrorCategory, RetryPolicy]:
        """Create default retry policies for different error categories."""
        return {
            ErrorCategory.NETWORK: RetryPolicy(
                max_attempts=5,
                base_delay=2.0,
                max_delay=30.0,
                backoff_strategy=BackoffStrategy.EXPONENTIAL_JITTER
            ),
            ErrorCategory.TOOL: RetryPolicy(
                max_attempts=3,
                base_delay=1.0,
                max_delay=15.0,
                backoff_strategy=BackoffStrategy.EXPONENTIAL
            ),
            ErrorCategory.RESOURCE: RetryPolicy(
                max_attempts=2,
                base_delay=5.0,
                max_delay=60.0,
                backoff_strategy=BackoffStrategy.LINEAR
            ),
            ErrorCategory.TIMEOUT: RetryPolicy(
                max_attempts=2,
                base_delay=10.0,
                max_delay=120.0,
                backoff_strategy=BackoffStrategy.FIXED
            ),
            ErrorCategory.MODULE: RetryPolicy(
                max_attempts=2,
                base_delay=3.0,
                max_delay=30.0,
                backoff_strategy=BackoffStrategy.EXPONENTIAL
            ),
            # Non-retryable categories
            ErrorCategory.SECURITY: RetryPolicy(max_attempts=0),
            ErrorCategory.AUTHORIZATION: RetryPolicy(max_attempts=0),
            ErrorCategory.VALIDATION: RetryPolicy(max_attempts=0),
            ErrorCategory.CONFIGURATION: RetryPolicy(max_attempts=0)
        }
    
    def get_retry_policy(
        self,
        error: RedTeamError,
        custom_policy: Optional[RetryPolicy] = None
    ) -> RetryPolicy:
        """Get retry policy for an error."""
        if custom_policy:
            return custom_policy
        
        return self.default_policies.get(
            error.category,
            RetryPolicy(max_attempts=1)  # Default minimal retry
        )
    
    def calculate_delay(
        self,
        attempt: int,
        policy: RetryPolicy
    ) -> float:
        """Calculate delay for retry attempt based on backoff strategy."""
        if policy.backoff_strategy == BackoffStrategy.FIXED:
            delay = policy.base_delay
        
        elif policy.backoff_strategy == BackoffStrategy.LINEAR:
            delay = policy.base_delay * attempt
        
        elif policy.backoff_strategy == BackoffStrategy.EXPONENTIAL:
            delay = policy.base_delay * (2 ** (attempt - 1))
        
        elif policy.backoff_strategy == BackoffStrategy.EXPONENTIAL_JITTER:
            base_delay = policy.base_delay * (2 ** (attempt - 1))
            jitter = random.uniform(0.1, 0.5) * base_delay
            delay = base_delay + jitter
        
        elif policy.backoff_strategy == BackoffStrategy.FIBONACCI:
            fib_sequence = [1, 1]
            for i in range(2, attempt + 1):
                fib_sequence.append(fib_sequence[i-1] + fib_sequence[i-2])
            delay = policy.base_delay * fib_sequence[min(attempt, len(fib_sequence) - 1)]
        
        else:
            delay = policy.base_delay
        
        # Apply jitter if enabled
        if policy.jitter and policy.backoff_strategy != BackoffStrategy.EXPONENTIAL_JITTER:
            jitter = random.uniform(0.8, 1.2)
            delay *= jitter
        
        # Ensure delay is within bounds
        return min(max(delay, 0.1), policy.max_delay)
    
    def should_retry(
        self,
        error: Exception,
        attempt: int,
        policy: RetryPolicy
    ) -> bool:
        """Determine if an error should be retried."""
        # Check attempt limit
        if attempt >= policy.max_attempts:
            return False
        
        # Check stop conditions
        for stop_exception in policy.stop_on_exceptions:
            if isinstance(error, stop_exception):
                return False
        
        # Check retry conditions
        should_retry = False
        for retry_exception in policy.retry_on_exceptions:
            if isinstance(error, retry_exception):
                should_retry = True
                break
        
        # For RedTeam errors, check recoverability
        if isinstance(error, RedTeamError):
            should_retry = should_retry and error.recoverable
        
        return should_retry
    
    def retry_sync(
        self,
        func: Callable,
        *args,
        policy: Optional[RetryPolicy] = None,
        context: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Any:
        """
        Execute function with retry logic (synchronous).
        
        Args:
            func: Function to execute
            *args: Function arguments
            policy: Custom retry policy
            context: Additional context for logging
            **kwargs: Function keyword arguments
            
        Returns:
            Function result
            
        Raises:
            Last exception if all retries fail
        """
        attempt = 1
        last_exception = None
        
        while True:
            try:
                self.logger.debug(f"Executing {func.__name__}, attempt {attempt}")
                result = func(*args, **kwargs)
                
                if attempt > 1:
                    self.logger.info(f"Function {func.__name__} succeeded on attempt {attempt}")
                
                return result
                
            except Exception as e:
                last_exception = e
                
                # Wrap non-RedTeam exceptions
                if not isinstance(e, RedTeamError):
                    from .error_types import wrap_exception
                    e = wrap_exception(e, context=context)
                
                # Get retry policy
                retry_policy = policy or self.get_retry_policy(e)
                
                # Check if we should retry
                if not self.should_retry(e, attempt, retry_policy):
                    self.logger.error(
                        f"Function {func.__name__} failed after {attempt} attempts: {str(e)}"
                    )
                    raise e
                
                # Calculate delay and wait
                delay = self.calculate_delay(attempt, retry_policy)
                self.logger.warning(
                    f"Function {func.__name__} failed on attempt {attempt}, "
                    f"retrying in {delay:.2f}s: {str(e)}"
                )
                
                time.sleep(delay)
                attempt += 1
        
        # This should never be reached, but just in case
        raise last_exception
    
    async def retry_async(
        self,
        func: Callable,
        *args,
        policy: Optional[RetryPolicy] = None,
        context: Optional[Dict[str, Any]] = None,
        **kwargs
    ) -> Any:
        """
        Execute async function with retry logic.
        
        Args:
            func: Async function to execute
            *args: Function arguments
            policy: Custom retry policy
            context: Additional context for logging
            **kwargs: Function keyword arguments
            
        Returns:
            Function result
            
        Raises:
            Last exception if all retries fail
        """
        attempt = 1
        last_exception = None
        
        while True:
            try:
                self.logger.debug(f"Executing async {func.__name__}, attempt {attempt}")
                result = await func(*args, **kwargs)
                
                if attempt > 1:
                    self.logger.info(f"Async function {func.__name__} succeeded on attempt {attempt}")
                
                return result
                
            except Exception as e:
                last_exception = e
                
                # Wrap non-RedTeam exceptions
                if not isinstance(e, RedTeamError):
                    from .error_types import wrap_exception
                    e = wrap_exception(e, context=context)
                
                # Get retry policy
                retry_policy = policy or self.get_retry_policy(e)
                
                # Check if we should retry
                if not self.should_retry(e, attempt, retry_policy):
                    self.logger.error(
                        f"Async function {func.__name__} failed after {attempt} attempts: {str(e)}"
                    )
                    raise e
                
                # Calculate delay and wait
                delay = self.calculate_delay(attempt, retry_policy)
                self.logger.warning(
                    f"Async function {func.__name__} failed on attempt {attempt}, "
                    f"retrying in {delay:.2f}s: {str(e)}"
                )
                
                await asyncio.sleep(delay)
                attempt += 1
        
        # This should never be reached, but just in case
        raise last_exception


def retry(
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    backoff_strategy: BackoffStrategy = BackoffStrategy.EXPONENTIAL,
    retry_on: Optional[List[type]] = None,
    stop_on: Optional[List[type]] = None
):
    """
    Decorator for adding retry logic to functions.
    
    Args:
        max_attempts: Maximum number of retry attempts
        base_delay: Base delay between retries
        max_delay: Maximum delay between retries
        backoff_strategy: Backoff strategy to use
        retry_on: List of exception types to retry on
        stop_on: List of exception types to stop retrying on
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            policy = RetryPolicy(
                max_attempts=max_attempts,
                base_delay=base_delay,
                max_delay=max_delay,
                backoff_strategy=backoff_strategy,
                retry_on_exceptions=retry_on or [RedTeamError],
                stop_on_exceptions=stop_on or []
            )
            
            retry_manager = RetryManager()
            return retry_manager.retry_sync(func, *args, policy=policy, **kwargs)
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            policy = RetryPolicy(
                max_attempts=max_attempts,
                base_delay=base_delay,
                max_delay=max_delay,
                backoff_strategy=backoff_strategy,
                retry_on_exceptions=retry_on or [RedTeamError],
                stop_on_exceptions=stop_on or []
            )
            
            retry_manager = RetryManager()
            return await retry_manager.retry_async(func, *args, policy=policy, **kwargs)
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return wrapper
    
    return decorator


# Convenience decorators for common retry patterns
def retry_network(max_attempts: int = 5, base_delay: float = 2.0):
    """Decorator for network operations with appropriate retry policy."""
    return retry(
        max_attempts=max_attempts,
        base_delay=base_delay,
        backoff_strategy=BackoffStrategy.EXPONENTIAL_JITTER
    )


def retry_tool(max_attempts: int = 3, base_delay: float = 1.0):
    """Decorator for tool operations with appropriate retry policy."""
    return retry(
        max_attempts=max_attempts,
        base_delay=base_delay,
        backoff_strategy=BackoffStrategy.EXPONENTIAL
    )


def retry_resource(max_attempts: int = 2, base_delay: float = 5.0):
    """Decorator for resource operations with appropriate retry policy."""
    return retry(
        max_attempts=max_attempts,
        base_delay=base_delay,
        backoff_strategy=BackoffStrategy.LINEAR
    )