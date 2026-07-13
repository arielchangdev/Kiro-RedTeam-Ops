"""
Unit tests for error types and exception handling.
"""
import pytest
from datetime import datetime
from unittest.mock import patch

from src.core.error_handling.error_types import (
    RedTeamError, SecurityError, NetworkError, ToolError, AuthorizationError,
    ValidationError, ConfigurationError, ResourceError, TimeoutError, ModuleError,
    ErrorSeverity, ErrorCategory, wrap_exception, EXCEPTION_MAPPING
)


class TestErrorSeverity:
    """Test cases for ErrorSeverity enum."""
    
    def test_error_severity_values(self):
        """Test error severity enum values."""
        assert ErrorSeverity.CRITICAL.value == "critical"
        assert ErrorSeverity.HIGH.value == "high"
        assert ErrorSeverity.MEDIUM.value == "medium"
        assert ErrorSeverity.LOW.value == "low"
        assert ErrorSeverity.INFO.value == "info"


class TestErrorCategory:
    """Test cases for ErrorCategory enum."""
    
    def test_error_category_values(self):
        """Test error category enum values."""
        assert ErrorCategory.SECURITY.value == "security"
        assert ErrorCategory.NETWORK.value == "network"
        assert ErrorCategory.TOOL.value == "tool"
        assert ErrorCategory.AUTHORIZATION.value == "authorization"
        assert ErrorCategory.VALIDATION.value == "validation"
        assert ErrorCategory.CONFIGURATION.value == "configuration"
        assert ErrorCategory.RESOURCE.value == "resource"
        assert ErrorCategory.TIMEOUT.value == "timeout"
        assert ErrorCategory.MODULE.value == "module"
        assert ErrorCategory.SYSTEM.value == "system"


class TestRedTeamError:
    """Test cases for RedTeamError base class."""
    
    def test_default_initialization(self):
        """Test default RedTeam error initialization."""
        error = RedTeamError("Test error message")
        
        assert str(error) == "Test error message"
        assert error.message == "Test error message"
        assert error.error_code == "RT_UNKNOWN"
        assert error.severity == ErrorSeverity.MEDIUM
        assert error.category == ErrorCategory.SYSTEM
        assert error.context == {}
        assert error.recoverable is True
        assert error.retry_count == 0
        assert error.max_retries == 3
        assert error.original_exception is None
        assert isinstance(error.timestamp, datetime)
        assert error.error_id.startswith("RT_UNKNOWN_")
    
    def test_custom_initialization(self):
        """Test custom RedTeam error initialization."""
        original_exc = ValueError("Original error")
        context = {"target": "example.com", "port": 80}
        
        error = RedTeamError(
            message="Custom error message",
            error_code="RT_CUSTOM",
            severity=ErrorSeverity.HIGH,
            category=ErrorCategory.NETWORK,
            context=context,
            recoverable=False,
            retry_count=2,
            max_retries=5,
            original_exception=original_exc
        )
        
        assert error.message == "Custom error message"
        assert error.error_code == "RT_CUSTOM"
        assert error.severity == ErrorSeverity.HIGH
        assert error.category == ErrorCategory.NETWORK
        assert error.context == context
        assert error.recoverable is False
        assert error.retry_count == 2
        assert error.max_retries == 5
        assert error.original_exception == original_exc
        assert error.error_id.startswith("RT_CUSTOM_")
    
    def test_to_dict(self):
        """Test converting error to dictionary."""
        original_exc = ValueError("Original error")
        context = {"key": "value"}
        
        error = RedTeamError(
            message="Test error",
            error_code="RT_TEST",
            severity=ErrorSeverity.HIGH,
            category=ErrorCategory.TOOL,
            context=context,
            recoverable=False,
            retry_count=1,
            max_retries=2,
            original_exception=original_exc
        )
        
        error_dict = error.to_dict()
        
        assert error_dict["message"] == "Test error"
        assert error_dict["error_code"] == "RT_TEST"
        assert error_dict["severity"] == "high"
        assert error_dict["category"] == "tool"
        assert error_dict["context"] == context
        assert error_dict["recoverable"] is False
        assert error_dict["retry_count"] == 1
        assert error_dict["max_retries"] == 2
        assert error_dict["original_exception"] == "Original error"
        assert "error_id" in error_dict
        assert "timestamp" in error_dict
    
    def test_can_retry(self):
        """Test can_retry method."""
        # Recoverable error within retry limit
        error1 = RedTeamError("Test", recoverable=True, retry_count=1, max_retries=3)
        assert error1.can_retry() is True
        
        # Recoverable error at retry limit
        error2 = RedTeamError("Test", recoverable=True, retry_count=3, max_retries=3)
        assert error2.can_retry() is False
        
        # Non-recoverable error
        error3 = RedTeamError("Test", recoverable=False, retry_count=1, max_retries=3)
        assert error3.can_retry() is False
    
    def test_increment_retry(self):
        """Test increment_retry method."""
        error = RedTeamError("Test", retry_count=1)
        
        error.increment_retry()
        
        assert error.retry_count == 2
    
    def test_error_id_generation(self):
        """Test that error IDs are unique."""
        error1 = RedTeamError("Test 1", error_code="RT_TEST")
        error2 = RedTeamError("Test 2", error_code="RT_TEST")
        
        assert error1.error_id != error2.error_id
        assert error1.error_id.startswith("RT_TEST_")
        assert error2.error_id.startswith("RT_TEST_")


