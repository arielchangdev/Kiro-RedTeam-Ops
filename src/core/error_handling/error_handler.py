"""
Unified error handler that integrates retry and recovery mechanisms.
"""
import logging
import asyncio
from typing import Dict, Any, Optional, List, Callable, Union
from datetime import datetime, timedelta
from functools import wraps

from .error_types import RedTeamError, ErrorCategory, ErrorSeverity, wrap_exception
from .error_context import ErrorContext, ErrorContextManager, RecoveryAction
from .recovery_manager import RecoveryManager
from .retry_manager import RetryManager, RetryPolicy
from .error_monitoring import ErrorMonitor, LogAlertHandler


class ErrorHandler:
    """
    Unified error handler that provides centralized error handling,
    retry logic, and recovery mechanisms for the red team automation system.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.context_manager = ErrorContextManager()
        self.recovery_manager = RecoveryManager()
        self.retry_manager = RetryManager()
        
        # Error callbacks
        self.error_callbacks: List[Callable] = []
        self.critical_error_callbacks: List[Callable] = []
        
        # Statistics
        self.error_stats = {
            "total_errors": 0,
            "handled_errors": 0,
            "unhandled_errors": 0,
            "recovery_attempts": 0,
            "successful_recoveries": 0
        }
        
        # Circuit breaker for preventing cascading failures
        self.circuit_breaker_thresholds = {
            "failure_threshold": 10,  # Number of failures before opening circuit
            "timeout_seconds": 300,   # Time to wait before trying again
            "success_threshold": 3    # Successful calls needed to close circuit
        }
        self.circuit_breaker_state = {
            "is_open": False,
            "failure_count": 0,
            "last_failure_time": None,
            "success_count": 0
        }  
      
        # Error rate limiting
        self.rate_limiter = {
            "max_errors_per_minute": 50,
            "error_timestamps": []
        }
        
        # Error monitoring
        self.error_monitor = ErrorMonitor()
        self.error_monitor.add_alert_handler(LogAlertHandler())
    
    def register_error_callback(self, callback: Callable) -> None:
        """Register callback to be called for all errors."""
        self.error_callbacks.append(callback)
    
    def register_critical_error_callback(self, callback: Callable) -> None:
        """Register callback to be called for critical errors."""
        self.critical_error_callbacks.append(callback)
    
    def _call_error_callbacks(self, error: RedTeamError, context: ErrorContext) -> None:
        """Call registered error callbacks."""
        for callback in self.error_callbacks:
            try:
                callback(error, context)
            except Exception as callback_error:
                self.logger.warning(f"Error callback failed: {callback_error}")
    
    def _handle_critical_error(self, error: RedTeamError, context: ErrorContext) -> None:
        """Handle critical errors with special processing."""
        self.logger.critical(f"Critical error detected: {error.error_id} - {error.message}")
        
        # Mark context as requiring manual intervention
        context.requires_manual_intervention = True
        context.escalated = True
        
        # Call critical error callbacks
        for callback in self.critical_error_callbacks:
            try:
                callback(error, context)
            except Exception as callback_error:
                self.logger.error(f"Critical error callback failed: {callback_error}")
    
    def handle_error(
        self,
        error: Exception,
        context: Optional[Dict[str, Any]] = None,
        exercise_id: Optional[str] = None,
        module_name: Optional[str] = None,
        operation: Optional[str] = None,
        original_function: Optional[Callable] = None,
        *args,
        **kwargs
    ) -> Any:
        """
        Handle error with unified error handling logic.
        
        Args:
            error: The error that occurred
            context: Additional context information
            exercise_id: ID of the exercise where error occurred
            module_name: Name of the module where error occurred
            operation: Name of the operation that failed
            original_function: Original function that failed (for recovery)
            *args: Original function arguments
            **kwargs: Original function keyword arguments
            
        Returns:
            Result of recovery attempt or raises error if recovery fails
        """
        self.error_stats["total_errors"] += 1
        
        # Check rate limiting
        if not self._check_rate_limit():
            self.logger.warning("Error rate limit exceeded, dropping error handling")
            self.error_stats["unhandled_errors"] += 1
            raise error
        
        # Check circuit breaker
        if not self._check_circuit_breaker():
            self.logger.warning("Circuit breaker is open, skipping error handling")
            self.error_stats["unhandled_errors"] += 1
            raise error
        
        recovery_successful = False
        
        try:
            # Wrap non-RedTeam errors
            if not isinstance(error, RedTeamError):
                error = wrap_exception(error, context=context)
            
            # Create error context
            error_context = self.context_manager.create_context(
                error_id=error.error_id,
                exercise_id=exercise_id,
                module_name=module_name,
                operation=operation
            )
            
            # Add additional context
            if context:
                error_context.execution_context = context
            
            # Add error to context
            error_context.add_error(error)
            
            self.logger.error(
                f"Handling error {error.error_id} in {module_name or 'unknown'}.{operation or 'unknown'}: {error.message}",
                extra={
                    "error_id": error.error_id,
                    "error_code": error.error_code,
                    "severity": error.severity.value,
                    "category": error.category.value,
                    "exercise_id": exercise_id,
                    "module_name": module_name,
                    "operation": operation
                }
            )
            
            # Call error callbacks
            self._call_error_callbacks(error, error_context)
            
            # Handle critical errors immediately
            if error.severity == ErrorSeverity.CRITICAL:
                self._handle_critical_error(error, error_context)
                self.error_stats["unhandled_errors"] += 1
                self._update_circuit_breaker(False)
                raise error
            
            # Attempt recovery
            try:
                self.error_stats["recovery_attempts"] += 1
                result = self.recovery_manager.handle_error(
                    error, error_context, original_function, *args, **kwargs
                )
                
                self.error_stats["handled_errors"] += 1
                self.error_stats["successful_recoveries"] += 1
                recovery_successful = True
                
                self.logger.info(f"Successfully recovered from error {error.error_id}")
                self._update_circuit_breaker(True)
                
                # Record successful recovery for monitoring
                self.error_monitor.record_error(error, error_context, recovery_successful=True)
                
                return result
                
            except Exception as recovery_error:
                self.logger.error(f"Recovery failed for error {error.error_id}: {recovery_error}")
                self.error_stats["unhandled_errors"] += 1
                
                # If recovery fails, re-raise original error
                self._update_circuit_breaker(False)
                
                # Record failed recovery for monitoring
                self.error_monitor.record_error(error, error_context, recovery_successful=False)
                
                raise error
                
        except Exception as handler_error:
            # If error handler itself fails, log and re-raise original error
            self.logger.critical(f"Error handler failed: {handler_error}")
            self.error_stats["unhandled_errors"] += 1
            if not recovery_successful:
                self._update_circuit_breaker(False)
            raise error    def 
register_fallback(self, operation: str, fallback_function: Callable) -> None:
        """Register a fallback function for an operation."""
        self.recovery_manager.register_fallback(operation, fallback_function)
    
    def get_error_statistics(self, exercise_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get comprehensive error statistics.
        
        Args:
            exercise_id: Optional exercise ID to filter statistics
            
        Returns:
            Dictionary containing error statistics
        """
        # Get context statistics
        context_stats = self.context_manager.get_error_statistics(exercise_id)
        
        # Get recovery statistics
        recovery_stats = self.recovery_manager.get_recovery_statistics(exercise_id)
        
        # Combine with handler statistics
        combined_stats = {
            **context_stats,
            **recovery_stats,
            "handler_stats": self.error_stats.copy(),
            "error_rate": self.error_stats["total_errors"] / max(1, self.error_stats["total_errors"]),
            "recovery_success_rate": (
                self.error_stats["successful_recoveries"] / 
                max(1, self.error_stats["recovery_attempts"])
            )
        }
        
        return combined_stats
    
    def get_unresolved_errors(self, exercise_id: Optional[str] = None) -> List[ErrorContext]:
        """Get all unresolved error contexts."""
        return self.context_manager.get_unresolved_contexts(exercise_id)
    
    def get_critical_errors(self) -> List[ErrorContext]:
        """Get all error contexts requiring manual intervention."""
        return self.context_manager.get_contexts_requiring_intervention()
    
    def cleanup_old_errors(self, max_age_hours: int = 24) -> int:
        """Clean up old resolved error contexts."""
        return self.context_manager.cleanup_resolved_contexts(max_age_hours)
    
    def _check_circuit_breaker(self) -> bool:
        """Check if circuit breaker allows operation."""
        if not self.circuit_breaker_state["is_open"]:
            return True
        
        # Check if timeout has passed
        if self.circuit_breaker_state["last_failure_time"]:
            time_since_failure = (
                datetime.now() - self.circuit_breaker_state["last_failure_time"]
            ).total_seconds()
            
            if time_since_failure >= self.circuit_breaker_thresholds["timeout_seconds"]:
                # Try to close circuit breaker
                self.circuit_breaker_state["is_open"] = False
                self.circuit_breaker_state["success_count"] = 0
                self.logger.info("Circuit breaker timeout expired, attempting to close")
                return True
        
        return False
    
    def _update_circuit_breaker(self, success: bool) -> None:
        """Update circuit breaker state based on operation result."""
        if success:
            self.circuit_breaker_state["failure_count"] = 0
            self.circuit_breaker_state["success_count"] += 1
            
            # Close circuit breaker if enough successes
            if (self.circuit_breaker_state["success_count"] >= 
                self.circuit_breaker_thresholds["success_threshold"]):
                self.circuit_breaker_state["is_open"] = False
                self.logger.info("Circuit breaker closed after successful operations")
        else:
            self.circuit_breaker_state["failure_count"] += 1
            self.circuit_breaker_state["success_count"] = 0
            
            # Open circuit breaker if too many failures
            if (self.circuit_breaker_state["failure_count"] >= 
                self.circuit_breaker_thresholds["failure_threshold"]):
                self.circuit_breaker_state["is_open"] = True
                self.circuit_breaker_state["last_failure_time"] = datetime.now()
                self.logger.warning("Circuit breaker opened due to excessive failures")
    
    def _check_rate_limit(self) -> bool:
        """Check if error rate limit is exceeded."""
        now = datetime.now()
        cutoff_time = now - timedelta(minutes=1)
        
        # Remove old timestamps
        self.rate_limiter["error_timestamps"] = [
            ts for ts in self.rate_limiter["error_timestamps"] 
            if ts > cutoff_time
        ]
        
        # Check if rate limit exceeded
        if (len(self.rate_limiter["error_timestamps"]) >= 
            self.rate_limiter["max_errors_per_minute"]):
            return False
        
        # Add current timestamp
        self.rate_limiter["error_timestamps"].append(now)
        return True
    
    def reset_circuit_breaker(self) -> None:
        """Manually reset circuit breaker state."""
        self.circuit_breaker_state = {
            "is_open": False,
            "failure_count": 0,
            "last_failure_time": None,
            "success_count": 0
        }
        self.logger.info("Circuit breaker manually reset")
    
    def get_circuit_breaker_status(self) -> Dict[str, Any]:
        """Get current circuit breaker status."""
        return {
            "is_open": self.circuit_breaker_state["is_open"],
            "failure_count": self.circuit_breaker_state["failure_count"],
            "success_count": self.circuit_breaker_state["success_count"],
            "last_failure_time": (
                self.circuit_breaker_state["last_failure_time"].isoformat()
                if self.circuit_breaker_state["last_failure_time"] else None
            ),
            "thresholds": self.circuit_breaker_thresholds.copy()
        }
    
    def configure_circuit_breaker(
        self,
        failure_threshold: Optional[int] = None,
        timeout_seconds: Optional[int] = None,
        success_threshold: Optional[int] = None
    ) -> None:
        """Configure circuit breaker parameters."""
        if failure_threshold is not None:
            self.circuit_breaker_thresholds["failure_threshold"] = failure_threshold
        if timeout_seconds is not None:
            self.circuit_breaker_thresholds["timeout_seconds"] = timeout_seconds
        if success_threshold is not None:
            self.circuit_breaker_thresholds["success_threshold"] = success_threshold
        
        self.logger.info(f"Circuit breaker configured: {self.circuit_breaker_thresholds}")
    
    def configure_rate_limiter(self, max_errors_per_minute: int) -> None:
        """Configure error rate limiter."""
        self.rate_limiter["max_errors_per_minute"] = max_errors_per_minute
        self.logger.info(f"Rate limiter configured: {max_errors_per_minute} errors/minute")
    
    def get_error_monitor(self):
        """Get the error monitor instance."""
        return self.error_monitor
    
    def get_active_alerts(self):
        """Get active alerts from error monitor."""
        return self.error_monitor.get_active_alerts()
    
    def get_error_trends(self, hours: int = 24):
        """Get error trends from error monitor."""
        return self.error_monitor.get_error_trends(hours)
    
    def acknowledge_alert(self, alert_id: str, user: str = "system") -> bool:
        """Acknowledge an alert."""
        return self.error_monitor.acknowledge_alert(alert_id, user)
    
    def resolve_alert(self, alert_id: str, user: str = "system") -> bool:
        """Resolve an alert."""
        return self.error_monitor.resolve_alert(alert_id, user)    

    def get_system_health_status(self) -> Dict[str, Any]:
        """Get comprehensive system health status."""
        stats = self.get_error_statistics()
        circuit_breaker_status = self.get_circuit_breaker_status()
        active_alerts = self.get_active_alerts()
        
        # Calculate health score (0-100)
        health_score = 100
        
        # Reduce score based on error rate
        if stats["handler_stats"]["total_errors"] > 0:
            error_rate = stats["handler_stats"]["unhandled_errors"] / stats["handler_stats"]["total_errors"]
            health_score -= min(error_rate * 50, 50)
        
        # Reduce score if circuit breaker is open
        if circuit_breaker_status["is_open"]:
            health_score -= 30
        
        # Reduce score based on active critical alerts
        critical_alerts = [a for a in active_alerts if a.alert_level.value == "critical"]
        health_score -= min(len(critical_alerts) * 10, 30)
        
        # Determine health status
        if health_score >= 80:
            health_status = "healthy"
        elif health_score >= 60:
            health_status = "degraded"
        elif health_score >= 40:
            health_status = "unhealthy"
        else:
            health_status = "critical"
        
        return {
            "health_status": health_status,
            "health_score": max(health_score, 0),
            "error_statistics": stats,
            "circuit_breaker": circuit_breaker_status,
            "active_alerts_count": len(active_alerts),
            "critical_alerts_count": len(critical_alerts),
            "timestamp": datetime.now().isoformat(),
            "recommendations": self._generate_health_recommendations(health_status, stats, circuit_breaker_status, active_alerts)
        }
    
    def _generate_health_recommendations(
        self, 
        health_status: str, 
        stats: Dict[str, Any], 
        circuit_breaker_status: Dict[str, Any], 
        active_alerts: List
    ) -> List[str]:
        """Generate health improvement recommendations."""
        recommendations = []
        
        if health_status == "critical":
            recommendations.append("Immediate attention required - system is in critical state")
            recommendations.append("Review and resolve all critical alerts")
            recommendations.append("Consider temporarily disabling non-essential operations")
        
        if circuit_breaker_status["is_open"]:
            recommendations.append("Circuit breaker is open - investigate underlying issues")
            recommendations.append("Consider manual circuit breaker reset after fixing root cause")
        
        if stats["handler_stats"]["total_errors"] > 0:
            error_rate = stats["handler_stats"]["unhandled_errors"] / stats["handler_stats"]["total_errors"]
            if error_rate > 0.5:
                recommendations.append("High error rate detected - review error patterns and root causes")
                recommendations.append("Consider implementing additional fallback mechanisms")
        
        critical_alerts = [a for a in active_alerts if a.alert_level.value == "critical"]
        if len(critical_alerts) > 0:
            recommendations.append(f"Resolve {len(critical_alerts)} critical alerts")
            recommendations.append("Review security and authorization configurations")
        
        unacknowledged_alerts = [a for a in active_alerts if not a.acknowledged]
        if len(unacknowledged_alerts) > 5:
            recommendations.append("High number of unacknowledged alerts - review alert handling process")
        
        if not recommendations:
            recommendations.append("System is operating normally")
            recommendations.append("Continue monitoring for any emerging issues")
        
        return recommendations
    
    def perform_health_check(self) -> Dict[str, Any]:
        """Perform comprehensive system health check."""
        health_status = self.get_system_health_status()
        
        # Additional health checks
        health_checks = {
            "error_handler_responsive": self._check_error_handler_responsive(),
            "recovery_manager_functional": self._check_recovery_manager_functional(),
            "retry_manager_functional": self._check_retry_manager_functional(),
            "monitoring_active": self._check_monitoring_active(),
            "circuit_breaker_functional": self._check_circuit_breaker_functional()
        }
        
        # Calculate overall health
        passed_checks = sum(1 for check in health_checks.values() if check)
        total_checks = len(health_checks)
        health_check_score = (passed_checks / total_checks) * 100
        
        return {
            **health_status,
            "health_checks": health_checks,
            "health_check_score": health_check_score,
            "checks_passed": passed_checks,
            "total_checks": total_checks
        }
    
    def _check_error_handler_responsive(self) -> bool:
        """Check if error handler is responsive."""
        try:
            # Test basic error handling functionality
            test_error = RedTeamError("Health check test error")
            test_context = self.context_manager.create_context(
                error_id=test_error.error_id,
                operation="health_check"
            )
            test_context.add_error(test_error)
            return True
        except Exception:
            return False
    
    def _check_recovery_manager_functional(self) -> bool:
        """Check if recovery manager is functional."""
        try:
            # Test recovery manager statistics
            stats = self.recovery_manager.get_recovery_statistics()
            return isinstance(stats, dict)
        except Exception:
            return False
    
    def _check_retry_manager_functional(self) -> bool:
        """Check if retry manager is functional."""
        try:
            # Test retry policy retrieval
            test_error = NetworkError("Test error")
            policy = self.retry_manager.get_retry_policy(test_error)
            return policy is not None
        except Exception:
            return False
    
    def _check_monitoring_active(self) -> bool:
        """Check if error monitoring is active."""
        try:
            # Test monitoring functionality
            trends = self.error_monitor.get_error_trends(1)
            return isinstance(trends, dict)
        except Exception:
            return False
    
    def _check_circuit_breaker_functional(self) -> bool:
        """Check if circuit breaker is functional."""
        try:
            # Test circuit breaker status retrieval
            status = self.get_circuit_breaker_status()
            return isinstance(status, dict) and "is_open" in status
        except Exception:
            return False
