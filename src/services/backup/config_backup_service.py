"""
配置備份和還原服務
提供系統配置的自動備份、驗證和還原功能
"""

import os
import json
import shutil
import asyncio
import logging
import hashlib
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
from dataclasses import dataclass, asdict
import tarfile
import yaml
import tempfile

from src.core.config.settings import Settings


@dataclass
class ConfigBackupItem:
    """配置備份項目"""
    path: str
    backup_path: str
    file_type: str  # file, directory, symlink
    size_bytes: int
    checksum: str
    permissions: str
    last_modified: datetime


@dataclass
class ConfigBackupResult:
    """配置備份結果"""
    backup_id: str
    timestamp: datetime
    backup_path: str
    items_count: int
    total_size_bytes: int
    duration_seconds: float
    success: bool
    items: List[ConfigBackupItem]
    error_message: Optional[str] = None


@dataclass
class ConfigRestoreResult:
    """配置還原結果"""
    restore_id: str
    timestamp: datetime
    backup_id: str
    restored_items: int
    failed_items: int
    duration_seconds: float
    success: bool
    restored_files: List[str]
    failed_files: List[str]
    error_message: Optional[str] = None


@dataclass
class ConfigValidationResult:
    """配置驗證結果"""
    validation_id: str
    timestamp: datetime
    backup_id: str
    valid_items: int
    invalid_items: int
    missing_items: int
    corrupted_items: int
    success: bool
    details: Dict[str, Any]
    errors: List[str]
    warnings: List[str]


