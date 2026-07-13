"""
Auto-repair system for Red Team Automation
自動修復系統
"""
import asyncio
import logging
import time
import json
import subprocess
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Set
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import docker
import aiohttp

from .runtime_error_monitor import (
    ServiceAnomalyDetection, ErrorClassification, ErrorSeverityLevel,
    ContainerStatus, ServiceHealthStatus
)


class RepairActionType(str, Enum):
    """修復動作類型"""
    RESTART_CONTAINER = "restart_container"
    RESTART_SERVICE = "restart_service"
    RELOAD_CONFIG = "reload_config"
    SCALE_SERVICE = "scale_service"
    CLEAR_CACHE = "clear_cache"
    FREE_RESOURCES = "free_resources"
    RESET_NETWORK = "reset_network"
    BACKUP_AND_RESTORE = "backup_and_restore"
    MANUAL_INTERVENTION = "manual_intervention"


class RepairStatus(str, Enum):
    """修復狀態"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    REQUIRES_APPROVAL = "requires_approval"


@dataclass
class RepairAction:
    """修復動作"""
    action_id: str
    action_type: RepairActionType
    target_service: str
    description: str
    command: Optional[str] = None
    parameters: Dict[str, Any] = field(default_factory=dict)
    requires_approval: bool = False
    timeout_seconds: int = 300
    retry_count: int = 0
    max_retries: int = 3
    created_at: datetime = field(default_factory=datetime.now)


@dataclass
class RepairResult:
    """修復結果"""
    action_id: str
    status: RepairStatus
    started_at: datetime
    completed_at: Optional[datetime] = None
    duration: float = 0.0
    success: bool = False
    error_message: Optional[str] = None
    output: Optional[str] = None
    retry_count: int = 0
    rollback_available: bool = False
    rollback_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RepairPlan:
    """修復計劃"""
    plan_id: str
    anomaly: ServiceAnomalyDetection
    classification: ErrorClassification
    actions: List[RepairAction] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)
    approved: bool = False
    executed: bool = False
    results: List[RepairResult] = field(default_factory=list)


class RepairStrategy(ABC):
    """修復策略抽象基類"""
    
    @abstractmethod
    def can_handle(self, anomaly: ServiceAnomalyDetection, classification: ErrorClassification) -> bool:
        """判斷是否可以處理此異常"""
        pass
    
    @abstractmethod
    async def create_repair_plan(
        self, 
        anomaly: ServiceAnomalyDetection, 
        classification: ErrorClassification
    ) -> RepairPlan:
        """創建修復計劃"""
        pass


class ContainerRestartStrategy(RepairStrategy):
    """容器重啟策略"""
    
    def can_handle(self, anomaly: ServiceAnomalyDetection, classification: ErrorClassification) -> bool:
        return anomaly.anomaly_type in [
            "container_not_running", 
            "service_unreachable", 
            "service_timeout"
        ]
    
    async def create_repair_plan(
        self, 
        anomaly: ServiceAnomalyDetection, 
        classification: ErrorClassification
    ) -> RepairPlan:
        plan_id = f"restart_{anomaly.service_name}_{int(time.time())}"
        
        actions = [
            RepairAction(
                action_id=f"{plan_id}_restart",
                action_type=RepairActionType.RESTART_CONTAINER,
                target_service=anomaly.service_name,
                description=f"Restart container {anomaly.service_name}",
                command=f"docker restart {anomaly.service_name}",
                timeout_seconds=120,
                requires_approval=anomaly.severity == ErrorSeverityLevel.CRITICAL
            )
        ]
        
        return RepairPlan(
            plan_id=plan_id,
            anomaly=anomaly,
            classification=classification,
            actions=actions
        )


class ServiceRestartStrategy(RepairStrategy):
    """服務重啟策略"""
    
    def can_handle(self, anomaly: ServiceAnomalyDetection, classification: ErrorClassification) -> bool:
        return anomaly.anomaly_type in [
            "service_error", 
            "high_memory_usage", 
            "frequent_restarts"
        ]
    
    async def create_repair_plan(
        self, 
        anomaly: ServiceAnomalyDetection, 
        classification: ErrorClassification
    ) -> RepairPlan:
        plan_id = f"service_restart_{anomaly.service_name}_{int(time.time())}"
        
        actions = []
        
        # 如果是記憶體使用過高，先嘗試清理快取
        if anomaly.anomaly_type == "high_memory_usage":
            actions.append(RepairAction(
                action_id=f"{plan_id}_clear_cache",
                action_type=RepairActionType.CLEAR_CACHE,
                target_service=anomaly.service_name,
                description=f"Clear cache for {anomaly.service_name}",
                timeout_seconds=60
            ))
        
        # 重啟服務
        actions.append(RepairAction(
            action_id=f"{plan_id}_restart",
            action_type=RepairActionType.RESTART_SERVICE,
            target_service=anomaly.service_name,
            description=f"Restart service {anomaly.service_name}",
            command=f"docker-compose restart {anomaly.service_name}",
            timeout_seconds=180,
            requires_approval=anomaly.severity == ErrorSeverityLevel.CRITICAL
        ))
        
        return RepairPlan(
            plan_id=plan_id,
            anomaly=anomaly,
            classification=classification,
            actions=actions
        )


class ConfigReloadStrategy(RepairStrategy):
    """配置重載策略"""
    
    def can_handle(self, anomaly: ServiceAnomalyDetection, classification: ErrorClassification) -> bool:
        return (
            "config" in anomaly.description.lower() or
            classification.error_type in ["api_error", "authentication"]
        )
    
    async def create_repair_plan(
        self, 
        anomaly: ServiceAnomalyDetection, 
        classification: ErrorClassification
    ) -> RepairPlan:
        plan_id = f"config_reload_{anomaly.service_name}_{int(time.time())}"
        
        actions = [
            RepairAction(
                action_id=f"{plan_id}_reload",
                action_type=RepairActionType.RELOAD_CONFIG,
                target_service=anomaly.service_name,
                description=f"Reload configuration for {anomaly.service_name}",
                timeout_seconds=60,
                requires_approval=True  # 配置重載通常需要審批
            )
        ]
        
        return RepairPlan(
            plan_id=plan_id,
            anomaly=anomaly,
            classification=classification,
            actions=actions
        )


class ResourceCleanupStrategy(RepairStrategy):
    """資源清理策略"""
    
    def can_handle(self, anomaly: ServiceAnomalyDetection, classification: ErrorClassification) -> bool:
        return anomaly.anomaly_type in [
            "high_cpu_usage", 
            "high_memory_usage", 
            "high_system_cpu", 
            "high_system_memory",
            "disk_space_critical"
        ]
    
    async def create_repair_plan(
        self, 
        anomaly: ServiceAnomalyDetection, 
        classification: ErrorClassification
    ) -> RepairPlan:
        plan_id = f"cleanup_{anomaly.service_name}_{int(time.time())}"
        
        actions = []
        
        if "memory" in anomaly.anomaly_type:
            actions.extend([
                RepairAction(
                    action_id=f"{plan_id}_clear_cache",
                    action_type=RepairActionType.CLEAR_CACHE,
                    target_service=anomaly.service_name,
                    description="Clear application cache",
                    timeout_seconds=60
                ),
                RepairAction(
                    action_id=f"{plan_id}_gc",
                    action_type=RepairActionType.FREE_RESOURCES,
                    target_service=anomaly.service_name,
                    description="Force garbage collection",
                    command="docker exec {service} sh -c 'kill -USR1 1'",
                    timeout_seconds=30
                )
            ])
        
        if "disk" in anomaly.anomaly_type:
            actions.extend([
                RepairAction(
                    action_id=f"{plan_id}_cleanup_logs",
                    action_type=RepairActionType.FREE_RESOURCES,
                    target_service="system",
                    description="Clean up old log files",
                    command="find /var/log -name '*.log' -mtime +7 -delete",
                    timeout_seconds=120,
                    requires_approval=True
                ),
                RepairAction(
                    action_id=f"{plan_id}_cleanup_docker",
                    action_type=RepairActionType.FREE_RESOURCES,
                    target_service="system",
                    description="Clean up Docker resources",
                    command="docker system prune -f",
                    timeout_seconds=300
                )
            ])
        
        return RepairPlan(
            plan_id=plan_id,
            anomaly=anomaly,
            classification=classification,
            actions=actions
        )


class NetworkResetStrategy(RepairStrategy):
    """網路重置策略"""
    
    def can_handle(self, anomaly: ServiceAnomalyDetection, classification: ErrorClassification) -> bool:
        return (
            classification.category.value == "network" or
            anomaly.anomaly_type in ["service_unreachable", "service_timeout"]
        )
    
    async def create_repair_plan(
        self, 
        anomaly: ServiceAnomalyDetection, 
        classification: ErrorClassification
    ) -> RepairPlan:
        plan_id = f"network_reset_{anomaly.service_name}_{int(time.time())}"
        
        actions = [
            RepairAction(
                action_id=f"{plan_id}_reset_network",
                action_type=RepairActionType.RESET_NETWORK,
                target_service=anomaly.service_name,
                description=f"Reset network for {anomaly.service_name}",
                command="docker network disconnect bridge {service} && docker network connect bridge {service}",
                timeout_seconds=60,
                requires_approval=True
            )
        ]
        
        return RepairPlan(
            plan_id=plan_id,
            anomaly=anomaly,
            classification=classification,
            actions=actions
        )


class DatabaseRecoveryStrategy(RepairStrategy):
    """資料庫恢復策略"""
    
    def can_handle(self, anomaly: ServiceAnomalyDetection, classification: ErrorClassification) -> bool:
        return (
            anomaly.service_name in ["mongodb", "redis"] or
            "database" in anomaly.description.lower() or
            anomaly.anomaly_type in ["connection_failed", "authentication_failed", "timeout"]
        )
    
    async def create_repair_plan(
        self, 
        anomaly: ServiceAnomalyDetection, 
        classification: ErrorClassification
    ) -> RepairPlan:
        plan_id = f"db_recovery_{anomaly.service_name}_{int(time.time())}"
        
        actions = []
        
        if anomaly.service_name == "mongodb":
            # MongoDB 特定修復步驟
            actions.extend([
                RepairAction(
                    action_id=f"{plan_id}_check_mongo_logs",
                    action_type=RepairActionType.FREE_RESOURCES,
                    target_service="mongodb",
                    description="Check MongoDB logs for errors",
                    command="docker logs mongodb --tail 100",
                    timeout_seconds=30
                ),
                RepairAction(
                    action_id=f"{plan_id}_repair_mongo",
                    action_type=RepairActionType.RESTART_SERVICE,
                    target_service="mongodb",
                    description="Restart MongoDB with repair option",
                    command="docker-compose restart mongodb",
                    timeout_seconds=180,
                    requires_approval=True
                )
            ])
        elif anomaly.service_name == "redis":
            # Redis 特定修復步驟
            actions.extend([
                RepairAction(
                    action_id=f"{plan_id}_redis_info",
                    action_type=RepairActionType.FREE_RESOURCES,
                    target_service="redis",
                    description="Check Redis server info",
                    command="docker exec redis redis-cli INFO server",
                    timeout_seconds=30
                ),
                RepairAction(
                    action_id=f"{plan_id}_redis_restart",
                    action_type=RepairActionType.RESTART_SERVICE,
                    target_service="redis",
                    description="Restart Redis service",
                    command="docker-compose restart redis",
                    timeout_seconds=120
                )
            ])
        
        return RepairPlan(
            plan_id=plan_id,
            anomaly=anomaly,
            classification=classification,
            actions=actions
        )


class PrometheusRecoveryStrategy(RepairStrategy):
    """Prometheus 監控恢復策略"""
    
    def can_handle(self, anomaly: ServiceAnomalyDetection, classification: ErrorClassification) -> bool:
        return (
            anomaly.service_name in ["prometheus", "grafana", "alertmanager"] or
            "monitoring" in anomaly.description.lower()
        )
    
    async def create_repair_plan(
        self, 
        anomaly: ServiceAnomalyDetection, 
        classification: ErrorClassification
    ) -> RepairPlan:
        plan_id = f"prometheus_recovery_{anomaly.service_name}_{int(time.time())}"
        
        actions = []
        
        if anomaly.service_name == "prometheus":
            actions.extend([
                RepairAction(
                    action_id=f"{plan_id}_validate_config",
                    action_type=RepairActionType.FREE_RESOURCES,
                    target_service="prometheus",
                    description="Validate Prometheus configuration",
                    command="docker exec prometheus promtool check config /etc/prometheus/prometheus.yml",
                    timeout_seconds=30
                ),
                RepairAction(
                    action_id=f"{plan_id}_reload_config",
                    action_type=RepairActionType.RELOAD_CONFIG,
                    target_service="prometheus",
                    description="Reload Prometheus configuration",
                    timeout_seconds=60
                ),
                RepairAction(
                    action_id=f"{plan_id}_restart_prometheus",
                    action_type=RepairActionType.RESTART_SERVICE,
                    target_service="prometheus",
                    description="Restart Prometheus if config reload fails",
                    command="docker-compose restart prometheus",
                    timeout_seconds=120
                )
            ])
        elif anomaly.service_name == "grafana":
            actions.extend([
                RepairAction(
                    action_id=f"{plan_id}_restart_grafana",
                    action_type=RepairActionType.RESTART_SERVICE,
                    target_service="grafana",
                    description="Restart Grafana service",
                    command="docker-compose restart grafana",
                    timeout_seconds=120
                )
            ])
        
        return RepairPlan(
            plan_id=plan_id,
            anomaly=anomaly,
            classification=classification,
            actions=actions
        )


class APIServiceRecoveryStrategy(RepairStrategy):
    """API 服務恢復策略"""
    
    def can_handle(self, anomaly: ServiceAnomalyDetection, classification: ErrorClassification) -> bool:
        return (
            anomaly.service_name in ["redteam-api", "api"] or
            classification.error_type in ["api_error", "http_error", "authentication"] or
            anomaly.anomaly_type in ["high_error_rate", "slow_response"]
        )
    
    async def create_repair_plan(
        self, 
        anomaly: ServiceAnomalyDetection, 
        classification: ErrorClassification
    ) -> RepairPlan:
        plan_id = f"api_recovery_{anomaly.service_name}_{int(time.time())}"
        
        actions = []
        
        # 檢查 API 健康狀態
        actions.append(RepairAction(
            action_id=f"{plan_id}_health_check",
            action_type=RepairActionType.FREE_RESOURCES,
            target_service=anomaly.service_name,
            description="Check API health endpoint",
            command="curl -f http://localhost:8000/health || echo 'Health check failed'",
            timeout_seconds=30
        ))
        
        # 如果是高錯誤率，先清理快取
        if anomaly.anomaly_type == "high_error_rate":
            actions.append(RepairAction(
                action_id=f"{plan_id}_clear_cache",
                action_type=RepairActionType.CLEAR_CACHE,
                target_service=anomaly.service_name,
                description="Clear API cache to resolve errors",
                timeout_seconds=60
            ))
        
        # 如果是慢回應，檢查資源使用
        if anomaly.anomaly_type == "slow_response":
            actions.append(RepairAction(
                action_id=f"{plan_id}_check_resources",
                action_type=RepairActionType.FREE_RESOURCES,
                target_service=anomaly.service_name,
                description="Check and free system resources",
                command="docker stats --no-stream {service}",
                timeout_seconds=30
            ))
        
        # 重啟 API 服務
        actions.append(RepairAction(
            action_id=f"{plan_id}_restart_api",
            action_type=RepairActionType.RESTART_SERVICE,
            target_service=anomaly.service_name,
            description="Restart API service",
            command="docker-compose restart redteam-api",
            timeout_seconds=180,
            requires_approval=classification.severity == ErrorSeverityLevel.CRITICAL
        ))
        
        return RepairPlan(
            plan_id=plan_id,
            anomaly=anomaly,
            classification=classification,
            actions=actions
        )


class RepairExecutor:
    """修復執行器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.docker_client = None
        
        # 初始化Docker客戶端
        try:
            self.docker_client = docker.from_env()
        except Exception as e:
            self.logger.error(f"Failed to initialize Docker client: {e}")
    
    async def execute_action(self, action: RepairAction) -> RepairResult:
        """執行修復動作"""
        result = RepairResult(
            action_id=action.action_id,
            status=RepairStatus.IN_PROGRESS,
            started_at=datetime.now()
        )
        
        try:
            self.logger.info(f"Executing repair action: {action.description}")
            
            # 根據動作類型執行相應的修復操作
            if action.action_type == RepairActionType.RESTART_CONTAINER:
                success, output = await self._restart_container(action)
            elif action.action_type == RepairActionType.RESTART_SERVICE:
                success, output = await self._restart_service(action)
            elif action.action_type == RepairActionType.RELOAD_CONFIG:
                success, output = await self._reload_config(action)
            elif action.action_type == RepairActionType.CLEAR_CACHE:
                success, output = await self._clear_cache(action)
            elif action.action_type == RepairActionType.FREE_RESOURCES:
                success, output = await self._free_resources(action)
            elif action.action_type == RepairActionType.RESET_NETWORK:
                success, output = await self._reset_network(action)
            else:
                success, output = False, f"Unsupported action type: {action.action_type}"
            
            result.success = success
            result.output = output
            result.status = RepairStatus.COMPLETED if success else RepairStatus.FAILED
            
        except asyncio.TimeoutError:
            result.success = False
            result.error_message = f"Action timed out after {action.timeout_seconds} seconds"
            result.status = RepairStatus.FAILED
            
        except Exception as e:
            result.success = False
            result.error_message = str(e)
            result.status = RepairStatus.FAILED
            self.logger.error(f"Failed to execute repair action {action.action_id}: {e}")
        
        finally:
            result.completed_at = datetime.now()
            result.duration = (result.completed_at - result.started_at).total_seconds()
        
        return result
    
    async def _restart_container(self, action: RepairAction) -> tuple[bool, str]:
        """重啟容器"""
        if not self.docker_client:
            return False, "Docker client not available"
        
        try:
            container = self.docker_client.containers.get(action.target_service)
            container.restart(timeout=30)
            
            # 等待容器啟動
            await asyncio.sleep(5)
            
            # 檢查容器狀態
            container.reload()
            if container.status == "running":
                return True, f"Container {action.target_service} restarted successfully"
            else:
                return False, f"Container {action.target_service} failed to start (status: {container.status})"
                
        except docker.errors.NotFound:
            return False, f"Container {action.target_service} not found"
        except Exception as e:
            return False, f"Failed to restart container: {str(e)}"
    
    async def _restart_service(self, action: RepairAction) -> tuple[bool, str]:
        """重啟服務"""
        try:
            # 記錄重啟前的狀態
            pre_restart_status = await self._get_service_status(action.target_service)
            
            # 使用docker-compose重啟服務
            cmd = action.command or f"docker-compose restart {action.target_service}"
            
            self.logger.info(f"Executing service restart: {cmd}")
            
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), 
                timeout=action.timeout_seconds
            )
            
            if process.returncode == 0:
                # 等待服務完全啟動
                await asyncio.sleep(10)
                
                # 驗證服務重啟成功
                post_restart_status = await self._get_service_status(action.target_service)
                
                if post_restart_status and post_restart_status.get('running', False):
                    return True, f"Service {action.target_service} restarted successfully. Status: {post_restart_status}"
                else:
                    return False, f"Service {action.target_service} failed to start properly after restart"
            else:
                error_msg = stderr.decode() if stderr else "Unknown error"
                return False, f"Service restart failed: {error_msg}"
                
        except asyncio.TimeoutError:
            return False, f"Service restart timed out after {action.timeout_seconds} seconds"
        except Exception as e:
            return False, f"Failed to restart service: {str(e)}"
    
    async def _get_service_status(self, service_name: str) -> Optional[Dict[str, Any]]:
        """獲取服務狀態"""
        try:
            if self.docker_client:
                container = self.docker_client.containers.get(service_name)
                return {
                    'running': container.status == 'running',
                    'status': container.status,
                    'health': getattr(container.attrs.get('State', {}), 'Health', {}).get('Status', 'unknown')
                }
        except Exception as e:
            self.logger.warning(f"Could not get status for service {service_name}: {e}")
        return None
    
    async def _reload_config(self, action: RepairAction) -> tuple[bool, str]:
        """重載配置"""
        try:
            # 先驗證配置檔案
            validation_result = await self._validate_config(action.target_service)
            if not validation_result[0]:
                return False, f"Configuration validation failed: {validation_result[1]}"
            
            # 備份當前配置狀態
            backup_info = await self._backup_service_state(action.target_service)
            
            # 根據服務類型執行配置重載
            if action.target_service == "prometheus":
                # 先驗證 Prometheus 配置
                validate_cmd = "docker exec prometheus promtool check config /etc/prometheus/prometheus.yml"
                validate_process = await asyncio.create_subprocess_shell(
                    validate_cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                validate_stdout, validate_stderr = await validate_process.communicate()
                
                if validate_process.returncode != 0:
                    return False, f"Prometheus config validation failed: {validate_stderr.decode()}"
                
                # 重載配置
                cmd = "docker exec prometheus kill -HUP 1"
                
            elif action.target_service == "nginx":
                # 測試 Nginx 配置
                test_cmd = "docker exec nginx nginx -t"
                test_process = await asyncio.create_subprocess_shell(
                    test_cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                test_stdout, test_stderr = await test_process.communicate()
                
                if test_process.returncode != 0:
                    return False, f"Nginx config test failed: {test_stderr.decode()}"
                
                cmd = "docker exec nginx nginx -s reload"
                
            elif action.target_service == "grafana":
                # Grafana 需要重啟來重載配置
                cmd = "docker restart grafana"
                
            elif action.target_service == "alertmanager":
                # 驗證 Alertmanager 配置
                validate_cmd = "docker exec alertmanager amtool check-config /etc/alertmanager/alertmanager.yml"
                validate_process = await asyncio.create_subprocess_shell(
                    validate_cmd,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE
                )
                await validate_process.communicate()
                
                if validate_process.returncode != 0:
                    return False, "Alertmanager config validation failed"
                
                cmd = "docker exec alertmanager kill -HUP 1"
                
            else:
                # 通用的配置重載方法
                cmd = f"docker exec {action.target_service} kill -HUP 1"
            
            self.logger.info(f"Executing config reload: {cmd}")
            
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), 
                timeout=action.timeout_seconds
            )
            
            if process.returncode == 0:
                # 等待配置生效
                await asyncio.sleep(5)
                
                # 驗證服務仍然健康
                health_check = await self._verify_service_health(action.target_service)
                if health_check[0]:
                    return True, f"Configuration reloaded successfully for {action.target_service}"
                else:
                    # 如果健康檢查失敗，嘗試恢復
                    await self._restore_service_state(action.target_service, backup_info)
                    return False, f"Config reload caused service issues: {health_check[1]}"
            else:
                error_msg = stderr.decode() if stderr else "Unknown error"
                return False, f"Config reload failed: {error_msg}"
                
        except asyncio.TimeoutError:
            return False, f"Config reload timed out after {action.timeout_seconds} seconds"
        except Exception as e:
            return False, f"Failed to reload config: {str(e)}"
    
    async def _validate_config(self, service_name: str) -> tuple[bool, str]:
        """驗證服務配置"""
        try:
            if service_name == "prometheus":
                cmd = "docker exec prometheus promtool check config /etc/prometheus/prometheus.yml"
            elif service_name == "nginx":
                cmd = "docker exec nginx nginx -t"
            elif service_name == "alertmanager":
                cmd = "docker exec alertmanager amtool check-config /etc/alertmanager/alertmanager.yml"
            else:
                return True, "No specific validation available"
            
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                return True, "Configuration is valid"
            else:
                return False, stderr.decode()
                
        except Exception as e:
            return False, f"Validation error: {str(e)}"
    
    async def _backup_service_state(self, service_name: str) -> Dict[str, Any]:
        """備份服務狀態"""
        try:
            backup_info = {
                'timestamp': datetime.now().isoformat(),
                'service': service_name
            }
            
            if self.docker_client:
                container = self.docker_client.containers.get(service_name)
                backup_info.update({
                    'container_id': container.id,
                    'status': container.status,
                    'image': container.image.tags[0] if container.image.tags else 'unknown'
                })
            
            return backup_info
            
        except Exception as e:
            self.logger.warning(f"Could not backup state for {service_name}: {e}")
            return {}
    
    async def _restore_service_state(self, service_name: str, backup_info: Dict[str, Any]) -> bool:
        """恢復服務狀態"""
        try:
            # 簡單的恢復策略：重啟服務
            if self.docker_client:
                container = self.docker_client.containers.get(service_name)
                container.restart()
                return True
        except Exception as e:
            self.logger.error(f"Could not restore state for {service_name}: {e}")
        return False
    
    async def _verify_service_health(self, service_name: str) -> tuple[bool, str]:
        """驗證服務健康狀態"""
        try:
            # 檢查容器狀態
            if self.docker_client:
                container = self.docker_client.containers.get(service_name)
                if container.status != 'running':
                    return False, f"Container is not running: {container.status}"
            
            # 根據服務類型進行特定的健康檢查
            if service_name == "prometheus":
                # 檢查 Prometheus API
                cmd = "curl -f http://localhost:9090/-/healthy"
            elif service_name == "grafana":
                # 檢查 Grafana API
                cmd = "curl -f http://localhost:3000/api/health"
            elif service_name == "redteam-api":
                # 檢查 API 健康端點
                cmd = "curl -f http://localhost:8000/health"
            else:
                return True, "No specific health check available"
            
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=30)
            
            if process.returncode == 0:
                return True, "Service is healthy"
            else:
                return False, f"Health check failed: {stderr.decode()}"
                
        except Exception as e:
            return False, f"Health check error: {str(e)}"
    
    async def _clear_cache(self, action: RepairAction) -> tuple[bool, str]:
        """清理快取"""
        try:
            if action.target_service == "redis":
                # 清理Redis快取
                cmd = "docker exec redis redis-cli FLUSHALL"
            elif action.target_service == "redteam-api":
                # 清理應用程式快取
                cmd = "docker exec redteam-api sh -c 'rm -rf /tmp/cache/*'"
            else:
                # 通用快取清理
                cmd = f"docker exec {action.target_service} sh -c 'rm -rf /tmp/* /var/tmp/*'"
            
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), 
                timeout=action.timeout_seconds
            )
            
            if process.returncode == 0:
                return True, f"Cache cleared for {action.target_service}"
            else:
                return False, stderr.decode()
                
        except Exception as e:
            return False, f"Failed to clear cache: {str(e)}"
    
    async def _free_resources(self, action: RepairAction) -> tuple[bool, str]:
        """釋放資源"""
        try:
            cmd = action.command
            if not cmd:
                # 預設的資源釋放命令
                if action.target_service == "system":
                    cmd = "sync && echo 3 > /proc/sys/vm/drop_caches"
                else:
                    cmd = f"docker exec {action.target_service} sh -c 'sync && echo 3 > /proc/sys/vm/drop_caches'"
            
            # 替換命令中的服務名稱佔位符
            cmd = cmd.replace("{service}", action.target_service)
            
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), 
                timeout=action.timeout_seconds
            )
            
            if process.returncode == 0:
                return True, f"Resources freed for {action.target_service}"
            else:
                return False, stderr.decode()
                
        except Exception as e:
            return False, f"Failed to free resources: {str(e)}"
    
    async def _reset_network(self, action: RepairAction) -> tuple[bool, str]:
        """重置網路"""
        try:
            # 重新連接Docker網路
            cmd = action.command.replace("{service}", action.target_service)
            
            process = await asyncio.create_subprocess_shell(
                cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), 
                timeout=action.timeout_seconds
            )
            
            if process.returncode == 0:
                return True, f"Network reset for {action.target_service}"
            else:
                return False, stderr.decode()
                
        except Exception as e:
            return False, f"Failed to reset network: {str(e)}"


