"""
Core interfaces package for red team automation system.
Exports all interface definitions and data models.
"""

from .base_module import BaseModule, ModuleResult, ExecutionContext, ModuleStatus
from .orchestration import (
    IOrchestrationEngine, 
    IWorkflowManager, 
    ISecurityController,
    TargetConfig,
    ExerciseResult,
    ExerciseStatus
)
from .data_models import (
    SecurityFinding,
    AttackPath,
    Recommendation,
    AssetInfo,
    ExecutionStep,
    TestScope,
    Severity,
    FindingType
)

__all__ = [
    # Base module interfaces
    'BaseModule',
    'ModuleResult', 
    'ExecutionContext',
    'ModuleStatus',
    
    # Orchestration interfaces
    'IOrchestrationEngine',
    'IWorkflowManager',
    'ISecurityController',
    'TargetConfig',
    'ExerciseResult',
    'ExerciseStatus',
    
    # Data models
    'SecurityFinding',
    'AttackPath',
    'Recommendation',
    'AssetInfo',
    'ExecutionStep',
    'TestScope',
    'Severity',
    'FindingType'
]