class ConfigBackupService:
    """配置備份服務"""
    
    def __init__(self, settings: Optional[Settings] = None):
        self.settings = settings or Settings()
        self.logger = logging.getLogger(__name__)
        
        # 備份目錄設定
        self.backup_dir = Path(self.settings.backup_dir or "data/backups/config")
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        # 需要備份的配置路徑
        self.config_paths = [
            "config/",
            "docker-compose.yml",
            "docker-compose.*.yml",
            ".env",
            ".env.*",
            "docker/",
            "scripts/",
            "pyproject.toml",
            "requirements.txt",
            "Dockerfile*",
            ".kiro/",
            "frontend/package.json",
            "frontend/tsconfig.json"
        ]
        
        # 排除模式
        self.exclude_patterns = [
            "*.log",
            "*.tmp",
            "__pycache__",
            "node_modules",
            ".git",
            "*.pyc",
            "*.pyo",
            ".DS_Store",
            "Thumbs.db",
            "*.swp",
            "*.swo",
            ".env.local",
            "*.secret"
        ]
    
    async def create_config_backup(self, description: Optional[str] = None) -> ConfigBackupResult:
        """建立配置備份"""
        backup_id = f"config_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        start_time = datetime.now()
        
        self.logger.info(f"開始配置備份: {backup_id}")
        
        try:
            # 建立備份目錄
            backup_path = self.backup_dir / backup_id
            backup_path.mkdir(exist_ok=True)
            
            # 收集需要備份的檔案
            backup_items = []
            total_size = 0
            
            for config_path in self.config_paths:
                items = await self._collect_config_items(config_path)
                backup_items.extend(items)
                total_size += sum(item.size_bytes for item in items)
            
            # 執行備份
            await self._backup_config_items(backup_items, backup_path)
            
            # 建立備份清單
            await self._create_backup_manifest(backup_items, backup_path, description)
            
            # 壓縮備份
            compressed_path = await self._compress_config_backup(backup_path)
            shutil.rmtree(backup_path)
            
            duration = (datetime.now() - start_time).total_seconds()
            
            result = ConfigBackupResult(
                backup_id=backup_id,
                timestamp=start_time,
                backup_path=compressed_path,
                items_count=len(backup_items),
                total_size_bytes=total_size,
                duration_seconds=duration,
                success=True,
                items=backup_items
            )
            
            # 儲存備份元資料
            await self._save_backup_metadata(result)
            
            self.logger.info(f"配置備份完成: {backup_id}, 項目: {len(backup_items)}, 大小: {total_size/1024/1024:.2f}MB")
            return result
            
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            error_msg = str(e)
            self.logger.error(f"配置備份失敗: {error_msg}")
            
            return ConfigBackupResult(
                backup_id=backup_id,
                timestamp=start_time,
                backup_path="",
                items_count=0,
                total_size_bytes=0,
                duration_seconds=duration,
                success=False,
                items=[],
                error_message=error_msg
            )
    
    async def _collect_config_items(self, config_path: str) -> List[ConfigBackupItem]:
        """收集配置項目"""
        items = []
        
        # 處理通配符路徑
        if "*" in config_path:
            import glob
            matching_paths = glob.glob(config_path)
        else:
            matching_paths = [config_path] if os.path.exists(config_path) else []
        
        for path in matching_paths:
            path_obj = Path(path)
            
            if path_obj.is_file():
                # 檢查是否應該排除
                if self._should_exclude(path):
                    continue
                
                item = await self._create_backup_item(path_obj)
                if item:
                    items.append(item)
                    
            elif path_obj.is_dir():
                # 遞迴處理目錄
                for file_path in path_obj.rglob("*"):
                    if file_path.is_file() and not self._should_exclude(str(file_path)):
                        item = await self._create_backup_item(file_path)
                        if item:
                            items.append(item)
        
        return items
    
    def _should_exclude(self, file_path: str) -> bool:
        """檢查檔案是否應該排除"""
        import fnmatch
        
        for pattern in self.exclude_patterns:
            if fnmatch.fnmatch(file_path, pattern) or fnmatch.fnmatch(os.path.basename(file_path), pattern):
                return True
        
        return False
    
    async def _create_backup_item(self, file_path: Path) -> Optional[ConfigBackupItem]:
        """建立備份項目"""
        try:
            stat = file_path.stat()
            
            # 計算檔案校驗和
            checksum = await self._calculate_checksum(file_path)
            
            # 取得檔案權限
            permissions = oct(stat.st_mode)[-3:]
            
            # 確定檔案類型
            if file_path.is_symlink():
                file_type = "symlink"
            elif file_path.is_dir():
                file_type = "directory"
            else:
                file_type = "file"
            
            return ConfigBackupItem(
                path=str(file_path),
                backup_path="",  # 稍後設定
                file_type=file_type,
                size_bytes=stat.st_size,
                checksum=checksum,
                permissions=permissions,
                last_modified=datetime.fromtimestamp(stat.st_mtime)
            )
            
        except Exception as e:
            self.logger.warning(f"無法建立備份項目 {file_path}: {e}")
            return None
    
    async def _calculate_checksum(self, file_path: Path) -> str:
        """計算檔案校驗和"""
        try:
            hash_md5 = hashlib.md5()
            
            with open(file_path, "rb") as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    hash_md5.update(chunk)
            
            return hash_md5.hexdigest()
            
        except Exception:
            return ""
    
    async def _backup_config_items(self, items: List[ConfigBackupItem], backup_path: Path):
        """備份配置項目"""
        for item in items:
            try:
                source_path = Path(item.path)
                
                # 計算相對路徑以保持目錄結構
                if source_path.is_absolute():
                    relative_path = source_path.relative_to(Path.cwd())
                else:
                    relative_path = source_path
                
                dest_path = backup_path / relative_path
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                
                if source_path.is_file():
                    shutil.copy2(source_path, dest_path)
                elif source_path.is_dir():
                    if not dest_path.exists():
                        dest_path.mkdir(parents=True, exist_ok=True)
                elif source_path.is_symlink():
                    # 處理符號連結
                    link_target = source_path.readlink()
                    dest_path.symlink_to(link_target)
                
                # 更新備份路徑
                item.backup_path = str(dest_path)
                
            except Exception as e:
                self.logger.error(f"備份項目失敗 {item.path}: {e}")
                raise
    
    async def _create_backup_manifest(self, items: List[ConfigBackupItem], backup_path: Path, description: Optional[str]):
        """建立備份清單"""
        manifest = {
            "backup_type": "configuration",
            "timestamp": datetime.now().isoformat(),
            "description": description or "自動配置備份",
            "items_count": len(items),
            "total_size_bytes": sum(item.size_bytes for item in items),
            "system_info": {
                "platform": os.name,
                "python_version": os.sys.version,
                "working_directory": os.getcwd(),
                "hostname": os.uname().nodename if hasattr(os, 'uname') else "unknown"
            },
            "items": [asdict(item) for item in items]
        }
        
        manifest_file = backup_path / "backup_manifest.json"
        with open(manifest_file, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2, default=str)
    
    async def _compress_config_backup(self, backup_path: Path) -> str:
        """壓縮配置備份"""
        compressed_file = f"{backup_path}.tar.gz"
        
        with tarfile.open(compressed_file, "w:gz") as tar:
            tar.add(backup_path, arcname=backup_path.name)
        
        return compressed_file
    
    async def _save_backup_metadata(self, result: ConfigBackupResult):
        """儲存備份元資料"""
        metadata_file = self.backup_dir / f"{result.backup_id}_metadata.json"
        
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(result), f, ensure_ascii=False, indent=2, default=str)
    
    async def restore_config_backup(self, backup_id: str, target_path: Optional[str] = None, 
                                  dry_run: bool = False) -> ConfigRestoreResult:
        """還原配置備份"""
        restore_id = f"restore_{backup_id}_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        start_time = datetime.now()
        
        self.logger.info(f"開始配置還原: {restore_id}, 備份: {backup_id}")
        
        try:
            # 載入備份元資料
            backup_metadata = await self._load_backup_metadata(backup_id)
            if not backup_metadata:
                raise Exception(f"找不到備份元資料: {backup_id}")
            
            # 解壓縮備份
            temp_dir = tempfile.mkdtemp(prefix="config_restore_")
            try:
                backup_file = backup_metadata["backup_path"]
                await self._extract_backup(backup_file, temp_dir)
                
                # 載入備份清單
                manifest_file = Path(temp_dir) / backup_id / "backup_manifest.json"
                with open(manifest_file, 'r', encoding='utf-8') as f:
                    manifest = json.load(f)
                
                # 執行還原
                restored_files = []
                failed_files = []
                
                for item_data in manifest["items"]:
                    try:
                        if dry_run:
                            self.logger.info(f"DRY RUN: 會還原 {item_data['path']}")
                            restored_files.append(item_data['path'])
                        else:
                            success = await self._restore_config_item(item_data, temp_dir, backup_id, target_path)
                            if success:
                                restored_files.append(item_data['path'])
                            else:
                                failed_files.append(item_data['path'])
                    
                    except Exception as e:
                        self.logger.error(f"還原項目失敗 {item_data['path']}: {e}")
                        failed_files.append(item_data['path'])
                
                duration = (datetime.now() - start_time).total_seconds()
                
                result = ConfigRestoreResult(
                    restore_id=restore_id,
                    timestamp=start_time,
                    backup_id=backup_id,
                    restored_items=len(restored_files),
                    failed_items=len(failed_files),
                    duration_seconds=duration,
                    success=len(failed_files) == 0,
                    restored_files=restored_files,
                    failed_files=failed_files
                )
                
                self.logger.info(f"配置還原完成: {restore_id}, 成功: {len(restored_files)}, 失敗: {len(failed_files)}")
                return result
                
            finally:
                # 清理臨時目錄
                shutil.rmtree(temp_dir, ignore_errors=True)
                
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            error_msg = str(e)
            self.logger.error(f"配置還原失敗: {error_msg}")
            
            return ConfigRestoreResult(
                restore_id=restore_id,
                timestamp=start_time,
                backup_id=backup_id,
                restored_items=0,
                failed_items=0,
                duration_seconds=duration,
                success=False,
                restored_files=[],
                failed_files=[],
                error_message=error_msg
            )
    
    async def _load_backup_metadata(self, backup_id: str) -> Optional[Dict[str, Any]]:
        """載入備份元資料"""
        metadata_file = self.backup_dir / f"{backup_id}_metadata.json"
        
        if not metadata_file.exists():
            return None
        
        try:
            with open(metadata_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"載入備份元資料失敗: {e}")
            return None
    
    async def _extract_backup(self, backup_file: str, extract_path: str):
        """解壓縮備份檔案"""
        with tarfile.open(backup_file, "r:gz") as tar:
            tar.extractall(extract_path)
    
    async def _restore_config_item(self, item_data: Dict[str, Any], temp_dir: str, 
                                 backup_id: str, target_path: Optional[str]) -> bool:
        """還原配置項目"""
        try:
            # 計算來源和目標路徑
            source_path = Path(temp_dir) / backup_id / item_data["path"]
            
            if target_path:
                dest_path = Path(target_path) / item_data["path"]
            else:
                dest_path = Path(item_data["path"])
            
            # 建立目標目錄
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            
            # 備份現有檔案
            if dest_path.exists():
                backup_existing_path = f"{dest_path}.backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                shutil.move(str(dest_path), backup_existing_path)
                self.logger.info(f"備份現有檔案: {dest_path} -> {backup_existing_path}")
            
            # 還原檔案
            if item_data["file_type"] == "file":
                shutil.copy2(source_path, dest_path)
            elif item_data["file_type"] == "directory":
                if not dest_path.exists():
                    dest_path.mkdir(parents=True, exist_ok=True)
            elif item_data["file_type"] == "symlink":
                link_target = source_path.readlink()
                dest_path.symlink_to(link_target)
            
            # 還原權限
            if item_data.get("permissions"):
                try:
                    permissions = int(item_data["permissions"], 8)
                    os.chmod(dest_path, permissions)
                except Exception as e:
                    self.logger.warning(f"無法還原權限 {dest_path}: {e}")
            
            return True
            
        except Exception as e:
            self.logger.error(f"還原項目失敗 {item_data['path']}: {e}")
            return False
    
    async def validate_config_backup(self, backup_id: str) -> ConfigValidationResult:
        """驗證配置備份"""
        validation_id = f"validation_{backup_id}_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        start_time = datetime.now()
        
        self.logger.info(f"開始配置備份驗證: {validation_id}")
        
        try:
            # 載入備份元資料
            backup_metadata = await self._load_backup_metadata(backup_id)
            if not backup_metadata:
                raise Exception(f"找不到備份元資料: {backup_id}")
            
            # 檢查備份檔案是否存在
            backup_file = backup_metadata["backup_path"]
            if not os.path.exists(backup_file):
                raise Exception(f"備份檔案不存在: {backup_file}")
            
            # 解壓縮並驗證內容
            temp_dir = tempfile.mkdtemp(prefix="config_validation_")
            try:
                await self._extract_backup(backup_file, temp_dir)
                
                # 載入備份清單
                manifest_file = Path(temp_dir) / backup_id / "backup_manifest.json"
                with open(manifest_file, 'r', encoding='utf-8') as f:
                    manifest = json.load(f)
                
                # 驗證每個項目
                valid_items = 0
                invalid_items = 0
                missing_items = 0
                corrupted_items = 0
                errors = []
                warnings = []
                
                for item_data in manifest["items"]:
                    validation_result = await self._validate_backup_item(item_data, temp_dir, backup_id)
                    
                    if validation_result["status"] == "valid":
                        valid_items += 1
                    elif validation_result["status"] == "missing":
                        missing_items += 1
                        errors.append(f"項目遺失: {item_data['path']}")
                    elif validation_result["status"] == "corrupted":
                        corrupted_items += 1
                        errors.append(f"項目損毀: {item_data['path']}")
                    else:
                        invalid_items += 1
                        warnings.append(f"項目無效: {item_data['path']}")
                
                total_items = len(manifest["items"])
                success = (missing_items == 0 and corrupted_items == 0)
                
                result = ConfigValidationResult(
                    validation_id=validation_id,
                    timestamp=start_time,
                    backup_id=backup_id,
                    valid_items=valid_items,
                    invalid_items=invalid_items,
                    missing_items=missing_items,
                    corrupted_items=corrupted_items,
                    success=success,
                    details={
                        "total_items": total_items,
                        "backup_file_size": os.path.getsize(backup_file),
                        "manifest_items": len(manifest["items"])
                    },
                    errors=errors,
                    warnings=warnings
                )
                
                self.logger.info(f"配置備份驗證完成: {validation_id}, 成功: {success}")
                return result
                
            finally:
                shutil.rmtree(temp_dir, ignore_errors=True)
                
        except Exception as e:
            error_msg = str(e)
            self.logger.error(f"配置備份驗證失敗: {error_msg}")
            
            return ConfigValidationResult(
                validation_id=validation_id,
                timestamp=start_time,
                backup_id=backup_id,
                valid_items=0,
                invalid_items=0,
                missing_items=0,
                corrupted_items=0,
                success=False,
                details={},
                errors=[error_msg],
                warnings=[]
            )
    
    async def _validate_backup_item(self, item_data: Dict[str, Any], temp_dir: str, backup_id: str) -> Dict[str, Any]:
        """驗證備份項目"""
        try:
            backup_item_path = Path(temp_dir) / backup_id / item_data["path"]
            
            # 檢查檔案是否存在
            if not backup_item_path.exists():
                return {"status": "missing", "reason": "檔案不存在"}
            
            # 檢查檔案大小
            if backup_item_path.is_file():
                actual_size = backup_item_path.stat().st_size
                expected_size = item_data.get("size_bytes", 0)
                
                if actual_size != expected_size:
                    return {"status": "corrupted", "reason": f"檔案大小不符: 預期 {expected_size}, 實際 {actual_size}"}
                
                # 檢查校驗和
                if item_data.get("checksum"):
                    actual_checksum = await self._calculate_checksum(backup_item_path)
                    expected_checksum = item_data["checksum"]
                    
                    if actual_checksum != expected_checksum:
                        return {"status": "corrupted", "reason": "校驗和不符"}
            
            return {"status": "valid", "reason": "驗證通過"}
            
        except Exception as e:
            return {"status": "invalid", "reason": str(e)}
    
    async def list_config_backups(self) -> List[Dict[str, Any]]:
        """列出配置備份"""
        backups = []
        
        for metadata_file in self.backup_dir.glob("*_metadata.json"):
            try:
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                
                backups.append({
                    "backup_id": metadata["backup_id"],
                    "timestamp": metadata["timestamp"],
                    "items_count": metadata["items_count"],
                    "total_size_bytes": metadata["total_size_bytes"],
                    "success": metadata["success"],
                    "backup_path": metadata["backup_path"]
                })
                
            except Exception as e:
                self.logger.error(f"讀取備份元資料失敗 {metadata_file}: {e}")
        
        return sorted(backups, key=lambda x: x["timestamp"], reverse=True)
    
    async def delete_config_backup(self, backup_id: str) -> bool:
        """刪除配置備份"""
        try:
            # 刪除備份檔案
            metadata = await self._load_backup_metadata(backup_id)
            if metadata and os.path.exists(metadata["backup_path"]):
                os.remove(metadata["backup_path"])
            
            # 刪除元資料檔案
            metadata_file = self.backup_dir / f"{backup_id}_metadata.json"
            if metadata_file.exists():
                metadata_file.unlink()
            
            self.logger.info(f"已刪除配置備份: {backup_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"刪除配置備份失敗 {backup_id}: {e}")
            return False
    
    async def cleanup_old_config_backups(self, retention_days: int = 30) -> int:
        """清理過期的配置備份"""
        cutoff_date = datetime.now() - timedelta(days=retention_days)
        deleted_count = 0
        
        backups = await self.list_config_backups()
        
        for backup in backups:
            backup_date = datetime.fromisoformat(backup["timestamp"])
            if backup_date < cutoff_date:
                if await self.delete_config_backup(backup["backup_id"]):
                    deleted_count += 1
        
        self.logger.info(f"清理了 {deleted_count} 個過期配置備份")
        return deleted_count