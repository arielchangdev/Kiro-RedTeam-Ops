"""
Integration tests for exercise execution API endpoints.
Tests the exercise execution, status monitoring, and results retrieval functionality.
"""
import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, AsyncMock, patch
from fastapi.testclient import TestClient
from fastapi import FastAPI

from src.api.v1.routes.exercises import router
from src.core.interfaces.data_models import (
    TargetConfig, ExerciseResult, ExerciseStatus, 
    AuthorizationLevel, TestScope, SecurityFinding, Severity, FindingType
)
from src.core.interfaces.auth_models import User, UserRole, Permission


# Test fixtures
@pytest.fixture
def app():
    """Create FastAPI test application."""
    app = FastAPI()
    app.include_router(router, prefix="/api/v1")
    return app


@pytest.fixture
def client(app):
    """Create test client."""
    return TestClient(app)


@pytest.fixture
def mock_user():
    """Create mock authenticated user."""
    return User(
        id="test-user-id",
        username="testuser",
        email="test@example.com",
        full_name="Test User",
        password_hash="hashed_password",
        role=UserRole.ADMIN
    )


@pytest.fixture
def sample_target_config():
    """Create sample target configuration."""
    return TargetConfig(
        id="test-exercise-id",
        name="Test Exercise",
        domain="example.com",
        ip_ranges=["192.168.1.0/24"],
        excluded_ips=["192.168.1.1"],
        authorized_by="Test Authorizer",
        authorization_document="/path/to/auth.pdf",
        authorization_level=AuthorizationLevel.LIMITED,
        test_scope=TestScope(
            included_networks=["192.168.1.0/24"],
            excluded_networks=["192.168.1.0/30"]
        )
    )


@pytest.fixture
def sample_exercise_result(sample_target_config):
    """Create sample exercise result."""
    return ExerciseResult(
        exercise_id="test-exercise-id",
        target_config=sample_target_config,
        status=ExerciseStatus.PENDING,
        workflow_id="test-workflow-id"
    )


