"""
資料庫備份服務
提供MongoDB資料庫的自動備份功能
"""

import os
import json
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pathlib import Path
import subprocess
import shutil
import tarfile
import gzip
from dataclasses import dataclass, asdict

from src.core.config.database import DatabaseConfig
from src.core.config.settings import Settings


@dataclass
class BackupConfig:
    """備份配置"""
    backup_path: str
    retention_days: int
    compression: bool
    encryption: bool
    schedule_cron: str
    max_backup_size_gb: int


@dataclass
class BackupResult:
    """備份結果"""
    backup_id: str
    timestamp: datetime
    database_name: str
    backup_path: str
    file_size_mb: float
    duration_seconds: float
    success: bool
    error_message: Optional[str] = None


class DatabaseBackupService:
    """資料庫備份服務"""
    
    def __init__(self, config: BackupConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.backup_dir = Path(config.backup_path)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
    async def create_backup(self, database_name: str) -> BackupResult:
        """建立資料庫備份"""
        backup_id = f"backup_{database_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        start_time = datetime.now()
        
        try:
            self.logger.info(f"開始備份資料庫: {database_name}")
            
            # 建立備份目錄
            backup_path = self.backup_dir / backup_id
            backup_path.mkdir(exist_ok=True)
            
            # 執行MongoDB備份
            dump_path = backup_path / "dump"
            await self._execute_mongodump(database_name, str(dump_path))
            
            # 壓縮備份檔案
            if self.config.compression:
                compressed_path = await self._compress_backup(backup_path)
                # 刪除原始備份目錄
                shutil.rmtree(dump_path)
                final_path = compressed_path
            else:
                final_path = str(backup_path)
            
            # 計算檔案大小
            file_size_mb = self._calculate_size(final_path) / (1024 * 1024)
            
            # 驗證備份完整性
            if not await self._verify_backup(final_path):
                raise Exception("備份完整性驗證失敗")
            
            duration = (datetime.now() - start_time).total_seconds()
            
            result = BackupResult(
                backup_id=backup_id,
                timestamp=start_time,
                database_name=database_name,
                backup_path=final_path,
                file_size_mb=file_size_mb,
                duration_seconds=duration,
                success=True
            )
            
            # 記錄備份資訊
            await self._save_backup_metadata(result)
            
            self.logger.info(f"備份完成: {backup_id}, 大小: {file_size_mb:.2f}MB")
            return result
            
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            error_msg = str(e)
            self.logger.error(f"備份失敗: {error_msg}")
            
            return BackupResult(
                backup_id=backup_id,
                timestamp=start_time,
                database_name=database_name,
                backup_path="",
                file_size_mb=0,
                duration_seconds=duration,
                success=False,
                error_message=error_msg
            )
    
    async def _execute_mongodump(self, database_name: str, output_path: str):
        """執行mongodump命令"""
        db_config = DatabaseConfig()
        
        cmd = [
            "mongodump",
            "--host", f"{db_config.host}:{db_config.port}",
            "--db", database_name,
            "--out", output_path
        ]
        
        # 如果有認證資訊
        if db_config.username:
            cmd.extend(["--username", db_config.username])
            cmd.extend(["--password", db_config.password])
            cmd.extend(["--authenticationDatabase", db_config.auth_database or "admin"])
        
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        stdout, stderr = await process.communicate()
        
        if process.returncode != 0:
            raise Exception(f"mongodump失敗: {stderr.decode()}")
    
    async def _compress_backup(self, backup_path: Path) -> str:
        """壓縮備份檔案"""
        compressed_file = f"{backup_path}.tar.gz"
        
        with tarfile.open(compressed_file, "w:gz") as tar:
            tar.add(backup_path, arcname=backup_path.name)
        
        return compressed_file
    
    def _calculate_size(self, path: str) -> int:
        """計算檔案或目錄大小"""
        if os.path.isfile(path):
            return os.path.getsize(path)
        
        total_size = 0
        for dirpath, dirnames, filenames in os.walk(path):
            for filename in filenames:
                filepath = os.path.join(dirpath, filename)
                total_size += os.path.getsize(filepath)
        return total_size
    
    async def _verify_backup(self, backup_path: str) -> bool:
        """驗證備份完整性"""
        try:
            if backup_path.endswith('.tar.gz'):
                # 驗證壓縮檔案
                with tarfile.open(backup_path, "r:gz") as tar:
                    tar.getnames()  # 嘗試讀取檔案列表
            else:
                # 驗證目錄結構
                if not os.path.exists(backup_path):
                    return False
            
            return True
        except Exception as e:
            self.logger.error(f"備份驗證失敗: {e}")
            return False
    
    async def _save_backup_metadata(self, result: BackupResult):
        """儲存備份元資料"""
        metadata_file = self.backup_dir / f"{result.backup_id}_metadata.json"
        
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(result), f, ensure_ascii=False, indent=2, default=str)
    
    async def list_backups(self, database_name: Optional[str] = None) -> List[BackupResult]:
        """列出備份"""
        backups = []
        
        for metadata_file in self.backup_dir.glob("*_metadata.json"):
            try:
                with open(metadata_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                backup_result = BackupResult(**data)
                
                if database_name is None or backup_result.database_name == database_name:
                    backups.append(backup_result)
                    
            except Exception as e:
                self.logger.error(f"讀取備份元資料失敗: {e}")
        
        return sorted(backups, key=lambda x: x.timestamp, reverse=True)
    
    async def delete_backup(self, backup_id: str) -> bool:
        """刪除備份"""
        try:
            # 刪除備份檔案
            backup_files = list(self.backup_dir.glob(f"{backup_id}*"))
            
            for file_path in backup_files:
                if file_path.is_file():
                    file_path.unlink()
                elif file_path.is_dir():
                    shutil.rmtree(file_path)
            
            self.logger.info(f"已刪除備份: {backup_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"刪除備份失敗: {e}")
            return False
    
    async def cleanup_old_backups(self):
        """清理過期備份"""
        cutoff_date = datetime.now() - timedelta(days=self.config.retention_days)
        
        backups = await self.list_backups()
        deleted_count = 0
        
        for backup in backups:
            if backup.timestamp < cutoff_date:
                if await self.delete_backup(backup.backup_id):
                    deleted_count += 1
        
        self.logger.info(f"清理了 {deleted_count} 個過期備份")
        return deleted_count
    
    async def get_backup_statistics(self) -> Dict[str, Any]:
        """取得備份統計資訊"""
        backups = await self.list_backups()
        
        if not backups:
            return {
                "total_backups": 0,
                "total_size_mb": 0,
                "success_rate": 0,
                "latest_backup": None,
                "databases": []
            }
        
        total_size = sum(b.file_size_mb for b in backups if b.success)
        successful_backups = [b for b in backups if b.success]
        success_rate = len(successful_backups) / len(backups) * 100
        
        databases = list(set(b.database_name for b in backups))
        
        return {
            "total_backups": len(backups),
            "successful_backups": len(successful_backups),
            "total_size_mb": total_size,
            "success_rate": success_rate,
            "latest_backup": backups[0].timestamp if backups else None,
            "databases": databases
        }


class AutoBackupScheduler:
    """自動備份排程器"""
    
    def __init__(self, backup_service: DatabaseBackupService):
        self.backup_service = backup_service
        self.logger = logging.getLogger(__name__)
        self.running = False
        
    async def start_scheduler(self, databases: List[str]):
        """啟動自動備份排程"""
        self.running = True
        self.logger.info("啟動自動備份排程器")
        
        while self.running:
            try:
                # 執行備份
                for db_name in databases:
                    await self.backup_service.create_backup(db_name)
                
                # 清理過期備份
                await self.backup_service.cleanup_old_backups()
                
                # 等待下次執行 (每24小時)
                await asyncio.sleep(24 * 60 * 60)
                
            except Exception as e:
                self.logger.error(f"自動備份執行失敗: {e}")
                await asyncio.sleep(60 * 60)  # 錯誤時等待1小時後重試
    
    def stop_scheduler(self):
        """停止自動備份排程"""
        self.running = False
        self.logger.info("停止自動備份排程器")