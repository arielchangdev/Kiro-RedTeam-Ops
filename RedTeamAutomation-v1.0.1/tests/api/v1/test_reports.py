"""
Unit tests for reports API endpoints.
Tests report generation, status tracking, and download functionality.
"""
import pytest
import asyncio
import uuid
import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock, MagicMock

from fastapi.testclient import TestClient
from fastapi import status, HTTPException

from src.api.v1.routes.reports import router, report_status_cache, ReportStatus
from src.core.interfaces.data_models import (
    ExerciseResult, ExerciseStatus, TargetConfig, SecurityFinding, 
    AttackPath, Recommendation, Severity, TestScope, FindingType
)
from src.core.interfaces.auth_models import User


# Test fixtures
@pytest.fixture
def mock_user():
    """Mock authenticated user."""
    return User(
        id="test-user-id",
        username="testuser",
        email="test@example.com",
        full_name="Test User",
        password_hash="hashed_password",
        role="admin"
    )


@pytest.fixture
def sample_exercise_result():
    """Sample exercise result for testing."""
    target_config = TargetConfig(
        id="test-exercise-id",
        name="Test Exercise",
        domain="example.com",
        ip_ranges=["192.168.1.0/24"],
        excluded_ips=[],
        authorized_by="Test Admin",
        authorization_document="test-auth.pdf",
        test_scope=TestScope()
    )
    
    findings = [
        SecurityFinding(
            id="finding-1",
            title="SQL Injection Vulnerability",
            description="SQL injection found in login form",
            severity=Severity.HIGH,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=8.5,
            affected_assets=["web-server-1"],
            exploit_proof="' OR 1=1 --",
            remediation="Use parameterized queries",
            references=["CVE-2023-1234"],
            module_source="web_scanner",
            discovered_at=datetime.now()
        )
    ]
    
    recommendations = [
        Recommendation(
            id="rec-1",
            title="Implement Input Validation",
            description="Add proper input validation to prevent SQL injection",
            priority=Severity.HIGH,
            effort_level="medium",
            cost_estimate="medium",
            implementation_steps=["Review code", "Add validation", "Test changes"]
        )
    ]
    
    return ExerciseResult(
        exercise_id="test-exercise-id",
        target_config=target_config,
        status=ExerciseStatus.COMPLETED,
        findings=findings,
        recommendations=recommendations,
        attack_paths=[],
        risk_score=7.5,
        start_time=datetime.now() - timedelta(hours=2),
        end_time=datetime.now()
    )


@pytest.fixture
def client():
    """Test client."""
    from fastapi import FastAPI
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_report_cache():
    """Clear report status cache before each test."""
    report_status_cache.clear()
    yield
    report_status_cache.clear()