class TestSecurityError:
    """Test cases for SecurityError class."""
    
    def test_default_initialization(self):
        """Test default security error initialization."""
        error = SecurityError("Security violation detected")
        
        assert error.message == "Security violation detected"
        assert error.error_code == "RT_SECURITY"
        assert error.severity == ErrorSeverity.CRITICAL
        assert error.category == ErrorCategory.SECURITY
        assert error.recoverable is False
        assert error.violation_type == "unknown"
        assert error.target is None
    
    def test_custom_initialization(self):
        """Test custom security error initialization."""
        error = SecurityError(
            message="Unauthorized access attempt",
            error_code="RT_SEC_UNAUTH",
            violation_type="unauthorized_access",
            target="192.168.1.100"
        )
        
        assert error.message == "Unauthorized access attempt"
        assert error.error_code == "RT_SEC_UNAUTH"
        assert error.violation_type == "unauthorized_access"
        assert error.target == "192.168.1.100"
        assert error.context["violation_type"] == "unauthorized_access"
        assert error.context["target"] == "192.168.1.100"


class TestNetworkError:
    """Test cases for NetworkError class."""
    
    def test_default_initialization(self):
        """Test default network error initialization."""
        error = NetworkError("Connection failed")
        
        assert error.message == "Connection failed"
        assert error.error_code == "RT_NETWORK"
        assert error.severity == ErrorSeverity.MEDIUM
        assert error.category == ErrorCategory.NETWORK
        assert error.recoverable is True
        assert error.max_retries == 5
        assert error.host is None
        assert error.port is None
        assert error.timeout is None
    
    def test_custom_initialization(self):
        """Test custom network error initialization."""
        error = NetworkError(
            message="Connection timeout",
            error_code="RT_NET_TIMEOUT",
            host="example.com",
            port=443,
            timeout=30.0
        )
        
        assert error.message == "Connection timeout"
        assert error.error_code == "RT_NET_TIMEOUT"
        assert error.host == "example.com"
        assert error.port == 443
        assert error.timeout == 30.0
        assert error.context["host"] == "example.com"
        assert error.context["port"] == 443
        assert error.context["timeout"] == 30.0


class TestToolError:
    """Test cases for ToolError class."""
    
    def test_default_initialization(self):
        """Test default tool error initialization."""
        error = ToolError("Tool execution failed")
        
        assert error.message == "Tool execution failed"
        assert error.error_code == "RT_TOOL"
        assert error.severity == ErrorSeverity.MEDIUM
        assert error.category == ErrorCategory.TOOL
        assert error.recoverable is True
        assert error.max_retries == 3
        assert error.tool_name is None
        assert error.command is None
        assert error.exit_code is None
        assert error.stderr is None
    
    def test_custom_initialization(self):
        """Test custom tool error initialization."""
        error = ToolError(
            message="Nmap scan failed",
            error_code="RT_TOOL_NMAP",
            tool_name="nmap",
            command="nmap -sS 192.168.1.0/24",
            exit_code=1,
            stderr="Permission denied"
        )
        
        assert error.message == "Nmap scan failed"
        assert error.error_code == "RT_TOOL_NMAP"
        assert error.tool_name == "nmap"
        assert error.command == "nmap -sS 192.168.1.0/24"
        assert error.exit_code == 1
        assert error.stderr == "Permission denied"
        assert error.context["tool_name"] == "nmap"
        assert error.context["command"] == "nmap -sS 192.168.1.0/24"
        assert error.context["exit_code"] == 1
        assert error.context["stderr"] == "Permission denied"