# Glob
al error handler instance
_global_error_handler: Optional[ErrorHandler] = None


def get_error_handler() -> ErrorHandler:
    """Get the global error handler instance."""
    global _global_error_handler
    if _global_error_handler is None:
        _global_error_handler = ErrorHandler()
    return _global_error_handler


def handle_errors(
    exercise_id: Optional[str] = None,
    module_name: Optional[str] = None,
    operation: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None
):
    """
    Decorator for automatic error handling.
    
    Args:
        exercise_id: Exercise ID for context
        module_name: Module name for context
        operation: Operation name for context
        context: Additional context information
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                error_handler = get_error_handler()
                return error_handler.handle_error(
                    error=e,
                    context=context,
                    exercise_id=exercise_id,
                    module_name=module_name,
                    operation=operation or func.__name__,
                    original_function=func,
                    *args,
                    **kwargs
                )
        
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                error_handler = get_error_handler()
                return await error_handler.handle_error_async(
                    error=e,
                    context=context,
                    exercise_id=exercise_id,
                    module_name=module_name,
                    operation=operation or func.__name__,
                    original_function=func,
                    *args,
                    **kwargs
                )
        
        # Return appropriate wrapper based on function type
        if asyncio.iscoroutinefunction(func):
            return async_wrapper
        else:
            return wrapper
    
    return decorator


def handle_errors_with_fallback(
    fallback_function: Callable,
    exercise_id: Optional[str] = None,
    module_name: Optional[str] = None,
    operation: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None
):
    """
    Decorator for automatic error handling with fallback function.
    
    Args:
        fallback_function: Function to use as fallback
        exercise_id: Exercise ID for context
        module_name: Module name for context
        operation: Operation name for context
        context: Additional context information
    """
    def decorator(func):
        # Register fallback function
        error_handler = get_error_handler()
        error_handler.register_fallback(operation or func.__name__, fallback_function)
        
        # Apply error handling decorator
        return handle_errors(
            exercise_id=exercise_id,
            module_name=module_name,
            operation=operation,
            context=context
        )(func)
    
    return decorator