"""
Unit tests for disaster recovery service.
"""
import pytest
import asyncio
import tempfile
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
import json
import yaml

from src.services.backup.disaster_recovery import (
    DisasterRecoveryService, RecoveryPlan, RecoveryExecution, 
    RecoveryStatus, RecoveryType
)
from src.services.backup.backup_service import BackupService, BackupMetadata


@pytest.fixture
def temp_recovery_dir():
    """Create temporary recovery directory."""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def mock_backup_service():
    """Create mock backup service."""
    service = Mock(spec=BackupService)
    
    # Mock backup metadata
    test_backup = BackupMetadata(
        backup_id="test_backup_1",
        timestamp=datetime.now(),
        backup_type="full",
        size_bytes=1024,
        duration_seconds=30.0,
        status="success",
        files=["test_backup.tar.gz"],
        checksum="abc123"
    )
    
    service.list_backups.return_value = [test_backup]
    service.get_backup_info.return_value = test_backup
    service.verify_backup.return_value = asyncio.Future()
    service.verify_backup.return_value.set_result(True)
    service.restore_backup.return_value = asyncio.Future()
    service.restore_backup.return_value.set_result(True)
    
    return service


@pytest.fixture
def recovery_service(mock_backup_service, temp_recovery_dir):
    """Create disaster recovery service instance."""
    with patch('src.services.backup.disaster_recovery.Path') as mock_path:
        # Mock the data directory to use temp directory
        mock_path.return_value = Path(temp_recovery_dir)
        
        service = DisasterRecoveryService(mock_backup_service)
        service.recovery_plans_dir = Path(temp_recovery_dir) / "recovery_plans"
        service.recovery_plans_dir.mkdir(parents=True, exist_ok=True)
        service.executions_file = Path(temp_recovery_dir) / "recovery_executions.json"
        
        return service


