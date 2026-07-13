"""
Recovery management system for handling failures and implementing recovery strategies.
"""
import logging
import asyncio
from typing import Dict, Any, Optional, List, Callable, Union
from datetime import datetime
from abc import ABC, abstractmethod

from .error_types import RedTeamError, ErrorCategory, ErrorSeverity
from .error_context import ErrorContext, RecoveryAction, ErrorContextManager
from .retry_manager import RetryManager, RetryPolicy


class RecoveryStrategy(ABC):
    """Abstract base class for recovery strategies."""
    
    @abstractmethod
    def can_handle(self, error: RedTeamError, context: ErrorContext) -> bool:
        """Check if this strategy can handle the error."""
        pass
    
    @abstractmethod
    def execute_recovery(
        self,
        error: RedTeamError,
        context: ErrorContext,
        original_function: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute recovery strategy."""
        pass
    
    @abstractmethod
    async def execute_recovery_async(
        self,
        error: RedTeamError,
        context: ErrorContext,
        original_function: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute recovery strategy asynchronously."""
        pass


class RetryRecoveryStrategy(RecoveryStrategy):
    """Recovery strategy that implements retry logic."""
    
    def __init__(self, retry_manager: RetryManager):
        self.retry_manager = retry_manager
        self.logger = logging.getLogger(__name__)
    
    def can_handle(self, error: RedTeamError, context: ErrorContext) -> bool:
        """Check if error can be retried."""
        return error.recoverable and context.should_retry()
    
    def execute_recovery(
        self,
        error: RedTeamError,
        context: ErrorContext,
        original_function: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute retry recovery."""
        self.logger.info(f"Attempting retry recovery for error {error.error_id}")
        
        try:
            # Get retry policy for this error
            policy = self.retry_manager.get_retry_policy(error)
            
            # Execute with retry
            result = self.retry_manager.retry_sync(
                original_function,
                *args,
                policy=policy,
                context=context.execution_context,
                **kwargs
            )
            
            # Record successful recovery
            context.add_recovery_attempt(
                RecoveryAction.RETRY,
                {"strategy": "retry", "attempts": error.retry_count + 1},
                success=True
            )
            
            return result
            
        except Exception as retry_error:
            # Record failed recovery
            context.add_recovery_attempt(
                RecoveryAction.RETRY,
                {
                    "strategy": "retry",
                    "attempts": error.retry_count + 1,
                    "final_error": str(retry_error)
                },
                success=False
            )
            raise retry_error
    
    async def execute_recovery_async(
        self,
        error: RedTeamError,
        context: ErrorContext,
        original_function: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute async retry recovery."""
        self.logger.info(f"Attempting async retry recovery for error {error.error_id}")
        
        try:
            # Get retry policy for this error
            policy = self.retry_manager.get_retry_policy(error)
            
            # Execute with retry
            result = await self.retry_manager.retry_async(
                original_function,
                *args,
                policy=policy,
                context=context.execution_context,
                **kwargs
            )
            
            # Record successful recovery
            context.add_recovery_attempt(
                RecoveryAction.RETRY,
                {"strategy": "async_retry", "attempts": error.retry_count + 1},
                success=True
            )
            
            return result
            
        except Exception as retry_error:
            # Record failed recovery
            context.add_recovery_attempt(
                RecoveryAction.RETRY,
                {
                    "strategy": "async_retry",
                    "attempts": error.retry_count + 1,
                    "final_error": str(retry_error)
                },
                success=False
            )
            raise retry_error


class FallbackRecoveryStrategy(RecoveryStrategy):
    """Recovery strategy that uses fallback methods."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.fallback_registry: Dict[str, List[Callable]] = {}
    
    def register_fallback(self, operation: str, fallback_function: Callable) -> None:
        """Register a fallback function for an operation."""
        if operation not in self.fallback_registry:
            self.fallback_registry[operation] = []
        self.fallback_registry[operation].append(fallback_function)
    
    def can_handle(self, error: RedTeamError, context: ErrorContext) -> bool:
        """Check if fallback is available."""
        operation = context.operation
        return operation is not None and operation in self.fallback_registry
    
    def execute_recovery(
        self,
        error: RedTeamError,
        context: ErrorContext,
        original_function: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute fallback recovery."""
        operation = context.operation
        fallback_functions = self.fallback_registry.get(operation, [])
        
        self.logger.info(f"Attempting fallback recovery for operation {operation}")
        
        for i, fallback_func in enumerate(fallback_functions):
            try:
                self.logger.info(f"Trying fallback method {i+1}/{len(fallback_functions)}")
                result = fallback_func(*args, **kwargs)
                
                # Record successful recovery
                context.add_recovery_attempt(
                    RecoveryAction.FALLBACK,
                    {
                        "strategy": "fallback",
                        "fallback_index": i,
                        "fallback_function": fallback_func.__name__
                    },
                    success=True
                )
                
                return result
                
            except Exception as fallback_error:
                self.logger.warning(f"Fallback method {i+1} failed: {str(fallback_error)}")
                continue
        
        # All fallbacks failed
        context.add_recovery_attempt(
            RecoveryAction.FALLBACK,
            {
                "strategy": "fallback",
                "attempted_fallbacks": len(fallback_functions),
                "all_failed": True
            },
            success=False
        )
        
        raise error  # Re-raise original error
    
    async def execute_recovery_async(
        self,
        error: RedTeamError,
        context: ErrorContext,
        original_function: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute async fallback recovery."""
        operation = context.operation
        fallback_functions = self.fallback_registry.get(operation, [])
        
        self.logger.info(f"Attempting async fallback recovery for operation {operation}")
        
        for i, fallback_func in enumerate(fallback_functions):
            try:
                self.logger.info(f"Trying async fallback method {i+1}/{len(fallback_functions)}")
                
                if asyncio.iscoroutinefunction(fallback_func):
                    result = await fallback_func(*args, **kwargs)
                else:
                    result = fallback_func(*args, **kwargs)
                
                # Record successful recovery
                context.add_recovery_attempt(
                    RecoveryAction.FALLBACK,
                    {
                        "strategy": "async_fallback",
                        "fallback_index": i,
                        "fallback_function": fallback_func.__name__
                    },
                    success=True
                )
                
                return result
                
            except Exception as fallback_error:
                self.logger.warning(f"Async fallback method {i+1} failed: {str(fallback_error)}")
                continue
        
        # All fallbacks failed
        context.add_recovery_attempt(
            RecoveryAction.FALLBACK,
            {
                "strategy": "async_fallback",
                "attempted_fallbacks": len(fallback_functions),
                "all_failed": True
            },
            success=False
        )
        
        raise error  # Re-raise original error


class SkipRecoveryStrategy(RecoveryStrategy):
    """Recovery strategy that skips failed operations."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    def can_handle(self, error: RedTeamError, context: ErrorContext) -> bool:
        """Check if error can be safely skipped."""
        # Only skip low severity errors or specific categories
        return (
            error.severity in [ErrorSeverity.LOW, ErrorSeverity.INFO] or
            error.category in [ErrorCategory.TOOL, ErrorCategory.MODULE]
        )
    
    def execute_recovery(
        self,
        error: RedTeamError,
        context: ErrorContext,
        original_function: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute skip recovery."""
        self.logger.warning(f"Skipping failed operation due to error: {error.message}")
        
        # Record skip recovery
        context.add_recovery_attempt(
            RecoveryAction.SKIP,
            {
                "strategy": "skip",
                "reason": "Low severity error or non-critical operation",
                "error_severity": error.severity.value
            },
            success=True
        )
        
        # Return None or empty result to indicate skipped operation
        return None
    
    async def execute_recovery_async(
        self,
        error: RedTeamError,
        context: ErrorContext,
        original_function: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute async skip recovery."""
        return self.execute_recovery(error, context, original_function, *args, **kwargs)


class GracefulDegradationStrategy(RecoveryStrategy):
    """Recovery strategy that implements graceful degradation."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.degradation_levels = {
            ErrorCategory.NETWORK: ["reduce_timeout", "use_cached_data", "skip_optional_requests"],
            ErrorCategory.TOOL: ["use_alternative_tool", "reduce_scan_depth", "skip_advanced_features"],
            ErrorCategory.RESOURCE: ["reduce_parallelism", "increase_timeouts", "free_unused_resources"],
            ErrorCategory.MODULE: ["disable_optional_modules", "use_basic_functionality", "skip_non_essential_steps"]
        }
    
    def can_handle(self, error: RedTeamError, context: ErrorContext) -> bool:
        """Check if graceful degradation is applicable."""
        return (
            error.category in self.degradation_levels and
            error.severity in [ErrorSeverity.MEDIUM, ErrorSeverity.HIGH] and
            not context.escalated
        )
    
    def execute_recovery(
        self,
        error: RedTeamError,
        context: ErrorContext,
        original_function: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute graceful degradation recovery."""
        self.logger.info(f"Attempting graceful degradation for error {error.error_id}")
        
        degradation_options = self.degradation_levels.get(error.category, [])
        
        for degradation_level in degradation_options:
            try:
                self.logger.info(f"Applying degradation level: {degradation_level}")
                
                # Modify execution context for degraded operation
                degraded_kwargs = self._apply_degradation(degradation_level, kwargs)
                
                if original_function:
                    result = original_function(*args, **degraded_kwargs)
                else:
                    result = None
                
                # Record successful degradation
                context.add_recovery_attempt(
                    RecoveryAction.FALLBACK,
                    {
                        "strategy": "graceful_degradation",
                        "degradation_level": degradation_level,
                        "applied_modifications": list(degraded_kwargs.keys())
                    },
                    success=True
                )
                
                return result
                
            except Exception as degradation_error:
                self.logger.warning(f"Degradation level {degradation_level} failed: {degradation_error}")
                continue
        
        # All degradation levels failed
        context.add_recovery_attempt(
            RecoveryAction.FALLBACK,
            {
                "strategy": "graceful_degradation",
                "attempted_levels": degradation_options,
                "all_failed": True
            },
            success=False
        )
        
        raise error
    
    async def execute_recovery_async(
        self,
        error: RedTeamError,
        context: ErrorContext,
        original_function: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute async graceful degradation recovery."""
        self.logger.info(f"Attempting async graceful degradation for error {error.error_id}")
        
        degradation_options = self.degradation_levels.get(error.category, [])
        
        for degradation_level in degradation_options:
            try:
                self.logger.info(f"Applying async degradation level: {degradation_level}")
                
                # Modify execution context for degraded operation
                degraded_kwargs = self._apply_degradation(degradation_level, kwargs)
                
                if original_function:
                    if asyncio.iscoroutinefunction(original_function):
                        result = await original_function(*args, **degraded_kwargs)
                    else:
                        result = original_function(*args, **degraded_kwargs)
                else:
                    result = None
                
                # Record successful degradation
                context.add_recovery_attempt(
                    RecoveryAction.FALLBACK,
                    {
                        "strategy": "async_graceful_degradation",
                        "degradation_level": degradation_level,
                        "applied_modifications": list(degraded_kwargs.keys())
                    },
                    success=True
                )
                
                return result
                
            except Exception as degradation_error:
                self.logger.warning(f"Async degradation level {degradation_level} failed: {degradation_error}")
                continue
        
        # All degradation levels failed
        context.add_recovery_attempt(
            RecoveryAction.FALLBACK,
            {
                "strategy": "async_graceful_degradation",
                "attempted_levels": degradation_options,
                "all_failed": True
            },
            success=False
        )
        
        raise error
    
    def _apply_degradation(self, degradation_level: str, kwargs: Dict[str, Any]) -> Dict[str, Any]:
        """Apply specific degradation modifications to function arguments."""
        degraded_kwargs = kwargs.copy()
        
        if degradation_level == "reduce_timeout":
            if "timeout" in degraded_kwargs:
                degraded_kwargs["timeout"] = max(degraded_kwargs["timeout"] * 0.5, 5)
            else:
                degraded_kwargs["timeout"] = 30
        
        elif degradation_level == "use_cached_data":
            degraded_kwargs["use_cache"] = True
            degraded_kwargs["cache_timeout"] = 3600
        
        elif degradation_level == "skip_optional_requests":
            degraded_kwargs["skip_optional"] = True
            degraded_kwargs["minimal_mode"] = True
        
        elif degradation_level == "reduce_scan_depth":
            if "depth" in degraded_kwargs:
                degraded_kwargs["depth"] = max(degraded_kwargs["depth"] // 2, 1)
            if "max_ports" in degraded_kwargs:
                degraded_kwargs["max_ports"] = min(degraded_kwargs["max_ports"], 100)
        
        elif degradation_level == "reduce_parallelism":
            if "max_workers" in degraded_kwargs:
                degraded_kwargs["max_workers"] = max(degraded_kwargs["max_workers"] // 2, 1)
            if "concurrent_requests" in degraded_kwargs:
                degraded_kwargs["concurrent_requests"] = max(degraded_kwargs["concurrent_requests"] // 2, 1)
        
        elif degradation_level == "increase_timeouts":
            if "timeout" in degraded_kwargs:
                degraded_kwargs["timeout"] = degraded_kwargs["timeout"] * 2
            if "retry_timeout" in degraded_kwargs:
                degraded_kwargs["retry_timeout"] = degraded_kwargs["retry_timeout"] * 1.5
        
        return degraded_kwargs


class CircuitBreakerRecoveryStrategy(RecoveryStrategy):
    """Recovery strategy that implements circuit breaker pattern for specific operations."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.operation_circuits = {}
        self.default_config = {
            "failure_threshold": 5,
            "timeout_seconds": 60,
            "success_threshold": 2
        }
    
    def can_handle(self, error: RedTeamError, context: ErrorContext) -> bool:
        """Check if circuit breaker recovery is applicable."""
        return (
            context.operation is not None and
            error.category in [ErrorCategory.NETWORK, ErrorCategory.TOOL, ErrorCategory.TIMEOUT] and
            error.recoverable
        )
    
    def execute_recovery(
        self,
        error: RedTeamError,
        context: ErrorContext,
        original_function: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute circuit breaker recovery."""
        operation = context.operation
        circuit = self._get_or_create_circuit(operation)
        
        if self._is_circuit_open(circuit):
            self.logger.warning(f"Circuit breaker open for operation {operation}")
            
            # Try to use cached result or fallback
            cached_result = self._get_cached_result(operation, args, kwargs)
            if cached_result is not None:
                context.add_recovery_attempt(
                    RecoveryAction.FALLBACK,
                    {
                        "strategy": "circuit_breaker_cache",
                        "operation": operation,
                        "used_cache": True
                    },
                    success=True
                )
                return cached_result
            
            # No cache available, record failure and re-raise
            context.add_recovery_attempt(
                RecoveryAction.ABORT,
                {
                    "strategy": "circuit_breaker",
                    "operation": operation,
                    "circuit_open": True,
                    "no_cache_available": True
                },
                success=False
            )
            raise error
        
        try:
            # Execute original function
            if original_function:
                result = original_function(*args, **kwargs)
            else:
                result = None
            
            # Record success
            self._record_success(circuit)
            self._cache_result(operation, args, kwargs, result)
            
            context.add_recovery_attempt(
                RecoveryAction.RETRY,
                {
                    "strategy": "circuit_breaker",
                    "operation": operation,
                    "circuit_closed": True
                },
                success=True
            )
            
            return result
            
        except Exception as execution_error:
            # Record failure
            self._record_failure(circuit)
            
            context.add_recovery_attempt(
                RecoveryAction.RETRY,
                {
                    "strategy": "circuit_breaker",
                    "operation": operation,
                    "execution_failed": True,
                    "circuit_failures": circuit["failure_count"]
                },
                success=False
            )
            
            raise execution_error
    
    async def execute_recovery_async(
        self,
        error: RedTeamError,
        context: ErrorContext,
        original_function: Callable,
        *args,
        **kwargs
    ) -> Any:
        """Execute async circuit breaker recovery."""
        operation = context.operation
        circuit = self._get_or_create_circuit(operation)
        
        if self._is_circuit_open(circuit):
            self.logger.warning(f"Circuit breaker open for async operation {operation}")
            
            # Try to use cached result or fallback
            cached_result = self._get_cached_result(operation, args, kwargs)
            if cached_result is not None:
                context.add_recovery_attempt(
                    RecoveryAction.FALLBACK,
                    {
                        "strategy": "async_circuit_breaker_cache",
                        "operation": operation,
                        "used_cache": True
                    },
                    success=True
                )
                return cached_result
            
            # No cache available, record failure and re-raise
            context.add_recovery_attempt(
                RecoveryAction.ABORT,
                {
                    "strategy": "async_circuit_breaker",
                    "operation": operation,
                    "circuit_open": True,
                    "no_cache_available": True
                },
                success=False
            )
            raise error
        
        try:
            # Execute original function
            if original_function:
                if asyncio.iscoroutinefunction(original_function):
                    result = await original_function(*args, **kwargs)
                else:
                    result = original_function(*args, **kwargs)
            else:
                result = None
            
            # Record success
            self._record_success(circuit)
            self._cache_result(operation, args, kwargs, result)
            
            context.add_recovery_attempt(
                RecoveryAction.RETRY,
                {
                    "strategy": "async_circuit_breaker",
                    "operation": operation,
                    "circuit_closed": True
                },
                success=True
            )
            
            return result
            
        except Exception as execution_error:
            # Record failure
            self._record_failure(circuit)
            
            context.add_recovery_attempt(
                RecoveryAction.RETRY,
                {
                    "strategy": "async_circuit_breaker",
                    "operation": operation,
                    "execution_failed": True,
                    "circuit_failures": circuit["failure_count"]
                },
                success=False
            )
            
            raise execution_error
    
    def _get_or_create_circuit(self, operation: str) -> Dict[str, Any]:
        """Get or create circuit breaker for operation."""
        if operation not in self.operation_circuits:
            self.operation_circuits[operation] = {
                "failure_count": 0,
                "success_count": 0,
                "last_failure_time": None,
                "is_open": False,
                "cache": {},
                **self.default_config
            }
        return self.operation_circuits[operation]
    
    def _is_circuit_open(self, circuit: Dict[str, Any]) -> bool:
        """Check if circuit breaker is open."""
        if not circuit["is_open"]:
            return False
        
        # Check if timeout has passed
        if circuit["last_failure_time"]:
            time_since_failure = (datetime.now() - circuit["last_failure_time"]).total_seconds()
            if time_since_failure >= circuit["timeout_seconds"]:
                circuit["is_open"] = False
                circuit["success_count"] = 0
                return False
        
        return True
    
    def _record_success(self, circuit: Dict[str, Any]) -> None:
        """Record successful operation."""
        circuit["failure_count"] = 0
        circuit["success_count"] += 1
        
        if circuit["success_count"] >= circuit["success_threshold"]:
            circuit["is_open"] = False
    
    def _record_failure(self, circuit: Dict[str, Any]) -> None:
        """Record failed operation."""
        circuit["failure_count"] += 1
        circuit["success_count"] = 0
        circuit["last_failure_time"] = datetime.now()
        
        if circuit["failure_count"] >= circuit["failure_threshold"]:
            circuit["is_open"] = True
    
    def _cache_result(self, operation: str, args: tuple, kwargs: Dict[str, Any], result: Any) -> None:
        """Cache successful result."""
        if operation in self.operation_circuits:
            cache_key = self._generate_cache_key(args, kwargs)
            self.operation_circuits[operation]["cache"][cache_key] = {
                "result": result,
                "timestamp": datetime.now()
            }
    
    def _get_cached_result(self, operation: str, args: tuple, kwargs: Dict[str, Any]) -> Any:
        """Get cached result if available and not expired."""
        if operation not in self.operation_circuits:
            return None
        
        cache_key = self._generate_cache_key(args, kwargs)
        cache = self.operation_circuits[operation]["cache"]
        
        if cache_key in cache:
            cached_entry = cache[cache_key]
            # Check if cache is still valid (5 minutes)
            if (datetime.now() - cached_entry["timestamp"]).total_seconds() < 300:
                return cached_entry["result"]
            else:
                # Remove expired cache entry
                del cache[cache_key]
        
        return None
    
    def _generate_cache_key(self, args: tuple, kwargs: Dict[str, Any]) -> str:
        """Generate cache key from function arguments."""
        import hashlib
        import json
        
        # Create a simple hash of arguments
        key_data = {
            "args": str(args),
            "kwargs": {k: str(v) for k, v in kwargs.items() if k not in ["timeout", "retry_count"]}
        }
        key_string = json.dumps(key_data, sort_keys=True)
        return hashlib.md5(key_string.encode()).hexdigest()


class RecoveryManager:
    """Manages error recovery strategies and execution."""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.context_manager = ErrorContextManager()
        self.retry_manager = RetryManager()
        
        # Initialize recovery strategies with enhanced options
        self.strategies: List[RecoveryStrategy] = [
            RetryRecoveryStrategy(self.retry_manager),
            CircuitBreakerRecoveryStrategy(),
            GracefulDegradationStrategy(),
            FallbackRecoveryStrategy(),
            SkipRecoveryStrategy()
        ]
        
        # Recovery callbacks
        self.recovery_callbacks: List[Callable] = []
        self.escalation_callbacks: List[Callable] = []
        
        # Recovery statistics
        self.recovery_stats = {
            "total_recovery_attempts": 0,
            "successful_recoveries": 0,
            "failed_recoveries": 0,
            "strategy_usage": {},
            "average_recovery_time": 0.0
        }
    
    def register_recovery_callback(self, callback: Callable) -> None:
        """Register callback to be called after recovery attempts."""
        self.recovery_callbacks.append(callback)
    
    def register_escalation_callback(self, callback: Callable) -> None:
        """Register callback to be called when errors are escalated."""
        self.escalation_callbacks.append(callback)
    
    def register_fallback(self, operation: str, fallback_function: Callable) -> None:
        """Register a fallback function for an operation."""
        for strategy in self.strategies:
            if isinstance(strategy, FallbackRecoveryStrategy):
                strategy.register_fallback(operation, fallback_function)
                break
    
    def handle_error(
        self,
        error: Exception,
        context: Optional[ErrorContext] = None,
        original_function: Optional[Callable] = None,
        *args,
        **kwargs
    ) -> Any:
        """
        Handle error with appropriate recovery strategy.
        
        Args:
            error: The error that occurred
            context: Error context (created if not provided)
            original_function: Original function that failed
            *args: Original function arguments
            **kwargs: Original function keyword arguments
            
        Returns:
            Result of recovery attempt or raises error if recovery fails
        """
        import time
        start_time = time.time()
        
        self.recovery_stats["total_recovery_attempts"] += 1
        
        # Wrap non-RedTeam errors
        if not isinstance(error, RedTeamError):
            from .error_types import wrap_exception
            error = wrap_exception(error)
        
        # Create context if not provided
        if context is None:
            context = self.context_manager.create_context(
                error_id=error.error_id,
                operation=original_function.__name__ if original_function else None
            )
        
        # Add error to context
        context.add_error(error)
        
        self.logger.error(f"Handling error {error.error_id}: {error.message}")
        
        # Try recovery strategies in order
        for strategy in self.strategies:
            if strategy.can_handle(error, context):
                strategy_name = strategy.__class__.__name__
                self.recovery_stats["strategy_usage"][strategy_name] = (
                    self.recovery_stats["strategy_usage"].get(strategy_name, 0) + 1
                )
                
                try:
                    self.logger.info(f"Attempting recovery with {strategy_name}")
                    
                    result = strategy.execute_recovery(
                        error, context, original_function, *args, **kwargs
                    )
                    
                    # Record successful recovery
                    recovery_time = time.time() - start_time
                    self.recovery_stats["successful_recoveries"] += 1
                    self._update_average_recovery_time(recovery_time)
                    
                    self.logger.info(f"Successfully recovered using {strategy_name} in {recovery_time:.2f}s")
                    
                    # Call recovery callbacks
                    for callback in self.recovery_callbacks:
                        try:
                            callback(error, context, True)
                        except Exception as callback_error:
                            self.logger.warning(f"Recovery callback failed: {callback_error}")
                    
                    return result
                    
                except Exception as recovery_error:
                    self.logger.warning(
                        f"Recovery strategy {strategy_name} failed: {recovery_error}"
                    )
                    continue
        
        # No recovery strategy succeeded
        recovery_time = time.time() - start_time
        self.recovery_stats["failed_recoveries"] += 1
        self._update_average_recovery_time(recovery_time)
        
        self.logger.error(f"All recovery strategies failed for error {error.error_id} after {recovery_time:.2f}s")
        
        # Check if we should escalate
        if context.should_escalate():
            self._escalate_error(error, context)
        
        # Call recovery callbacks with failure
        for callback in self.recovery_callbacks:
            try:
                callback(error, context, False)
            except Exception as callback_error:
                self.logger.warning(f"Recovery callback failed: {callback_error}")
        
        # Re-raise the original error
        raise error
    
    async def handle_error_async(
        self,
        error: Exception,
        context: Optional[ErrorContext] = None,
        original_function: Optional[Callable] = None,
        *args,
        **kwargs
    ) -> Any:
        """
        Handle error asynchronously with appropriate recovery strategy.
        
        Args:
            error: The error that occurred
            context: Error context (created if not provided)
            original_function: Original function that failed
            *args: Original function arguments
            **kwargs: Original function keyword arguments
            
        Returns:
            Result of recovery attempt or raises error if recovery fails
        """
        import time
        start_time = time.time()
        
        self.recovery_stats["total_recovery_attempts"] += 1
        
        # Wrap non-RedTeam errors
        if not isinstance(error, RedTeamError):
            from .error_types import wrap_exception
            error = wrap_exception(error)
        
        # Create context if not provided
        if context is None:
            context = self.context_manager.create_context(
                error_id=error.error_id,
                operation=original_function.__name__ if original_function else None
            )
        
        # Add error to context
        context.add_error(error)
        
        self.logger.error(f"Handling async error {error.error_id}: {error.message}")
        
        # Try recovery strategies in order
        for strategy in self.strategies:
            if strategy.can_handle(error, context):
                strategy_name = strategy.__class__.__name__
                self.recovery_stats["strategy_usage"][strategy_name] = (
                    self.recovery_stats["strategy_usage"].get(strategy_name, 0) + 1
                )
                
                try:
                    self.logger.info(f"Attempting async recovery with {strategy_name}")
                    
                    result = await strategy.execute_recovery_async(
                        error, context, original_function, *args, **kwargs
                    )
                    
                    # Record successful recovery
                    recovery_time = time.time() - start_time
                    self.recovery_stats["successful_recoveries"] += 1
                    self._update_average_recovery_time(recovery_time)
                    
                    self.logger.info(f"Successfully recovered using async {strategy_name} in {recovery_time:.2f}s")
                    
                    # Call recovery callbacks
                    for callback in self.recovery_callbacks:
                        try:
                            if asyncio.iscoroutinefunction(callback):
                                await callback(error, context, True)
                            else:
                                callback(error, context, True)
                        except Exception as callback_error:
                            self.logger.warning(f"Recovery callback failed: {callback_error}")
                    
                    return result
                    
                except Exception as recovery_error:
                    self.logger.warning(
                        f"Async recovery strategy {strategy_name} failed: {recovery_error}"
                    )
                    continue
        
        # No recovery strategy succeeded
        recovery_time = time.time() - start_time
        self.recovery_stats["failed_recoveries"] += 1
        self._update_average_recovery_time(recovery_time)
        
        self.logger.error(f"All async recovery strategies failed for error {error.error_id} after {recovery_time:.2f}s")
        
        # Check if we should escalate
        if context.should_escalate():
            await self._escalate_error_async(error, context)
        
        # Call recovery callbacks with failure
        for callback in self.recovery_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(error, context, False)
                else:
                    callback(error, context, False)
            except Exception as callback_error:
                self.logger.warning(f"Recovery callback failed: {callback_error}")
        
        # Re-raise the original error
        raise error
    
    def _escalate_error(self, error: RedTeamError, context: ErrorContext) -> None:
        """Escalate error to higher level handlers."""
        self.logger.critical(f"Escalating error {error.error_id}: {error.message}")
        
        context.escalated = True
        context.requires_manual_intervention = True
        
        # Call escalation callbacks
        for callback in self.escalation_callbacks:
            try:
                callback(error, context)
            except Exception as callback_error:
                self.logger.error(f"Escalation callback failed: {callback_error}")
    
    async def _escalate_error_async(self, error: RedTeamError, context: ErrorContext) -> None:
        """Escalate error asynchronously."""
        self.logger.critical(f"Escalating async error {error.error_id}: {error.message}")
        
        context.escalated = True
        context.requires_manual_intervention = True
        
        # Call escalation callbacks
        for callback in self.escalation_callbacks:
            try:
                if asyncio.iscoroutinefunction(callback):
                    await callback(error, context)
                else:
                    callback(error, context)
            except Exception as callback_error:
                self.logger.error(f"Escalation callback failed: {callback_error}")
    
    def _update_average_recovery_time(self, recovery_time: float) -> None:
        """Update average recovery time with new measurement."""
        total_attempts = self.recovery_stats["total_recovery_attempts"]
        if total_attempts == 1:
            self.recovery_stats["average_recovery_time"] = recovery_time
        else:
            # Calculate running average
            current_avg = self.recovery_stats["average_recovery_time"]
            self.recovery_stats["average_recovery_time"] = (
                (current_avg * (total_attempts - 1) + recovery_time) / total_attempts
            )
    
    def get_recovery_statistics(self, exercise_id: Optional[str] = None) -> Dict[str, Any]:
        """Get comprehensive recovery statistics."""
        contexts = self.context_manager.get_exercise_contexts(exercise_id) if exercise_id else list(self.context_manager.contexts.values())
        
        total_errors = len(contexts)
        recovered_errors = len([ctx for ctx in contexts if ctx.is_resolved])
        escalated_errors = len([ctx for ctx in contexts if ctx.escalated])
        
        # Count recovery attempts by strategy from contexts
        context_strategy_counts = {}
        total_recovery_attempts_from_contexts = 0
        successful_recoveries_from_contexts = 0
        
        for context in contexts:
            for attempt in context.recovery_attempts:
                total_recovery_attempts_from_contexts += 1
                strategy = attempt.get("details", {}).get("strategy", "unknown")
                context_strategy_counts[strategy] = context_strategy_counts.get(strategy, 0) + 1
                
                if attempt.get("success", False):
                    successful_recoveries_from_contexts += 1
        
        # Combine with manager-level statistics
        combined_stats = {
            "total_errors": total_errors,
            "recovered_errors": recovered_errors,
            "escalated_errors": escalated_errors,
            "recovery_rate": recovered_errors / total_errors if total_errors > 0 else 0,
            "escalation_rate": escalated_errors / total_errors if total_errors > 0 else 0,
            "context_strategy_usage": context_strategy_counts,
            "manager_statistics": self.recovery_stats.copy(),
            "total_recovery_attempts": max(
                total_recovery_attempts_from_contexts,
                self.recovery_stats["total_recovery_attempts"]
            ),
            "successful_recoveries": max(
                successful_recoveries_from_contexts,
                self.recovery_stats["successful_recoveries"]
            ),
            "failed_recoveries": self.recovery_stats["failed_recoveries"],
            "average_recovery_time": self.recovery_stats["average_recovery_time"],
            "strategy_success_rates": self._calculate_strategy_success_rates()
        }
        
        return combined_stats
    
    def _calculate_strategy_success_rates(self) -> Dict[str, float]:
        """Calculate success rates for each recovery strategy."""
        success_rates = {}
        
        # Get all contexts to analyze strategy performance
        all_contexts = list(self.context_manager.contexts.values())
        
        strategy_attempts = {}
        strategy_successes = {}
        
        for context in all_contexts:
            for attempt in context.recovery_attempts:
                strategy = attempt.get("details", {}).get("strategy", "unknown")
                
                strategy_attempts[strategy] = strategy_attempts.get(strategy, 0) + 1
                
                if attempt.get("success", False):
                    strategy_successes[strategy] = strategy_successes.get(strategy, 0) + 1
        
        for strategy, attempts in strategy_attempts.items():
            successes = strategy_successes.get(strategy, 0)
            success_rates[strategy] = successes / attempts if attempts > 0 else 0
        
        return success_rates
    
    def get_strategy_performance_report(self) -> Dict[str, Any]:
        """Get detailed performance report for each recovery strategy."""
        all_contexts = list(self.context_manager.contexts.values())
        
        strategy_performance = {}
        
        for context in all_contexts:
            for attempt in context.recovery_attempts:
                strategy = attempt.get("details", {}).get("strategy", "unknown")
                
                if strategy not in strategy_performance:
                    strategy_performance[strategy] = {
                        "total_attempts": 0,
                        "successful_attempts": 0,
                        "failed_attempts": 0,
                        "success_rate": 0.0,
                        "error_categories": {},
                        "average_attempt_time": 0.0,
                        "last_used": None
                    }
                
                perf = strategy_performance[strategy]
                perf["total_attempts"] += 1
                
                if attempt.get("success", False):
                    perf["successful_attempts"] += 1
                else:
                    perf["failed_attempts"] += 1
                
                # Track error categories this strategy handles
                if context.error and hasattr(context.error, 'category'):
                    category = context.error.category.value
                    perf["error_categories"][category] = perf["error_categories"].get(category, 0) + 1
                
                # Update last used timestamp
                attempt_time = attempt.get("timestamp")
                if attempt_time and (not perf["last_used"] or attempt_time > perf["last_used"]):
                    perf["last_used"] = attempt_time
        
        # Calculate success rates
        for strategy, perf in strategy_performance.items():
            if perf["total_attempts"] > 0:
                perf["success_rate"] = perf["successful_attempts"] / perf["total_attempts"]
        
        return strategy_performance
    
    def optimize_strategy_order(self) -> None:
        """Optimize the order of recovery strategies based on performance."""
        performance_report = self.get_strategy_performance_report()
        
        # Create a mapping of strategy class names to performance data
        strategy_scores = {}
        
        for strategy in self.strategies:
            strategy_name = strategy.__class__.__name__
            
            # Find corresponding performance data
            perf_key = None
            for perf_strategy in performance_report:
                if strategy_name.lower() in perf_strategy.lower() or perf_strategy.lower() in strategy_name.lower():
                    perf_key = perf_strategy
                    break
            
            if perf_key and performance_report[perf_key]["total_attempts"] > 0:
                perf = performance_report[perf_key]
                # Score based on success rate and usage frequency
                score = perf["success_rate"] * 0.7 + min(perf["total_attempts"] / 100, 1.0) * 0.3
            else:
                # Default score for strategies without performance data
                score = 0.5
            
            strategy_scores[strategy] = score
        
        # Sort strategies by score (highest first)
        self.strategies.sort(key=lambda s: strategy_scores.get(s, 0.5), reverse=True)
        
        self.logger.info("Recovery strategy order optimized based on performance")
        for i, strategy in enumerate(self.strategies):
            score = strategy_scores.get(strategy, 0.5)
            self.logger.info(f"  {i+1}. {strategy.__class__.__name__} (score: {score:.3f})")
    
    def reset_statistics(self) -> None:
        """Reset recovery statistics."""
        self.recovery_stats = {
            "total_recovery_attempts": 0,
            "successful_recoveries": 0,
            "failed_recoveries": 0,
            "strategy_usage": {},
            "average_recovery_time": 0.0
        }
        self.logger.info("Recovery statistics reset")
    
    def get_circuit_breaker_status(self) -> Dict[str, Any]:
        """Get status of all circuit breakers."""
        circuit_breaker_strategy = None
        for strategy in self.strategies:
            if isinstance(strategy, CircuitBreakerRecoveryStrategy):
                circuit_breaker_strategy = strategy
                break
        
        if not circuit_breaker_strategy:
            return {"circuit_breakers": {}, "total_circuits": 0}
        
        circuit_status = {}
        for operation, circuit in circuit_breaker_strategy.operation_circuits.items():
            circuit_status[operation] = {
                "is_open": circuit["is_open"],
                "failure_count": circuit["failure_count"],
                "success_count": circuit["success_count"],
                "last_failure_time": (
                    circuit["last_failure_time"].isoformat()
                    if circuit["last_failure_time"] else None
                ),
                "cache_entries": len(circuit["cache"]),
                "failure_threshold": circuit["failure_threshold"],
                "timeout_seconds": circuit["timeout_seconds"]
            }
        
        return {
            "circuit_breakers": circuit_status,
            "total_circuits": len(circuit_status),
            "open_circuits": len([c for c in circuit_status.values() if c["is_open"]]),
            "closed_circuits": len([c for c in circuit_status.values() if not c["is_open"]])
        }