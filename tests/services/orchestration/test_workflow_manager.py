"""
Unit tests for workflow manager.
"""
import pytest
from datetime import datetime
from unittest.mock import Mock, patch

from src.services.orchestration.workflow_manager import WorkflowManager, WorkflowStep, WorkflowStepType
from src.core.interfaces.orchestration import TargetConfig, ExerciseStatus
from src.core.interfaces.base_module import BaseModule, ModuleResult, ExecutionContext, ModuleStatus


class MockModule(BaseModule):
    """Mock module for testing."""
    
    def __init__(self, name: str, should_fail: bool = False):
        super().__init__(name)
        self.should_fail = should_fail
        self.execute_called = False
        self.cleanup_called = False
    
    def execute(self, context: ExecutionContext) -> ModuleResult:
        self.execute_called = True
        if self.should_fail:
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.FAILED,
                data={},
                errors=["Mock failure"]
            )
        
        return ModuleResult(
            module_name=self.name,
            status=ModuleStatus.COMPLETED,
            data={
                "success": True, 
                "vulnerabilities_found": True,
                "access_gained": True,
                "persistence_established": True
            }
        )
    
    def validate_target(self, target: str) -> bool:
        return True
    
    def cleanup(self, context: ExecutionContext) -> None:
        self.cleanup_called = True


@pytest.fixture
def workflow_manager():
    """Create workflow manager instance for testing."""
    return WorkflowManager()


@pytest.fixture
def target_config():
    """Create target configuration for testing."""
    return TargetConfig(
        id="test-target-1",
        name="Test Target",
        domain="example.com",
        ip_ranges=["192.168.1.0/24"],
        excluded_ips=["192.168.1.1"],
        authorized_by="test-user",
        authorization_document="auth-doc-123",
        test_scope={"web": True, "network": True},
        created_at=datetime.now(),
        updated_at=datetime.now()
    )