class TestDisasterRecoveryService:
    """Test disaster recovery service functionality."""
    
    def test_recovery_service_initialization(self, recovery_service, mock_backup_service):
        """Test recovery service initialization."""
        assert recovery_service.backup_service == mock_backup_service
        assert recovery_service.recovery_plans_dir.exists()
        assert len(recovery_service._executions_cache) == 0
    
    def test_create_full_system_recovery_plan(self, recovery_service):
        """Test creation of full system recovery plan."""
        plan = recovery_service._create_full_system_recovery_plan()
        
        assert plan.plan_id == "full_system_recovery"
        assert plan.name == "完整系統恢復"
        assert plan.recovery_type == RecoveryType.FULL_SYSTEM
        assert len(plan.steps) > 0
        assert len(plan.rollback_steps) > 0
        assert plan.estimated_duration_minutes > 0
        
        # Check that all steps have required fields
        for step in plan.steps:
            assert "step" in step
            assert "name" in step
            assert "action" in step
            assert "description" in step
    
    def test_create_database_recovery_plan(self, recovery_service):
        """Test creation of database recovery plan."""
        plan = recovery_service._create_database_recovery_plan()
        
        assert plan.plan_id == "database_recovery"
        assert plan.recovery_type == RecoveryType.DATABASE_ONLY
        assert len(plan.steps) > 0
        assert any("MongoDB" in step["description"] for step in plan.steps)
        assert any("Redis" in step["description"] for step in plan.steps)
    
    def test_save_and_load_recovery_plan(self, recovery_service):
        """Test saving and loading recovery plans."""
        # Create test plan
        test_plan = RecoveryPlan(
            plan_id="test_plan",
            name="測試計畫",
            description="測試用的恢復計畫",
            recovery_type=RecoveryType.CONFIG_ONLY,
            estimated_duration_minutes=15,
            prerequisites=["測試先決條件"],
            steps=[
                {
                    "step": 1,
                    "name": "測試步驟",
                    "action": "test_action",
                    "description": "測試步驟描述"
                }
            ],
            rollback_steps=[
                {
                    "step": 1,
                    "name": "回滾步驟",
                    "action": "rollback_action",
                    "description": "回滾步驟描述"
                }
            ]
        )
        
        # Save plan
        recovery_service._save_recovery_plan(test_plan)
        
        # Check file was created
        plan_file = recovery_service.recovery_plans_dir / "test_plan.yaml"
        assert plan_file.exists()
        
        # Load plan
        loaded_plan = recovery_service.load_recovery_plan("test_plan")
        
        assert loaded_plan is not None
        assert loaded_plan.plan_id == test_plan.plan_id
        assert loaded_plan.name == test_plan.name
        assert loaded_plan.recovery_type == test_plan.recovery_type
        assert len(loaded_plan.steps) == len(test_plan.steps)
        assert len(loaded_plan.rollback_steps) == len(test_plan.rollback_steps)
    
    def test_list_recovery_plans(self, recovery_service):
        """Test listing recovery plans."""
        # Should have default plans
        plans = recovery_service.list_recovery_plans()
        
        assert len(plans) >= 4  # At least the 4 default plans
        
        plan_ids = [plan.plan_id for plan in plans]
        assert "full_system_recovery" in plan_ids
        assert "database_recovery" in plan_ids
        assert "config_recovery" in plan_ids
        assert "application_data_recovery" in plan_ids
    
    @patch('src.services.backup.disaster_recovery.db_manager')
    async def test_execute_recovery_success(self, mock_db_manager, recovery_service):
        """Test successful recovery execution."""
        # Mock database health check
        mock_db_manager.health_check.return_value = {
            "mongodb": {"status": "healthy"},
            "redis": {"status": "healthy"}
        }
        
        # Mock subprocess calls
        with patch('subprocess.run') as mock_run:
            mock_run.return_value = Mock(returncode=0, stderr="", stdout="")
            
            execution = await recovery_service.execute_recovery(
                "database_recovery", 
                "test_backup_1"
            )
            
            assert isinstance(execution, RecoveryExecution)
            assert execution.plan_id == "database_recovery"
            assert execution.backup_id == "test_backup_1"
            assert execution.status in [RecoveryStatus.SUCCESS, RecoveryStatus.IN_PROGRESS]
            assert execution.start_time is not None
            assert len(execution.logs) > 0
    
    async def test_execute_recovery_plan_not_found(self, recovery_service):
        """Test recovery execution with non-existent plan."""
        with pytest.raises(ValueError, match="Recovery plan not found"):
            await recovery_service.execute_recovery("non_existent_plan")
    
    @patch('src.services.backup.disaster_recovery.db_manager')
    async def test_verify_backup_step(self, mock_db_manager, recovery_service):
        """Test verify backup recovery step."""
        result = await recovery_service._verify_backup_step("test_backup_1")
        assert result is True
        
        # Test with no backup ID
        result = await recovery_service._verify_backup_step(None)
        assert result is False
    
    @patch('subprocess.run')
    async def test_stop_services_step(self, mock_run, recovery_service):
        """Test stop services recovery step."""
        mock_run.return_value = Mock(returncode=0, stderr="", stdout="")
        
        result = await recovery_service._stop_services_step()
        assert result is True
        
        mock_run.assert_called_once()
        call_args = mock_run.call_args[0][0]
        assert "docker-compose" in call_args
        assert "down" in call_args
    
    @patch('subprocess.run')
    async def test_start_services_step(self, mock_run, recovery_service):
        """Test start services recovery step."""
        mock_run.return_value = Mock(returncode=0, stderr="", stdout="")
        
        with patch('asyncio.sleep'):  # Mock sleep to speed up test
            result = await recovery_service._start_services_step()
            assert result is True
        
        mock_run.assert_called_once()
        call_args = mock_run.call_args[0][0]
        assert "docker-compose" in call_args
        assert "up" in call_args
        assert "-d" in call_args
    
    @patch('src.services.backup.disaster_recovery.db_manager')
    async def test_verify_system_step(self, mock_db_manager, recovery_service):
        """Test system verification step."""
        # Mock healthy system
        mock_db_manager.health_check.return_value = {
            "mongodb": {"status": "healthy"},
            "redis": {"status": "healthy"}
        }
        
        result = await recovery_service._verify_system_step()
        assert result is True
        
        # Mock unhealthy system
        mock_db_manager.health_check.return_value = {
            "mongodb": {"status": "unhealthy"},
            "redis": {"status": "healthy"}
        }
        
        result = await recovery_service._verify_system_step()
        assert result is False
    
    @patch('src.services.backup.disaster_recovery.db_manager')
    async def test_verify_data_integrity_step(self, mock_db_manager, recovery_service):
        """Test data integrity verification step."""
        # Mock MongoDB session
        mock_db = AsyncMock()
        mock_db.list_collection_names.return_value = ["exercises", "findings", "target_configs"]
        mock_db.__getitem__.return_value.count_documents.return_value = 10
        
        mock_db_manager.get_mongodb_session.return_value.__aenter__.return_value = mock_db
        
        result = await recovery_service._verify_data_integrity_step()
        assert result is True
        
        # Test with no collections
        mock_db.list_collection_names.return_value = []
        
        result = await recovery_service._verify_data_integrity_step()
        assert result is False
    
    async def test_rollback_recovery(self, recovery_service):
        """Test recovery rollback."""
        # Create test execution
        execution = RecoveryExecution(
            execution_id="test_execution",
            plan_id="database_recovery",
            backup_id="test_backup_1",
            start_time=datetime.now(),
            end_time=None,
            status=RecoveryStatus.FAILED,
            current_step=2,
            total_steps=5,
            error_message="Test failure",
            logs=["Step 1 completed", "Step 2 failed"],
            rollback_executed=False
        )
        
        recovery_service._executions_cache.append(execution)
        
        with patch.object(recovery_service, '_execute_rollback_step') as mock_rollback:
            mock_rollback.return_value = True
            
            result = await recovery_service.rollback_recovery("test_execution")
            assert result is True
            assert execution.rollback_executed is True
            assert "Rollback completed" in execution.logs
    
    async def test_rollback_recovery_not_found(self, recovery_service):
        """Test rollback with non-existent execution."""
        result = await recovery_service.rollback_recovery("non_existent")
        assert result is False
    
    async def test_rollback_recovery_already_executed(self, recovery_service):
        """Test rollback when already executed."""
        execution = RecoveryExecution(
            execution_id="test_execution",
            plan_id="database_recovery",
            backup_id="test_backup_1",
            start_time=datetime.now(),
            end_time=None,
            status=RecoveryStatus.FAILED,
            current_step=2,
            total_steps=5,
            error_message="Test failure",
            logs=[],
            rollback_executed=True  # Already executed
        )
        
        recovery_service._executions_cache.append(execution)
        
        result = await recovery_service.rollback_recovery("test_execution")
        assert result is False
    
    def test_get_recovery_status(self, recovery_service):
        """Test getting recovery execution status."""
        # Create test execution
        execution = RecoveryExecution(
            execution_id="test_execution",
            plan_id="database_recovery",
            backup_id="test_backup_1",
            start_time=datetime.now(),
            end_time=None,
            status=RecoveryStatus.IN_PROGRESS,
            current_step=2,
            total_steps=5,
            error_message=None,
            logs=["Step 1 completed", "Step 2 in progress"]
        )
        
        recovery_service._executions_cache.append(execution)
        
        status = recovery_service.get_recovery_status("test_execution")
        assert status == execution
        
        # Test non-existent execution
        status = recovery_service.get_recovery_status("non_existent")
        assert status is None
    
    def test_list_recovery_executions(self, recovery_service):
        """Test listing recovery executions."""
        # Create test executions
        execution1 = RecoveryExecution(
            execution_id="execution_1",
            plan_id="database_recovery",
            backup_id="backup_1",
            start_time=datetime.now() - timedelta(hours=2),
            end_time=datetime.now() - timedelta(hours=1),
            status=RecoveryStatus.SUCCESS,
            current_step=5,
            total_steps=5,
            error_message=None,
            logs=["Completed successfully"]
        )
        
        execution2 = RecoveryExecution(
            execution_id="execution_2",
            plan_id="full_system_recovery",
            backup_id="backup_2",
            start_time=datetime.now() - timedelta(minutes=30),
            end_time=None,
            status=RecoveryStatus.IN_PROGRESS,
            current_step=3,
            total_steps=7,
            error_message=None,
            logs=["Step 1 completed", "Step 2 completed", "Step 3 in progress"]
        )
        
        recovery_service._executions_cache.extend([execution1, execution2])
        
        executions = recovery_service.list_recovery_executions()
        
        assert len(executions) == 2
        # Should be sorted by start time, most recent first
        assert executions[0].execution_id == "execution_2"
        assert executions[1].execution_id == "execution_1"
    
    @patch('src.services.backup.disaster_recovery.db_manager')
    async def test_test_recovery_plan(self, mock_db_manager, recovery_service):
        """Test recovery plan testing."""
        # Mock database health check
        mock_db_manager.health_check.return_value = {
            "mongodb": {"status": "healthy"}
        }
        
        # Mock disk usage check
        with patch('shutil.disk_usage') as mock_disk:
            mock_disk.return_value = (1000000000, 500000000, 2000000000)  # 2GB free
            
            result = await recovery_service.test_recovery_plan("database_recovery")
            
            assert result["status"] in ["success", "warning", "error"]
            assert "plan_id" in result
            assert "plan_name" in result
            assert "prerequisites_check" in result
            assert "steps_validation" in result
            assert "estimated_duration" in result
    
    async def test_test_recovery_plan_not_found(self, recovery_service):
        """Test testing non-existent recovery plan."""
        result = await recovery_service.test_recovery_plan("non_existent_plan")
        
        assert result["status"] == "error"
        assert "not found" in result["message"]
    
    @patch('src.services.backup.disaster_recovery.db_manager')
    async def test_check_prerequisite_backup_available(self, mock_db_manager, recovery_service):
        """Test prerequisite checking for backup availability."""
        result = await recovery_service._check_prerequisite("備份檔案可用且完整")
        assert result is True  # Mock backup service has backups
    
    @patch('src.services.backup.disaster_recovery.db_manager')
    async def test_check_prerequisite_database_service(self, mock_db_manager, recovery_service):
        """Test prerequisite checking for database service."""
        # Mock healthy database
        mock_db_manager.health_check.return_value = {
            "mongodb": {"status": "healthy"}
        }
        
        result = await recovery_service._check_prerequisite("資料庫服務正在運行")
        assert result is True
        
        # Mock unhealthy database
        mock_db_manager.health_check.return_value = {
            "mongodb": {"status": "unhealthy"}
        }
        
        result = await recovery_service._check_prerequisite("資料庫服務正在運行")
        assert result is False
    
    @patch('shutil.disk_usage')
    async def test_check_prerequisite_disk_space(self, mock_disk, recovery_service):
        """Test prerequisite checking for disk space."""
        # Mock sufficient disk space (2GB free)
        mock_disk.return_value = (1000000000, 500000000, 2000000000)
        
        result = await recovery_service._check_prerequisite("足夠的磁碟空間")
        assert result is True
        
        # Mock insufficient disk space (500MB free)
        mock_disk.return_value = (1000000000, 500000000, 500000000)
        
        result = await recovery_service._check_prerequisite("足夠的磁碟空間")
        assert result is False
    
    def test_validate_recovery_step(self, recovery_service):
        """Test recovery step validation."""
        # Test valid step
        valid_step = {
            "step": 1,
            "name": "驗證備份",
            "action": "verify_backup",
            "description": "檢查備份完整性"
        }
        
        result = recovery_service._validate_recovery_step(valid_step)
        assert result is True
        
        # Test invalid step
        invalid_step = {
            "step": 1,
            "name": "無效步驟",
            "action": "unknown_action",
            "description": "未知操作"
        }
        
        result = recovery_service._validate_recovery_step(invalid_step)
        assert result is False