class TestExerciseExecution:
    """Test exercise execution endpoints."""
    
    @patch('src.api.v1.routes.exercises.check_permission')
    @patch('src.api.v1.routes.exercises.TargetConfigRepository')
    @patch('src.api.v1.routes.exercises.ExerciseResultRepository')
    @patch('src.api.v1.routes.exercises.WorkflowManager')
    def test_start_exercise_execution_success(
        self, mock_workflow_manager, mock_result_repo, mock_target_repo, 
        mock_check_permission, client, mock_user, sample_target_config, sample_exercise_result
    ):
        """Test successful exercise execution start."""
        # Setup mocks
        mock_check_permission.return_value = mock_user
        mock_target_repo.return_value.get_by_id = AsyncMock(return_value=sample_target_config)
        mock_result_repo.return_value.find_by_exercise_id = AsyncMock(return_value=None)
        mock_result_repo.return_value.create = AsyncMock()
        mock_workflow_manager.return_value.create_workflow = Mock(return_value="test-workflow-id")
        
        # Make request
        response = client.post(
            "/api/v1/exercises/test-exercise-id/execute",
            json={"force_restart": False},
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert data["exercise_id"] == "test-exercise-id"
        assert data["status"] == "running"
        assert data["workflow_id"] == "test-workflow-id"
        assert data["message"] == "Exercise execution started successfully"
        
        # Verify repository calls
        mock_target_repo.return_value.get_by_id.assert_called_once_with("test-exercise-id")
        mock_result_repo.return_value.create.assert_called_once()
        mock_workflow_manager.return_value.create_workflow.assert_called_once()
    
    @patch('src.api.v1.routes.exercises.check_permission')
    @patch('src.repositories.target_config_repository.TargetConfigRepository')
    @patch('src.repositories.exercise_result_repository.ExerciseResultRepository')
    def test_start_exercise_execution_already_running(
        self, mock_result_repo, mock_target_repo, mock_check_permission, 
        client, mock_user, sample_target_config, sample_exercise_result
    ):
        """Test starting exercise that is already running."""
        # Setup mocks
        mock_check_permission.return_value = mock_user
        mock_target_repo.return_value.get_by_id = AsyncMock(return_value=sample_target_config)
        
        # Set exercise as already running
        sample_exercise_result.status = ExerciseStatus.RUNNING
        mock_result_repo.return_value.find_by_exercise_id = AsyncMock(return_value=sample_exercise_result)
        
        # Make request without force restart
        response = client.post(
            "/api/v1/exercises/test-exercise-id/execute",
            json={"force_restart": False},
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == 400
        assert "already running" in response.json()["detail"]
    
    @patch('src.api.v1.routes.exercises.check_permission')
    @patch('src.repositories.target_config_repository.TargetConfigRepository')
    def test_start_exercise_execution_not_found(
        self, mock_target_repo, mock_check_permission, client, mock_user
    ):
        """Test starting exercise that doesn't exist."""
        # Setup mocks
        mock_check_permission.return_value = mock_user
        mock_target_repo.return_value.get_by_id = AsyncMock(return_value=None)
        
        # Make request
        response = client.post(
            "/api/v1/exercises/nonexistent-id/execute",
            json={"force_restart": False},
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == 404
        assert "Exercise not found" in response.json()["detail"]
    
    @patch('src.api.v1.routes.exercises.check_permission')
    @patch('src.repositories.exercise_result_repository.ExerciseResultRepository')
    @patch('src.services.orchestration.workflow_manager.WorkflowManager')
    def test_stop_exercise_execution_success(
        self, mock_workflow_manager, mock_result_repo, mock_check_permission, 
        client, mock_user, sample_exercise_result
    ):
        """Test successful exercise execution stop."""
        # Setup mocks
        mock_check_permission.return_value = mock_user
        sample_exercise_result.status = ExerciseStatus.RUNNING
        sample_exercise_result.start_time = datetime.now()
        mock_result_repo.return_value.find_by_exercise_id = AsyncMock(return_value=sample_exercise_result)
        mock_result_repo.return_value.update = AsyncMock()
        mock_workflow_manager.return_value.cancel_workflow = Mock()
        
        # Make request
        response = client.post(
            "/api/v1/exercises/test-exercise-id/stop",
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert data["exercise_id"] == "test-exercise-id"
        assert data["status"] == "cancelled"
        assert data["message"] == "Exercise execution stopped successfully"
        
        # Verify workflow was cancelled
        mock_workflow_manager.return_value.cancel_workflow.assert_called_once_with("test-workflow-id")
        mock_result_repo.return_value.update.assert_called_once()
    
    @patch('src.api.v1.routes.exercises.check_permission')
    @patch('src.repositories.exercise_result_repository.ExerciseResultRepository')
    def test_stop_exercise_execution_not_running(
        self, mock_result_repo, mock_check_permission, client, mock_user, sample_exercise_result
    ):
        """Test stopping exercise that is not running."""
        # Setup mocks
        mock_check_permission.return_value = mock_user
        sample_exercise_result.status = ExerciseStatus.COMPLETED
        mock_result_repo.return_value.find_by_exercise_id = AsyncMock(return_value=sample_exercise_result)
        
        # Make request
        response = client.post(
            "/api/v1/exercises/test-exercise-id/stop",
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == 400
        assert "not currently running" in response.json()["detail"]


class TestExerciseStatus:
    """Test exercise status monitoring endpoints."""
    
    @patch('src.api.v1.routes.exercises.check_permission')
    @patch('src.repositories.exercise_result_repository.ExerciseResultRepository')
    @patch('src.services.orchestration.workflow_manager.WorkflowManager')
    def test_get_exercise_status_success(
        self, mock_workflow_manager, mock_result_repo, mock_check_permission, 
        client, mock_user, sample_exercise_result
    ):
        """Test successful exercise status retrieval."""
        # Setup mocks
        mock_check_permission.return_value = mock_user
        sample_exercise_result.status = ExerciseStatus.RUNNING
        sample_exercise_result.start_time = datetime.now()
        mock_result_repo.return_value.find_by_exercise_id = AsyncMock(return_value=sample_exercise_result)
        
        # Mock workflow details
        mock_workflow = Mock()
        mock_workflow.current_step = "vulnerability_scan"
        mock_workflow.steps = [Mock() for _ in range(5)]  # 5 total steps
        # Mark 2 steps as completed
        for i in range(2):
            mock_workflow.steps[i].status = Mock()
            mock_workflow.steps[i].status.value = "completed"
        for i in range(2, 5):
            mock_workflow.steps[i].status = Mock()
            mock_workflow.steps[i].status.value = "pending"
        
        mock_workflow_manager.return_value.get_workflow = Mock(return_value=mock_workflow)
        
        # Make request
        response = client.get(
            "/api/v1/exercises/test-exercise-id/status",
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert data["exercise_id"] == "test-exercise-id"
        assert data["status"] == "running"
        assert data["workflow_id"] == "test-workflow-id"
        assert data["current_step"] == "vulnerability_scan"
        assert data["progress_percentage"] == 40.0  # 2/5 * 100
        assert data["steps_completed"] == 2
        assert data["total_steps"] == 5
    
    @patch('src.api.v1.routes.exercises.check_permission')
    @patch('src.repositories.exercise_result_repository.ExerciseResultRepository')
    def test_get_exercise_status_not_found(
        self, mock_result_repo, mock_check_permission, client, mock_user
    ):
        """Test getting status for non-existent exercise."""
        # Setup mocks
        mock_check_permission.return_value = mock_user
        mock_result_repo.return_value.find_by_exercise_id = AsyncMock(return_value=None)
        
        # Make request
        response = client.get(
            "/api/v1/exercises/nonexistent-id/status",
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == 404
        assert "Exercise not found" in response.json()["detail"]


class TestExerciseResults:
    """Test exercise results retrieval endpoints."""
    
    @patch('src.api.v1.routes.exercises.check_permission')
    @patch('src.repositories.exercise_result_repository.ExerciseResultRepository')
    def test_get_exercise_results_completed(
        self, mock_result_repo, mock_check_permission, client, mock_user, sample_exercise_result
    ):
        """Test getting results for completed exercise."""
        # Setup mocks
        mock_check_permission.return_value = mock_user
        sample_exercise_result.status = ExerciseStatus.COMPLETED
        sample_exercise_result.start_time = datetime.now() - timedelta(hours=2)
        sample_exercise_result.end_time = datetime.now()
        
        # Add some sample findings
        sample_exercise_result.findings = [
            SecurityFinding(
                id="finding-1",
                title="SQL Injection",
                description="SQL injection vulnerability found",
                severity=Severity.HIGH,
                finding_type=FindingType.VULNERABILITY,
                cvss_score=8.5,
                affected_assets=["web-server-1"],
                remediation="Use parameterized queries",
                module_source="vulnerability_scanner"
            )
        ]
        
        mock_result_repo.return_value.find_by_exercise_id = AsyncMock(return_value=sample_exercise_result)
        
        # Make request
        response = client.get(
            "/api/v1/exercises/test-exercise-id/results",
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert data["exercise_id"] == "test-exercise-id"
        assert data["status"] == "completed"
        assert data["results"] is not None
        assert data["summary"] is not None
        assert "executive_report" in data["download_links"]
        assert "technical_report" in data["download_links"]
        assert "comprehensive_report" in data["download_links"]
    
    @patch('src.api.v1.routes.exercises.check_permission')
    @patch('src.repositories.exercise_result_repository.ExerciseResultRepository')
    def test_get_exercise_results_running(
        self, mock_result_repo, mock_check_permission, client, mock_user, sample_exercise_result
    ):
        """Test getting results for running exercise."""
        # Setup mocks
        mock_check_permission.return_value = mock_user
        sample_exercise_result.status = ExerciseStatus.RUNNING
        sample_exercise_result.start_time = datetime.now()
        mock_result_repo.return_value.find_by_exercise_id = AsyncMock(return_value=sample_exercise_result)
        
        # Make request
        response = client.get(
            "/api/v1/exercises/test-exercise-id/results",
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert data["exercise_id"] == "test-exercise-id"
        assert data["status"] == "running"
        assert data["results"] is not None
        assert data["summary"] is None  # No summary for running exercise
        assert len(data["download_links"]) == 0  # No download links for running exercise
    
    @patch('src.api.v1.routes.exercises.check_permission')
    @patch('src.repositories.exercise_result_repository.ExerciseResultRepository')
    def test_get_exercise_results_without_details(
        self, mock_result_repo, mock_check_permission, client, mock_user, sample_exercise_result
    ):
        """Test getting results without detailed data."""
        # Setup mocks
        mock_check_permission.return_value = mock_user
        sample_exercise_result.status = ExerciseStatus.COMPLETED
        mock_result_repo.return_value.find_by_exercise_id = AsyncMock(return_value=sample_exercise_result)
        
        # Make request without details
        response = client.get(
            "/api/v1/exercises/test-exercise-id/results?include_details=false",
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == 200
        data = response.json()
        assert data["exercise_id"] == "test-exercise-id"
        assert data["status"] == "completed"
        assert data["results"] is None  # No detailed results
        assert data["summary"] is not None  # Summary should still be included


class TestExerciseExecutionIntegration:
    """Integration tests for complete exercise execution flow."""
    
    @patch('src.api.v1.routes.exercises.check_permission')
    @patch('src.repositories.target_config_repository.TargetConfigRepository')
    @patch('src.repositories.exercise_result_repository.ExerciseResultRepository')
    @patch('src.services.orchestration.workflow_manager.WorkflowManager')
    def test_complete_exercise_execution_flow(
        self, mock_workflow_manager, mock_result_repo, mock_target_repo, 
        mock_check_permission, client, mock_user, sample_target_config
    ):
        """Test complete exercise execution flow from start to completion."""
        # Setup mocks
        mock_check_permission.return_value = mock_user
        mock_target_repo.return_value.get_by_id = AsyncMock(return_value=sample_target_config)
        mock_result_repo.return_value.find_by_exercise_id = AsyncMock(return_value=None)
        mock_result_repo.return_value.create = AsyncMock()
        mock_result_repo.return_value.update = AsyncMock()
        mock_workflow_manager.return_value.create_workflow = Mock(return_value="test-workflow-id")
        
        # 1. Start exercise execution
        start_response = client.post(
            "/api/v1/exercises/test-exercise-id/execute",
            json={"force_restart": False},
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert start_response.status_code == 200
        assert start_response.json()["status"] == "running"
        
        # 2. Check status while running
        running_result = ExerciseResult(
            exercise_id="test-exercise-id",
            target_config=sample_target_config,
            status=ExerciseStatus.RUNNING,
            start_time=datetime.now(),
            workflow_id="test-workflow-id"
        )
        mock_result_repo.return_value.find_by_exercise_id = AsyncMock(return_value=running_result)
        
        status_response = client.get(
            "/api/v1/exercises/test-exercise-id/status",
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert status_response.status_code == 200
        assert status_response.json()["status"] == "running"
        
        # 3. Get results after completion
        completed_result = ExerciseResult(
            exercise_id="test-exercise-id",
            target_config=sample_target_config,
            status=ExerciseStatus.COMPLETED,
            start_time=datetime.now() - timedelta(hours=1),
            end_time=datetime.now(),
            workflow_id="test-workflow-id"
        )
        mock_result_repo.return_value.find_by_exercise_id = AsyncMock(return_value=completed_result)
        
        results_response = client.get(
            "/api/v1/exercises/test-exercise-id/results",
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert results_response.status_code == 200
        assert results_response.json()["status"] == "completed"
        assert len(results_response.json()["download_links"]) > 0


class TestExerciseExecutionPermissions:
    """Test permission requirements for exercise execution endpoints."""
    
    @patch('src.api.v1.routes.exercises.check_permission')
    def test_execute_requires_execute_permission(self, mock_check_permission, client):
        """Test that execute endpoint requires execute permission."""
        from fastapi import HTTPException
        mock_check_permission.side_effect = HTTPException(status_code=403, detail="Insufficient permissions")
        
        response = client.post(
            "/api/v1/exercises/test-exercise-id/execute",
            json={"force_restart": False},
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert response.status_code == 403
    
    @patch('src.api.v1.routes.exercises.check_permission')
    def test_status_requires_read_permission(self, mock_check_permission, client):
        """Test that status endpoint requires read permission."""
        from fastapi import HTTPException
        mock_check_permission.side_effect = HTTPException(status_code=403, detail="Insufficient permissions")
        
        response = client.get(
            "/api/v1/exercises/test-exercise-id/status",
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert response.status_code == 403
    
    @patch('src.api.v1.routes.exercises.check_permission')
    def test_results_requires_read_permission(self, mock_check_permission, client):
        """Test that results endpoint requires read permission."""
        from fastapi import HTTPException
        mock_check_permission.side_effect = HTTPException(status_code=403, detail="Insufficient permissions")
        
        response = client.get(
            "/api/v1/exercises/test-exercise-id/results",
            headers={"Authorization": "Bearer test-token"}
        )
        
        assert response.status_code == 403


if __name__ == "__main__":
    pytest.main([__file__])
