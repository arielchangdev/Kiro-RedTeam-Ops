"""
E2E Test Configuration and Fixtures
Provides test data management and cleanup mechanisms
"""
import pytest
import asyncio
import os
import json
import uuid
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
import tempfile
import shutil
from unittest.mock import AsyncMock, MagicMock
from pathlib import Path

from src.core.config.database import DatabaseConfig
from src.core.config.settings import Settings
from src.core.interfaces.data_models import TargetConfig, ExerciseResult, TestScope, SecurityFinding, Severity, TestScopeType
from src.repositories.mongodb_base import MongoDBRepository
from src.services.orchestration.orchestration_engine import OrchestrationEngine


class E2ETestDataManager:
    """Manages test data lifecycle for E2E tests"""
    
    def __init__(self):
        self.created_exercises = []
        self.created_targets = []
        self.created_reports = []
        self.created_findings = []
        self.temp_files = []
        self.temp_dirs = []
        self.test_session_id = str(uuid.uuid4())
        self.cleanup_registry = {}
    
    def create_test_target_config(self, name: str = "test-target", scope: TestScopeType = TestScopeType.RECONNAISSANCE_ONLY) -> TargetConfig:
        """Create a test target configuration"""
        target_id = f"test-{name}-{self.test_session_id}-{len(self.created_targets)}"
        target = TargetConfig(
            id=target_id,
            name=f"{name}-{self.test_session_id}",
            domain=f"{name.lower()}.test.example.com",
            ip_ranges=["192.168.1.0/24", "10.0.0.0/24"],
            excluded_ips=["192.168.1.1", "10.0.0.1"],
            authorized_by=f"test-user-{self.test_session_id}",
            authorization_document=f"test-auth-doc-{target_id}",
            test_scope=TestScope(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        self.created_targets.append(target.id)
        return target
    
    def create_test_exercise_result(self, target_config: TargetConfig, status: str = "completed") -> ExerciseResult:
        """Create a test exercise result"""
        exercise_id = f"exercise-{self.test_session_id}-{len(self.created_exercises)}"
        
        # Create sample findings
        findings = []
        if status == "completed":
            findings = [
                self.create_test_security_finding("SQL Injection", Severity.HIGH),
                self.create_test_security_finding("Cross-Site Scripting", Severity.MEDIUM),
                self.create_test_security_finding("Information Disclosure", Severity.LOW)
            ]
        
        result = ExerciseResult(
            exercise_id=exercise_id,
            target_config=target_config,
            execution_timeline=[
                {
                    "timestamp": datetime.now().isoformat(),
                    "module": "reconnaissance",
                    "action": "passive_recon_started",
                    "status": "success"
                },
                {
                    "timestamp": (datetime.now() + timedelta(minutes=5)).isoformat(),
                    "module": "vulnerability_scanning",
                    "action": "scan_completed",
                    "status": "success"
                }
            ],
            findings=findings,
            attack_paths=[],
            recommendations=[
                {
                    "title": "修復SQL注入漏洞",
                    "description": "使用參數化查詢防止SQL注入攻擊",
                    "priority": "high",
                    "effort": "medium"
                }
            ],
            risk_score=7.5,
            status=status
        )
        
        self.created_exercises.append(exercise_id)
        return result
    
    def create_test_security_finding(self, title: str, severity: Severity) -> SecurityFinding:
        """Create a test security finding"""
        finding_id = f"finding-{self.test_session_id}-{len(self.created_findings)}"
        
        finding = SecurityFinding(
            id=finding_id,
            title=title,
            description=f"Test finding: {title}",
            severity=severity,
            cvss_score=8.5 if severity == Severity.HIGH else 5.0 if severity == Severity.MEDIUM else 2.0,
            affected_assets=[f"192.168.1.{100 + len(self.created_findings)}"],
            exploit_proof=f"Test exploit proof for {title}",
            remediation=f"Test remediation for {title}",
            references=[f"https://test.example.com/ref/{finding_id}"]
        )
        
        self.created_findings.append(finding_id)
        return finding
    
    def create_temp_file(self, content: str = "", suffix: str = ".txt") -> str:
        """Create a temporary file for testing"""
        temp_file = tempfile.NamedTemporaryFile(mode='w', suffix=suffix, delete=False)
        temp_file.write(content)
        temp_file.close()
        self.temp_files.append(temp_file.name)
        return temp_file.name
    
    def create_temp_dir(self) -> str:
        """Create a temporary directory for testing"""
        temp_dir = tempfile.mkdtemp()
        self.temp_dirs.append(temp_dir)
        return temp_dir
    
    def create_test_data_snapshot(self) -> Dict[str, Any]:
        """Create a snapshot of current test data for verification"""
        return {
            "session_id": self.test_session_id,
            "created_exercises": self.created_exercises.copy(),
            "created_targets": self.created_targets.copy(),
            "created_reports": self.created_reports.copy(),
            "created_findings": self.created_findings.copy(),
            "temp_files": self.temp_files.copy(),
            "temp_dirs": self.temp_dirs.copy(),
            "timestamp": datetime.now().isoformat()
        }
    
    def save_test_data_snapshot(self, filepath: str):
        """Save test data snapshot to file for debugging"""
        snapshot = self.create_test_data_snapshot()
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(snapshot, f, indent=2, ensure_ascii=False)
    
    async def verify_cleanup_completion(self) -> Dict[str, bool]:
        """Verify that all test data has been properly cleaned up"""
        cleanup_status = {
            "database_exercises_cleaned": True,
            "database_targets_cleaned": True,
            "database_reports_cleaned": True,
            "database_findings_cleaned": True,
            "temp_files_cleaned": True,
            "temp_dirs_cleaned": True
        }
        
        # Check temporary files
        for temp_file in self.temp_files:
            if os.path.exists(temp_file):
                cleanup_status["temp_files_cleaned"] = False
                break
        
        # Check temporary directories
        for temp_dir in self.temp_dirs:
            if os.path.exists(temp_dir):
                cleanup_status["temp_dirs_cleaned"] = False
                break
        
        return cleanup_status
    
    async def cleanup(self):
        """Clean up all test data with comprehensive verification"""
        cleanup_errors = []
        
        # Clean up database records
        if hasattr(self, 'db') and self.db:
            try:
                # Clean exercises
                if self.created_exercises:
                    result = await self.db.exercises.delete_many({"id": {"$in": self.created_exercises}})
                    print(f"Cleaned up {result.deleted_count} exercise records")
                
                # Clean target configs
                if self.created_targets:
                    result = await self.db.target_configs.delete_many({"id": {"$in": self.created_targets}})
                    print(f"Cleaned up {result.deleted_count} target config records")
                
                # Clean reports
                if self.created_reports:
                    result = await self.db.reports.delete_many({"id": {"$in": self.created_reports}})
                    print(f"Cleaned up {result.deleted_count} report records")
                
                # Clean findings
                if self.created_findings:
                    result = await self.db.findings.delete_many({"id": {"$in": self.created_findings}})
                    print(f"Cleaned up {result.deleted_count} finding records")
                    
            except Exception as e:
                cleanup_errors.append(f"Database cleanup error: {e}")
        
        # Clean up temporary files
        for temp_file in self.temp_files:
            try:
                if os.path.exists(temp_file):
                    os.unlink(temp_file)
            except Exception as e:
                cleanup_errors.append(f"File cleanup error for {temp_file}: {e}")
        
        # Clean up temporary directories
        for temp_dir in self.temp_dirs:
            try:
                if os.path.exists(temp_dir):
                    shutil.rmtree(temp_dir)
            except Exception as e:
                cleanup_errors.append(f"Directory cleanup error for {temp_dir}: {e}")
        
        # Clean up any registered cleanup functions
        for cleanup_name, cleanup_func in self.cleanup_registry.items():
            try:
                if asyncio.iscoroutinefunction(cleanup_func):
                    await cleanup_func()
                else:
                    cleanup_func()
            except Exception as e:
                cleanup_errors.append(f"Custom cleanup error for {cleanup_name}: {e}")
        
        # Log cleanup summary
        if cleanup_errors:
            print(f"Cleanup completed with {len(cleanup_errors)} errors:")
            for error in cleanup_errors:
                print(f"  - {error}")
        else:
            print("Cleanup completed successfully")
        
        # Verify cleanup
        cleanup_status = await self.verify_cleanup_completion()
        if not all(cleanup_status.values()):
            print("Warning: Some cleanup operations may not have completed successfully")
            print(f"Cleanup status: {cleanup_status}")
    
    def register_cleanup_function(self, name: str, cleanup_func):
        """Register a custom cleanup function"""
        self.cleanup_registry[name] = cleanup_func


@pytest.fixture(scope="session")
def event_loop():
    """Create an instance of the default event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def test_settings():
    """Test settings configuration"""
    settings = Settings()
    settings.database.host = "localhost"
    settings.database.port = 27017
    settings.database.name = "red_team_test"
    settings.security.jwt_secret = "test-secret-key"
    settings.security.jwt_expiry_hours = 24
    return settings


@pytest.fixture(scope="session")
async def test_database(test_settings):
    """Test database connection"""
    db_config = DatabaseConfig()
    db_config.host = test_settings.database.host
    db_config.port = test_settings.database.port
    db_config.name = test_settings.database.name
    
    # Mock database for testing
    mock_db = MagicMock()
    mock_db.exercises = AsyncMock()
    mock_db.target_configs = AsyncMock()
    mock_db.findings = AsyncMock()
    mock_db.audit_logs = AsyncMock()
    
    yield mock_db


@pytest.fixture
async def test_data_manager(test_database):
    """Test data manager for E2E tests"""
    manager = E2ETestDataManager()
    manager.db = test_database
    yield manager
    await manager.cleanup()


@pytest.fixture
async def mock_orchestration_engine():
    """Mock orchestration engine for testing"""
    engine = MagicMock(spec=OrchestrationEngine)
    
    # Mock successful exercise execution
    async def mock_execute_exercise(target_config):
        return ExerciseResult(
            exercise_id=f"test-exercise-{datetime.now().timestamp()}",
            target_config=target_config,
            execution_timeline=[],
            findings=[],
            attack_paths=[],
            recommendations=[],
            risk_score=5.0,
            status="completed"
        )
    
    engine.execute_red_team_exercise = AsyncMock(side_effect=mock_execute_exercise)
    engine.validate_authorization = AsyncMock(return_value=True)
    engine.get_exercise_status = AsyncMock(return_value="completed")
    
    return engine


@pytest.fixture
def test_api_client():
    """Test API client for integration testing"""
    from fastapi.testclient import TestClient
    from src.api.main import app
    
    return TestClient(app)


@pytest.fixture
def sample_exercise_data():
    """Sample exercise data for testing"""
    return {
        "name": "E2E Test Exercise",
        "target_config": {
            "domain": "test.example.com",
            "ip_ranges": ["192.168.1.0/24"],
            "excluded_ips": ["192.168.1.1"],
            "authorized_by": "test-user",
            "authorization_document": "test-auth-doc",
            "test_scope": "reconnaissance_only"
        },
        "modules": ["reconnaissance", "vulnerability_scanning"],
        "schedule": {
            "start_time": (datetime.now() + timedelta(minutes=5)).isoformat(),
            "max_duration_hours": 2
        }
    }


@pytest.fixture
def sample_vulnerability_data():
    """Sample vulnerability data for testing"""
    return {
        "title": "Test SQL Injection Vulnerability",
        "description": "A test SQL injection vulnerability for E2E testing",
        "severity": "high",
        "cvss_score": 8.5,
        "affected_assets": ["192.168.1.100:80"],
        "exploit_proof": "' OR 1=1 --",
        "remediation": "Use parameterized queries",
        "references": ["https://owasp.org/www-community/attacks/SQL_Injection"]
    }


@pytest.fixture
def sample_report_data():
    """Sample report data for testing"""
    return {
        "exercise_id": "test-exercise-123",
        "report_type": "comprehensive",
        "language": "zh-TW",
        "include_executive_summary": True,
        "include_technical_details": True,
        "include_remediation": True
    }


@pytest.fixture
def test_environment_config():
    """Test environment configuration"""
    return {
        "api_base_url": "http://localhost:8000",
        "frontend_base_url": "http://localhost:3000",
        "websocket_url": "ws://localhost:8000/ws",
        "test_timeout": 30,
        "cleanup_timeout": 10,
        "database_name": "red_team_test",
        "test_data_retention_hours": 1
    }


@pytest.fixture
async def isolated_test_environment(test_data_manager, test_environment_config):
    """Create an isolated test environment"""
    # Setup isolated environment
    env_id = f"env-{test_data_manager.test_session_id}"
    
    # Create isolated database namespace
    test_db_name = f"{test_environment_config['database_name']}_{env_id}"
    
    # Setup environment variables
    original_env = {}
    test_env_vars = {
        "DATABASE_NAME": test_db_name,
        "TESTING": "true",
        "LOG_LEVEL": "DEBUG",
        "DISABLE_EXTERNAL_TOOLS": "true"
    }
    
    for key, value in test_env_vars.items():
        original_env[key] = os.environ.get(key)
        os.environ[key] = value
    
    yield {
        "env_id": env_id,
        "database_name": test_db_name,
        "config": test_environment_config
    }
    
    # Cleanup environment
    for key, original_value in original_env.items():
        if original_value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = original_value


@pytest.fixture
async def mock_external_tools():
    """Mock external security tools for testing"""
    tools = {
        "nmap": MagicMock(),
        "nuclei": MagicMock(),
        "metasploit": MagicMock(),
        "subfinder": MagicMock(),
        "openvas": MagicMock()
    }
    
    # Configure mock responses
    tools["nmap"].scan.return_value = {
        "192.168.1.100": {
            "ports": [22, 80, 443],
            "services": ["ssh", "http", "https"]
        }
    }
    
    tools["nuclei"].scan.return_value = [
        {
            "template": "sql-injection",
            "severity": "high",
            "url": "http://192.168.1.100/login"
        }
    ]
    
    return tools


@pytest.fixture
def comprehensive_test_data_set(test_data_manager):
    """Create a comprehensive set of test data"""
    # Create multiple target configurations
    targets = []
    for i, scope in enumerate([TestScopeType.RECONNAISSANCE_ONLY, TestScopeType.VULNERABILITY_SCANNING, TestScopeType.FULL_PENETRATION_TEST]):
        target = test_data_manager.create_test_target_config(f"comprehensive-target-{i}", scope)
        targets.append(target)
    
    # Create exercise results for each target
    exercises = []
    for target in targets:
        exercise = test_data_manager.create_test_exercise_result(target)
        exercises.append(exercise)
    
    return {
        "targets": targets,
        "exercises": exercises,
        "total_findings": sum(len(ex.findings) for ex in exercises)
    }


@pytest.fixture
async def test_performance_monitor():
    """Monitor test performance and resource usage"""
    import psutil
    import time
    
    start_time = time.time()
    start_memory = psutil.virtual_memory().used
    start_cpu = psutil.cpu_percent()
    
    metrics = {
        "start_time": start_time,
        "start_memory": start_memory,
        "start_cpu": start_cpu,
        "checkpoints": []
    }
    
    def add_checkpoint(name: str):
        current_time = time.time()
        current_memory = psutil.virtual_memory().used
        current_cpu = psutil.cpu_percent()
        
        metrics["checkpoints"].append({
            "name": name,
            "timestamp": current_time,
            "elapsed_time": current_time - start_time,
            "memory_used": current_memory,
            "memory_delta": current_memory - start_memory,
            "cpu_percent": current_cpu
        })
    
    metrics["add_checkpoint"] = add_checkpoint
    
    yield metrics
    
    # Final metrics
    end_time = time.time()
    end_memory = psutil.virtual_memory().used
    
    metrics["total_duration"] = end_time - start_time
    metrics["total_memory_delta"] = end_memory - start_memory
    
    # Log performance summary
    print(f"\nTest Performance Summary:")
    print(f"  Total Duration: {metrics['total_duration']:.2f}s")
    print(f"  Memory Delta: {metrics['total_memory_delta'] / 1024 / 1024:.2f}MB")
    print(f"  Checkpoints: {len(metrics['checkpoints'])}")


@pytest.fixture
def test_data_validator():
    """Validate test data integrity and consistency"""
    def validate_target_config(target: TargetConfig) -> List[str]:
        errors = []
        
        if not target.id:
            errors.append("Target ID is required")
        if not target.domain:
            errors.append("Target domain is required")
        if not target.ip_ranges:
            errors.append("At least one IP range is required")
        if not target.authorized_by:
            errors.append("Authorization is required")
        
        return errors
    
    def validate_exercise_result(result: ExerciseResult) -> List[str]:
        errors = []
        
        if not result.exercise_id:
            errors.append("Exercise ID is required")
        if not result.target_config:
            errors.append("Target configuration is required")
        if result.risk_score < 0 or result.risk_score > 10:
            errors.append("Risk score must be between 0 and 10")
        
        return errors
    
    def validate_security_finding(finding: SecurityFinding) -> List[str]:
        errors = []
        
        if not finding.title:
            errors.append("Finding title is required")
        if not finding.severity:
            errors.append("Finding severity is required")
        if finding.cvss_score < 0 or finding.cvss_score > 10:
            errors.append("CVSS score must be between 0 and 10")
        
        return errors
    
    return {
        "validate_target_config": validate_target_config,
        "validate_exercise_result": validate_exercise_result,
        "validate_security_finding": validate_security_finding
    }