"""
Error handling and recovery system for red team automation.
Provides unified error handling, automatic retry mechanisms, and fault recovery.
"""

from .error_types import (
    RedTeamError,
    SecurityError,
    NetworkError,
    ToolError,
    AuthorizationError,
    ValidationError,
    ConfigurationError,
    ResourceError,
    TimeoutError,
    ModuleError
)

# Avoid circular imports by importing these lazily
# from .error_handler import ErrorHandler
# from .retry_manager import RetryManager
# from .recovery_manager import RecoveryManager
# from .error_context import ErrorContext

__all__ = [
    'RedTeamError',
    'SecurityError', 
    'NetworkError',
    'ToolError',
    'AuthorizationError',
    'ValidationError',
    'ConfigurationError',
    'ResourceError',
    'TimeoutError',
    'ModuleError'
    # 'ErrorHandler',
    # 'RetryManager',
    # 'RecoveryManager',
    # 'ErrorContext'
]