class TestAuthorizationError:
    """Test cases for AuthorizationError class."""
    
    def test_default_initialization(self):
        """Test default authorization error initialization."""
        error = AuthorizationError("Access denied")
        
        assert error.message == "Access denied"
        assert error.error_code == "RT_AUTH"
        assert error.severity == ErrorSeverity.HIGH
        assert error.category == ErrorCategory.AUTHORIZATION
        assert error.recoverable is False
        assert error.target is None
        assert error.required_permission is None
        assert error.user is None
    
    def test_custom_initialization(self):
        """Test custom authorization error initialization."""
        error = AuthorizationError(
            message="Insufficient privileges",
            error_code="RT_AUTH_PRIV",
            target="admin_panel",
            required_permission="admin_access",
            user="test_user"
        )
        
        assert error.message == "Insufficient privileges"
        assert error.error_code == "RT_AUTH_PRIV"
        assert error.target == "admin_panel"
        assert error.required_permission == "admin_access"
        assert error.user == "test_user"
        assert error.context["target"] == "admin_panel"
        assert error.context["required_permission"] == "admin_access"
        assert error.context["user"] == "test_user"


class TestValidationError:
    """Test cases for ValidationError class."""
    
    def test_default_initialization(self):
        """Test default validation error initialization."""
        error = ValidationError("Invalid input")
        
        assert error.message == "Invalid input"
        assert error.error_code == "RT_VALIDATION"
        assert error.severity == ErrorSeverity.MEDIUM
        assert error.category == ErrorCategory.VALIDATION
        assert error.recoverable is False
        assert error.field is None
        assert error.value is None
        assert error.expected_format is None
        assert error.validation_errors == []
    
    def test_custom_initialization(self):
        """Test custom validation error initialization."""
        validation_errors = ["Field is required", "Invalid format"]
        
        error = ValidationError(
            message="Email validation failed",
            error_code="RT_VAL_EMAIL",
            field="email",
            value="invalid-email",
            expected_format="email",
            validation_errors=validation_errors
        )
        
        assert error.message == "Email validation failed"
        assert error.error_code == "RT_VAL_EMAIL"
        assert error.field == "email"
        assert error.value == "invalid-email"
        assert error.expected_format == "email"
        assert error.validation_errors == validation_errors
        assert error.context["field"] == "email"
        assert error.context["value"] == "invalid-email"
        assert error.context["expected_format"] == "email"
        assert error.context["validation_errors"] == validation_errors


class TestConfigurationError:
    """Test cases for ConfigurationError class."""
    
    def test_default_initialization(self):
        """Test default configuration error initialization."""
        error = ConfigurationError("Configuration error")
        
        assert error.message == "Configuration error"
        assert error.error_code == "RT_CONFIG"
        assert error.severity == ErrorSeverity.HIGH
        assert error.category == ErrorCategory.CONFIGURATION
        assert error.recoverable is False
        assert error.config_file is None
        assert error.config_key is None
        assert error.expected_value is None
    
    def test_custom_initialization(self):
        """Test custom configuration error initialization."""
        error = ConfigurationError(
            message="Missing API key",
            error_code="RT_CONFIG_API",
            config_file="config.yaml",
            config_key="api_key",
            expected_value="string"
        )
        
        assert error.message == "Missing API key"
        assert error.error_code == "RT_CONFIG_API"
        assert error.config_file == "config.yaml"
        assert error.config_key == "api_key"
        assert error.expected_value == "string"
        assert error.context["config_file"] == "config.yaml"
        assert error.context["config_key"] == "api_key"
        assert error.context["expected_value"] == "string"


