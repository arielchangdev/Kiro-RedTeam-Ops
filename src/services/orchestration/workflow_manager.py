"""
Workflow manager implementation for red team automation system.
Handles workflow definition, execution, and state management.
"""
import uuid
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum
import logging

from src.core.interfaces.orchestration import IWorkflowManager, TargetConfig, ExerciseStatus
from src.core.interfaces.base_module import BaseModule, ModuleResult, ExecutionContext, ModuleStatus


class WorkflowStepType(Enum):
    """Types of workflow steps."""
    MODULE_EXECUTION = "module_execution"
    CONDITION_CHECK = "condition_check"
    PARALLEL_EXECUTION = "parallel_execution"
    SEQUENTIAL_EXECUTION = "sequential_execution"


@dataclass
class WorkflowStep:
    """Individual step in a workflow."""
    id: str
    name: str
    step_type: WorkflowStepType
    module_name: Optional[str] = None
    dependencies: List[str] = field(default_factory=list)
    conditions: Dict[str, Any] = field(default_factory=dict)
    parameters: Dict[str, Any] = field(default_factory=dict)
    timeout_seconds: int = 3600  # 1 hour default
    retry_count: int = 3
    status: ModuleStatus = ModuleStatus.PENDING


@dataclass
class Workflow:
    """Complete workflow definition."""
    id: str
    name: str
    target_config: TargetConfig
    steps: List[WorkflowStep]
    status: ExerciseStatus = ExerciseStatus.PENDING
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    current_step: Optional[str] = None
    results: Dict[str, ModuleResult] = field(default_factory=dict)


