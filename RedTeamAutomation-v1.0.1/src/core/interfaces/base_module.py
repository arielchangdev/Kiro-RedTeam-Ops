"""
Base module interface for red team automation system.
Defines the contract that all modules must implement.
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class ModuleStatus(Enum):
    """Module execution status enumeration."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class ExecutionContext:
    """Context information for module execution."""
    exercise_id: str
    target_config: Dict[str, Any]
    previous_results: Dict[str, Any]
    security_constraints: Dict[str, Any]
    timestamp: datetime


@dataclass
class ModuleResult:
    """Result returned by module execution."""
    module_name: str
    status: ModuleStatus
    data: Dict[str, Any]
    errors: Optional[list] = None
    execution_time: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None


class BaseModule(ABC):
    """Abstract base class for all red team automation modules."""
    
    def __init__(self, name: str):
        self.name = name
        self.status = ModuleStatus.PENDING
    
    @abstractmethod
    def execute(self, context: ExecutionContext) -> ModuleResult:
        """
        Execute the module with given context.
        
        Args:
            context: Execution context containing target and configuration
            
        Returns:
            ModuleResult: Result of module execution
        """
        pass
    
    @abstractmethod
    def validate_target(self, target: str) -> bool:
        """
        Validate if the target is authorized and within scope.
        
        Args:
            target: Target to validate
            
        Returns:
            bool: True if target is valid and authorized
        """
        pass
    
    @abstractmethod
    def cleanup(self, context: ExecutionContext) -> None:
        """
        Clean up any artifacts created during execution.
        
        Args:
            context: Execution context for cleanup
        """
        pass
    
    def get_status(self) -> ModuleStatus:
        """Get current module status."""
        return self.status
    
    def set_status(self, status: ModuleStatus) -> None:
        """Set module status."""
        self.status = status