class TestResourceError:
    """Test cases for ResourceError class."""
    
    def test_default_initialization(self):
        """Test default resource error initialization."""
        error = ResourceError("Resource unavailable")
        
        assert error.message == "Resource unavailable"
        assert error.error_code == "RT_RESOURCE"
        assert error.severity == ErrorSeverity.MEDIUM
        assert error.category == ErrorCategory.RESOURCE
        assert error.recoverable is True
        assert error.max_retries == 2
        assert error.resource_type is None
        assert error.required_amount is None
        assert error.available_amount is None
    
    def test_custom_initialization(self):
        """Test custom resource error initialization."""
        error = ResourceError(
            message="Insufficient memory",
            error_code="RT_RES_MEMORY",
            resource_type="memory",
            required_amount=1024.0,
            available_amount=512.0
        )
        
        assert error.message == "Insufficient memory"
        assert error.error_code == "RT_RES_MEMORY"
        assert error.resource_type == "memory"
        assert error.required_amount == 1024.0
        assert error.available_amount == 512.0
        assert error.context["resource_type"] == "memory"
        assert error.context["required_amount"] == 1024.0
        assert error.context["available_amount"] == 512.0


class TestTimeoutError:
    """Test cases for TimeoutError class."""
    
    def test_default_initialization(self):
        """Test default timeout error initialization."""
        error = TimeoutError("Operation timed out")
        
        assert error.message == "Operation timed out"
        assert error.error_code == "RT_TIMEOUT"
        assert error.severity == ErrorSeverity.MEDIUM
        assert error.category == ErrorCategory.TIMEOUT
        assert error.recoverable is True
        assert error.max_retries == 2
        assert error.operation is None
        assert error.timeout_seconds is None
        assert error.elapsed_seconds is None
    
    def test_custom_initialization(self):
        """Test custom timeout error initialization."""
        error = TimeoutError(
            message="Scan timeout",
            error_code="RT_TIMEOUT_SCAN",
            operation="port_scan",
            timeout_seconds=300.0,
            elapsed_seconds=305.0
        )
        
        assert error.message == "Scan timeout"
        assert error.error_code == "RT_TIMEOUT_SCAN"
        assert error.operation == "port_scan"
        assert error.timeout_seconds == 300.0
        assert error.elapsed_seconds == 305.0
        assert error.context["operation"] == "port_scan"
        assert error.context["timeout_seconds"] == 300.0
        assert error.context["elapsed_seconds"] == 305.0


class TestModuleError:
    """Test cases for ModuleError class."""
    
    def test_default_initialization(self):
        """Test default module error initialization."""
        error = ModuleError("Module failed")
        
        assert error.message == "Module failed"
        assert error.error_code == "RT_MODULE"
        assert error.severity == ErrorSeverity.MEDIUM
        assert error.category == ErrorCategory.MODULE
        assert error.recoverable is True
        assert error.max_retries == 2
        assert error.module_name is None
        assert error.module_phase is None
        assert error.module_status is None
    
    def test_custom_initialization(self):
        """Test custom module error initialization."""
        error = ModuleError(
            message="Reconnaissance module failed",
            error_code="RT_MOD_RECON",
            module_name="passive_recon",
            module_phase="execution",
            module_status="failed"
        )
        
        assert error.message == "Reconnaissance module failed"
        assert error.error_code == "RT_MOD_RECON"
        assert error.module_name == "passive_recon"
        assert error.module_phase == "execution"
        assert error.module_status == "failed"
        assert error.context["module_name"] == "passive_recon"
        assert error.context["module_phase"] == "execution"
        assert error.context["module_status"] == "failed"


