"""
回滾管理器測試
"""

import pytest
import asyncio
import tempfile
import shutil
import json
import os
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock

from src.services.backup.rollback_manager import (
    RollbackManager, RollbackPoint, RollbackOperation, RollbackValidationResult,
    RollbackStatus, RollbackType
)
from src.services.backup.config_backup_service import ConfigBackupService, ConfigBackupResult


@pytest.fixture
def temp_workspace():
    """建立臨時工作空間"""
    temp_dir = tempfile.mkdtemp()
    original_cwd = os.getcwd()
    os.chdir(temp_dir)
    
    # 建立測試檔案結構
    test_files = {
        "docker-compose.yml": "version: '3.8'\nservices:\n  test: {}\n",
        ".env": "TEST_VAR=test_value\n",
        "config/test.yml": "test: configuration\n"
    }
    
    for file_path, content in test_files.items():
        path_obj = Path(file_path)
        path_obj.parent.mkdir(parents=True, exist_ok=True)
        path_obj.write_text(content)
    
    yield temp_dir
    
    os.chdir(original_cwd)
    shutil.rmtree(temp_dir)


@pytest.fixture
def mock_backup_service():
    """模擬備份服務"""
    service = Mock(spec=ConfigBackupService)
    
    # 模擬成功的備份結果
    backup_result = ConfigBackupResult(
        backup_id="test_backup_123",
        timestamp=datetime.now(),
        backup_path="/tmp/test_backup.tar.gz",
        items_count=5,
        total_size_bytes=1024,
        duration_seconds=10.0,
        success=True,
        items=[]
    )
    
    service.create_config_backup = AsyncMock(return_value=backup_result)
    service._load_backup_metadata = AsyncMock(return_value={
        "backup_id": "test_backup_123",
        "backup_path": "/tmp/test_backup.tar.gz",
        "success": True
    })
    service.validate_config_backup = AsyncMock(return_value=Mock(
        success=True,
        errors=[],
        warnings=[]
    ))
    service.restore_config_backup = AsyncMock(return_value=Mock(
        success=True,
        restored_items=5,
        failed_items=0,
        error_message=None
    ))
    service.delete_config_backup = AsyncMock(return_value=True)
    
    return service


@pytest.fixture
def rollback_manager(mock_backup_service, temp_workspace):
    """建立回滾管理器實例"""
    manager = RollbackManager(mock_backup_service)
    # 清空初始載入的回滾點
    manager.rollback_points = []
    manager.rollback_operations = []
    return manager


