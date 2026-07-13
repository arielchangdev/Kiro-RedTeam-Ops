"""
Unit tests for error context management.
"""
import pytest
from datetime import datetime, timedelta
from unittest.mock import Mock

from src.core.error_handling.error_context import (
    ErrorContext, ErrorContextManager, RecoveryAction
)
from src.core.error_handling.error_types import (
    RedTeamError, SecurityError, NetworkError, ToolError, 
    ErrorSeverity, ErrorCategory
)


class TestErrorContext:
    """Test cases for ErrorContext class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.error_context = ErrorContext(
            error_id="test_error_123",
            exercise_id="exercise_456",
            module_name="test_module",
            operation="test_operation"
        )
    
    def test_initialization(self):
        """Test error context initialization."""
        assert self.error_context.error_id == "test_error_123"
        assert self.error_context.exercise_id == "exercise_456"
        assert self.error_context.module_name == "test_module"
        assert self.error_context.operation == "test_operation"
        assert self.error_context.error is None
        assert len(self.error_context.error_chain) == 0
        assert len(self.error_context.recovery_attempts) == 0
        assert self.error_context.is_resolved is False
        assert self.error_context.requires_manual_intervention is False
        assert self.error_context.escalated is False
    
    def test_add_error(self):
        """Test adding error to context."""
        error = NetworkError("Connection failed", host="example.com")
        
        self.error_context.add_error(error)
        
        assert self.error_context.error == error
        assert len(self.error_context.error_chain) == 1
        assert self.error_context.error_chain[0] == error
        assert self.error_context.last_updated > self.error_context.created_at
    
    def test_add_critical_error(self):
        """Test adding critical error sets manual intervention flag."""
        critical_error = SecurityError("Critical security violation")
        
        self.error_context.add_error(critical_error)
        
        assert self.error_context.requires_manual_intervention is True
        assert self.error_context.recovery_action == RecoveryAction.MANUAL_INTERVENTION
    
    def test_add_non_recoverable_error(self):
        """Test adding non-recoverable error sets manual intervention."""
        error = SecurityError("Security violation")
        error.recoverable = False
        
        self.error_context.add_error(error)
        
        assert self.error_context.recovery_action == RecoveryAction.MANUAL_INTERVENTION
    
    def test_add_recovery_attempt_success(self):
        """Test adding successful recovery attempt."""
        self.error_context.add_recovery_attempt(
            RecoveryAction.RETRY,
            {"strategy": "exponential_backoff", "attempts": 2},
            success=True
        )
        
        assert len(self.error_context.recovery_attempts) == 1
        attempt = self.error_context.recovery_attempts[0]
        assert attempt["action"] == RecoveryAction.RETRY.value
        assert attempt["success"] is True
        assert "timestamp" in attempt
        assert self.error_context.is_resolved is True
    
    def test_add_recovery_attempt_failure(self):
        """Test adding failed recovery attempt."""
        self.error_context.add_recovery_attempt(
            RecoveryAction.FALLBACK,
            {"strategy": "alternative_tool", "error": "fallback failed"},
            success=False
        )
        
        assert len(self.error_context.recovery_attempts) == 1
        attempt = self.error_context.recovery_attempts[0]
        assert attempt["action"] == RecoveryAction.FALLBACK.value
        assert attempt["success"] is False
        assert self.error_context.is_resolved is False
    
    def test_should_retry_with_retryable_error(self):
        """Test should_retry with retryable error."""
        error = NetworkError("Connection failed")
        error.max_retries = 3
        self.error_context.add_error(error)
        
        # No retry attempts yet
        assert self.error_context.should_retry() is True
        
        # Add one retry attempt
        self.error_context.add_recovery_attempt(
            RecoveryAction.RETRY, {"attempt": 1}, success=False
        )
        assert self.error_context.should_retry() is True
        
        # Add more retry attempts to exceed limit
        for i in range(2, 4):
            self.error_context.add_recovery_attempt(
                RecoveryAction.RETRY, {"attempt": i}, success=False
            )
        
        assert self.error_context.should_retry() is False
    
    def test_should_retry_with_non_retryable_error(self):
        """Test should_retry with non-retryable error."""
        error = SecurityError("Security violation")
        error.recoverable = False
        self.error_context.add_error(error)
        
        assert self.error_context.should_retry() is False
    
    def test_should_escalate_critical_error(self):
        """Test should_escalate with critical error."""
        critical_error = SecurityError("Critical security issue")
        self.error_context.add_error(critical_error)
        
        assert self.error_context.should_escalate() is True
    
    def test_should_escalate_multiple_failed_attempts(self):
        """Test should_escalate with multiple failed recovery attempts."""
        error = NetworkError("Network issue")
        self.error_context.add_error(error)
        
        # Add multiple failed recovery attempts
        for i in range(3):
            self.error_context.add_recovery_attempt(
                RecoveryAction.RETRY, {"attempt": i + 1}, success=False
            )
        
        assert self.error_context.should_escalate() is True
    
    def test_should_not_escalate_already_escalated(self):
        """Test should_escalate returns False if already escalated."""
        critical_error = SecurityError("Critical issue")
        self.error_context.add_error(critical_error)
        self.error_context.escalated = True
        
        assert self.error_context.should_escalate() is False
    
    def test_get_recommended_action_resolved(self):
        """Test recommended action for resolved error."""
        self.error_context.is_resolved = True
        
        action = self.error_context.get_recommended_action()
        assert action == RecoveryAction.RETRY
    
    def test_get_recommended_action_no_error(self):
        """Test recommended action when no error is set."""
        action = self.error_context.get_recommended_action()
        assert action == RecoveryAction.ABORT
    
    def test_get_recommended_action_security_error(self):
        """Test recommended action for security error."""
        security_error = SecurityError("Security violation")
        self.error_context.add_error(security_error)
        
        action = self.error_context.get_recommended_action()
        assert action == RecoveryAction.MANUAL_INTERVENTION
    
    def test_get_recommended_action_authorization_error(self):
        """Test recommended action for authorization error."""
        from src.core.error_handling.error_types import AuthorizationError
        auth_error = AuthorizationError("Access denied")
        self.error_context.add_error(auth_error)
        
        action = self.error_context.get_recommended_action()
        assert action == RecoveryAction.MANUAL_INTERVENTION
    
    def test_get_recommended_action_configuration_error(self):
        """Test recommended action for configuration error."""
        from src.core.error_handling.error_types import ConfigurationError
        config_error = ConfigurationError("Invalid configuration")
        self.error_context.add_error(config_error)
        
        action = self.error_context.get_recommended_action()
        assert action == RecoveryAction.MANUAL_INTERVENTION
    
    def test_get_recommended_action_should_retry(self):
        """Test recommended action when should retry."""
        error = NetworkError("Network failure")
        error.max_retries = 3
        self.error_context.add_error(error)
        
        action = self.error_context.get_recommended_action()
        assert action == RecoveryAction.RETRY
    
    def test_get_recommended_action_should_escalate(self):
        """Test recommended action when should escalate."""
        error = NetworkError("Network failure")
        self.error_context.add_error(error)
        
        # Add multiple failed attempts to trigger escalation
        for i in range(3):
            self.error_context.add_recovery_attempt(
                RecoveryAction.RETRY, {"attempt": i + 1}, success=False
            )
        
        action = self.error_context.get_recommended_action()
        assert action == RecoveryAction.ESCALATE
    
    def test_get_recommended_action_with_fallback(self):
        """Test recommended action when fallback options available."""
        error = ToolError("Tool failed")
        self.error_context.add_error(error)
        self.error_context.fallback_options = ["alternative_tool"]
        
        # Make it not retryable
        error.max_retries = 0
        
        action = self.error_context.get_recommended_action()
        assert action == RecoveryAction.FALLBACK
    
    def test_get_recommended_action_skip_low_severity(self):
        """Test recommended action to skip low severity errors."""
        error = ToolError("Minor tool issue", severity=ErrorSeverity.LOW)
        self.error_context.add_error(error)
        
        # Make it not retryable and no fallbacks
        error.max_retries = 0
        
        action = self.error_context.get_recommended_action()
        assert action == RecoveryAction.SKIP
    
    def test_to_dict(self):
        """Test converting context to dictionary."""
        error = NetworkError("Network error")
        self.error_context.add_error(error)
        self.error_context.add_recovery_attempt(
            RecoveryAction.RETRY, {"attempt": 1}, success=False
        )
        
        context_dict = self.error_context.to_dict()
        
        assert context_dict["error_id"] == "test_error_123"
        assert context_dict["exercise_id"] == "exercise_456"
        assert context_dict["module_name"] == "test_module"
        assert context_dict["operation"] == "test_operation"
        assert context_dict["error"] is not None
        assert len(context_dict["error_chain"]) == 1
        assert len(context_dict["recovery_attempts"]) == 1
        assert "created_at" in context_dict
        assert "last_updated" in context_dict
    
    def test_from_dict(self):
        """Test creating context from dictionary."""
        context_data = {
            "error_id": "dict_error_123",
            "exercise_id": "dict_exercise_456",
            "module_name": "dict_module",
            "operation": "dict_operation",
            "error": None,
            "error_chain": [],
            "target_config": {"target": "example.com"},
            "execution_context": {"step": 1},
            "environment_info": {"os": "linux"},
            "recovery_attempts": [],
            "recovery_action": RecoveryAction.RETRY.value,
            "fallback_options": ["option1"],
            "created_at": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
            "is_resolved": False,
            "requires_manual_intervention": False,
            "escalated": False
        }
        
        context = ErrorContext.from_dict(context_data)
        
        assert context.error_id == "dict_error_123"
        assert context.exercise_id == "dict_exercise_456"
        assert context.module_name == "dict_module"
        assert context.operation == "dict_operation"
        assert context.recovery_action == RecoveryAction.RETRY


class TestErrorContextManager:
    """Test cases for ErrorContextManager class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.context_manager = ErrorContextManager()
    
    def test_initialization(self):
        """Test context manager initialization."""
        assert len(self.context_manager.contexts) == 0
        assert len(self.context_manager.exercise_contexts) == 0
    
    def test_create_context(self):
        """Test creating error context."""
        context = self.context_manager.create_context(
            error_id="test_error_123",
            exercise_id="exercise_456",
            module_name="test_module",
            operation="test_operation"
        )
        
        assert context.error_id == "test_error_123"
        assert context.exercise_id == "exercise_456"
        assert context.module_name == "test_module"
        assert context.operation == "test_operation"
        
        # Check that context is stored
        assert "test_error_123" in self.context_manager.contexts
        assert self.context_manager.contexts["test_error_123"] == context
        
        # Check exercise context mapping
        assert "exercise_456" in self.context_manager.exercise_contexts
        assert "test_error_123" in self.context_manager.exercise_contexts["exercise_456"]
    
    def test_create_context_without_exercise(self):
        """Test creating context without exercise ID."""
        context = self.context_manager.create_context(
            error_id="no_exercise_error",
            module_name="test_module"
        )
        
        assert context.error_id == "no_exercise_error"
        assert context.exercise_id is None
        assert "no_exercise_error" in self.context_manager.contexts
        assert len(self.context_manager.exercise_contexts) == 0
    
    def test_get_context(self):
        """Test getting context by ID."""
        context = self.context_manager.create_context("get_test_error")
        
        retrieved_context = self.context_manager.get_context("get_test_error")
        assert retrieved_context == context
        
        # Test getting non-existent context
        non_existent = self.context_manager.get_context("non_existent")
        assert non_existent is None
    
    def test_get_exercise_contexts(self):
        """Test getting contexts for specific exercise."""
        # Create contexts for different exercises
        context1 = self.context_manager.create_context("error1", "exercise1")
        context2 = self.context_manager.create_context("error2", "exercise1")
        context3 = self.context_manager.create_context("error3", "exercise2")
        
        exercise1_contexts = self.context_manager.get_exercise_contexts("exercise1")
        assert len(exercise1_contexts) == 2
        assert context1 in exercise1_contexts
        assert context2 in exercise1_contexts
        assert context3 not in exercise1_contexts
        
        exercise2_contexts = self.context_manager.get_exercise_contexts("exercise2")
        assert len(exercise2_contexts) == 1
        assert context3 in exercise2_contexts
    
    def test_get_unresolved_contexts(self):
        """Test getting unresolved contexts."""
        # Create resolved and unresolved contexts
        resolved_context = self.context_manager.create_context("resolved_error", "exercise1")
        resolved_context.is_resolved = True
        
        unresolved_context1 = self.context_manager.create_context("unresolved_error1", "exercise1")
        unresolved_context2 = self.context_manager.create_context("unresolved_error2", "exercise2")
        
        # Test getting all unresolved contexts
        all_unresolved = self.context_manager.get_unresolved_contexts()
        assert len(all_unresolved) == 2
        assert resolved_context not in all_unresolved
        assert unresolved_context1 in all_unresolved
        assert unresolved_context2 in all_unresolved
        
        # Test getting unresolved contexts for specific exercise
        exercise1_unresolved = self.context_manager.get_unresolved_contexts("exercise1")
        assert len(exercise1_unresolved) == 1
        assert unresolved_context1 in exercise1_unresolved
        assert unresolved_context2 not in exercise1_unresolved
    
    def test_get_contexts_requiring_intervention(self):
        """Test getting contexts requiring manual intervention."""
        # Create contexts with different intervention requirements
        normal_context = self.context_manager.create_context("normal_error")
        
        intervention_context1 = self.context_manager.create_context("intervention_error1")
        intervention_context1.requires_manual_intervention = True
        
        intervention_context2 = self.context_manager.create_context("intervention_error2")
        intervention_context2.requires_manual_intervention = True
        intervention_context2.is_resolved = True  # Resolved, shouldn't be included
        
        intervention_contexts = self.context_manager.get_contexts_requiring_intervention()
        
        assert len(intervention_contexts) == 1
        assert intervention_context1 in intervention_contexts
        assert normal_context not in intervention_contexts
        assert intervention_context2 not in intervention_contexts
    
    def test_cleanup_resolved_contexts(self):
        """Test cleaning up old resolved contexts."""
        # Create old resolved context
        old_resolved = self.context_manager.create_context("old_resolved", "exercise1")
        old_resolved.is_resolved = True
        old_resolved.last_updated = datetime.now() - timedelta(hours=25)
        
        # Create recent resolved context
        recent_resolved = self.context_manager.create_context("recent_resolved", "exercise1")
        recent_resolved.is_resolved = True
        recent_resolved.last_updated = datetime.now() - timedelta(hours=1)
        
        # Create unresolved context (should not be cleaned up)
        unresolved = self.context_manager.create_context("unresolved", "exercise1")
        
        removed_count = self.context_manager.cleanup_resolved_contexts(max_age_hours=24)
        
        assert removed_count == 1
        assert "old_resolved" not in self.context_manager.contexts
        assert "recent_resolved" in self.context_manager.contexts
        assert "unresolved" in self.context_manager.contexts
        
        # Check exercise context mapping is also cleaned up
        exercise1_contexts = self.context_manager.exercise_contexts["exercise1"]
        assert "old_resolved" not in exercise1_contexts
        assert "recent_resolved" in exercise1_contexts
        assert "unresolved" in exercise1_contexts
    
    def test_get_error_statistics(self):
        """Test getting error statistics."""
        # Create contexts with different states and error types
        resolved_context = self.context_manager.create_context("resolved", "exercise1")
        resolved_context.is_resolved = True
        resolved_error = NetworkError("Resolved network error")
        resolved_context.add_error(resolved_error)
        
        unresolved_context = self.context_manager.create_context("unresolved", "exercise1")
        unresolved_error = ToolError("Unresolved tool error")
        unresolved_context.add_error(unresolved_error)
        
        intervention_context = self.context_manager.create_context("intervention", "exercise2")
        intervention_context.requires_manual_intervention = True
        critical_error = SecurityError("Critical security error")
        intervention_context.add_error(critical_error)
        
        # Test statistics for specific exercise
        exercise1_stats = self.context_manager.get_error_statistics("exercise1")
        assert exercise1_stats["total_errors"] == 2
        assert exercise1_stats["resolved_errors"] == 1
        assert exercise1_stats["unresolved_errors"] == 1
        assert exercise1_stats["resolution_rate"] == 0.5
        assert "network" in exercise1_stats["category_distribution"]
        assert "tool" in exercise1_stats["category_distribution"]
        
        # Test statistics for all exercises
        all_stats = self.context_manager.get_error_statistics()
        assert all_stats["total_errors"] == 3
        assert all_stats["resolved_errors"] == 1
        assert all_stats["unresolved_errors"] == 2
        assert all_stats["manual_intervention_required"] == 1
        assert "security" in all_stats["category_distribution"]
        assert "critical" in all_stats["severity_distribution"]
    
    def test_get_error_statistics_empty(self):
        """Test getting error statistics when no contexts exist."""
        stats = self.context_manager.get_error_statistics()
        
        assert stats["total_errors"] == 0
        assert stats["resolved_errors"] == 0
        assert stats["unresolved_errors"] == 0
        assert stats["resolution_rate"] == 0
        assert stats["manual_intervention_required"] == 0
        assert len(stats["severity_distribution"]) == 0
        assert len(stats["category_distribution"]) == 0


class TestRecoveryAction:
    """Test cases for RecoveryAction enum."""
    
    def test_recovery_action_values(self):
        """Test recovery action enum values."""
        assert RecoveryAction.RETRY.value == "retry"
        assert RecoveryAction.SKIP.value == "skip"
        assert RecoveryAction.FALLBACK.value == "fallback"
        assert RecoveryAction.ABORT.value == "abort"
        assert RecoveryAction.ESCALATE.value == "escalate"
        assert RecoveryAction.MANUAL_INTERVENTION.value == "manual_intervention"
    
    def test_recovery_action_from_string(self):
        """Test creating recovery action from string."""
        assert RecoveryAction("retry") == RecoveryAction.RETRY
        assert RecoveryAction("fallback") == RecoveryAction.FALLBACK
        assert RecoveryAction("manual_intervention") == RecoveryAction.MANUAL_INTERVENTION