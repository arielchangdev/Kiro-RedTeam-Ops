"""
配置備份服務測試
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
import tarfile

from src.services.backup.config_backup_service import (
    ConfigBackupService, ConfigBackupItem, ConfigBackupResult, 
    ConfigRestoreResult, ConfigValidationResult
)
from src.core.config.settings import Settings

# 設定所有測試為異步
pytestmark = pytest.mark.asyncio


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
        "config/test.yml": "test: configuration\n",
        "scripts/test.sh": "#!/bin/bash\necho 'test'\n",
        "pyproject.toml": "[tool.poetry]\nname = 'test'\n"
    }
    
    for file_path, content in test_files.items():
        path_obj = Path(file_path)
        path_obj.parent.mkdir(parents=True, exist_ok=True)
        path_obj.write_text(content)
    
    yield temp_dir
    
    os.chdir(original_cwd)
    shutil.rmtree(temp_dir)


@pytest.fixture
def temp_backup_dir():
    """建立臨時備份目錄"""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def mock_settings(temp_backup_dir):
    """模擬設定"""
    settings = Mock(spec=Settings)
    settings.backup_dir = temp_backup_dir
    return settings


@pytest.fixture
def backup_service(mock_settings):
    """建立備份服務實例"""
    return ConfigBackupService(mock_settings)


class TestConfigBackupService:
    """配置備份服務測試"""
    
    def test_initialization(self, backup_service, temp_backup_dir):
        """測試初始化"""
        assert backup_service.backup_dir == Path(temp_backup_dir)
        assert backup_service.backup_dir.exists()
        assert len(backup_service.config_paths) > 0
        assert len(backup_service.exclude_patterns) > 0
    
    def test_should_exclude(self, backup_service):
        """測試檔案排除邏輯"""
        # 應該排除的檔案
        assert backup_service._should_exclude("test.log")
        assert backup_service._should_exclude("__pycache__")
        assert backup_service._should_exclude("node_modules")
        assert backup_service._should_exclude(".env.local")
        
        # 不應該排除的檔案
        assert not backup_service._should_exclude("config/test.yml")
        assert not backup_service._should_exclude("docker-compose.yml")
        assert not backup_service._should_exclude("scripts/test.sh")
    
    @pytest.mark.asyncio
    async def test_calculate_checksum(self, backup_service, temp_workspace):
        """測試校驗和計算"""
        test_file = Path("test_checksum.txt")
        test_content = "test content for checksum"
        test_file.write_text(test_content)
        
        checksum = await backup_service._calculate_checksum(test_file)
        
        assert len(checksum) == 32  # MD5 hex length
        assert checksum.isalnum()
        
        # 相同內容應該產生相同校驗和
        checksum2 = await backup_service._calculate_checksum(test_file)
        assert checksum == checksum2
    
    @pytest.mark.asyncio
    async def test_create_backup_item(self, backup_service, temp_workspace):
        """測試建立備份項目"""
        test_file = Path("docker-compose.yml")
        
        item = await backup_service._create_backup_item(test_file)
        
        assert item is not None
        assert item.path == str(test_file)
        assert item.file_type == "file"
        assert item.size_bytes > 0
        assert len(item.checksum) == 32
        assert len(item.permissions) == 3
        assert isinstance(item.last_modified, datetime)
    
    @pytest.mark.asyncio
    async def test_collect_config_items(self, backup_service, temp_workspace):
        """測試收集配置項目"""
        # 測試單一檔案
        items = await backup_service._collect_config_items("docker-compose.yml")
        assert len(items) == 1
        assert items[0].path == "docker-compose.yml"
        
        # 測試目錄
        items = await backup_service._collect_config_items("config/")
        assert len(items) >= 1
        assert any("config/test.yml" in item.path for item in items)
        
        # 測試通配符
        items = await backup_service._collect_config_items("*.yml")
        yml_files = [item for item in items if item.path.endswith('.yml')]
        assert len(yml_files) >= 1
    
    async def test_create_config_backup_success(self, backup_service, temp_workspace):
        """測試成功建立配置備份"""
        result = await backup_service.create_config_backup("測試備份")
        
        assert result.success
        assert result.backup_id.startswith("config_")
        assert result.items_count > 0
        assert result.total_size_bytes > 0
        assert result.duration_seconds >= 0
        assert os.path.exists(result.backup_path)
        assert result.backup_path.endswith(".tar.gz")
        
        # 檢查備份檔案是否為有效的tar.gz
        with tarfile.open(result.backup_path, "r:gz") as tar:
            names = tar.getnames()
            assert len(names) > 0
    
    async def test_backup_manifest_creation(self, backup_service, temp_workspace):
        """測試備份清單建立"""
        result = await backup_service.create_config_backup("測試清單")
        
        # 解壓縮並檢查清單
        temp_extract = tempfile.mkdtemp()
        try:
            with tarfile.open(result.backup_path, "r:gz") as tar:
                tar.extractall(temp_extract)
            
            manifest_file = Path(temp_extract) / result.backup_id / "backup_manifest.json"
            assert manifest_file.exists()
            
            with open(manifest_file, 'r', encoding='utf-8') as f:
                manifest = json.load(f)
            
            assert manifest["backup_type"] == "configuration"
            assert manifest["description"] == "測試清單"
            assert manifest["items_count"] > 0
            assert "system_info" in manifest
            assert "items" in manifest
            
        finally:
            shutil.rmtree(temp_extract)
    
    async def test_backup_metadata_saving(self, backup_service, temp_workspace):
        """測試備份元資料儲存"""
        result = await backup_service.create_config_backup("測試元資料")
        
        metadata_file = backup_service.backup_dir / f"{result.backup_id}_metadata.json"
        assert metadata_file.exists()
        
        with open(metadata_file, 'r', encoding='utf-8') as f:
            metadata = json.load(f)
        
        assert metadata["backup_id"] == result.backup_id
        assert metadata["success"] == result.success
        assert metadata["items_count"] == result.items_count
    
    async def test_list_config_backups(self, backup_service, temp_workspace):
        """測試列出配置備份"""
        # 建立多個備份
        result1 = await backup_service.create_config_backup("備份1")
        result2 = await backup_service.create_config_backup("備份2")
        
        backups = await backup_service.list_config_backups()
        
        assert len(backups) >= 2
        
        # 檢查是否按時間排序（最新的在前）
        backup_ids = [b["backup_id"] for b in backups]
        assert result2.backup_id in backup_ids
        assert result1.backup_id in backup_ids
        
        # 最新的應該在前面
        assert backups[0]["backup_id"] == result2.backup_id
    
    async def test_validate_config_backup_success(self, backup_service, temp_workspace):
        """測試成功驗證配置備份"""
        result = await backup_service.create_config_backup("驗證測試")
        
        validation = await backup_service.validate_config_backup(result.backup_id)
        
        assert validation.success
        assert validation.backup_id == result.backup_id
        assert validation.valid_items > 0
        assert validation.missing_items == 0
        assert validation.corrupted_items == 0
        assert len(validation.errors) == 0
    
    async def test_validate_config_backup_missing_file(self, backup_service, temp_workspace):
        """測試驗證遺失備份檔案"""
        result = await backup_service.create_config_backup("遺失測試")
        
        # 刪除備份檔案
        os.remove(result.backup_path)
        
        validation = await backup_service.validate_config_backup(result.backup_id)
        
        assert not validation.success
        assert len(validation.errors) > 0
        assert "備份檔案不存在" in validation.errors[0]
    
    async def test_restore_config_backup_success(self, backup_service, temp_workspace):
        """測試成功還原配置備份"""
        # 建立備份
        result = await backup_service.create_config_backup("還原測試")
        
        # 修改一些檔案
        Path("docker-compose.yml").write_text("modified content")
        Path("new_file.txt").write_text("new file")
        
        # 執行還原
        restore_result = await backup_service.restore_config_backup(result.backup_id)
        
        assert restore_result.success
        assert restore_result.backup_id == result.backup_id
        assert restore_result.restored_items > 0
        assert restore_result.failed_items == 0
        assert len(restore_result.restored_files) > 0
        
        # 檢查檔案是否已還原
        content = Path("docker-compose.yml").read_text()
        assert "version: '3.8'" in content
        assert "modified content" not in content
    
    async def test_restore_config_backup_dry_run(self, backup_service, temp_workspace):
        """測試乾跑還原"""
        result = await backup_service.create_config_backup("乾跑測試")
        
        # 修改檔案
        original_content = Path("docker-compose.yml").read_text()
        Path("docker-compose.yml").write_text("modified for dry run")
        
        # 執行乾跑還原
        restore_result = await backup_service.restore_config_backup(
            result.backup_id, 
            dry_run=True
        )
        
        assert restore_result.success
        assert restore_result.restored_items > 0
        
        # 檔案不應該被實際還原
        current_content = Path("docker-compose.yml").read_text()
        assert current_content == "modified for dry run"
    
    async def test_restore_to_different_path(self, backup_service, temp_workspace):
        """測試還原到不同路徑"""
        result = await backup_service.create_config_backup("路徑測試")
        
        # 建立目標目錄
        target_dir = Path("restore_target")
        target_dir.mkdir()
        
        restore_result = await backup_service.restore_config_backup(
            result.backup_id,
            target_path=str(target_dir)
        )
        
        assert restore_result.success
        
        # 檢查檔案是否還原到目標目錄
        restored_file = target_dir / "docker-compose.yml"
        assert restored_file.exists()
        
        content = restored_file.read_text()
        assert "version: '3.8'" in content
    
    async def test_delete_config_backup(self, backup_service, temp_workspace):
        """測試刪除配置備份"""
        result = await backup_service.create_config_backup("刪除測試")
        
        # 確認備份存在
        assert os.path.exists(result.backup_path)
        metadata_file = backup_service.backup_dir / f"{result.backup_id}_metadata.json"
        assert metadata_file.exists()
        
        # 刪除備份
        success = await backup_service.delete_config_backup(result.backup_id)
        
        assert success
        assert not os.path.exists(result.backup_path)
        assert not metadata_file.exists()
    
    async def test_cleanup_old_config_backups(self, backup_service, temp_workspace):
        """測試清理過期配置備份"""
        # 建立新備份
        recent_result = await backup_service.create_config_backup("最近備份")
        
        # 模擬舊備份（修改元資料時間戳）
        old_backup_id = "config_20200101_120000"
        old_metadata = {
            "backup_id": old_backup_id,
            "timestamp": (datetime.now() - timedelta(days=40)).isoformat(),
            "backup_path": str(backup_service.backup_dir / f"{old_backup_id}.tar.gz"),
            "success": True,
            "items_count": 1,
            "total_size_bytes": 100
        }
        
        # 建立舊備份檔案和元資料
        old_backup_file = Path(old_metadata["backup_path"])
        old_backup_file.write_text("old backup")
        
        old_metadata_file = backup_service.backup_dir / f"{old_backup_id}_metadata.json"
        with open(old_metadata_file, 'w', encoding='utf-8') as f:
            json.dump(old_metadata, f, default=str)
        
        # 執行清理
        deleted_count = await backup_service.cleanup_old_config_backups(retention_days=30)
        
        assert deleted_count >= 1
        assert not old_backup_file.exists()
        assert not old_metadata_file.exists()
        
        # 最近的備份應該保留
        assert os.path.exists(recent_result.backup_path)
    
    async def test_backup_with_symlinks(self, backup_service, temp_workspace):
        """測試包含符號連結的備份"""
        # 建立符號連結
        target_file = Path("target.txt")
        target_file.write_text("target content")
        
        symlink_file = Path("config/symlink.txt")
        symlink_file.parent.mkdir(exist_ok=True)
        
        try:
            symlink_file.symlink_to("../target.txt")
            
            result = await backup_service.create_config_backup("符號連結測試")
            
            assert result.success
            
            # 檢查符號連結是否包含在備份中
            symlink_items = [item for item in result.items if item.file_type == "symlink"]
            assert len(symlink_items) > 0
            
        except OSError:
            # 在某些系統上可能無法建立符號連結
            pytest.skip("無法建立符號連結")
    
    async def test_backup_error_handling(self, backup_service):
        """測試備份錯誤處理"""
        # 測試不存在的路徑
        with patch.object(backup_service, 'config_paths', ["/non/existent/path"]):
            result = await backup_service.create_config_backup("錯誤測試")
            
            # 應該成功但沒有項目
            assert result.success
            assert result.items_count == 0
    
    async def test_restore_nonexistent_backup(self, backup_service):
        """測試還原不存在的備份"""
        restore_result = await backup_service.restore_config_backup("nonexistent_backup")
        
        assert not restore_result.success
        assert restore_result.error_message is not None
        assert "找不到備份元資料" in restore_result.error_message
    
    async def test_validate_nonexistent_backup(self, backup_service):
        """測試驗證不存在的備份"""
        validation = await backup_service.validate_config_backup("nonexistent_backup")
        
        assert not validation.success
        assert len(validation.errors) > 0
        assert "找不到備份元資料" in validation.errors[0]


@pytest.mark.asyncio
class TestConfigBackupServiceIntegration:
    """配置備份服務整合測試"""
    
    async def test_full_backup_restore_cycle(self, backup_service, temp_workspace):
        """測試完整的備份還原週期"""
        # 1. 建立初始狀態
        initial_files = {
            "docker-compose.yml": "version: '3.8'\nservices:\n  app: {}\n",
            "config/app.yml": "app:\n  name: test\n  version: 1.0\n",
            ".env": "APP_ENV=production\nDEBUG=false\n"
        }
        
        for file_path, content in initial_files.items():
            path_obj = Path(file_path)
            path_obj.parent.mkdir(parents=True, exist_ok=True)
            path_obj.write_text(content)
        
        # 2. 建立備份
        backup_result = await backup_service.create_config_backup("整合測試備份")
        assert backup_result.success
        
        # 3. 修改檔案
        Path("docker-compose.yml").write_text("version: '3.8'\nservices:\n  modified: {}\n")
        Path("config/app.yml").write_text("app:\n  name: modified\n  version: 2.0\n")
        Path(".env").write_text("APP_ENV=development\nDEBUG=true\n")
        Path("new_file.txt").write_text("new content")
        
        # 4. 驗證備份
        validation = await backup_service.validate_config_backup(backup_result.backup_id)
        assert validation.success
        
        # 5. 還原備份
        restore_result = await backup_service.restore_config_backup(backup_result.backup_id)
        assert restore_result.success
        
        # 6. 驗證還原結果
        assert Path("docker-compose.yml").read_text() == initial_files["docker-compose.yml"]
        assert Path("config/app.yml").read_text() == initial_files["config/app.yml"]
        assert Path(".env").read_text() == initial_files[".env"]
        
        # 新檔案應該仍然存在（備份不會刪除新檔案）
        assert Path("new_file.txt").exists()
    
    async def test_concurrent_backup_operations(self, backup_service, temp_workspace):
        """測試並發備份操作"""
        # 建立多個並發備份
        tasks = []
        for i in range(3):
            task = backup_service.create_config_backup(f"並發備份_{i}")
            tasks.append(task)
        
        results = await asyncio.gather(*tasks)
        
        # 所有備份都應該成功
        for result in results:
            assert result.success
            assert os.path.exists(result.backup_path)
        
        # 備份ID應該不同
        backup_ids = [result.backup_id for result in results]
        assert len(set(backup_ids)) == len(backup_ids)
    
    async def test_backup_with_large_files(self, backup_service, temp_workspace):
        """測試大檔案備份"""
        # 建立大檔案（1MB）
        large_content = "x" * (1024 * 1024)
        Path("config/large_file.txt").write_text(large_content)
        
        result = await backup_service.create_config_backup("大檔案測試")
        
        assert result.success
        assert result.total_size_bytes >= 1024 * 1024
        
        # 驗證大檔案可以正確還原
        Path("config/large_file.txt").write_text("modified")
        
        restore_result = await backup_service.restore_config_backup(result.backup_id)
        assert restore_result.success
        
        restored_content = Path("config/large_file.txt").read_text()
        assert restored_content == large_content