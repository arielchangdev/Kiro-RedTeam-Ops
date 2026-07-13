"""
Orchestration engine interfaces for red team automation system.
Defines contracts for workflow management and module coordination.
"""
from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
from datetime import datetime
from enum import Enum

from .base_module import ModuleResult, ExecutionContext


class ExerciseStatus(Enum):
    """Red team exercise status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    PAUSED = "paused"


@dataclass
class TargetConfig:
    """Target configuration for red team exercise."""
    id: str
    name: str
    domain: str
    ip_ranges: List[str]
    excluded_ips: List[str]
    authorized_by: str
    authorization_document: str
    test_scope: Dict[str, Any]
    created_at: datetime
    updated_at: datetime


@dataclass
class ExerciseResult:
    """Complete result of red team exercise."""
    exercise_id: str
    target_config: TargetConfig
    execution_timeline: List[Dict[str, Any]]
    findings: List[Dict[str, Any]]
    attack_paths: List[Dict[str, Any]]
    recommendations: List[Dict[str, Any]]
    risk_score: float
    status: ExerciseStatus
    start_time: datetime
    end_time: Optional[datetime] = None


class IOrchestrationEngine(ABC):
    """Interface for orchestration engine."""
    
    @abstractmethod
    def execute_red_team_exercise(self, target_config: TargetConfig) -> ExerciseResult:
        """
        Execute complete red team exercise workflow.
        
        Args:
            target_config: Target configuration and authorization
            
        Returns:
            ExerciseResult: Complete exercise results
        """
        pass
    
    @abstractmethod
    def validate_authorization(self, target: str) -> bool:
        """
        Validate testing authorization for target.
        
        Args:
            target: Target to validate authorization for
            
        Returns:
            bool: True if authorized
        """
        pass
    
    @abstractmethod
    def register_module(self, module_name: str, module_class: type) -> None:
        """
        Register a module with the orchestration engine.
        
        Args:
            module_name: Name of the module
            module_class: Module class implementing BaseModule
        """
        pass
    
    @abstractmethod
    def get_exercise_status(self, exercise_id: str) -> ExerciseStatus:
        """
        Get current status of exercise.
        
        Args:
            exercise_id: Exercise identifier
            
        Returns:
            ExerciseStatus: Current exercise status
        """
        pass


class IWorkflowManager(ABC):
    """Interface for workflow management."""
    
    @abstractmethod
    def create_workflow(self, target_config: TargetConfig) -> str:
        """
        Create new workflow for target.
        
        Args:
            target_config: Target configuration
            
        Returns:
            str: Workflow ID
        """
        pass
    
    @abstractmethod
    def execute_workflow(self, workflow_id: str) -> List[ModuleResult]:
        """
        Execute workflow steps.
        
        Args:
            workflow_id: Workflow identifier
            
        Returns:
            List[ModuleResult]: Results from each workflow step
        """
        pass
    
    @abstractmethod
    def pause_workflow(self, workflow_id: str) -> None:
        """Pause workflow execution."""
        pass
    
    @abstractmethod
    def resume_workflow(self, workflow_id: str) -> None:
        """Resume paused workflow."""
        pass
    
    @abstractmethod
    def cancel_workflow(self, workflow_id: str) -> None:
        """Cancel workflow execution."""
        pass


class ISecurityController(ABC):
    """Interface for security controls and authorization."""
    
    @abstractmethod
    def validate_target_authorization(self, target: str, authorization_doc: str) -> bool:
        """
        Validate target is authorized for testing.
        
        Args:
            target: Target to validate
            authorization_doc: Authorization document reference
            
        Returns:
            bool: True if authorized
        """
        pass
    
    @abstractmethod
    def check_destructive_operation(self, operation: str, target: str) -> bool:
        """
        Check if operation is destructive and should be blocked.
        
        Args:
            operation: Operation to check
            target: Target of operation
            
        Returns:
            bool: True if operation is safe
        """
        pass
    
    @abstractmethod
    def log_security_event(self, event: Dict[str, Any]) -> None:
        """
        Log security-related event.
        
        Args:
            event: Security event details
        """
        pass