class TestRollbackManager:
    """回滾管理器測試"""
    
    def test_initialization(self, rollback_manager):
        """測試初始化"""
        assert rollback_manager.backup_service is not None
        assert rollback_manager.rollback_dir.exists()
        assert isinstance(rollback_manager.rollback_points, list)
        assert isinstance(rollback_manager.rollback_operations, list)
    
    async def test_create_rollback_point_success(self, rollback_manager):
        """測試成功建立回滾點"""
        with patch.object(rollback_manager, '_collect_system_state') as mock_collect, \
             patch.object(rollback_manager, '_identify_affected_components') as mock_identify, \
             patch.object(rollback_manager, '_save_rollback_point') as mock_save:
            
            mock_collect.return_value = {"test": "state"}
            mock_identify.return_value = ["docker-compose", "config"]
            mock_save.return_value = None
            
            rollback_point = await rollback_manager.create_rollback_point(
                description="測試回滾點",
                rollback_type=RollbackType.CONFIGURATION,
                created_by="test_user"
            )
            
            assert rollback_point.rollback_id.startswith("rollback_")
            assert rollback_point.description == "測試回滾點"
            assert rollback_point.rollback_type == RollbackType.CONFIGURATION
            assert rollback_point.created_by == "test_user"
            assert rollback_point.backup_id == "test_backup_123"
            assert rollback_point.system_state == {"test": "state"}
            assert rollback_point.affected_components == ["docker-compose", "config"]
            
            # 檢查是否已加入到回滾點列表
            assert rollback_point in rollback_manager.rollback_points
    
    async def test_create_rollback_point_backup_failure(self, rollback_manager):
        """測試備份失敗時的回滾點建立"""
        # 模擬備份失敗
        rollback_manager.backup_service.create_config_backup.return_value = ConfigBackupResult(
            backup_id="",
            timestamp=datetime.now(),
            backup_path="",
            items_count=0,
            total_size_bytes=0,
            duration_seconds=0.0,
            success=False,
            items=[],
            error_message="備份失敗"
        )
        
        with pytest.raises(Exception, match="建立備份失敗"):
            await rollback_manager.create_rollback_point("失敗測試")
    
    @patch('psutil.process_iter')
    async def test_collect_system_state(self, mock_process_iter, rollback_manager):
        """測試收集系統狀態"""
        # 模擬進程
        mock_proc = Mock()
        mock_proc.info = {
            'pid': 1234,
            'name': 'python',
            'cmdline': ['python', 'app.py'],
            'status': 'running'
        }
        mock_process_iter.return_value = [mock_proc]
        
        with patch('subprocess.run') as mock_run:
            # 模擬docker命令
            mock_run.return_value = Mock(
                returncode=0,
                stdout='{"Names": "test_container", "Status": "Up"}\n'
            )
            
            state = await rollback_manager._collect_system_state()
            
            assert "timestamp" in state
            assert "working_directory" in state
            assert "environment_variables" in state
            assert "running_processes" in state
            assert "docker_containers" in state
    
    async def test_identify_affected_components(self, rollback_manager):
        """測試識別受影響的組件"""
        # 配置回滾
        components = await rollback_manager._identify_affected_components(RollbackType.CONFIGURATION)
        expected_config_components = [
            "docker-compose", "environment-variables", "application-config",
            "monitoring-config", "network-config"
        ]
        assert components == expected_config_components
        
        # 全系統回滾
        components = await rollback_manager._identify_affected_components(RollbackType.FULL_SYSTEM)
        assert len(components) > len(expected_config_components)
        assert "database-config" in components
        assert "security-config" in components
    
    async def test_save_and_load_rollback_point(self, rollback_manager, temp_workspace):
        """測試儲存和載入回滾點"""
        rollback_point = RollbackPoint(
            rollback_id="test_rollback_123",
            timestamp=datetime.now(),
            description="測試儲存",
            rollback_type=RollbackType.CONFIGURATION,
            backup_id="backup_123",
            created_by="test",
            system_state={"test": "data"},
            affected_components=["test"]
        )
        
        # 儲存回滾點
        await rollback_manager._save_rollback_point(rollback_point)
        
        # 檢查檔案是否建立
        rollback_file = rollback_manager.rollback_dir / "test_rollback_123.json"
        assert rollback_file.exists()
        
        # 檢查檔案內容
        with open(rollback_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        assert data["rollback_id"] == "test_rollback_123"
        assert data["description"] == "測試儲存"
        assert data["rollback_type"] == "configuration"
    
    async def test_validate_rollback_success(self, rollback_manager):
        """測試成功驗證回滾"""
        # 建立測試回滾點
        rollback_point = RollbackPoint(
            rollback_id="test_rollback_123",
            timestamp=datetime.now(),
            description="驗證測試",
            rollback_type=RollbackType.CONFIGURATION,
            backup_id="test_backup_123",
            created_by="test",
            system_state={"test": "state"},
            affected_components=["docker-compose"]
        )
        rollback_manager.rollback_points.append(rollback_point)
        
        with patch.object(rollback_manager, '_collect_system_state') as mock_collect, \
             patch.object(rollback_manager, '_compare_system_states') as mock_compare, \
             patch('os.path.exists') as mock_exists:
            
            mock_collect.return_value = {"test": "current_state"}
            mock_compare.return_value = {"significant_changes": False}
            mock_exists.return_value = True
            
            validation = await rollback_manager.validate_rollback("test_rollback_123")
            
            assert validation.is_valid
            assert validation.can_rollback
            assert len(validation.validation_errors) == 0
            assert validation.rollback_point_id == "test_rollback_123"
    
    async def test_validate_rollback_missing_backup(self, rollback_manager):
        """測試驗證遺失備份的回滾"""
        rollback_point = RollbackPoint(
            rollback_id="test_rollback_123",
            timestamp=datetime.now(),
            description="遺失備份測試",
            rollback_type=RollbackType.CONFIGURATION,
            backup_id="missing_backup",
            created_by="test",
            system_state={},
            affected_components=[]
        )
        rollback_manager.rollback_points.append(rollback_point)
        
        # 模擬找不到備份
        rollback_manager.backup_service._load_backup_metadata.return_value = None
        
        validation = await rollback_manager.validate_rollback("test_rollback_123")
        
        assert not validation.is_valid
        assert not validation.can_rollback
        assert len(validation.validation_errors) > 0
        assert "備份不存在" in validation.validation_errors[0]
    
    def test_compare_system_states(self, rollback_manager):
        """測試系統狀態比較"""
        old_state = {
            "running_processes": [{"name": "python"}, {"name": "docker"}],
            "docker_containers": [{"Names": "container1"}],
            "file_permissions": {"test.txt": "644"},
            "environment_variables": {"PATH": "/usr/bin", "TEST": "old"}
        }
        
        new_state = {
            "running_processes": [{"name": "python"}, {"name": "nginx"}],  # docker -> nginx
            "docker_containers": [{"Names": "container2"}],  # container1 -> container2
            "file_permissions": {"test.txt": "755"},  # 644 -> 755
            "environment_variables": {"PATH": "/usr/bin", "TEST": "new"}  # old -> new
        }
        
        changes = rollback_manager._compare_system_states(old_state, new_state)
        
        assert changes["significant_changes"]
        assert "docker" in changes["changed_processes"]
        assert "nginx" in changes["changed_processes"]
        assert "container1" in changes["changed_containers"]
        assert "container2" in changes["changed_containers"]
        assert len(changes["changed_permissions"]) > 0
        assert len(changes["changed_environment"]) > 0
    
    def test_estimate_rollback_duration(self, rollback_manager):
        """測試回滾時間估算"""
        rollback_point = RollbackPoint(
            rollback_id="test",
            timestamp=datetime.now(),
            description="時間測試",
            rollback_type=RollbackType.CONFIGURATION,
            backup_id="test",
            created_by="test",
            system_state={},
            affected_components=[]
        )
        
        # 無變化的情況
        state_changes = {"significant_changes": False, "changed_containers": []}
        duration = rollback_manager._estimate_rollback_duration(rollback_point, state_changes)
        assert duration >= 5.0  # 基礎時間
        
        # 有重大變化的情況
        state_changes = {
            "significant_changes": True,
            "changed_containers": ["container1", "container2"]
        }
        duration_with_changes = rollback_manager._estimate_rollback_duration(rollback_point, state_changes)
        assert duration_with_changes > duration
    
    def test_identify_affected_services(self, rollback_manager):
        """測試識別受影響的服務"""
        rollback_point = RollbackPoint(
            rollback_id="test",
            timestamp=datetime.now(),
            description="服務測試",
            rollback_type=RollbackType.CONFIGURATION,
            backup_id="test",
            created_by="test",
            system_state={},
            affected_components=["docker-compose", "network-config"]
        )
        
        services = rollback_manager._identify_affected_services(rollback_point)
        
        assert "api" in services
        assert "mongodb" in services
        assert "network-service" in services
    
    def test_requires_downtime(self, rollback_manager):
        """測試停機需求判斷"""
        # 全系統回滾需要停機
        full_rollback = RollbackPoint(
            rollback_id="test",
            timestamp=datetime.now(),
            description="全系統測試",
            rollback_type=RollbackType.FULL_SYSTEM,
            backup_id="test",
            created_by="test",
            system_state={},
            affected_components=[]
        )
        
        assert rollback_manager._requires_downtime(full_rollback, {})
        
        # 有容器變化需要停機
        config_rollback = RollbackPoint(
            rollback_id="test",
            timestamp=datetime.now(),
            description="配置測試",
            rollback_type=RollbackType.CONFIGURATION,
            backup_id="test",
            created_by="test",
            system_state={},
            affected_components=[]
        )
        
        state_changes = {"changed_containers": ["container1"]}
        assert rollback_manager._requires_downtime(config_rollback, state_changes)
        
        # 無重大變化不需要停機
        state_changes = {"significant_changes": False, "changed_containers": []}
        assert not rollback_manager._requires_downtime(config_rollback, state_changes)
    
    async def test_execute_rollback_success(self, rollback_manager):
        """測試成功執行回滾"""
        # 建立測試回滾點
        rollback_point = RollbackPoint(
            rollback_id="test_rollback_123",
            timestamp=datetime.now(),
            description="執行測試",
            rollback_type=RollbackType.CONFIGURATION,
            backup_id="test_backup_123",
            created_by="test",
            system_state={},
            affected_components=[]
        )
        rollback_manager.rollback_points.append(rollback_point)
        
        with patch.object(rollback_manager, 'validate_rollback') as mock_validate, \
             patch.object(rollback_manager, '_stop_services_for_rollback') as mock_stop, \
             patch.object(rollback_manager, '_restart_services_after_rollback') as mock_restart, \
             patch.object(rollback_manager, '_verify_rollback_success') as mock_verify:
            
            # 模擬驗證成功
            mock_validate.return_value = Mock(can_rollback=True, validation_errors=[])
            mock_stop.return_value = None
            mock_restart.return_value = None
            mock_verify.return_value = True
            
            operation = await rollback_manager.execute_rollback("test_rollback_123")
            
            assert operation.status == RollbackStatus.COMPLETED
            assert operation.rollback_point_id == "test_rollback_123"
            assert operation.progress_percentage == 100.0
            assert operation.completed_steps == operation.total_steps
            assert operation.error_message is None
            assert len(operation.rollback_log) > 0
    
    async def test_execute_rollback_validation_failure(self, rollback_manager):
        """測試驗證失敗的回滾執行"""
        rollback_point = RollbackPoint(
            rollback_id="test_rollback_123",
            timestamp=datetime.now(),
            description="驗證失敗測試",
            rollback_type=RollbackType.CONFIGURATION,
            backup_id="test_backup_123",
            created_by="test",
            system_state={},
            affected_components=[]
        )
        rollback_manager.rollback_points.append(rollback_point)
        
        with patch.object(rollback_manager, 'validate_rollback') as mock_validate:
            # 模擬驗證失敗
            mock_validate.return_value = Mock(
                can_rollback=False,
                validation_errors=["備份檔案損毀"]
            )
            
            operation = await rollback_manager.execute_rollback("test_rollback_123")
            
            assert operation.status == RollbackStatus.FAILED
            assert operation.error_message is not None
            assert "備份檔案損毀" in operation.error_message
    
    async def test_execute_rollback_with_force(self, rollback_manager):
        """測試強制執行回滾"""
        rollback_point = RollbackPoint(
            rollback_id="test_rollback_123",
            timestamp=datetime.now(),
            description="強制執行測試",
            rollback_type=RollbackType.CONFIGURATION,
            backup_id="test_backup_123",
            created_by="test",
            system_state={},
            affected_components=[]
        )
        rollback_manager.rollback_points.append(rollback_point)
        
        with patch.object(rollback_manager, '_stop_services_for_rollback') as mock_stop, \
             patch.object(rollback_manager, '_restart_services_after_rollback') as mock_restart, \
             patch.object(rollback_manager, '_verify_rollback_success') as mock_verify:
            
            mock_stop.return_value = None
            mock_restart.return_value = None
            mock_verify.return_value = True
            
            # 強制執行，跳過驗證
            operation = await rollback_manager.execute_rollback("test_rollback_123", force=True)
            
            assert operation.status == RollbackStatus.COMPLETED
            # 驗證步驟應該被跳過，但其他步驟正常執行
            assert operation.completed_steps == operation.total_steps
    
    @patch('subprocess.run')
    async def test_stop_services_for_rollback(self, mock_run, rollback_manager):
        """測試為回滾停止服務"""
        mock_run.return_value = Mock(returncode=0, stderr="")
        
        operation = RollbackOperation(
            operation_id="test_op",
            rollback_point_id="test_rollback",
            timestamp=datetime.now(),
            status=RollbackStatus.IN_PROGRESS,
            progress_percentage=0.0,
            current_step="停止服務",
            total_steps=6,
            completed_steps=0,
            duration_seconds=0.0,
            rollback_log=[]
        )
        
        await rollback_manager._stop_services_for_rollback("test_rollback", operation)
        
        mock_run.assert_called_once()
        call_args = mock_run.call_args[0][0]
        assert "docker-compose" in call_args
        assert "down" in call_args
        
        assert len(operation.rollback_log) > 0
        assert any("停止Docker Compose服務" in log for log in operation.rollback_log)
    
    @patch('subprocess.run')
    async def test_restart_services_after_rollback(self, mock_run, rollback_manager):
        """測試回滾後重啟服務"""
        mock_run.return_value = Mock(returncode=0, stderr="")
        
        operation = RollbackOperation(
            operation_id="test_op",
            rollback_point_id="test_rollback",
            timestamp=datetime.now(),
            status=RollbackStatus.IN_PROGRESS,
            progress_percentage=0.0,
            current_step="重啟服務",
            total_steps=6,
            completed_steps=0,
            duration_seconds=0.0,
            rollback_log=[]
        )
        
        with patch('asyncio.sleep'):  # 跳過等待時間
            await rollback_manager._restart_services_after_rollback("test_rollback", operation)
        
        mock_run.assert_called_once()
        call_args = mock_run.call_args[0][0]
        assert "docker-compose" in call_args
        assert "up" in call_args
        assert "-d" in call_args
        
        assert len(operation.rollback_log) > 0
        assert any("重啟Docker Compose服務" in log for log in operation.rollback_log)
    
    @patch('subprocess.run')
    async def test_verify_rollback_success(self, mock_run, rollback_manager):
        """測試驗證回滾成功"""
        # 模擬有服務在運行
        mock_run.return_value = Mock(returncode=0, stdout="service1    Up    0.0.0.0:8000->8000/tcp")
        
        operation = RollbackOperation(
            operation_id="test_op",
            rollback_point_id="test_rollback",
            timestamp=datetime.now(),
            status=RollbackStatus.IN_PROGRESS,
            progress_percentage=0.0,
            current_step="驗證",
            total_steps=6,
            completed_steps=0,
            duration_seconds=0.0,
            rollback_log=[]
        )
        
        result = await rollback_manager._verify_rollback_success("test_rollback", operation)
        
        assert result is True
        mock_run.assert_called_once()
        call_args = mock_run.call_args[0][0]
        assert "docker-compose" in call_args
        assert "ps" in call_args
    
    def test_list_rollback_points(self, rollback_manager):
        """測試列出回滾點"""
        # 建立測試回滾點
        points = []
        for i in range(3):
            point = RollbackPoint(
                rollback_id=f"rollback_{i}",
                timestamp=datetime.now() - timedelta(hours=i),
                description=f"測試回滾點 {i}",
                rollback_type=RollbackType.CONFIGURATION,
                backup_id=f"backup_{i}",
                created_by="test",
                system_state={},
                affected_components=[]
            )
            points.append(point)
        
        rollback_manager.rollback_points = points
        
        # 測試列出所有回滾點
        all_points = rollback_manager.list_rollback_points()
        assert len(all_points) == 3
        
        # 應該按時間排序（最新的在前）
        assert all_points[0].rollback_id == "rollback_0"
        assert all_points[1].rollback_id == "rollback_1"
        assert all_points[2].rollback_id == "rollback_2"
        
        # 測試限制數量
        limited_points = rollback_manager.list_rollback_points(limit=2)
        assert len(limited_points) == 2
    
    def test_get_rollback_point(self, rollback_manager):
        """測試取得回滾點詳情"""
        point = RollbackPoint(
            rollback_id="test_rollback_123",
            timestamp=datetime.now(),
            description="測試回滾點",
            rollback_type=RollbackType.CONFIGURATION,
            backup_id="backup_123",
            created_by="test",
            system_state={},
            affected_components=[]
        )
        rollback_manager.rollback_points.append(point)
        
        # 測試存在的回滾點
        found_point = rollback_manager.get_rollback_point("test_rollback_123")
        assert found_point == point
        
        # 測試不存在的回滾點
        not_found = rollback_manager.get_rollback_point("nonexistent")
        assert not_found is None
    
    def test_list_rollback_operations(self, rollback_manager):
        """測試列出回滾操作"""
        operations = []
        for i in range(3):
            operation = RollbackOperation(
                operation_id=f"operation_{i}",
                rollback_point_id=f"rollback_{i}",
                timestamp=datetime.now() - timedelta(minutes=i),
                status=RollbackStatus.COMPLETED,
                progress_percentage=100.0,
                current_step="完成",
                total_steps=6,
                completed_steps=6,
                duration_seconds=30.0
            )
            operations.append(operation)
        
        rollback_manager.rollback_operations = operations
        
        # 測試列出所有操作
        all_operations = rollback_manager.list_rollback_operations()
        assert len(all_operations) == 3
        
        # 應該按時間排序（最新的在前）
        assert all_operations[0].operation_id == "operation_0"
        
        # 測試限制數量
        limited_operations = rollback_manager.list_rollback_operations(limit=1)
        assert len(limited_operations) == 1
    
    async def test_delete_rollback_point(self, rollback_manager, temp_workspace):
        """測試刪除回滾點"""
        # 建立測試回滾點
        point = RollbackPoint(
            rollback_id="test_rollback_123",
            timestamp=datetime.now(),
            description="刪除測試",
            rollback_type=RollbackType.CONFIGURATION,
            backup_id="backup_123",
            created_by="test",
            system_state={},
            affected_components=[],
            pre_rollback_backup_id="pre_backup_123"
        )
        rollback_manager.rollback_points.append(point)
        
        # 建立回滾點檔案
        rollback_file = rollback_manager.rollback_dir / "test_rollback_123.json"
        rollback_file.write_text("{}")
        
        success = await rollback_manager.delete_rollback_point("test_rollback_123")
        
        assert success
        assert not rollback_file.exists()
        assert point not in rollback_manager.rollback_points
        
        # 檢查是否嘗試刪除關聯的備份
        rollback_manager.backup_service.delete_config_backup.assert_any_call("backup_123")
        rollback_manager.backup_service.delete_config_backup.assert_any_call("pre_backup_123")
    
    async def test_cleanup_old_rollback_points(self, rollback_manager):
        """測試清理過期回滾點"""
        # 建立新舊回滾點
        recent_point = RollbackPoint(
            rollback_id="recent_rollback",
            timestamp=datetime.now() - timedelta(days=1),
            description="最近回滾點",
            rollback_type=RollbackType.CONFIGURATION,
            backup_id="recent_backup",
            created_by="test",
            system_state={},
            affected_components=[]
        )
        
        old_point = RollbackPoint(
            rollback_id="old_rollback",
            timestamp=datetime.now() - timedelta(days=40),
            description="過期回滾點",
            rollback_type=RollbackType.CONFIGURATION,
            backup_id="old_backup",
            created_by="test",
            system_state={},
            affected_components=[]
        )
        
        rollback_manager.rollback_points = [recent_point, old_point]
        
        with patch.object(rollback_manager, 'delete_rollback_point') as mock_delete:
            mock_delete.return_value = True
            
            deleted_count = await rollback_manager.cleanup_old_rollback_points(retention_days=30)
            
            assert deleted_count == 1
            mock_delete.assert_called_once_with("old_rollback")


@pytest.mark.asyncio
class TestRollbackManagerIntegration:
    """回滾管理器整合測試"""
    
    async def test_full_rollback_cycle(self, rollback_manager, temp_workspace):
        """測試完整的回滾週期"""
        with patch.object(rollback_manager, '_collect_system_state') as mock_collect, \
             patch.object(rollback_manager, '_stop_services_for_rollback') as mock_stop, \
             patch.object(rollback_manager, '_restart_services_after_rollback') as mock_restart, \
             patch.object(rollback_manager, '_verify_rollback_success') as mock_verify:
            
            mock_collect.return_value = {"test": "state"}
            mock_stop.return_value = None
            mock_restart.return_value = None
            mock_verify.return_value = True
            
            # 1. 建立回滾點
            rollback_point = await rollback_manager.create_rollback_point(
                description="整合測試回滾點",
                rollback_type=RollbackType.CONFIGURATION
            )
            
            assert rollback_point.rollback_id.startswith("rollback_")
            
            # 2. 驗證回滾點
            validation = await rollback_manager.validate_rollback(rollback_point.rollback_id)
            assert validation.is_valid
            assert validation.can_rollback
            
            # 3. 執行回滾
            operation = await rollback_manager.execute_rollback(rollback_point.rollback_id)
            assert operation.status == RollbackStatus.COMPLETED
            
            # 4. 檢查回滾點列表
            points = rollback_manager.list_rollback_points()
            assert len(points) >= 1
            assert rollback_point in points
            
            # 5. 檢查操作列表
            operations = rollback_manager.list_rollback_operations()
            assert len(operations) >= 1
            assert operation in operations
    
    async def test_multiple_rollback_points_management(self, rollback_manager):
        """測試多個回滾點管理"""
        with patch.object(rollback_manager, '_collect_system_state') as mock_collect:
            mock_collect.return_value = {"test": "state"}
            
            # 建立多個回滾點
            points = []
            for i in range(3):
                point = await rollback_manager.create_rollback_point(
                    description=f"回滾點 {i}",
                    rollback_type=RollbackType.CONFIGURATION
                )
                points.append(point)
                
                # 模擬時間間隔
                await asyncio.sleep(0.01)
            
            # 檢查所有回滾點都已建立
            all_points = rollback_manager.list_rollback_points()
            assert len(all_points) >= 3
            
            # 檢查時間排序
            timestamps = [point.timestamp for point in all_points[:3]]
            assert timestamps == sorted(timestamps, reverse=True)
            
            # 刪除中間的回滾點
            middle_point = points[1]
            success = await rollback_manager.delete_rollback_point(middle_point.rollback_id)
            assert success
            
            # 檢查回滾點已被刪除
            remaining_points = rollback_manager.list_rollback_points()
            rollback_ids = [point.rollback_id for point in remaining_points]
            assert middle_point.rollback_id not in rollback_ids
    
    async def test_rollback_with_system_changes(self, rollback_manager):
        """測試系統變化情況下的回滾"""
        with patch.object(rollback_manager, '_collect_system_state') as mock_collect:
            # 建立回滾點時的系統狀態
            initial_state = {
                "running_processes": [{"name": "python"}],
                "docker_containers": [{"Names": "container1"}],
                "environment_variables": {"TEST": "initial"}
            }
            mock_collect.return_value = initial_state
            
            rollback_point = await rollback_manager.create_rollback_point("系統變化測試")
            
            # 模擬系統狀態變化
            changed_state = {
                "running_processes": [{"name": "python"}, {"name": "nginx"}],
                "docker_containers": [{"Names": "container2"}],
                "environment_variables": {"TEST": "changed"}
            }
            mock_collect.return_value = changed_state
            
            # 驗證回滾點（應該檢測到變化）
            validation = await rollback_manager.validate_rollback(rollback_point.rollback_id)
            
            assert validation.is_valid  # 仍然有效
            assert validation.can_rollback  # 仍然可以回滾
            assert len(validation.validation_warnings) > 0  # 但有警告
            assert validation.required_downtime  # 需要停機
            assert validation.estimated_duration_minutes > 5.0  # 估算時間增加