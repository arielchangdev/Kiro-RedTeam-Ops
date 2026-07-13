"""
Custom error types for red team automation system.
Defines hierarchical error types with specific handling requirements.
"""
from typing import Dict, Any, Optional, List
from datetime import datetime
from enum import Enum


class ErrorSeverity(str, Enum):
    """Error severity levels."""
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class ErrorCategory(str, Enum):
    """Error categories for classification."""
    SECURITY = "security"
    NETWORK = "network"
    TOOL = "tool"
    AUTHORIZATION = "authorization"
    VALIDATION = "validation"
    CONFIGURATION = "configuration"
    RESOURCE = "resource"
    TIMEOUT = "timeout"
    MODULE = "module"
    SYSTEM = "system"


class RedTeamError(Exception):
    """Base exception class for red team automation system."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "RT_UNKNOWN",
        severity: ErrorSeverity = ErrorSeverity.MEDIUM,
        category: ErrorCategory = ErrorCategory.SYSTEM,
        context: Optional[Dict[str, Any]] = None,
        recoverable: bool = True,
        retry_count: int = 0,
        max_retries: int = 3,
        original_exception: Optional[Exception] = None
    ):
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.severity = severity
        self.category = category
        self.context = context or {}
        self.recoverable = recoverable
        self.retry_count = retry_count
        self.max_retries = max_retries
        self.original_exception = original_exception
        self.timestamp = datetime.now()
        self.error_id = self._generate_error_id()
    
    def _generate_error_id(self) -> str:
        """Generate unique error ID."""
        import uuid
        return f"{self.error_code}_{uuid.uuid4().hex[:8]}"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert error to dictionary for logging/serialization."""
        return {
            "error_id": self.error_id,
            "message": self.message,
            "error_code": self.error_code,
            "severity": self.severity.value,
            "category": self.category.value,
            "context": self.context,
            "recoverable": self.recoverable,
            "retry_count": self.retry_count,
            "max_retries": self.max_retries,
            "timestamp": self.timestamp.isoformat(),
            "original_exception": str(self.original_exception) if self.original_exception else None
        }
    
    def can_retry(self) -> bool:
        """Check if error can be retried."""
        return self.recoverable and self.retry_count < self.max_retries
    
    def increment_retry(self) -> None:
        """Increment retry count."""
        self.retry_count += 1


class SecurityError(RedTeamError):
    """Security-related errors that require immediate attention."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "RT_SECURITY",
        violation_type: str = "unknown",
        target: Optional[str] = None,
        **kwargs
    ):
        super().__init__(
            message=message,
            error_code=error_code,
            severity=ErrorSeverity.CRITICAL,
            category=ErrorCategory.SECURITY,
            recoverable=False,  # Security errors are not recoverable
            **kwargs
        )
        self.violation_type = violation_type
        self.target = target
        self.context.update({
            "violation_type": violation_type,
            "target": target
        })


class NetworkError(RedTeamError):
    """Network connectivity and communication errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "RT_NETWORK",
        host: Optional[str] = None,
        port: Optional[int] = None,
        timeout: Optional[float] = None,
        **kwargs
    ):
        super().__init__(
            message=message,
            error_code=error_code,
            severity=ErrorSeverity.MEDIUM,
            category=ErrorCategory.NETWORK,
            recoverable=True,
            max_retries=5,
            **kwargs
        )
        self.host = host
        self.port = port
        self.timeout = timeout
        self.context.update({
            "host": host,
            "port": port,
            "timeout": timeout
        })


class ToolError(RedTeamError):
    """External tool execution errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "RT_TOOL",
        tool_name: Optional[str] = None,
        command: Optional[str] = None,
        exit_code: Optional[int] = None,
        stderr: Optional[str] = None,
        **kwargs
    ):
        super().__init__(
            message=message,
            error_code=error_code,
            severity=ErrorSeverity.MEDIUM,
            category=ErrorCategory.TOOL,
            recoverable=True,
            max_retries=3,
            **kwargs
        )
        self.tool_name = tool_name
        self.command = command
        self.exit_code = exit_code
        self.stderr = stderr
        self.context.update({
            "tool_name": tool_name,
            "command": command,
            "exit_code": exit_code,
            "stderr": stderr
        })


class AuthorizationError(RedTeamError):
    """Authorization and permission errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "RT_AUTH",
        target: Optional[str] = None,
        required_permission: Optional[str] = None,
        user: Optional[str] = None,
        **kwargs
    ):
        super().__init__(
            message=message,
            error_code=error_code,
            severity=ErrorSeverity.HIGH,
            category=ErrorCategory.AUTHORIZATION,
            recoverable=False,  # Authorization errors require manual intervention
            **kwargs
        )
        self.target = target
        self.required_permission = required_permission
        self.user = user
        self.context.update({
            "target": target,
            "required_permission": required_permission,
            "user": user
        })


