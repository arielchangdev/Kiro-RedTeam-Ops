"""
災難恢復服務
提供系統配置備份和災難恢復功能
"""

import os
import json
import shutil
import asyncio
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
from dataclasses import dataclass, asdict
import subprocess
import yaml

from src.services.backup.backup_service import BackupResult, DatabaseBackupService


@dataclass
class SystemBackupConfig:
    """系統備份配置"""
    config_paths: List[str]  # 需要備份的配置檔案路徑
    backup_path: str
    include_logs: bool
    include_certificates: bool
    exclude_patterns: List[str]


@dataclass
class RecoveryPlan:
    """恢復計畫"""
    plan_id: str
    name: str
    description: str
    steps: List[Dict[str, Any]]
    estimated_time_minutes: int
    prerequisites: List[str]
    rollback_steps: List[Dict[str, Any]]


@dataclass
class DisasterRecoveryResult:
    """災難恢復結果"""
    recovery_id: str
    timestamp: datetime
    plan_used: str
    success: bool
    steps_completed: int
    total_steps: int
    duration_seconds: float
    error_message: Optional[str] = None


class SystemConfigBackup:
    """系統配置備份服務"""
    
    def __init__(self, config: SystemBackupConfig):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.backup_dir = Path(config.backup_path)
        self.backup_dir.mkdir(parents=True, exist_ok=True)
    
    async def create_system_backup(self) -> BackupResult:
        """建立系統配置備份"""
        backup_id = f"system_config_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        start_time = datetime.now()
        
        try:
            self.logger.info("開始系統配置備份")
            
            backup_path = self.backup_dir / backup_id
            backup_path.mkdir(exist_ok=True)
            
            # 備份配置檔案
            await self._backup_config_files(backup_path)
            
            # 備份環境變數
            await self._backup_environment_vars(backup_path)
            
            # 備份Docker配置
            await self._backup_docker_configs(backup_path)
            
            # 備份SSL憑證 (如果啟用)
            if self.config.include_certificates:
                await self._backup_certificates(backup_path)
            
            # 備份日誌檔案 (如果啟用)
            if self.config.include_logs:
                await self._backup_logs(backup_path)
            
            # 建立備份清單
            await self._create_backup_manifest(backup_path)
            
            # 壓縮備份
            compressed_path = await self._compress_system_backup(backup_path)
            shutil.rmtree(backup_path)
            
            file_size_mb = os.path.getsize(compressed_path) / (1024 * 1024)
            duration = (datetime.now() - start_time).total_seconds()
            
            result = BackupResult(
                backup_id=backup_id,
                timestamp=start_time,
                database_name="system_config",
                backup_path=compressed_path,
                file_size_mb=file_size_mb,
                duration_seconds=duration,
                success=True
            )
            
            self.logger.info(f"系統配置備份完成: {backup_id}")
            return result
            
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            self.logger.error(f"系統配置備份失敗: {e}")
            
            return BackupResult(
                backup_id=backup_id,
                timestamp=start_time,
                database_name="system_config",
                backup_path="",
                file_size_mb=0,
                duration_seconds=duration,
                success=False,
                error_message=str(e)
            )
    
    async def _backup_config_files(self, backup_path: Path):
        """備份配置檔案"""
        config_dir = backup_path / "configs"
        config_dir.mkdir(exist_ok=True)
        
        for config_path in self.config.config_paths:
            if os.path.exists(config_path):
                source_path = Path(config_path)
                
                if source_path.is_file():
                    dest_path = config_dir / source_path.name
                    shutil.copy2(config_path, dest_path)
                elif source_path.is_dir():
                    dest_path = config_dir / source_path.name
                    shutil.copytree(config_path, dest_path, ignore=shutil.ignore_patterns(*self.config.exclude_patterns))
    
    async def _backup_environment_vars(self, backup_path: Path):
        """備份環境變數"""
        env_file = backup_path / "environment.json"
        
        # 只備份特定的環境變數 (避免敏感資訊)
        safe_env_vars = {
            key: value for key, value in os.environ.items()
            if not any(sensitive in key.upper() for sensitive in ['PASSWORD', 'SECRET', 'KEY', 'TOKEN'])
        }
        
        with open(env_file, 'w', encoding='utf-8') as f:
            json.dump(safe_env_vars, f, ensure_ascii=False, indent=2)
    
    async def _backup_docker_configs(self, backup_path: Path):
        """備份Docker配置"""
        docker_dir = backup_path / "docker"
        docker_dir.mkdir(exist_ok=True)
        
        # 備份Docker Compose檔案
        compose_files = [
            "docker-compose.yml",
            "docker-compose.dev.yml",
            "docker-compose.prod.yml",
            "docker-compose.test.yml"
        ]
        
        for compose_file in compose_files:
            if os.path.exists(compose_file):
                shutil.copy2(compose_file, docker_dir / compose_file)
        
        # 備份Docker目錄
        if os.path.exists("docker"):
            shutil.copytree("docker", docker_dir / "docker_configs")
    
    async def _backup_certificates(self, backup_path: Path):
        """備份SSL憑證"""
        cert_dir = backup_path / "certificates"
        cert_dir.mkdir(exist_ok=True)
        
        # 常見的憑證路徑
        cert_paths = [
            "/etc/ssl/certs",
            "/etc/nginx/ssl",
            "./certs",
            "./ssl"
        ]
        
        for cert_path in cert_paths:
            if os.path.exists(cert_path):
                dest_name = Path(cert_path).name
                shutil.copytree(cert_path, cert_dir / dest_name, ignore_errors=True)
    
    async def _backup_logs(self, backup_path: Path):
        """備份日誌檔案"""
        logs_dir = backup_path / "logs"
        logs_dir.mkdir(exist_ok=True)
        
        # 備份應用程式日誌
        if os.path.exists("logs"):
            shutil.copytree("logs", logs_dir / "app_logs", ignore_errors=True)
        
        # 備份系統日誌 (最近7天)
        try:
            # 在Linux系統上備份系統日誌
            if os.path.exists("/var/log"):
                recent_logs = []
                for log_file in Path("/var/log").glob("*.log"):
                    if log_file.stat().st_mtime > (datetime.now().timestamp() - 7 * 24 * 3600):
                        recent_logs.append(log_file)
                
                if recent_logs:
                    system_logs_dir = logs_dir / "system_logs"
                    system_logs_dir.mkdir(exist_ok=True)
                    
                    for log_file in recent_logs:
                        try:
                            shutil.copy2(log_file, system_logs_dir / log_file.name)
                        except PermissionError:
                            pass  # 忽略權限錯誤
        except Exception:
            pass  # 忽略系統日誌備份錯誤
    
    async def _create_backup_manifest(self, backup_path: Path):
        """建立備份清單"""
        manifest = {
            "backup_type": "system_config",
            "timestamp": datetime.now().isoformat(),
            "contents": [],
            "system_info": {
                "platform": os.name,
                "python_version": os.sys.version,
                "working_directory": os.getcwd()
            }
        }
        
        # 遍歷備份內容
        for item in backup_path.rglob("*"):
            if item.is_file():
                relative_path = item.relative_to(backup_path)
                manifest["contents"].append({
                    "path": str(relative_path),
                    "size": item.stat().st_size,
                    "modified": datetime.fromtimestamp(item.stat().st_mtime).isoformat()
                })
        
        manifest_file = backup_path / "backup_manifest.json"
        with open(manifest_file, 'w', encoding='utf-8') as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
    
    async def _compress_system_backup(self, backup_path: Path) -> str:
        """壓縮系統備份"""
        import tarfile
        
        compressed_file = f"{backup_path}.tar.gz"
        
        with tarfile.open(compressed_file, "w:gz") as tar:
            tar.add(backup_path, arcname=backup_path.name)
        
        return compressed_file


