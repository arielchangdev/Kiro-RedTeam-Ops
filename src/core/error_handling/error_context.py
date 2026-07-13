"""
Error context management for tracking error state and recovery information.
"""
from typing import Dict, Any, Optional, List
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum

from .error_types import RedTeamError, ErrorSeverity, ErrorCategory


class RecoveryAction(str, Enum):
    """Types of recovery actions that can be taken."""
    RETRY = "retry"
    SKIP = "skip"
    FALLBACK = "fallback"
    ABORT = "abort"
    ESCALATE = "escalate"
    MANUAL_INTERVENTION = "manual_intervention"


@dataclass
class ErrorContext:
    """Context information for error handling and recovery."""
    
    # Error identification
    error_id: str
    exercise_id: Optional[str] = None
    module_name: Optional[str] = None
    operation: Optional[str] = None
    
    # Error details
    error: Optional[RedTeamError] = None
    error_chain: List[RedTeamError] = field(default_factory=list)
    
    # Context information
    target_config: Optional[Dict[str, Any]] = None
    execution_context: Optional[Dict[str, Any]] = None
    environment_info: Dict[str, Any] = field(default_factory=dict)
    
    # Recovery information
    recovery_attempts: List[Dict[str, Any]] = field(default_factory=list)
    recovery_action: Optional[RecoveryAction] = None
    fallback_options: List[str] = field(default_factory=list)
    
    # Timing information
    created_at: datetime = field(default_factory=datetime.now)
    last_updated: datetime = field(default_factory=datetime.now)
    
    # State tracking
    is_resolved: bool = False
    requires_manual_intervention: bool = False
    escalated: bool = False
    
    def add_error(self, error: RedTeamError) -> None:
        """Add an error to the context."""
        self.error = error
        self.error_chain.append(error)
        self.last_updated = datetime.now()
        
        # Update flags based on error properties
        if error.severity == ErrorSeverity.CRITICAL:
            self.requires_manual_intervention = True
        
        if not error.recoverable:
            self.recovery_action = RecoveryAction.MANUAL_INTERVENTION
    
    def add_recovery_attempt(
        self,
        action: RecoveryAction,
        details: Dict[str, Any],
        success: bool = False
    ) -> None:
        """Record a recovery attempt."""
        attempt = {
            "action": action.value,
            "details": details,
            "success": success,
            "timestamp": datetime.now().isoformat()
        }
        self.recovery_attempts.append(attempt)
        self.last_updated = datetime.now()
        
        if success:
            self.is_resolved = True
    
    def should_retry(self) -> bool:
        """Check if the error should be retried."""
        if not self.error or not self.error.can_retry():
            return False
        
        # Check if we've already tried retry
        retry_attempts = [
            attempt for attempt in self.recovery_attempts
            if attempt["action"] == RecoveryAction.RETRY.value
        ]
        
        return len(retry_attempts) < self.error.max_retries
    
    def should_escalate(self) -> bool:
        """Check if the error should be escalated."""
        if self.escalated:
            return False
        
        # Escalate if critical error or multiple failed recovery attempts
        if self.error and self.error.severity == ErrorSeverity.CRITICAL:
            return True
        
        failed_attempts = [
            attempt for attempt in self.recovery_attempts
            if not attempt["success"]
        ]
        
        return len(failed_attempts) >= 3
    
    def get_recommended_action(self) -> RecoveryAction:
        """Get recommended recovery action based on context."""
        if self.is_resolved:
            return RecoveryAction.RETRY  # Already resolved, safe to retry
        
        if not self.error:
            return RecoveryAction.ABORT
        
        # Security errors require manual intervention
        if self.error.category == ErrorCategory.SECURITY:
            return RecoveryAction.MANUAL_INTERVENTION
        
        # Authorization errors cannot be automatically recovered
        if self.error.category == ErrorCategory.AUTHORIZATION:
            return RecoveryAction.MANUAL_INTERVENTION
        
        # Configuration errors need manual fix
        if self.error.category == ErrorCategory.CONFIGURATION:
            return RecoveryAction.MANUAL_INTERVENTION
        
        # Check if we should retry
        if self.should_retry():
            return RecoveryAction.RETRY
        
        # Check if we should escalate
        if self.should_escalate():
            return RecoveryAction.ESCALATE
        
        # Check for fallback options
        if self.fallback_options:
            return RecoveryAction.FALLBACK
        
        # Skip if error is not critical
        if self.error.severity in [ErrorSeverity.LOW, ErrorSeverity.INFO]:
            return RecoveryAction.SKIP
        
        # Default to manual intervention for unhandled cases
        return RecoveryAction.MANUAL_INTERVENTION
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert context to dictionary for serialization."""
        return {
            "error_id": self.error_id,
            "exercise_id": self.exercise_id,
            "module_name": self.module_name,
            "operation": self.operation,
            "error": self.error.to_dict() if self.error else None,
            "error_chain": [error.to_dict() for error in self.error_chain],
            "target_config": self.target_config,
            "execution_context": self.execution_context,
            "environment_info": self.environment_info,
            "recovery_attempts": self.recovery_attempts,
            "recovery_action": self.recovery_action.value if self.recovery_action else None,
            "fallback_options": self.fallback_options,
            "created_at": self.created_at.isoformat(),
            "last_updated": self.last_updated.isoformat(),
            "is_resolved": self.is_resolved,
            "requires_manual_intervention": self.requires_manual_intervention,
            "escalated": self.escalated
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ErrorContext':
        """Create context from dictionary."""
        # Convert datetime strings back to datetime objects
        if 'created_at' in data and isinstance(data['created_at'], str):
            data['created_at'] = datetime.fromisoformat(data['created_at'])
        
        if 'last_updated' in data and isinstance(data['last_updated'], str):
            data['last_updated'] = datetime.fromisoformat(data['last_updated'])
        
        # Convert recovery action string back to enum
        if 'recovery_action' in data and data['recovery_action']:
            data['recovery_action'] = RecoveryAction(data['recovery_action'])
        
        # Note: Error objects would need to be reconstructed from their dict representation
        # This is simplified for now
        
        return cls(**data)


class ErrorContextManager:
    """Manages error contexts for exercises and modules."""
    
    def __init__(self):
        self.contexts: Dict[str, ErrorContext] = {}
        self.exercise_contexts: Dict[str, List[str]] = {}  # exercise_id -> error_ids
    
    def create_context(
        self,
        error_id: str,
        exercise_id: Optional[str] = None,
        module_name: Optional[str] = None,
        operation: Optional[str] = None
    ) -> ErrorContext:
        """Create a new error context."""
        context = ErrorContext(
            error_id=error_id,
            exercise_id=exercise_id,
            module_name=module_name,
            operation=operation
        )
        
        self.contexts[error_id] = context
        
        if exercise_id:
            if exercise_id not in self.exercise_contexts:
                self.exercise_contexts[exercise_id] = []
            self.exercise_contexts[exercise_id].append(error_id)
        
        return context
    
    def get_context(self, error_id: str) -> Optional[ErrorContext]:
        """Get error context by ID."""
        return self.contexts.get(error_id)
    
    def get_exercise_contexts(self, exercise_id: str) -> List[ErrorContext]:
        """Get all error contexts for an exercise."""
        error_ids = self.exercise_contexts.get(exercise_id, [])
        return [self.contexts[error_id] for error_id in error_ids if error_id in self.contexts]
    
    def get_unresolved_contexts(self, exercise_id: Optional[str] = None) -> List[ErrorContext]:
        """Get all unresolved error contexts."""
        contexts = []
        
        if exercise_id:
            contexts = self.get_exercise_contexts(exercise_id)
        else:
            contexts = list(self.contexts.values())
        
        return [ctx for ctx in contexts if not ctx.is_resolved]
    
    def get_contexts_requiring_intervention(self) -> List[ErrorContext]:
        """Get contexts that require manual intervention."""
        return [
            ctx for ctx in self.contexts.values()
            if ctx.requires_manual_intervention and not ctx.is_resolved
        ]
    
    def cleanup_resolved_contexts(self, max_age_hours: int = 24) -> int:
        """Clean up old resolved contexts."""
        cutoff_time = datetime.now().timestamp() - (max_age_hours * 3600)
        removed_count = 0
        
        contexts_to_remove = []
        for error_id, context in self.contexts.items():
            if (context.is_resolved and 
                context.last_updated.timestamp() < cutoff_time):
                contexts_to_remove.append(error_id)
        
        for error_id in contexts_to_remove:
            del self.contexts[error_id]
            removed_count += 1
            
            # Clean up exercise context references
            for exercise_id, error_ids in self.exercise_contexts.items():
                if error_id in error_ids:
                    error_ids.remove(error_id)
        
        return removed_count
    
    def get_error_statistics(self, exercise_id: Optional[str] = None) -> Dict[str, Any]:
        """Get error statistics."""
        contexts = []
        
        if exercise_id:
            contexts = self.get_exercise_contexts(exercise_id)
        else:
            contexts = list(self.contexts.values())
        
        total_errors = len(contexts)
        resolved_errors = len([ctx for ctx in contexts if ctx.is_resolved])
        unresolved_errors = total_errors - resolved_errors
        
        # Count by severity
        severity_counts = {}
        for ctx in contexts:
            if ctx.error:
                severity = ctx.error.severity.value
                severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        # Count by category
        category_counts = {}
        for ctx in contexts:
            if ctx.error:
                category = ctx.error.category.value
                category_counts[category] = category_counts.get(category, 0) + 1
        
        return {
            "total_errors": total_errors,
            "resolved_errors": resolved_errors,
            "unresolved_errors": unresolved_errors,
            "resolution_rate": resolved_errors / total_errors if total_errors > 0 else 0,
            "severity_distribution": severity_counts,
            "category_distribution": category_counts,
            "manual_intervention_required": len(self.get_contexts_requiring_intervention())
        }