@pytest.mark.asyncio
class TestDisasterRecoveryIntegration:
    """Integration tests for disaster recovery service."""
    
    async def test_execution_persistence(self, recovery_service):
        """Test that recovery executions are properly saved and loaded."""
        # Create test execution
        execution = RecoveryExecution(
            execution_id="persistence_test",
            plan_id="database_recovery",
            backup_id="test_backup",
            start_time=datetime.now(),
            end_time=None,
            status=RecoveryStatus.IN_PROGRESS,
            current_step=1,
            total_steps=3,
            error_message=None,
            logs=["Started recovery"]
        )
        
        recovery_service._executions_cache.append(execution)
        recovery_service._save_executions()
        
        # Create new service instance to test loading
        new_service = DisasterRecoveryService(recovery_service.backup_service)
        new_service.executions_file = recovery_service.executions_file
        new_service._load_executions()
        
        # Check that execution was loaded
        loaded_executions = new_service.list_recovery_executions()
        assert len(loaded_executions) >= 1
        
        # Find our test execution
        found_execution = None
        for exec_item in loaded_executions:
            if exec_item.execution_id == "persistence_test":
                found_execution = exec_item
                break
        
        assert found_execution is not None
        assert found_execution.plan_id == "database_recovery"
        assert found_execution.status == RecoveryStatus.IN_PROGRESS
        assert found_execution.current_step == 1
        assert found_execution.total_steps == 3