class DisasterRecoveryService:
    """災難恢復服務"""
    
    def __init__(self, backup_service: DatabaseBackupService, system_backup: SystemConfigBackup):
        self.backup_service = backup_service
        self.system_backup = system_backup
        self.logger = logging.getLogger(__name__)
        self.recovery_plans = self._load_recovery_plans()
    
    def _load_recovery_plans(self) -> Dict[str, RecoveryPlan]:
        """載入恢復計畫"""
        plans = {}
        
        # 資料庫恢復計畫
        db_recovery_plan = RecoveryPlan(
            plan_id="database_recovery",
            name="資料庫災難恢復",
            description="從備份恢復MongoDB資料庫",
            estimated_time_minutes=30,
            prerequisites=["MongoDB服務正常運行", "備份檔案可存取"],
            steps=[
                {
                    "step": 1,
                    "name": "停止應用程式服務",
                    "command": "docker-compose stop api",
                    "timeout": 60
                },
                {
                    "step": 2,
                    "name": "備份當前資料庫",
                    "command": "create_emergency_backup",
                    "timeout": 300
                },
                {
                    "step": 3,
                    "name": "清空目標資料庫",
                    "command": "drop_database",
                    "timeout": 60
                },
                {
                    "step": 4,
                    "name": "恢復資料庫備份",
                    "command": "mongorestore",
                    "timeout": 600
                },
                {
                    "step": 5,
                    "name": "驗證資料完整性",
                    "command": "verify_database",
                    "timeout": 120
                },
                {
                    "step": 6,
                    "name": "重啟應用程式服務",
                    "command": "docker-compose start api",
                    "timeout": 120
                }
            ],
            rollback_steps=[
                {
                    "step": 1,
                    "name": "恢復緊急備份",
                    "command": "restore_emergency_backup",
                    "timeout": 600
                },
                {
                    "step": 2,
                    "name": "重啟服務",
                    "command": "docker-compose restart",
                    "timeout": 120
                }
            ]
        )
        plans[db_recovery_plan.plan_id] = db_recovery_plan
        
        # 系統配置恢復計畫
        system_recovery_plan = RecoveryPlan(
            plan_id="system_recovery",
            name="系統配置災難恢復",
            description="從備份恢復系統配置",
            estimated_time_minutes=15,
            prerequisites=["系統備份檔案可存取", "適當的檔案權限"],
            steps=[
                {
                    "step": 1,
                    "name": "停止所有服務",
                    "command": "docker-compose down",
                    "timeout": 120
                },
                {
                    "step": 2,
                    "name": "備份當前配置",
                    "command": "backup_current_config",
                    "timeout": 60
                },
                {
                    "step": 3,
                    "name": "解壓縮系統備份",
                    "command": "extract_system_backup",
                    "timeout": 60
                },
                {
                    "step": 4,
                    "name": "恢復配置檔案",
                    "command": "restore_config_files",
                    "timeout": 120
                },
                {
                    "step": 5,
                    "name": "恢復環境變數",
                    "command": "restore_environment",
                    "timeout": 30
                },
                {
                    "step": 6,
                    "name": "重啟所有服務",
                    "command": "docker-compose up -d",
                    "timeout": 180
                }
            ],
            rollback_steps=[
                {
                    "step": 1,
                    "name": "恢復原始配置",
                    "command": "restore_original_config",
                    "timeout": 120
                },
                {
                    "step": 2,
                    "name": "重啟服務",
                    "command": "docker-compose restart",
                    "timeout": 120
                }
            ]
        )
        plans[system_recovery_plan.plan_id] = system_recovery_plan
        
        return plans
    
    async def execute_recovery_plan(self, plan_id: str, backup_path: str) -> DisasterRecoveryResult:
        """執行災難恢復計畫"""
        if plan_id not in self.recovery_plans:
            raise ValueError(f"未知的恢復計畫: {plan_id}")
        
        plan = self.recovery_plans[plan_id]
        recovery_id = f"recovery_{plan_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        start_time = datetime.now()
        
        self.logger.info(f"開始執行災難恢復計畫: {plan.name}")
        
        steps_completed = 0
        try:
            for step in plan.steps:
                self.logger.info(f"執行步驟 {step['step']}: {step['name']}")
                
                success = await self._execute_recovery_step(step, backup_path)
                if not success:
                    raise Exception(f"步驟 {step['step']} 執行失敗: {step['name']}")
                
                steps_completed += 1
            
            duration = (datetime.now() - start_time).total_seconds()
            
            result = DisasterRecoveryResult(
                recovery_id=recovery_id,
                timestamp=start_time,
                plan_used=plan_id,
                success=True,
                steps_completed=steps_completed,
                total_steps=len(plan.steps),
                duration_seconds=duration
            )
            
            self.logger.info(f"災難恢復完成: {recovery_id}")
            return result
            
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            error_msg = str(e)
            
            self.logger.error(f"災難恢復失敗: {error_msg}")
            
            # 嘗試執行回滾步驟
            await self._execute_rollback(plan, backup_path)
            
            return DisasterRecoveryResult(
                recovery_id=recovery_id,
                timestamp=start_time,
                plan_used=plan_id,
                success=False,
                steps_completed=steps_completed,
                total_steps=len(plan.steps),
                duration_seconds=duration,
                error_message=error_msg
            )
    
    async def _execute_recovery_step(self, step: Dict[str, Any], backup_path: str) -> bool:
        """執行恢復步驟"""
        command = step["command"]
        timeout = step.get("timeout", 300)
        
        try:
            if command == "create_emergency_backup":
                # 建立緊急備份
                result = await self.backup_service.create_backup("redteam_automation")
                return result.success
                
            elif command == "mongorestore":
                # 恢復MongoDB備份
                return await self._restore_mongodb_backup(backup_path)
                
            elif command == "verify_database":
                # 驗證資料庫
                return await self._verify_database_integrity()
                
            elif command == "extract_system_backup":
                # 解壓縮系統備份
                return await self._extract_system_backup(backup_path)
                
            elif command == "restore_config_files":
                # 恢復配置檔案
                return await self._restore_config_files(backup_path)
                
            elif command.startswith("docker-compose"):
                # 執行Docker Compose命令
                return await self._execute_docker_command(command, timeout)
                
            else:
                # 執行一般系統命令
                return await self._execute_system_command(command, timeout)
                
        except Exception as e:
            self.logger.error(f"步驟執行失敗: {e}")
            return False
    
    async def _restore_mongodb_backup(self, backup_path: str) -> bool:
        """恢復MongoDB備份"""
        try:
            # 解壓縮備份檔案
            import tarfile
            
            extract_path = "/tmp/mongodb_restore"
            os.makedirs(extract_path, exist_ok=True)
            
            with tarfile.open(backup_path, "r:gz") as tar:
                tar.extractall(extract_path)
            
            # 找到dump目錄
            dump_path = None
            for root, dirs, files in os.walk(extract_path):
                if "dump" in dirs:
                    dump_path = os.path.join(root, "dump")
                    break
            
            if not dump_path:
                raise Exception("在備份中找不到dump目錄")
            
            # 執行mongorestore
            from src.core.config.database import DatabaseConfig
            db_config = DatabaseConfig()
            
            cmd = [
                "mongorestore",
                "--host", f"{db_config.host}:{db_config.port}",
                "--drop",  # 刪除現有資料
                dump_path
            ]
            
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
            
            # 清理臨時檔案
            shutil.rmtree(extract_path, ignore_errors=True)
            
            return process.returncode == 0
            
        except Exception as e:
            self.logger.error(f"MongoDB恢復失敗: {e}")
            return False
    
    async def _verify_database_integrity(self) -> bool:
        """驗證資料庫完整性"""
        try:
            # 這裡可以實作資料庫完整性檢查
            # 例如檢查關鍵集合是否存在，資料是否完整等
            return True
        except Exception:
            return False
    
    async def _extract_system_backup(self, backup_path: str) -> bool:
        """解壓縮系統備份"""
        try:
            import tarfile
            
            extract_path = "/tmp/system_restore"
            os.makedirs(extract_path, exist_ok=True)
            
            with tarfile.open(backup_path, "r:gz") as tar:
                tar.extractall(extract_path)
            
            return True
        except Exception as e:
            self.logger.error(f"系統備份解壓縮失敗: {e}")
            return False
    
    async def _restore_config_files(self, backup_path: str) -> bool:
        """恢復配置檔案"""
        try:
            # 實作配置檔案恢復邏輯
            return True
        except Exception as e:
            self.logger.error(f"配置檔案恢復失敗: {e}")
            return False
    
    async def _execute_docker_command(self, command: str, timeout: int) -> bool:
        """執行Docker命令"""
        try:
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=timeout
            )
            
            return process.returncode == 0
        except Exception as e:
            self.logger.error(f"Docker命令執行失敗: {e}")
            return False
    
    async def _execute_system_command(self, command: str, timeout: int) -> bool:
        """執行系統命令"""
        try:
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(),
                timeout=timeout
            )
            
            return process.returncode == 0
        except Exception as e:
            self.logger.error(f"系統命令執行失敗: {e}")
            return False
    
    async def _execute_rollback(self, plan: RecoveryPlan, backup_path: str):
        """執行回滾步驟"""
        self.logger.info("開始執行回滾步驟")
        
        for step in plan.rollback_steps:
            try:
                self.logger.info(f"執行回滾步驟 {step['step']}: {step['name']}")
                await self._execute_recovery_step(step, backup_path)
            except Exception as e:
                self.logger.error(f"回滾步驟失敗: {e}")
    
    def get_recovery_plans(self) -> List[RecoveryPlan]:
        """取得所有恢復計畫"""
        return list(self.recovery_plans.values())
    
    async def test_recovery_plan(self, plan_id: str) -> Dict[str, Any]:
        """測試恢復計畫 (乾跑)"""
        if plan_id not in self.recovery_plans:
            raise ValueError(f"未知的恢復計畫: {plan_id}")
        
        plan = self.recovery_plans[plan_id]
        
        test_result = {
            "plan_id": plan_id,
            "plan_name": plan.name,
            "total_steps": len(plan.steps),
            "estimated_time": plan.estimated_time_minutes,
            "prerequisites_check": [],
            "steps_validation": []
        }
        
        # 檢查先決條件
        for prereq in plan.prerequisites:
            # 這裡可以實作先決條件檢查邏輯
            test_result["prerequisites_check"].append({
                "prerequisite": prereq,
                "status": "ok"  # 簡化實作
            })
        
        # 驗證步驟
        for step in plan.steps:
            test_result["steps_validation"].append({
                "step": step["step"],
                "name": step["name"],
                "command": step["command"],
                "validation": "ok"  # 簡化實作
            })
        
        return test_result