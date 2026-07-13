"""
回滾管理器
提供配置變更的回滾和版本控制功能
"""

import os
import json
import shutil
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from pathlib import Path
from dataclasses import dataclass, asdict
from enum import Enum
import tempfile
import hashlib

from .config_backup_service import ConfigBackupService, ConfigBackupResult, ConfigRestoreResult


class RollbackStatus(Enum):
    """回滾狀態"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class RollbackType(Enum):
    """回滾類型"""
    CONFIGURATION = "configuration"
    FULL_SYSTEM = "full_system"
    SELECTIVE = "selective"


@dataclass
class RollbackPoint:
    """回滾點"""
    rollback_id: str
    timestamp: datetime
    description: str
    rollback_type: RollbackType
    backup_id: str
    created_by: str
    system_state: Dict[str, Any]
    affected_components: List[str]
    pre_rollback_backup_id: Optional[str] = None


@dataclass
class RollbackOperation:
    """回滾操作"""
    operation_id: str
    rollback_point_id: str
    timestamp: datetime
    status: RollbackStatus
    progress_percentage: float
    current_step: str
    total_steps: int
    completed_steps: int
    duration_seconds: float
    error_message: Optional[str] = None
    rollback_log: List[str] = None
    
    def __post_init__(self):
        if self.rollback_log is None:
            self.rollback_log = []


@dataclass
class RollbackValidationResult:
    """回滾驗證結果"""
    validation_id: str
    rollback_point_id: str
    timestamp: datetime
    is_valid: bool
    can_rollback: bool
    validation_errors: List[str]
    validation_warnings: List[str]
    estimated_duration_minutes: float
    affected_services: List[str]
    required_downtime: bool


class RollbackManager:
    """回滾管理器"""
    
    def __init__(self, backup_service: Optional[ConfigBackupService] = None):
        self.backup_service = backup_service or ConfigBackupService()
        self.logger = logging.getLogger(__name__)
        
        # 回滾點存儲目錄
        self.rollback_dir = Path("data/rollback")
        self.rollback_dir.mkdir(parents=True, exist_ok=True)
        
        # 回滾點和操作緩存
        self.rollback_points: List[RollbackPoint] = []
        self.rollback_operations: List[RollbackOperation] = []
    
    async def create_rollback_point(self, description: str, 
                                  rollback_type: RollbackType = RollbackType.CONFIGURATION,
                                  created_by: str = "system") -> RollbackPoint:
        """建立回滾點"""
        rollback_id = f"rollback_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        
        self.logger.info(f"建立回滾點: {rollback_id}")
        
        try:
            # 建立配置備份
            backup_result = await self.backup_service.create_config_backup(
                description=f"回滾點備份: {description}"
            )
            
            if not backup_result.success:
                raise Exception(f"建立備份失敗: {backup_result.error_message}")
            
            # 收集系統狀態
            system_state = await self._collect_system_state()
            
            # 確定受影響的組件
            affected_components = await self._identify_affected_components(rollback_type)
            
            # 建立回滾點
            rollback_point = RollbackPoint(
                rollback_id=rollback_id,
                timestamp=datetime.now(),
                description=description,
                rollback_type=rollback_type,
                backup_id=backup_result.backup_id,
                created_by=created_by,
                system_state=system_state,
                affected_components=affected_components
            )
            
            # 儲存回滾點
            await self._save_rollback_point(rollback_point)
            self.rollback_points.append(rollback_point)
            
            self.logger.info(f"回滾點建立完成: {rollback_id}")
            return rollback_point
            
        except Exception as e:
            error_msg = str(e)
            self.logger.error(f"建立回滾點失敗: {error_msg}")
            raise Exception(f"建立回滾點失敗: {error_msg}")
    
    async def _collect_system_state(self) -> Dict[str, Any]:
        """收集系統狀態"""
        try:
            system_state = {
                "timestamp": datetime.now().isoformat(),
                "working_directory": os.getcwd(),
                "environment_variables": dict(os.environ),
                "running_processes": await self._get_running_processes(),
                "docker_containers": await self._get_docker_containers(),
                "file_permissions": await self._get_critical_file_permissions(),
                "network_configuration": await self._get_network_configuration(),
                "system_resources": await self._get_system_resources()
            }
            
            return system_state
            
        except Exception as e:
            self.logger.warning(f"收集系統狀態時發生錯誤: {e}")
            return {"error": str(e), "timestamp": datetime.now().isoformat()}
    
    async def _get_running_processes(self) -> List[Dict[str, Any]]:
        """取得運行中的進程"""
        try:
            import psutil
            processes = []
            
            for proc in psutil.process_iter(['pid', 'name', 'cmdline', 'status']):
                try:
                    proc_info = proc.info
                    if proc_info['name'] in ['python', 'docker', 'mongod', 'redis-server', 'nginx']:
                        processes.append(proc_info)
                except (psutil.NoSuchProcess, psutil.AccessDenied):
                    continue
            
            return processes
            
        except ImportError:
            self.logger.warning("psutil 未安裝，無法收集進程資訊")
            return []
        except Exception as e:
            self.logger.warning(f"收集進程資訊失敗: {e}")
            return []
    
    async def _get_docker_containers(self) -> List[Dict[str, Any]]:
        """取得Docker容器狀態"""
        try:
            import subprocess
            result = subprocess.run(
                ["docker", "ps", "-a", "--format", "json"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                containers = []
                for line in result.stdout.strip().split('\n'):
                    if line:
                        try:
                            containers.append(json.loads(line))
                        except json.JSONDecodeError:
                            continue
                return containers
            else:
                return []
                
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception) as e:
            self.logger.warning(f"收集Docker容器資訊失敗: {e}")
            return []
    
    async def _get_critical_file_permissions(self) -> Dict[str, str]:
        """取得關鍵檔案權限"""
        critical_files = [
            "docker-compose.yml",
            "config/",
            ".env",
            "scripts/",
            "src/"
        ]
        
        permissions = {}
        
        for file_path in critical_files:
            try:
                path_obj = Path(file_path)
                if path_obj.exists():
                    stat = path_obj.stat()
                    permissions[file_path] = oct(stat.st_mode)[-3:]
            except Exception as e:
                permissions[file_path] = f"error: {e}"
        
        return permissions
    
    async def _get_network_configuration(self) -> Dict[str, Any]:
        """取得網路配置"""
        try:
            network_config = {
                "hostname": os.uname().nodename if hasattr(os, 'uname') else "unknown",
                "docker_networks": await self._get_docker_networks(),
                "listening_ports": await self._get_listening_ports()
            }
            
            return network_config
            
        except Exception as e:
            self.logger.warning(f"收集網路配置失敗: {e}")
            return {"error": str(e)}
    
    async def _get_docker_networks(self) -> List[Dict[str, Any]]:
        """取得Docker網路"""
        try:
            import subprocess
            result = subprocess.run(
                ["docker", "network", "ls", "--format", "json"],
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                networks = []
                for line in result.stdout.strip().split('\n'):
                    if line:
                        try:
                            networks.append(json.loads(line))
                        except json.JSONDecodeError:
                            continue
                return networks
            else:
                return []
                
        except Exception as e:
            self.logger.warning(f"收集Docker網路資訊失敗: {e}")
            return []
    
    async def _get_listening_ports(self) -> List[Dict[str, Any]]:
        """取得監聽端口"""
        try:
            import psutil
            connections = psutil.net_connections(kind='inet')
            
            listening_ports = []
            for conn in connections:
                if conn.status == psutil.CONN_LISTEN:
                    listening_ports.append({
                        "address": conn.laddr.ip,
                        "port": conn.laddr.port,
                        "pid": conn.pid
                    })
            
            return listening_ports
            
        except ImportError:
            self.logger.warning("psutil 未安裝，無法收集端口資訊")
            return []
        except Exception as e:
            self.logger.warning(f"收集端口資訊失敗: {e}")
            return []
    
    async def _get_system_resources(self) -> Dict[str, Any]:
        """取得系統資源"""
        try:
            import psutil
            
            return {
                "cpu_percent": psutil.cpu_percent(interval=1),
                "memory_percent": psutil.virtual_memory().percent,
                "disk_usage": {
                    "total": psutil.disk_usage('/').total,
                    "used": psutil.disk_usage('/').used,
                    "free": psutil.disk_usage('/').free,
                    "percent": psutil.disk_usage('/').percent
                }
            }
            
        except ImportError:
            self.logger.warning("psutil 未安裝，無法收集系統資源資訊")
            return {}
        except Exception as e:
            self.logger.warning(f"收集系統資源失敗: {e}")
            return {"error": str(e)}
    
    async def _identify_affected_components(self, rollback_type: RollbackType) -> List[str]:
        """識別受影響的組件"""
        if rollback_type == RollbackType.CONFIGURATION:
            return [
                "docker-compose",
                "environment-variables",
                "application-config",
                "monitoring-config",
                "network-config"
            ]
        elif rollback_type == RollbackType.FULL_SYSTEM:
            return [
                "docker-compose",
                "environment-variables",
                "application-config",
                "monitoring-config",
                "network-config",
                "database-config",
                "security-config",
                "logging-config"
            ]
        else:  # SELECTIVE
            return ["selective-components"]
    
    async def _save_rollback_point(self, rollback_point: RollbackPoint):
        """儲存回滾點"""
        rollback_file = self.rollback_dir / f"{rollback_point.rollback_id}.json"
        
        with open(rollback_file, 'w', encoding='utf-8') as f:
            json.dump(asdict(rollback_point), f, ensure_ascii=False, indent=2, default=str)
    
    def list_rollback_points(self, limit: Optional[int] = None) -> List[RollbackPoint]:
        """列出回滾點"""
        rollback_points = sorted(self.rollback_points, key=lambda x: x.timestamp, reverse=True)
        
        if limit:
            return rollback_points[:limit]
        
        return rollback_points
    
    def get_rollback_point(self, rollback_point_id: str) -> Optional[RollbackPoint]:
        """取得回滾點詳情"""
        return self._find_rollback_point(rollback_point_id)
    
    def _find_rollback_point(self, rollback_point_id: str) -> Optional[RollbackPoint]:
        """尋找回滾點"""
        for rollback_point in self.rollback_points:
            if rollback_point.rollback_id == rollback_point_id:
                return rollback_point
        return None
    
    async def delete_rollback_point(self, rollback_point_id: str) -> bool:
        """刪除回滾點"""
        try:
            rollback_point = self._find_rollback_point(rollback_point_id)
            if not rollback_point:
                return False
            
            # 刪除關聯的備份
            await self.backup_service.delete_config_backup(rollback_point.backup_id)
            
            if rollback_point.pre_rollback_backup_id:
                await self.backup_service.delete_config_backup(rollback_point.pre_rollback_backup_id)
            
            # 刪除回滾點檔案
            rollback_file = self.rollback_dir / f"{rollback_point_id}.json"
            if rollback_file.exists():
                rollback_file.unlink()
            
            # 從緩存中移除
            self.rollback_points = [rp for rp in self.rollback_points if rp.rollback_id != rollback_point_id]
            
            self.logger.info(f"已刪除回滾點: {rollback_point_id}")
            return True
            
        except Exception as e:
            self.logger.error(f"刪除回滾點失敗 {rollback_point_id}: {e}")
            return False