class ValidationError(RedTeamError):
    """Data validation and format errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "RT_VALIDATION",
        field: Optional[str] = None,
        value: Optional[Any] = None,
        expected_format: Optional[str] = None,
        validation_errors: Optional[List[str]] = None,
        **kwargs
    ):
        super().__init__(
            message=message,
            error_code=error_code,
            severity=ErrorSeverity.MEDIUM,
            category=ErrorCategory.VALIDATION,
            recoverable=False,  # Validation errors require data correction
            **kwargs
        )
        self.field = field
        self.value = value
        self.expected_format = expected_format
        self.validation_errors = validation_errors or []
        self.context.update({
            "field": field,
            "value": str(value) if value is not None else None,
            "expected_format": expected_format,
            "validation_errors": self.validation_errors
        })


class ConfigurationError(RedTeamError):
    """Configuration and setup errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "RT_CONFIG",
        config_file: Optional[str] = None,
        config_key: Optional[str] = None,
        expected_value: Optional[str] = None,
        **kwargs
    ):
        super().__init__(
            message=message,
            error_code=error_code,
            severity=ErrorSeverity.HIGH,
            category=ErrorCategory.CONFIGURATION,
            recoverable=False,  # Configuration errors require manual fix
            **kwargs
        )
        self.config_file = config_file
        self.config_key = config_key
        self.expected_value = expected_value
        self.context.update({
            "config_file": config_file,
            "config_key": config_key,
            "expected_value": expected_value
        })


class ResourceError(RedTeamError):
    """Resource availability and allocation errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "RT_RESOURCE",
        resource_type: Optional[str] = None,
        required_amount: Optional[float] = None,
        available_amount: Optional[float] = None,
        **kwargs
    ):
        super().__init__(
            message=message,
            error_code=error_code,
            severity=ErrorSeverity.MEDIUM,
            category=ErrorCategory.RESOURCE,
            recoverable=True,
            max_retries=2,
            **kwargs
        )
        self.resource_type = resource_type
        self.required_amount = required_amount
        self.available_amount = available_amount
        self.context.update({
            "resource_type": resource_type,
            "required_amount": required_amount,
            "available_amount": available_amount
        })


class TimeoutError(RedTeamError):
    """Timeout and deadline errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "RT_TIMEOUT",
        operation: Optional[str] = None,
        timeout_seconds: Optional[float] = None,
        elapsed_seconds: Optional[float] = None,
        **kwargs
    ):
        super().__init__(
            message=message,
            error_code=error_code,
            severity=ErrorSeverity.MEDIUM,
            category=ErrorCategory.TIMEOUT,
            recoverable=True,
            max_retries=2,
            **kwargs
        )
        self.operation = operation
        self.timeout_seconds = timeout_seconds
        self.elapsed_seconds = elapsed_seconds
        self.context.update({
            "operation": operation,
            "timeout_seconds": timeout_seconds,
            "elapsed_seconds": elapsed_seconds
        })


class ModuleError(RedTeamError):
    """Module execution and lifecycle errors."""
    
    def __init__(
        self,
        message: str,
        error_code: str = "RT_MODULE",
        module_name: Optional[str] = None,
        module_phase: Optional[str] = None,
        module_status: Optional[str] = None,
        **kwargs
    ):
        super().__init__(
            message=message,
            error_code=error_code,
            severity=ErrorSeverity.MEDIUM,
            category=ErrorCategory.MODULE,
            recoverable=True,
            max_retries=2,
            **kwargs
        )
        self.module_name = module_name
        self.module_phase = module_phase
        self.module_status = module_status
        self.context.update({
            "module_name": module_name,
            "module_phase": module_phase,
            "module_status": module_status
        })


# Error mapping for converting standard exceptions to RedTeam errors
EXCEPTION_MAPPING = {
    ConnectionError: NetworkError,
    TimeoutError: TimeoutError,
    PermissionError: AuthorizationError,
    ValueError: ValidationError,
    FileNotFoundError: ConfigurationError,
    MemoryError: ResourceError,
    OSError: ToolError
}


def wrap_exception(
    exception: Exception,
    message: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None
) -> RedTeamError:
    """
    Wrap a standard exception in appropriate RedTeam error type.
    
    Args:
        exception: Original exception to wrap
        message: Optional custom message
        context: Additional context information
        
    Returns:
        RedTeamError: Wrapped exception
    """
    exception_type = type(exception)
    error_class = EXCEPTION_MAPPING.get(exception_type, RedTeamError)
    
    error_message = message or str(exception)
    
    return error_class(
        message=error_message,
        original_exception=exception,
        context=context or {}
    )