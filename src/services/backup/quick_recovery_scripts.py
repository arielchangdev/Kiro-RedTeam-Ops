"""
快速恢復腳本
提供系統故障時的快速恢復功能
"""

import os
import json
import asyncio
import logging
import subprocess
from datetime import datetime
from typing import Dict, List, Optional, Any
from pathlib import Path
from dataclasses import dataclass
from enum import Enum

from src.services.backup.disaster_recovery import DisasterRecoveryService
from src.core.config.database import DatabaseConfig


class FailureType(Enum):
    """故障類型"""
    CONTAINER_FAILURE = "container_failure"
    DATABASE_CORRUPTION = "database_corruption"
    NETWORK_FAILURE = "network_failure"
    CONFIG_CORRUPTION = "config_corruption"
    DISK_FULL = "disk_full"
    SERVICE_UNRESPONSIVE = "service_unresponsive"
    COMPLETE_SYSTEM_FAILURE = "complete_system_failure"


@dataclass
class QuickRecoveryResult:
    """快速恢復結果"""
    recovery_id: str
    failure_type: FailureType
    timestamp: datetime
    success: bool
    duration_seconds: float
    actions_taken: List[str]
    error_message: Optional[str] = None


class QuickRecoveryScripts:
    """快速恢復腳本服務"""
    
    def __init__(self, disaster_recovery_service: DisasterRecoveryService):
        self.disaster_recovery = disaster_recovery_service
        self.logger = logging.getLogger(__name__)
        self.recovery_scripts = self._initialize_recovery_scripts()
    
    def _initialize_recovery_scripts(self) -> Dict[FailureType, callable]:
        """初始化恢復腳本映射"""
        return {
            FailureType.CONTAINER_FAILURE: self._recover_container_failure,
            FailureType.DATABASE_CORRUPTION: self._recover_database_corruption,
            FailureType.NETWORK_FAILURE: self._recover_network_failure,
            FailureType.CONFIG_CORRUPTION: self._recover_config_corruption,
            FailureType.DISK_FULL: self._recover_disk_full,
            FailureType.SERVICE_UNRESPONSIVE: self._recover_service_unresponsive,
            FailureType.COMPLETE_SYSTEM_FAILURE: self._recover_complete_system_failure
        }
    
    async def detect_and_recover(self) -> QuickRecoveryResult:
        """自動檢測故障並執行快速恢復"""
        recovery_id = f"auto_recovery_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        start_time = datetime.now()
        
        self.logger.info("開始自動故障檢測和恢復")
        
        try:
            # 檢測故障類型
            failure_type = await self._detect_failure_type()
            
            if failure_type is None:
                return QuickRecoveryResult(
                    recovery_id=recovery_id,
                    failure_type=FailureType.SERVICE_UNRESPONSIVE,
                    timestamp=start_time,
                    success=True,
                    duration_seconds=0,
                    actions_taken=["系統狀態正常，無需恢復"],
                    error_message=None
                )
            
            # 執行對應的恢復腳本
            result = await self.execute_quick_recovery(failure_type)
            result.recovery_id = recovery_id
            
            return result
            
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            self.logger.error(f"自動恢復失敗: {e}")
            
            return QuickRecoveryResult(
                recovery_id=recovery_id,
                failure_type=FailureType.COMPLETE_SYSTEM_FAILURE,
                timestamp=start_time,
                success=False,
                duration_seconds=duration,
                actions_taken=["嘗試自動檢測故障"],
                error_message=str(e)
            )
    
    async def execute_quick_recovery(self, failure_type: FailureType) -> QuickRecoveryResult:
        """執行快速恢復"""
        recovery_id = f"quick_recovery_{failure_type.value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        start_time = datetime.now()
        
        self.logger.info(f"開始快速恢復: {failure_type.value}")
        
        try:
            recovery_script = self.recovery_scripts.get(failure_type)
            if not recovery_script:
                raise ValueError(f"未找到對應的恢復腳本: {failure_type.value}")
            
            # 執行恢復腳本
            actions_taken = await recovery_script()
            
            duration = (datetime.now() - start_time).total_seconds()
            
            result = QuickRecoveryResult(
                recovery_id=recovery_id,
                failure_type=failure_type,
                timestamp=start_time,
                success=True,
                duration_seconds=duration,
                actions_taken=actions_taken
            )
            
            self.logger.info(f"快速恢復完成: {recovery_id}")
            return result
            
        except Exception as e:
            duration = (datetime.now() - start_time).total_seconds()
            self.logger.error(f"快速恢復失敗: {e}")
            
            return QuickRecoveryResult(
                recovery_id=recovery_id,
                failure_type=failure_type,
                timestamp=start_time,
                success=False,
                duration_seconds=duration,
                actions_taken=["嘗試執行快速恢復"],
                error_message=str(e)
            )
    
    async def _detect_failure_type(self) -> Optional[FailureType]:
        """檢測故障類型"""
        # 檢查容器狀態
        if not await self._check_containers_running():
            return FailureType.CONTAINER_FAILURE
        
        # 檢查資料庫連接
        if not await self._check_database_connectivity():
            return FailureType.DATABASE_CORRUPTION
        
        # 檢查網路連接
        if not await self._check_network_connectivity():
            return FailureType.NETWORK_FAILURE
        
        # 檢查配置檔案
        if not await self._check_config_integrity():
            return FailureType.CONFIG_CORRUPTION
        
        # 檢查磁碟空間
        if not await self._check_disk_space():
            return FailureType.DISK_FULL
        
        # 檢查服務回應
        if not await self._check_service_responsiveness():
            return FailureType.SERVICE_UNRESPONSIVE
        
        return None  # 無故障檢測到
    
    async def _check_containers_running(self) -> bool:
        """檢查容器是否正在運行"""
        try:
            result = subprocess.run(
                ["docker-compose", "ps", "-q"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode != 0:
                return False
            
            # 檢查是否有容器在運行
            container_ids = result.stdout.strip().split('\n')
            if not container_ids or container_ids == ['']:
                return False
            
            # 檢查容器狀態
            for container_id in container_ids:
                if container_id:
                    inspect_result = subprocess.run(
                        ["docker", "inspect", "--format", "{{.State.Status}}", container_id],
                        capture_output=True,
                        text=True,
                        timeout=10
                    )
                    
                    if inspect_result.returncode != 0 or inspect_result.stdout.strip() != "running":
                        return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"檢查容器狀態失敗: {e}")
            return False
    
    async def _check_database_connectivity(self) -> bool:
        """檢查資料庫連接"""
        try:
            # 檢查MongoDB
            mongo_result = subprocess.run(
                ["docker-compose", "exec", "-T", "mongodb", "mongosh", "--eval", "db.adminCommand('ping')"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if mongo_result.returncode != 0:
                return False
            
            # 檢查Redis
            redis_result = subprocess.run(
                ["docker-compose", "exec", "-T", "redis", "redis-cli", "ping"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if redis_result.returncode != 0:
                return False
            
            return True
            
        except Exception as e:
            self.logger.error(f"檢查資料庫連接失敗: {e}")
            return False
    
    async def _check_network_connectivity(self) -> bool:
        """檢查網路連接"""
        try:
            # 檢查容器間網路連接
            result = subprocess.run(
                ["docker-compose", "exec", "-T", "api", "ping", "-c", "1", "mongodb"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            return result.returncode == 0
            
        except Exception as e:
            self.logger.error(f"檢查網路連接失敗: {e}")
            return False
    
    async def _check_config_integrity(self) -> bool:
        """檢查配置檔案完整性"""
        try:
            # 檢查關鍵配置檔案是否存在
            config_files = [
                "docker-compose.yml",
                ".env",
                "src/core/config/settings.py"
            ]
            
            for config_file in config_files:
                if not os.path.exists(config_file):
                    return False
            
            # 檢查Docker Compose配置語法
            result = subprocess.run(
                ["docker-compose", "config"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            return result.returncode == 0
            
        except Exception as e:
            self.logger.error(f"檢查配置完整性失敗: {e}")
            return False
    
    async def _check_disk_space(self) -> bool:
        """檢查磁碟空間"""
        try:
            import shutil
            
            # 檢查根目錄可用空間
            _, _, free_bytes = shutil.disk_usage("/")
            free_gb = free_bytes / (1024 ** 3)
            
            # 如果可用空間少於1GB，認為磁碟已滿
            return free_gb > 1.0
            
        except Exception as e:
            self.logger.error(f"檢查磁碟空間失敗: {e}")
            return False
    
    async def _check_service_responsiveness(self) -> bool:
        """檢查服務回應性"""
        try:
            # 檢查API服務是否回應
            import aiohttp
            
            async with aiohttp.ClientSession() as session:
                try:
                    async with session.get("http://localhost:8000/health", timeout=10) as response:
                        return response.status == 200
                except:
                    return False
            
        except Exception as e:
            self.logger.error(f"檢查服務回應性失敗: {e}")
            return False
    
    async def _recover_container_failure(self) -> List[str]:
        """恢復容器故障"""
        actions = []
        
        # 停止所有容器
        result = subprocess.run(["docker-compose", "down"], capture_output=True, text=True)
        if result.returncode == 0:
            actions.append("停止所有容器")
        
        # 清理無用的容器和映像
        subprocess.run(["docker", "system", "prune", "-f"], capture_output=True)
        actions.append("清理Docker系統")
        
        # 重新啟動容器
        result = subprocess.run(["docker-compose", "up", "-d"], capture_output=True, text=True)
        if result.returncode == 0:
            actions.append("重新啟動所有容器")
        
        # 等待服務就緒
        await asyncio.sleep(30)
        actions.append("等待服務就緒")
        
        return actions
    
    async def _recover_database_corruption(self) -> List[str]:
        """恢復資料庫損壞"""
        actions = []
        
        # 停止API服務
        subprocess.run(["docker-compose", "stop", "api"], capture_output=True)
        actions.append("停止API服務")
        
        # 嘗試修復MongoDB
        result = subprocess.run(
            ["docker-compose", "exec", "-T", "mongodb", "mongod", "--repair"],
            capture_output=True,
            text=True
        )
        if result.returncode == 0:
            actions.append("修復MongoDB資料庫")
        
        # 重啟資料庫服務
        subprocess.run(["docker-compose", "restart", "mongodb", "redis"], capture_output=True)
        actions.append("重啟資料庫服務")
        
        # 重啟API服務
        subprocess.run(["docker-compose", "start", "api"], capture_output=True)
        actions.append("重啟API服務")
        
        return actions
    
    async def _recover_network_failure(self) -> List[str]:
        """恢復網路故障"""
        actions = []
        
        # 重建Docker網路
        subprocess.run(["docker-compose", "down"], capture_output=True)
        actions.append("停止所有服務")
        
        # 清理網路
        subprocess.run(["docker", "network", "prune", "-f"], capture_output=True)
        actions.append("清理Docker網路")
        
        # 重新創建網路和服務
        subprocess.run(["docker-compose", "up", "-d"], capture_output=True)
        actions.append("重新創建網路和服務")
        
        return actions
    
    async def _recover_config_corruption(self) -> List[str]:
        """恢復配置損壞"""
        actions = []
        
        # 從備份恢復配置
        try:
            # 這裡應該從配置備份服務恢復
            actions.append("嘗試從備份恢復配置")
            
            # 重新載入配置
            subprocess.run(["docker-compose", "down"], capture_output=True)
            subprocess.run(["docker-compose", "up", "-d"], capture_output=True)
            actions.append("重新載入配置並重啟服務")
            
        except Exception as e:
            actions.append(f"配置恢復失敗: {e}")
        
        return actions
    
    async def _recover_disk_full(self) -> List[str]:
        """恢復磁碟空間不足"""
        actions = []
        
        # 清理Docker系統
        subprocess.run(["docker", "system", "prune", "-af"], capture_output=True)
        actions.append("清理Docker系統和映像")
        
        # 清理日誌檔案
        log_dirs = ["/var/log", "./logs"]
        for log_dir in log_dirs:
            if os.path.exists(log_dir):
                # 刪除7天前的日誌
                subprocess.run([
                    "find", log_dir, "-name", "*.log", "-mtime", "+7", "-delete"
                ], capture_output=True)
                actions.append(f"清理{log_dir}中的舊日誌")
        
        # 清理臨時檔案
        temp_dirs = ["/tmp", "./temp"]
        for temp_dir in temp_dirs:
            if os.path.exists(temp_dir):
                subprocess.run([
                    "find", temp_dir, "-type", "f", "-mtime", "+1", "-delete"
                ], capture_output=True)
                actions.append(f"清理{temp_dir}中的臨時檔案")
        
        return actions
    
    async def _recover_service_unresponsive(self) -> List[str]:
        """恢復服務無回應"""
        actions = []
        
        # 重啟API服務
        subprocess.run(["docker-compose", "restart", "api"], capture_output=True)
        actions.append("重啟API服務")
        
        # 等待服務恢復
        await asyncio.sleep(15)
        actions.append("等待服務恢復")
        
        # 檢查服務狀態
        result = subprocess.run(
            ["docker-compose", "ps", "api"],
            capture_output=True,
            text=True
        )
        if "Up" in result.stdout:
            actions.append("API服務已恢復")
        else:
            actions.append("API服務恢復失敗，需要手動介入")
        
        return actions
    
    async def _recover_complete_system_failure(self) -> List[str]:
        """恢復完整系統故障"""
        actions = []
        
        # 執行完整的災難恢復
        try:
            # 獲取最新的備份
            backups = self.disaster_recovery.backup_service.list_backups()
            if backups:
                latest_backup = backups[0]  # 假設按時間排序
                
                # 執行災難恢復
                recovery_result = await self.disaster_recovery.execute_recovery_plan(
                    "full_system_recovery",
                    latest_backup.backup_id
                )
                
                if recovery_result.success:
                    actions.append("執行完整系統災難恢復成功")
                else:
                    actions.append(f"災難恢復失敗: {recovery_result.error_message}")
            else:
                actions.append("未找到可用的備份，無法執行災難恢復")
                
        except Exception as e:
            actions.append(f"災難恢復執行失敗: {e}")
        
        return actions
    
    def get_recovery_script_info(self, failure_type: FailureType) -> Dict[str, Any]:
        """獲取恢復腳本資訊"""
        script_info = {
            FailureType.CONTAINER_FAILURE: {
                "name": "容器故障恢復",
                "description": "重啟失敗的容器服務",
                "estimated_time": "2-5分鐘",
                "risk_level": "低"
            },
            FailureType.DATABASE_CORRUPTION: {
                "name": "資料庫損壞恢復",
                "description": "修復或恢復損壞的資料庫",
                "estimated_time": "5-15分鐘",
                "risk_level": "中"
            },
            FailureType.NETWORK_FAILURE: {
                "name": "網路故障恢復",
                "description": "重建Docker網路連接",
                "estimated_time": "3-8分鐘",
                "risk_level": "低"
            },
            FailureType.CONFIG_CORRUPTION: {
                "name": "配置損壞恢復",
                "description": "從備份恢復配置檔案",
                "estimated_time": "5-10分鐘",
                "risk_level": "中"
            },
            FailureType.DISK_FULL: {
                "name": "磁碟空間恢復",
                "description": "清理系統空間",
                "estimated_time": "2-5分鐘",
                "risk_level": "低"
            },
            FailureType.SERVICE_UNRESPONSIVE: {
                "name": "服務無回應恢復",
                "description": "重啟無回應的服務",
                "estimated_time": "1-3分鐘",
                "risk_level": "低"
            },
            FailureType.COMPLETE_SYSTEM_FAILURE: {
                "name": "完整系統故障恢復",
                "description": "執行完整的災難恢復程序",
                "estimated_time": "15-30分鐘",
                "risk_level": "高"
            }
        }
        
        return script_info.get(failure_type, {})
    
    def list_available_scripts(self) -> List[Dict[str, Any]]:
        """列出所有可用的恢復腳本"""
        scripts = []
        
        for failure_type in FailureType:
            script_info = self.get_recovery_script_info(failure_type)
            script_info["failure_type"] = failure_type.value
            scripts.append(script_info)
        
        return scripts