class TestExceptionMapping:
    """Test cases for exception mapping and wrapping."""
    
    def test_exception_mapping_exists(self):
        """Test that exception mapping dictionary exists and has expected entries."""
        assert isinstance(EXCEPTION_MAPPING, dict)
        assert ConnectionError in EXCEPTION_MAPPING
        assert TimeoutError in EXCEPTION_MAPPING
        assert PermissionError in EXCEPTION_MAPPING
        assert ValueError in EXCEPTION_MAPPING
        assert FileNotFoundError in EXCEPTION_MAPPING
        assert MemoryError in EXCEPTION_MAPPING
        assert OSError in EXCEPTION_MAPPING
    
    def test_exception_mapping_values(self):
        """Test that exception mapping values are correct."""
        assert EXCEPTION_MAPPING[ConnectionError] == NetworkError
        assert EXCEPTION_MAPPING[TimeoutError] == TimeoutError
        assert EXCEPTION_MAPPING[PermissionError] == AuthorizationError
        assert EXCEPTION_MAPPING[ValueError] == ValidationError
        assert EXCEPTION_MAPPING[FileNotFoundError] == ConfigurationError
        assert EXCEPTION_MAPPING[MemoryError] == ResourceError
        assert EXCEPTION_MAPPING[OSError] == ToolError
    
    def test_wrap_exception_mapped_exception(self):
        """Test wrapping mapped standard exceptions."""
        original_exc = ConnectionError("Connection failed")
        
        wrapped = wrap_exception(original_exc)
        
        assert isinstance(wrapped, NetworkError)
        assert wrapped.message == "Connection failed"
        assert wrapped.original_exception == original_exc
    
    def test_wrap_exception_unmapped_exception(self):
        """Test wrapping unmapped standard exceptions."""
        original_exc = RuntimeError("Runtime error")
        
        wrapped = wrap_exception(original_exc)
        
        assert isinstance(wrapped, RedTeamError)
        assert wrapped.message == "Runtime error"
        assert wrapped.original_exception == original_exc
    
    def test_wrap_exception_with_custom_message(self):
        """Test wrapping exception with custom message."""
        original_exc = ValueError("Original message")
        custom_message = "Custom error message"
        
        wrapped = wrap_exception(original_exc, message=custom_message)
        
        assert isinstance(wrapped, ValidationError)
        assert wrapped.message == custom_message
        assert wrapped.original_exception == original_exc
    
    def test_wrap_exception_with_context(self):
        """Test wrapping exception with additional context."""
        original_exc = ConnectionError("Connection failed")
        context = {"host": "example.com", "port": 80}
        
        wrapped = wrap_exception(original_exc, context=context)
        
        assert isinstance(wrapped, NetworkError)
        assert wrapped.context == context
        assert wrapped.original_exception == original_exc
    
    def test_wrap_exception_already_redteam_error(self):
        """Test wrapping an exception that's already a RedTeam error."""
        original_error = NetworkError("Already a RedTeam error")
        
        # Should still wrap it, but preserve the original
        wrapped = wrap_exception(original_error)
        
        assert isinstance(wrapped, NetworkError)
        assert wrapped.original_exception == original_error
    
    def test_wrap_exception_preserves_traceback(self):
        """Test that wrapping preserves original exception for traceback."""
        def raise_original():
            raise ValueError("Original error with traceback")
        
        try:
            raise_original()
        except ValueError as e:
            wrapped = wrap_exception(e)
            
            assert wrapped.original_exception == e
            assert str(wrapped.original_exception) == "Original error with traceback"


class TestErrorInheritance:
    """Test cases for error inheritance and polymorphism."""
    
    def test_all_errors_inherit_from_redteam_error(self):
        """Test that all custom errors inherit from RedTeamError."""
        error_classes = [
            SecurityError, NetworkError, ToolError, AuthorizationError,
            ValidationError, ConfigurationError, ResourceError, 
            TimeoutError, ModuleError
        ]
        
        for error_class in error_classes:
            error = error_class("Test message")
            assert isinstance(error, RedTeamError)
            assert isinstance(error, Exception)
    
    def test_error_polymorphism(self):
        """Test that errors can be handled polymorphically."""
        errors = [
            SecurityError("Security issue"),
            NetworkError("Network issue"),
            ToolError("Tool issue")
        ]
        
        for error in errors:
            # All should have RedTeamError interface
            assert hasattr(error, 'error_id')
            assert hasattr(error, 'severity')
            assert hasattr(error, 'category')
            assert hasattr(error, 'recoverable')
            assert hasattr(error, 'can_retry')
            assert hasattr(error, 'to_dict')
    
    def test_error_specific_attributes(self):
        """Test that specific error types have their unique attributes."""
        # Security error specific attributes
        security_error = SecurityError("Test", violation_type="test_violation")
        assert hasattr(security_error, 'violation_type')
        assert security_error.violation_type == "test_violation"
        
        # Network error specific attributes
        network_error = NetworkError("Test", host="example.com", port=80)
        assert hasattr(network_error, 'host')
        assert hasattr(network_error, 'port')
        assert network_error.host == "example.com"
        assert network_error.port == 80
        
        # Tool error specific attributes
        tool_error = ToolError("Test", tool_name="nmap", exit_code=1)
        assert hasattr(tool_error, 'tool_name')
        assert hasattr(tool_error, 'exit_code')
        assert tool_error.tool_name == "nmap"
        assert tool_error.exit_code == 1