class TestWorkflowManager:
    """Test cases for WorkflowManager."""
    
    def test_create_workflow(self, workflow_manager, target_config):
        """Test workflow creation."""
        workflow_id = workflow_manager.create_workflow(target_config)
        
        assert workflow_id is not None
        assert len(workflow_id) > 0
        
        workflow = workflow_manager.get_workflow(workflow_id)
        assert workflow is not None
        assert workflow.target_config == target_config
        assert workflow.status == ExerciseStatus.PENDING
        assert len(workflow.steps) > 0
    
    def test_register_module(self, workflow_manager):
        """Test module registration."""
        mock_module = MockModule("test_module")
        workflow_manager.register_module("test_module", mock_module)
        
        assert "test_module" in workflow_manager.registered_modules
        assert workflow_manager.registered_modules["test_module"] == mock_module
    
    def test_workflow_execution_success(self, workflow_manager, target_config):
        """Test successful workflow execution."""
        # Register mock modules for all workflow steps
        recon_module = MockModule("reconnaissance")
        vuln_module = MockModule("vulnerability")
        exploit_module = MockModule("exploitation")
        persist_module = MockModule("persistence")
        exfil_module = MockModule("exfiltration")
        
        workflow_manager.register_module("reconnaissance", recon_module)
        workflow_manager.register_module("vulnerability", vuln_module)
        workflow_manager.register_module("exploitation", exploit_module)
        workflow_manager.register_module("persistence", persist_module)
        workflow_manager.register_module("exfiltration", exfil_module)
        
        # Create and execute workflow
        workflow_id = workflow_manager.create_workflow(target_config)
        results = workflow_manager.execute_workflow(workflow_id)
        
        # Verify execution
        assert len(results) > 0
        workflow = workflow_manager.get_workflow(workflow_id)
        assert workflow.status == ExerciseStatus.COMPLETED
        assert workflow.started_at is not None
        assert workflow.completed_at is not None
        
        # Verify modules were called
        assert recon_module.execute_called
    
    def test_workflow_execution_with_failure(self, workflow_manager, target_config):
        """Test workflow execution with module failure."""
        # Register failing module
        failing_module = MockModule("reconnaissance", should_fail=True)
        workflow_manager.register_module("reconnaissance", failing_module)
        
        # Create and execute workflow
        workflow_id = workflow_manager.create_workflow(target_config)
        
        with pytest.raises(Exception):
            workflow_manager.execute_workflow(workflow_id)
        
        workflow = workflow_manager.get_workflow(workflow_id)
        assert workflow.status == ExerciseStatus.FAILED
    
    def test_workflow_pause_resume(self, workflow_manager, target_config):
        """Test workflow pause and resume functionality."""
        workflow_id = workflow_manager.create_workflow(target_config)
        
        # Start workflow (simulate running state)
        workflow = workflow_manager.get_workflow(workflow_id)
        workflow.status = ExerciseStatus.RUNNING
        
        # Test pause
        workflow_manager.pause_workflow(workflow_id)
        assert workflow_manager.get_workflow_status(workflow_id) == ExerciseStatus.PAUSED
        
        # Test resume
        workflow_manager.resume_workflow(workflow_id)
        assert workflow_manager.get_workflow_status(workflow_id) == ExerciseStatus.RUNNING
    
    def test_workflow_cancellation(self, workflow_manager, target_config):
        """Test workflow cancellation."""
        workflow_id = workflow_manager.create_workflow(target_config)
        
        workflow_manager.cancel_workflow(workflow_id)
        
        workflow = workflow_manager.get_workflow(workflow_id)
        assert workflow.status == ExerciseStatus.CANCELLED
        assert workflow.completed_at is not None
    
    def test_dependency_resolution(self, workflow_manager):
        """Test workflow step dependency resolution."""
        steps = [
            WorkflowStep(
                id="step_c",
                name="Step C",
                step_type=WorkflowStepType.MODULE_EXECUTION,
                dependencies=["step_a", "step_b"]
            ),
            WorkflowStep(
                id="step_a",
                name="Step A",
                step_type=WorkflowStepType.MODULE_EXECUTION
            ),
            WorkflowStep(
                id="step_b",
                name="Step B",
                step_type=WorkflowStepType.MODULE_EXECUTION,
                dependencies=["step_a"]
            )
        ]
        
        resolved_steps = workflow_manager._resolve_dependencies(steps)
        
        # Verify correct order: A, B, C
        assert resolved_steps[0].id == "step_a"
        assert resolved_steps[1].id == "step_b"
        assert resolved_steps[2].id == "step_c"
    
    def test_circular_dependency_detection(self, workflow_manager):
        """Test detection of circular dependencies."""
        steps = [
            WorkflowStep(
                id="step_a",
                name="Step A",
                step_type=WorkflowStepType.MODULE_EXECUTION,
                dependencies=["step_b"]
            ),
            WorkflowStep(
                id="step_b",
                name="Step B",
                step_type=WorkflowStepType.MODULE_EXECUTION,
                dependencies=["step_a"]
            )
        ]
        
        with pytest.raises(ValueError, match="Circular dependency detected"):
            workflow_manager._resolve_dependencies(steps)
    
    def test_step_condition_checking(self, workflow_manager):
        """Test step condition evaluation."""
        step = WorkflowStep(
            id="test_step",
            name="Test Step",
            step_type=WorkflowStepType.MODULE_EXECUTION,
            conditions={"vulnerabilities_found": True}
        )
        
        # Test with matching condition
        previous_results = {
            "prev_step": ModuleResult(
                module_name="prev_module",
                status=ModuleStatus.COMPLETED,
                data={"vulnerabilities_found": True}
            )
        }
        
        assert workflow_manager._check_step_conditions(step, previous_results) is True
        
        # Test with non-matching condition
        previous_results = {
            "prev_step": ModuleResult(
                module_name="prev_module",
                status=ModuleStatus.COMPLETED,
                data={"vulnerabilities_found": False}
            )
        }
        
        assert workflow_manager._check_step_conditions(step, previous_results) is False
    
    def test_nonexistent_workflow_operations(self, workflow_manager):
        """Test operations on non-existent workflows."""
        fake_id = "non-existent-workflow"
        
        with pytest.raises(ValueError, match="Workflow .* not found"):
            workflow_manager.execute_workflow(fake_id)
        
        with pytest.raises(ValueError, match="Workflow .* not found"):
            workflow_manager.pause_workflow(fake_id)
        
        with pytest.raises(ValueError, match="Workflow .* not found"):
            workflow_manager.resume_workflow(fake_id)
        
        with pytest.raises(ValueError, match="Workflow .* not found"):
            workflow_manager.cancel_workflow(fake_id)
        
        with pytest.raises(ValueError, match="Workflow .* not found"):
            workflow_manager.get_workflow_status(fake_id)
    
    def test_unregistered_module_execution(self, workflow_manager, target_config):
        """Test execution with unregistered module."""
        workflow_id = workflow_manager.create_workflow(target_config)
        
        # Don't register any modules, so execution should fail
        with pytest.raises(Exception):
            workflow_manager.execute_workflow(workflow_id)


if __name__ == "__main__":
    pytest.main([__file__])