class SafetyChecker:
    """安全檢查器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 安全規則
        self.safety_rules = {
            # 不允許在生產環境中自動執行的動作
            'production_restricted_actions': [
                RepairActionType.BACKUP_AND_RESTORE,
                RepairActionType.RESET_NETWORK
            ],
            
            # 需要審批的動作
            'approval_required_actions': [
                RepairActionType.RELOAD_CONFIG,
                RepairActionType.RESET_NETWORK
            ],
            
            # 高風險服務
            'critical_services': [
                'mongodb', 'redis', 'redteam-api'
            ],
            
            # 最大重試次數
            'max_retries': 3,
            
            # 冷卻時間（秒）
            'cooldown_period': 300
        }
        
        # 執行歷史
        self.execution_history: Dict[str, List[datetime]] = {}
    
    def validate_repair_plan(self, plan: RepairPlan, environment: str = "production") -> tuple[bool, List[str]]:
        """驗證修復計劃的安全性"""
        issues = []
        warnings = []
        
        for action in plan.actions:
            # 檢查生產環境限制
            if (environment == "production" and 
                action.action_type in self.safety_rules['production_restricted_actions']):
                issues.append(f"Action {action.action_type} is restricted in production environment")
            
            # 檢查關鍵服務
            if (action.target_service in self.safety_rules['critical_services'] and
                action.action_type in [RepairActionType.RESTART_CONTAINER, RepairActionType.RESTART_SERVICE]):
                action.requires_approval = True
                warnings.append(f"Action on critical service {action.target_service} requires approval")
            
            # 檢查冷卻時間
            if not self._check_cooldown(action.target_service, action.action_type):
                issues.append(f"Action {action.action_type} on {action.target_service} is in cooldown period")
            
            # 檢查命令安全性
            if action.command:
                if self._is_dangerous_command(action.command):
                    issues.append(f"Dangerous command detected in action {action.action_id}: {action.command}")
                    action.requires_approval = True
            
            # 檢查超時設定
            if action.timeout_seconds > 600:  # 10分鐘
                warnings.append(f"Action {action.action_id} has unusually long timeout: {action.timeout_seconds}s")
            
            # 檢查重試次數
            if action.max_retries > self.safety_rules['max_retries']:
                warnings.append(f"Action {action.action_id} exceeds maximum retry limit")
                action.max_retries = self.safety_rules['max_retries']
        
        # 檢查計劃整體安全性
        restart_actions = [a for a in plan.actions if a.action_type in [
            RepairActionType.RESTART_CONTAINER, RepairActionType.RESTART_SERVICE
        ]]
        
        if len(restart_actions) > 3:
            issues.append("Too many restart actions in single plan - potential system instability")
        
        # 記錄警告但不阻止執行
        if warnings:
            self.logger.warning(f"Repair plan {plan.plan_id} has warnings: {warnings}")
        
        return len(issues) == 0, issues
    
    def _check_cooldown(self, service: str, action_type: RepairActionType) -> bool:
        """檢查冷卻時間"""
        key = f"{service}_{action_type.value}"
        
        if key not in self.execution_history:
            return True
        
        recent_executions = self.execution_history[key]
        cutoff_time = datetime.now() - timedelta(seconds=self.safety_rules['cooldown_period'])
        
        # 移除過期的執行記錄
        recent_executions = [exec_time for exec_time in recent_executions if exec_time > cutoff_time]
        self.execution_history[key] = recent_executions
        
        # 檢查是否在冷卻期內
        return len(recent_executions) == 0
    
    def record_execution(self, service: str, action_type: RepairActionType):
        """記錄執行"""
        key = f"{service}_{action_type.value}"
        
        if key not in self.execution_history:
            self.execution_history[key] = []
        
        self.execution_history[key].append(datetime.now())
    
    def _is_dangerous_command(self, command: str) -> bool:
        """檢查命令是否危險"""
        dangerous_patterns = [
            'rm -rf /',
            'dd if=',
            'mkfs.',
            'fdisk',
            'format',
            'shutdown',
            'reboot',
            'halt',
            'init 0',
            'init 6',
            'kill -9 1',
            'killall',
            'pkill -f',
            '> /dev/',
            'chmod 777',
            'chown root',
            'sudo su',
            'su -',
            'passwd',
            'userdel',
            'groupdel'
        ]
        
        command_lower = command.lower()
        return any(pattern in command_lower for pattern in dangerous_patterns)
    
    def is_action_safe(self, action: RepairAction, environment: str = "production") -> tuple[bool, str]:
        """檢查單個動作是否安全"""
        # 檢查生產環境限制
        if (environment == "production" and 
            action.action_type in self.safety_rules['production_restricted_actions']):
            return False, f"Action {action.action_type} is restricted in production"
        
        # 檢查冷卻時間
        if not self._check_cooldown(action.target_service, action.action_type):
            return False, f"Action is in cooldown period"
        
        # 檢查重試次數
        if action.retry_count >= self.safety_rules['max_retries']:
            return False, f"Maximum retry count exceeded"
        
        # 檢查命令安全性
        if action.command and self._is_dangerous_command(action.command):
            return False, f"Dangerous command detected: {action.command}"
        
        return True, "Action is safe to execute"


class AutoRepairSystem:
    """自動修復系統"""
    
    def __init__(self, environment: str = "production"):
        self.logger = logging.getLogger(__name__)
        self.environment = environment
        
        # 初始化組件
        self.strategies: List[RepairStrategy] = [
            ContainerRestartStrategy(),
            ServiceRestartStrategy(),
            ConfigReloadStrategy(),
            ResourceCleanupStrategy(),
            NetworkResetStrategy(),
            DatabaseRecoveryStrategy(),
            PrometheusRecoveryStrategy(),
            APIServiceRecoveryStrategy()
        ]
        
        self.executor = RepairExecutor()
        self.safety_checker = SafetyChecker()
        
        # 修復計劃和結果
        self.repair_plans: Dict[str, RepairPlan] = {}
        self.pending_approvals: Dict[str, RepairPlan] = {}
        
        # 配置
        self.auto_approve_low_risk = True
        self.auto_execute_approved = True
        
        # 回調函數
        self.approval_callbacks: List[Callable] = []
        self.completion_callbacks: List[Callable] = []
    
    async def handle_anomaly(
        self, 
        anomaly: ServiceAnomalyDetection, 
        classification: ErrorClassification
    ) -> Optional[RepairPlan]:
        """處理異常並創建修復計劃"""
        try:
            # 尋找合適的修復策略
            strategy = self._find_strategy(anomaly, classification)
            if not strategy:
                self.logger.warning(f"No repair strategy found for anomaly: {anomaly.anomaly_type}")
                return None
            
            # 創建修復計劃
            plan = await strategy.create_repair_plan(anomaly, classification)
            
            # 安全檢查
            is_safe, issues = self.safety_checker.validate_repair_plan(plan, self.environment)
            if not is_safe:
                self.logger.warning(f"Repair plan {plan.plan_id} failed safety check: {issues}")
                # 可以選擇創建需要手動審批的計劃
                for action in plan.actions:
                    action.requires_approval = True
            
            # 儲存修復計劃
            self.repair_plans[plan.plan_id] = plan
            
            # 檢查是否需要審批
            needs_approval = any(action.requires_approval for action in plan.actions)
            
            if needs_approval:
                self.pending_approvals[plan.plan_id] = plan
                self.logger.info(f"Repair plan {plan.plan_id} requires approval")
                
                # 觸發審批回調
                for callback in self.approval_callbacks:
                    try:
                        await callback(plan)
                    except Exception as e:
                        self.logger.error(f"Error in approval callback: {e}")
            else:
                # 自動執行低風險修復
                if self.auto_approve_low_risk:
                    plan.approved = True
                    if self.auto_execute_approved:
                        await self._execute_plan(plan)
            
            return plan
            
        except Exception as e:
            self.logger.error(f"Failed to handle anomaly: {e}")
            return None
    
    def _find_strategy(
        self, 
        anomaly: ServiceAnomalyDetection, 
        classification: ErrorClassification
    ) -> Optional[RepairStrategy]:
        """尋找合適的修復策略"""
        for strategy in self.strategies:
            if strategy.can_handle(anomaly, classification):
                return strategy
        return None
    
    async def approve_plan(self, plan_id: str, approved: bool = True) -> bool:
        """審批修復計劃"""
        if plan_id not in self.pending_approvals:
            return False
        
        plan = self.pending_approvals[plan_id]
        plan.approved = approved
        
        if approved:
            self.logger.info(f"Repair plan {plan_id} approved")
            del self.pending_approvals[plan_id]
            
            if self.auto_execute_approved:
                await self._execute_plan(plan)
        else:
            self.logger.info(f"Repair plan {plan_id} rejected")
            del self.pending_approvals[plan_id]
        
        return True
    
    async def execute_plan(self, plan_id: str) -> bool:
        """手動執行修復計劃"""
        if plan_id not in self.repair_plans:
            return False
        
        plan = self.repair_plans[plan_id]
        if not plan.approved:
            self.logger.warning(f"Cannot execute unapproved plan {plan_id}")
            return False
        
        return await self._execute_plan(plan)
    
    async def _execute_plan(self, plan: RepairPlan) -> bool:
        """執行修復計劃"""
        try:
            self.logger.info(f"Executing repair plan {plan.plan_id}")
            plan.executed = True
            
            for action in plan.actions:
                # 安全檢查
                is_safe, reason = self.safety_checker.is_action_safe(action, self.environment)
                if not is_safe:
                    result = RepairResult(
                        action_id=action.action_id,
                        status=RepairStatus.SKIPPED,
                        started_at=datetime.now(),
                        completed_at=datetime.now(),
                        success=False,
                        error_message=f"Action skipped: {reason}"
                    )
                    plan.results.append(result)
                    continue
                
                # 執行動作
                result = await self.executor.execute_action(action)
                plan.results.append(result)
                
                # 記錄執行
                self.safety_checker.record_execution(action.target_service, action.action_type)
                
                # 如果動作失敗且可以重試
                if not result.success and action.retry_count < action.max_retries:
                    action.retry_count += 1
                    self.logger.info(f"Retrying action {action.action_id} (attempt {action.retry_count + 1})")
                    
                    # 等待一段時間後重試
                    await asyncio.sleep(min(30 * action.retry_count, 300))
                    
                    retry_result = await self.executor.execute_action(action)
                    plan.results.append(retry_result)
                    
                    if retry_result.success:
                        result = retry_result
                
                # 如果關鍵動作失敗，停止執行計劃
                if not result.success and action.action_type in [
                    RepairActionType.RESTART_CONTAINER, 
                    RepairActionType.RESTART_SERVICE
                ]:
                    self.logger.error(f"Critical action {action.action_id} failed, stopping plan execution")
                    break
                
                # 動作間等待
                await asyncio.sleep(5)
            
            # 觸發完成回調
            for callback in self.completion_callbacks:
                try:
                    await callback(plan)
                except Exception as e:
                    self.logger.error(f"Error in completion callback: {e}")
            
            # 計算整體成功率
            successful_actions = len([r for r in plan.results if r.success])
            total_actions = len(plan.results)
            success_rate = successful_actions / total_actions if total_actions > 0 else 0
            
            self.logger.info(f"Repair plan {plan.plan_id} completed with {success_rate:.1%} success rate")
            
            return success_rate > 0.5  # 超過50%的動作成功就認為計劃成功
            
        except Exception as e:
            self.logger.error(f"Failed to execute repair plan {plan.plan_id}: {e}")
            return False
    
    def add_approval_callback(self, callback: Callable):
        """添加審批回調"""
        self.approval_callbacks.append(callback)
    
    def add_completion_callback(self, callback: Callable):
        """添加完成回調"""
        self.completion_callbacks.append(callback)
    
    def get_repair_status(self) -> Dict[str, Any]:
        """獲取修復狀態"""
        return {
            'total_plans': len(self.repair_plans),
            'pending_approvals': len(self.pending_approvals),
            'executed_plans': len([p for p in self.repair_plans.values() if p.executed]),
            'successful_repairs': len([
                p for p in self.repair_plans.values() 
                if p.executed and any(r.success for r in p.results)
            ]),
            'environment': self.environment,
            'auto_approve_enabled': self.auto_approve_low_risk,
            'auto_execute_enabled': self.auto_execute_approved
        }
    
    def get_repair_history(self, hours: int = 24) -> List[Dict[str, Any]]:
        """獲取修復歷史"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        
        recent_plans = [
            plan for plan in self.repair_plans.values()
            if plan.created_at > cutoff_time
        ]
        
        history = []
        for plan in recent_plans:
            plan_data = {
                'plan_id': plan.plan_id,
                'anomaly_type': plan.anomaly.anomaly_type,
                'service': plan.anomaly.service_name,
                'severity': plan.anomaly.severity.value,
                'created_at': plan.created_at.isoformat(),
                'approved': plan.approved,
                'executed': plan.executed,
                'actions': len(plan.actions),
                'successful_actions': len([r for r in plan.results if r.success]),
                'failed_actions': len([r for r in plan.results if not r.success])
            }
            history.append(plan_data)
        
        return sorted(history, key=lambda x: x['created_at'], reverse=True)
    
    def get_pending_approvals(self) -> List[Dict[str, Any]]:
        """獲取待審批的修復計劃"""
        approvals = []
        
        for plan in self.pending_approvals.values():
            approval_data = {
                'plan_id': plan.plan_id,
                'anomaly_type': plan.anomaly.anomaly_type,
                'service': plan.anomaly.service_name,
                'severity': plan.anomaly.severity.value,
                'description': plan.anomaly.description,
                'created_at': plan.created_at.isoformat(),
                'actions': [
                    {
                        'action_type': action.action_type.value,
                        'description': action.description,
                        'requires_approval': action.requires_approval
                    }
                    for action in plan.actions
                ]
            }
            approvals.append(approval_data)
        
        return sorted(approvals, key=lambda x: x['created_at'])