class WorkflowManager(IWorkflowManager):
    """
    Manages workflow creation, execution, and state tracking.
    Implements task scheduling and status management for red team exercises.
    """
    
    def __init__(self):
        self.workflows: Dict[str, Workflow] = {}
        self.registered_modules: Dict[str, BaseModule] = {}
        self.data_passing_manager = None
        self.logger = logging.getLogger(__name__)
        
    def register_module(self, module_name: str, module: BaseModule) -> None:
        """Register a module for workflow execution."""
        self.registered_modules[module_name] = module
        self.logger.info(f"Registered module: {module_name}")
    
    def set_data_passing_manager(self, data_passing_manager) -> None:
        """Set the data passing manager for inter-module communication."""
        self.data_passing_manager = data_passing_manager
        self.logger.info("Data passing manager configured")
    
    def create_workflow(self, target_config: TargetConfig) -> str:
        """
        Create new workflow for target configuration.
        
        Args:
            target_config: Target configuration for the exercise
            
        Returns:
            str: Workflow ID
        """
        workflow_id = str(uuid.uuid4())
        
        # Define standard red team workflow steps
        steps = self._create_standard_workflow_steps()
        
        workflow = Workflow(
            id=workflow_id,
            name=f"Red Team Exercise - {target_config.name}",
            target_config=target_config,
            steps=steps
        )
        
        self.workflows[workflow_id] = workflow
        self.logger.info(f"Created workflow {workflow_id} for target {target_config.name}")
        
        return workflow_id
    
    def execute_workflow(self, workflow_id: str) -> List[ModuleResult]:
        """
        Execute workflow steps in defined order.
        
        Args:
            workflow_id: Workflow identifier
            
        Returns:
            List[ModuleResult]: Results from each executed step
        """
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        workflow = self.workflows[workflow_id]
        workflow.status = ExerciseStatus.RUNNING
        workflow.started_at = datetime.now()
        
        self.logger.info(f"Starting workflow execution: {workflow_id}")
        
        try:
            results = []
            
            # Execute steps in dependency order
            execution_order = self._resolve_dependencies(workflow.steps)
            
            for step in execution_order:
                workflow.current_step = step.id
                self.logger.info(f"Executing step: {step.name}")
                
                # Check if step conditions are met
                if not self._check_step_conditions(step, workflow.results):
                    self.logger.info(f"Skipping step {step.name} - conditions not met")
                    continue
                
                # Execute the step
                result = self._execute_step(step, workflow)
                results.append(result)
                workflow.results[step.id] = result
                
                # Check if step failed and should stop workflow
                if result.status == ModuleStatus.FAILED and not self._should_continue_on_failure(step):
                    self.logger.error(f"Workflow stopped due to failed step: {step.name}")
                    workflow.status = ExerciseStatus.FAILED
                    workflow.completed_at = datetime.now()
                    raise RuntimeError(f"Workflow execution failed at step: {step.name}")
            
            # Mark workflow as completed if all steps succeeded
            if workflow.status == ExerciseStatus.RUNNING:
                workflow.status = ExerciseStatus.COMPLETED
                workflow.completed_at = datetime.now()
                self.logger.info(f"Workflow {workflow_id} completed successfully")
            
            return results
            
        except Exception as e:
            self.logger.error(f"Workflow execution failed: {str(e)}")
            workflow.status = ExerciseStatus.FAILED
            workflow.completed_at = datetime.now()
            raise
    
    def pause_workflow(self, workflow_id: str) -> None:
        """Pause workflow execution."""
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        workflow = self.workflows[workflow_id]
        if workflow.status == ExerciseStatus.RUNNING:
            workflow.status = ExerciseStatus.PAUSED
            self.logger.info(f"Paused workflow: {workflow_id}")
    
    def resume_workflow(self, workflow_id: str) -> None:
        """Resume paused workflow."""
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        workflow = self.workflows[workflow_id]
        if workflow.status == ExerciseStatus.PAUSED:
            workflow.status = ExerciseStatus.RUNNING
            self.logger.info(f"Resumed workflow: {workflow_id}")
    
    def cancel_workflow(self, workflow_id: str) -> None:
        """Cancel workflow execution."""
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        workflow = self.workflows[workflow_id]
        workflow.status = ExerciseStatus.CANCELLED
        workflow.completed_at = datetime.now()
        self.logger.info(f"Cancelled workflow: {workflow_id}")
    
    def get_workflow_status(self, workflow_id: str) -> ExerciseStatus:
        """Get current workflow status."""
        if workflow_id not in self.workflows:
            raise ValueError(f"Workflow {workflow_id} not found")
        
        return self.workflows[workflow_id].status
    
    def get_workflow(self, workflow_id: str) -> Optional[Workflow]:
        """Get workflow by ID."""
        return self.workflows.get(workflow_id)
    
    def _create_standard_workflow_steps(self) -> List[WorkflowStep]:
        """Create standard red team workflow steps."""
        return [
            WorkflowStep(
                id="recon_passive",
                name="Passive Reconnaissance",
                step_type=WorkflowStepType.MODULE_EXECUTION,
                module_name="reconnaissance",
                parameters={"mode": "passive"}
            ),
            WorkflowStep(
                id="recon_active",
                name="Active Reconnaissance",
                step_type=WorkflowStepType.MODULE_EXECUTION,
                module_name="reconnaissance",
                dependencies=["recon_passive"],
                parameters={"mode": "active"}
            ),
            WorkflowStep(
                id="vulnerability_scan",
                name="Vulnerability Scanning",
                step_type=WorkflowStepType.MODULE_EXECUTION,
                module_name="vulnerability",
                dependencies=["recon_active"]
            ),
            WorkflowStep(
                id="exploitation",
                name="Exploitation",
                step_type=WorkflowStepType.MODULE_EXECUTION,
                module_name="exploitation",
                dependencies=["vulnerability_scan"],
                conditions={"vulnerabilities_found": True}
            ),
            WorkflowStep(
                id="persistence",
                name="Persistence",
                step_type=WorkflowStepType.MODULE_EXECUTION,
                module_name="persistence",
                dependencies=["exploitation"],
                conditions={"access_gained": True}
            ),
            WorkflowStep(
                id="data_exfiltration",
                name="Data Exfiltration Simulation",
                step_type=WorkflowStepType.MODULE_EXECUTION,
                module_name="exfiltration",
                dependencies=["persistence"],
                conditions={"persistence_established": True}
            )
        ]
    
    def _resolve_dependencies(self, steps: List[WorkflowStep]) -> List[WorkflowStep]:
        """Resolve step dependencies and return execution order."""
        # Simple topological sort for dependency resolution
        step_map = {step.id: step for step in steps}
        visited = set()
        temp_visited = set()
        result = []
        
        def visit(step_id: str):
            if step_id in temp_visited:
                raise ValueError(f"Circular dependency detected involving step: {step_id}")
            if step_id in visited:
                return
            
            temp_visited.add(step_id)
            step = step_map[step_id]
            
            # Visit dependencies first
            for dep_id in step.dependencies:
                if dep_id in step_map:
                    visit(dep_id)
            
            temp_visited.remove(step_id)
            visited.add(step_id)
            result.append(step)
        
        # Visit all steps
        for step in steps:
            if step.id not in visited:
                visit(step.id)
        
        return result
    
    def _check_step_conditions(self, step: WorkflowStep, previous_results: Dict[str, ModuleResult]) -> bool:
        """Check if step conditions are satisfied."""
        if not step.conditions:
            return True
        
        for condition_key, expected_value in step.conditions.items():
            # Check conditions based on previous step results
            condition_met = False
            
            for result in previous_results.values():
                if condition_key in result.data:
                    if result.data[condition_key] == expected_value:
                        condition_met = True
                        break
            
            if not condition_met:
                return False
        
        return True
    
    def _execute_step(self, step: WorkflowStep, workflow: Workflow) -> ModuleResult:
        """Execute a single workflow step."""
        step.status = ModuleStatus.RUNNING
        
        try:
            if step.step_type == WorkflowStepType.MODULE_EXECUTION:
                return self._execute_module_step(step, workflow)
            else:
                # Handle other step types in future iterations
                return ModuleResult(
                    module_name=step.name,
                    status=ModuleStatus.COMPLETED,
                    data={"message": f"Step type {step.step_type} not yet implemented"}
                )
        
        except Exception as e:
            self.logger.error(f"Step execution failed: {str(e)}")
            step.status = ModuleStatus.FAILED
            return ModuleResult(
                module_name=step.name,
                status=ModuleStatus.FAILED,
                data={},
                errors=[str(e)]
            )
    
    def _execute_module_step(self, step: WorkflowStep, workflow: Workflow) -> ModuleResult:
        """Execute a module-based workflow step."""
        if not step.module_name or step.module_name not in self.registered_modules:
            raise ValueError(f"Module {step.module_name} not registered")
        
        module = self.registered_modules[step.module_name]
        
        # Create execution context
        context = ExecutionContext(
            exercise_id=workflow.id,
            target_config=workflow.target_config.__dict__,
            previous_results={k: v.data for k, v in workflow.results.items()},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        # Execute module with retry logic
        for attempt in range(step.retry_count):
            try:
                result = module.execute(context)
                step.status = result.status
                return result
            
            except Exception as e:
                self.logger.warning(f"Module execution attempt {attempt + 1} failed: {str(e)}")
                if attempt == step.retry_count - 1:
                    raise
        
        # This should never be reached due to the raise above
        raise RuntimeError("Module execution failed after all retries")
    
    def _should_continue_on_failure(self, step: WorkflowStep) -> bool:
        """Determine if workflow should continue when step fails."""
        # For now, stop on any failure. This can be made configurable later.
        return False