class TestReportGeneration:
    """Test report generation endpoints."""
    
    @patch('src.api.v1.routes.reports.get_current_user')
    @patch('src.api.v1.routes.reports.check_permission')
    @patch('src.repositories.exercise_result_repository.ExerciseResultRepository')
    @patch('src.services.reporting.report_engine.ReportEngine')
    def test_generate_report_success(
        self, 
        mock_report_engine,
        mock_repo,
        mock_check_permission,
        mock_get_user,
        client,
        mock_user,
        sample_exercise_result
    ):
        """Test successful report generation request."""
        # Setup mocks
        mock_get_user.return_value = mock_user
        mock_check_permission.return_value = mock_user
        
        mock_repo_instance = Mock()
        mock_repo_instance.get_by_id = AsyncMock(return_value=sample_exercise_result)
        mock_repo.return_value = mock_repo_instance
        
        mock_engine_instance = Mock()
        mock_engine_instance.list_available_templates.return_value = ["comprehensive", "executive", "technical"]
        mock_report_engine.return_value = mock_engine_instance
        
        # Make request
        response = client.post(
            "/reports/test-exercise-id/generate",
            json={
                "template_name": "comprehensive",
                "output_format": "pdf",
                "custom_variables": {"test": "value"}
            },
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == status.HTTP_202_ACCEPTED
        data = response.json()
        assert data["exercise_id"] == "test-exercise-id"
        assert data["status"] == ReportStatus.PENDING
        assert data["template_name"] == "comprehensive"
        assert data["output_format"] == "pdf"
        assert "report_id" in data
        
        # Check cache
        assert len(report_status_cache) == 1
        report_id = data["report_id"]
        assert report_id in report_status_cache
        assert report_status_cache[report_id]["status"] == ReportStatus.PENDING
    
    @patch('src.api.v1.routes.reports.get_current_user')
    @patch('src.api.v1.routes.reports.check_permission')
    @patch('src.repositories.exercise_result_repository.ExerciseResultRepository')
    def test_generate_report_exercise_not_found(
        self,
        mock_repo,
        mock_check_permission,
        mock_get_user,
        client,
        mock_user
    ):
        """Test report generation for non-existent exercise."""
        # Setup mocks
        mock_get_user.return_value = mock_user
        mock_check_permission.return_value = mock_user
        
        mock_repo_instance = Mock()
        mock_repo_instance.get_by_id = AsyncMock(return_value=None)
        mock_repo.return_value = mock_repo_instance
        
        # Make request
        response = client.post(
            "/reports/non-existent-id/generate",
            json={"template_name": "comprehensive"},
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "Exercise not found" in response.json()["detail"]


class TestReportStatus:
    """Test report status endpoints."""
    
    @patch('src.api.v1.routes.reports.get_current_user')
    @patch('src.api.v1.routes.reports.check_permission')
    def test_get_report_status_success(
        self,
        mock_check_permission,
        mock_get_user,
        client,
        mock_user
    ):
        """Test successful report status retrieval."""
        # Setup mocks
        mock_get_user.return_value = mock_user
        mock_check_permission.return_value = mock_user
        
        # Add test report to cache
        report_id = str(uuid.uuid4())
        report_status_cache[report_id] = {
            "report_id": report_id,
            "exercise_id": "test-exercise-id",
            "status": ReportStatus.GENERATING,
            "template_name": "comprehensive",
            "output_format": "pdf",
            "requested_at": datetime.now(),
            "started_at": datetime.now(),
            "completed_at": None,
            "progress_percentage": 50.0,
            "file_path": None,
            "file_size_bytes": None,
            "error_message": None,
            "last_updated": datetime.now()
        }
        
        # Make request
        response = client.get(
            f"/reports/status/{report_id}",
            headers={"Authorization": "Bearer test-token"}
        )
        
        # Assertions
        assert response.status_code == status.HTTP_200_OK
        data = response.json()
        assert data["report_id"] == report_id
        assert data["status"] == ReportStatus.GENERATING
        assert data["progress_percentage"] == 50.0


class TestReportDownload:
    """Test report download endpoints."""
    
    @patch('src.api.v1.routes.reports.get_current_user')
    @patch('src.api.v1.routes.reports.check_permission')
    def test_download_report_success(
        self,
        mock_check_permission,
        mock_get_user,
        client,
        mock_user
    ):
        """Test successful report download."""
        # Setup mocks
        mock_get_user.return_value = mock_user
        mock_check_permission.return_value = mock_user
        
        # Create temporary file
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as temp_file:
            temp_file.write(b"Test PDF content")
            temp_path = temp_file.name
        
        try:
            # Add test report to cache
            report_id = str(uuid.uuid4())
            report_status_cache[report_id] = {
                "report_id": report_id,
                "exercise_id": "test-exercise-id",
                "status": ReportStatus.COMPLETED,
                "template_name": "comprehensive",
                "output_format": "pdf",
                "requested_at": datetime.now(),
                "started_at": datetime.now(),
                "completed_at": datetime.now(),
                "progress_percentage": 100.0,
                "file_path": temp_path,
                "file_size_bytes": 16,
                "error_message": None,
                "last_updated": datetime.now()
            }
            
            # Make request
            response = client.get(
                f"/reports/download/{report_id}",
                headers={"Authorization": "Bearer test-token"}
            )
            
            # Assertions
            assert response.status_code == status.HTTP_200_OK
            assert response.headers["content-type"] == "application/pdf"
            assert "attachment" in response.headers.get("content-disposition", "")
            
        finally:
            # Cleanup
            if os.path.exists(temp_path):
                os.unlink(temp_path)


class TestAuthentication:
    """Test authentication and authorization."""
    
    def test_generate_report_unauthorized(self, client):
        """Test report generation without authentication."""
        with patch('src.api.v1.routes.reports.get_current_user') as mock_get_user:
            mock_get_user.side_effect = HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token"
            )
            
            response = client.post(
                "/reports/test-exercise-id/generate",
                json={"template_name": "comprehensive"}
            )
            
            assert response.status_code == status.HTTP_401_UNAUTHORIZED


if __name__ == "__main__":
    pytest.main([__file__])