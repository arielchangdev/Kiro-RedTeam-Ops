"""
Runtime error monitoring system for Red Team Automation
運行時錯誤監控系統
"""
import asyncio
import logging
import time
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Set
from dataclasses import dataclass, field
from enum import Enum
from abc import ABC, abstractmethod
import docker
import aiohttp
import psutil

from src.core.error_handling.error_types import ErrorSeverity, ErrorCategory
from src.core.error_handling.error_context import ErrorContext


class ContainerStatus(str, Enum):
    """容器狀態"""
    RUNNING = "running"
    STOPPED = "stopped"
    PAUSED = "paused"
    RESTARTING = "restarting"
    REMOVING = "removing"
    DEAD = "dead"
    CREATED = "created"
    EXITED = "exited"
    UNKNOWN = "unknown"


class ServiceHealthStatus(str, Enum):
    """服務健康狀態"""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    DEGRADED = "degraded"
    UNKNOWN = "unknown"


class ErrorSeverityLevel(str, Enum):
    """錯誤嚴重程度"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class ContainerHealth:
    """容器健康狀態"""
    container_id: str
    container_name: str
    status: ContainerStatus
    health_status: ServiceHealthStatus
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    memory_limit: float = 0.0
    network_rx: float = 0.0
    network_tx: float = 0.0
    restart_count: int = 0
    last_restart: Optional[datetime] = None
    uptime: float = 0.0
    exit_code: Optional[int] = None
    error_message: Optional[str] = None
    last_check: datetime = field(default_factory=datetime.now)


@dataclass
class ServiceAnomalyDetection:
    """服務異常檢測結果"""
    service_name: str
    anomaly_type: str
    severity: ErrorSeverityLevel
    description: str
    detected_at: datetime
    metrics: Dict[str, Any] = field(default_factory=dict)
    threshold_exceeded: Dict[str, float] = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)


@dataclass
class ErrorClassification:
    """錯誤分類結果"""
    error_id: str
    category: ErrorCategory
    severity: ErrorSeverityLevel
    error_type: str
    description: str
    affected_services: List[str] = field(default_factory=list)
    root_cause: Optional[str] = None
    impact_assessment: str = ""
    recovery_suggestions: List[str] = field(default_factory=list)
    classified_at: datetime = field(default_factory=datetime.now)


class ContainerMonitor:
    """容器監控器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.docker_client = None
        self.monitored_containers: Dict[str, ContainerHealth] = {}
        self.monitoring_active = False
        self.monitoring_interval = 30  # seconds
        
        # 初始化Docker客戶端
        try:
            self.docker_client = docker.from_env()
            self.logger.info("Docker client initialized successfully")
        except Exception as e:
            self.logger.error(f"Failed to initialize Docker client: {e}")
    
    async def start_monitoring(self, container_names: Optional[List[str]] = None):
        """開始監控容器"""
        if not self.docker_client:
            raise RuntimeError("Docker client not available")
        
        self.monitoring_active = True
        
        # 如果沒有指定容器名稱，監控所有Red Team相關容器
        if not container_names:
            container_names = self._get_redteam_containers()
        
        self.logger.info(f"Starting container monitoring for: {container_names}")
        
        # 啟動監控循環
        asyncio.create_task(self._monitoring_loop(container_names))
    
    async def stop_monitoring(self):
        """停止監控"""
        self.monitoring_active = False
        self.logger.info("Container monitoring stopped")
    
    def _get_redteam_containers(self) -> List[str]:
        """獲取Red Team相關容器名稱"""
        redteam_containers = []
        
        try:
            containers = self.docker_client.containers.list(all=True)
            for container in containers:
                # 檢查容器名稱或標籤是否與Red Team相關
                name = container.name
                if any(keyword in name.lower() for keyword in [
                    'redteam', 'red-team', 'mongodb', 'redis', 'prometheus', 
                    'grafana', 'alertmanager', 'nginx'
                ]):
                    redteam_containers.append(name)
        except Exception as e:
            self.logger.error(f"Failed to get container list: {e}")
        
        return redteam_containers
    
    async def _monitoring_loop(self, container_names: List[str]):
        """監控循環"""
        while self.monitoring_active:
            try:
                for container_name in container_names:
                    health = await self._check_container_health(container_name)
                    if health:
                        self.monitored_containers[container_name] = health
                
                await asyncio.sleep(self.monitoring_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in container monitoring loop: {e}")
                await asyncio.sleep(self.monitoring_interval)
    
    async def _check_container_health(self, container_name: str) -> Optional[ContainerHealth]:
        """檢查單個容器健康狀態"""
        try:
            container = self.docker_client.containers.get(container_name)
            
            # 獲取容器基本狀態
            status = ContainerStatus(container.status.lower())
            
            # 獲取容器統計資料
            stats = container.stats(stream=False)
            
            # 計算CPU使用率
            cpu_usage = self._calculate_cpu_usage(stats)
            
            # 計算記憶體使用率
            memory_usage, memory_limit = self._calculate_memory_usage(stats)
            
            # 計算網路I/O
            network_rx, network_tx = self._calculate_network_io(stats)
            
            # 獲取重啟次數
            restart_count = container.attrs.get('RestartCount', 0)
            
            # 獲取啟動時間
            started_at = container.attrs.get('State', {}).get('StartedAt')
            uptime = 0.0
            if started_at:
                start_time = datetime.fromisoformat(started_at.replace('Z', '+00:00'))
                uptime = (datetime.now(start_time.tzinfo) - start_time).total_seconds()
            
            # 獲取退出代碼
            exit_code = container.attrs.get('State', {}).get('ExitCode')
            
            # 判斷健康狀態
            health_status = self._determine_health_status(container, status, cpu_usage, memory_usage)
            
            return ContainerHealth(
                container_id=container.id,
                container_name=container_name,
                status=status,
                health_status=health_status,
                cpu_usage=cpu_usage,
                memory_usage=memory_usage,
                memory_limit=memory_limit,
                network_rx=network_rx,
                network_tx=network_tx,
                restart_count=restart_count,
                uptime=uptime,
                exit_code=exit_code,
                last_check=datetime.now()
            )
            
        except docker.errors.NotFound:
            self.logger.warning(f"Container {container_name} not found")
            return None
        except Exception as e:
            self.logger.error(f"Failed to check container {container_name}: {e}")
            return None
    
    def _calculate_cpu_usage(self, stats: Dict[str, Any]) -> float:
        """計算CPU使用率"""
        try:
            cpu_stats = stats['cpu_stats']
            precpu_stats = stats['precpu_stats']
            
            cpu_delta = cpu_stats['cpu_usage']['total_usage'] - precpu_stats['cpu_usage']['total_usage']
            system_delta = cpu_stats['system_cpu_usage'] - precpu_stats['system_cpu_usage']
            
            if system_delta > 0 and cpu_delta > 0:
                cpu_usage = (cpu_delta / system_delta) * len(cpu_stats['cpu_usage']['percpu_usage']) * 100.0
                return min(cpu_usage, 100.0)
        except (KeyError, ZeroDivisionError):
            pass
        
        return 0.0
    
    def _calculate_memory_usage(self, stats: Dict[str, Any]) -> tuple[float, float]:
        """計算記憶體使用率"""
        try:
            memory_stats = stats['memory_stats']
            usage = memory_stats.get('usage', 0)
            limit = memory_stats.get('limit', 0)
            
            return float(usage), float(limit)
        except KeyError:
            return 0.0, 0.0
    
    def _calculate_network_io(self, stats: Dict[str, Any]) -> tuple[float, float]:
        """計算網路I/O"""
        try:
            networks = stats.get('networks', {})
            total_rx = sum(net.get('rx_bytes', 0) for net in networks.values())
            total_tx = sum(net.get('tx_bytes', 0) for net in networks.values())
            
            return float(total_rx), float(total_tx)
        except (KeyError, TypeError):
            return 0.0, 0.0
    
    def _determine_health_status(
        self, 
        container, 
        status: ContainerStatus, 
        cpu_usage: float, 
        memory_usage: float
    ) -> ServiceHealthStatus:
        """判斷容器健康狀態"""
        # 如果容器沒有運行，直接返回不健康
        if status != ContainerStatus.RUNNING:
            return ServiceHealthStatus.UNHEALTHY
        
        # 檢查容器內建健康檢查
        health = container.attrs.get('State', {}).get('Health', {})
        if health:
            health_status = health.get('Status', '').lower()
            if health_status == 'healthy':
                return ServiceHealthStatus.HEALTHY
            elif health_status == 'unhealthy':
                return ServiceHealthStatus.UNHEALTHY
            elif health_status == 'starting':
                return ServiceHealthStatus.DEGRADED
        
        # 基於資源使用率判斷
        if cpu_usage > 90 or (memory_usage > 0 and memory_usage / (1024**3) > 2):  # 2GB
            return ServiceHealthStatus.DEGRADED
        
        return ServiceHealthStatus.HEALTHY
    
    def get_container_health(self, container_name: str) -> Optional[ContainerHealth]:
        """獲取容器健康狀態"""
        return self.monitored_containers.get(container_name)
    
    def get_all_container_health(self) -> Dict[str, ContainerHealth]:
        """獲取所有容器健康狀態"""
        return self.monitored_containers.copy()
    
    def get_unhealthy_containers(self) -> List[ContainerHealth]:
        """獲取不健康的容器"""
        return [
            health for health in self.monitored_containers.values()
            if health.health_status in [ServiceHealthStatus.UNHEALTHY, ServiceHealthStatus.DEGRADED]
        ]


class ServiceAnomalyDetector:
    """服務異常檢測器"""
    
    def __init__(self, container_monitor: ContainerMonitor):
        self.container_monitor = container_monitor
        self.logger = logging.getLogger(__name__)
        
        # 異常檢測閾值
        self.thresholds = {
            'cpu_usage_high': 80.0,
            'cpu_usage_critical': 95.0,
            'memory_usage_high': 80.0,
            'memory_usage_critical': 95.0,
            'restart_count_warning': 3,
            'restart_count_critical': 5,
            'response_time_warning': 2.0,
            'response_time_critical': 5.0,
            'error_rate_warning': 0.05,  # 5%
            'error_rate_critical': 0.10   # 10%
        }
        
        # 異常檢測歷史
        self.anomaly_history: List[ServiceAnomalyDetection] = []
        self.max_history_size = 1000
    
    async def detect_anomalies(self) -> List[ServiceAnomalyDetection]:
        """檢測服務異常"""
        anomalies = []
        
        # 檢測容器異常
        container_anomalies = await self._detect_container_anomalies()
        anomalies.extend(container_anomalies)
        
        # 檢測服務回應異常
        service_anomalies = await self._detect_service_response_anomalies()
        anomalies.extend(service_anomalies)
        
        # 檢測資源使用異常
        resource_anomalies = await self._detect_resource_anomalies()
        anomalies.extend(resource_anomalies)
        
        # 記錄異常歷史
        for anomaly in anomalies:
            self.anomaly_history.append(anomaly)
        
        # 限制歷史大小
        if len(self.anomaly_history) > self.max_history_size:
            self.anomaly_history = self.anomaly_history[-self.max_history_size:]
        
        return anomalies
    
    async def _detect_container_anomalies(self) -> List[ServiceAnomalyDetection]:
        """檢測容器異常"""
        anomalies = []
        
        for container_name, health in self.container_monitor.get_all_container_health().items():
            # 檢測容器狀態異常
            if health.status != ContainerStatus.RUNNING:
                anomalies.append(ServiceAnomalyDetection(
                    service_name=container_name,
                    anomaly_type="container_not_running",
                    severity=ErrorSeverityLevel.CRITICAL,
                    description=f"Container {container_name} is not running (status: {health.status.value})",
                    detected_at=datetime.now(),
                    metrics={"status": health.status.value, "exit_code": health.exit_code},
                    recommendations=[
                        "Check container logs for errors",
                        "Restart the container",
                        "Check resource availability"
                    ]
                ))
            
            # 檢測CPU使用率異常
            if health.cpu_usage > self.thresholds['cpu_usage_critical']:
                anomalies.append(ServiceAnomalyDetection(
                    service_name=container_name,
                    anomaly_type="high_cpu_usage",
                    severity=ErrorSeverityLevel.CRITICAL,
                    description=f"Container {container_name} has critical CPU usage: {health.cpu_usage:.1f}%",
                    detected_at=datetime.now(),
                    metrics={"cpu_usage": health.cpu_usage},
                    threshold_exceeded={"cpu_usage_critical": self.thresholds['cpu_usage_critical']},
                    recommendations=[
                        "Check for CPU-intensive processes",
                        "Scale the service horizontally",
                        "Optimize application performance"
                    ]
                ))
            elif health.cpu_usage > self.thresholds['cpu_usage_high']:
                anomalies.append(ServiceAnomalyDetection(
                    service_name=container_name,
                    anomaly_type="high_cpu_usage",
                    severity=ErrorSeverityLevel.HIGH,
                    description=f"Container {container_name} has high CPU usage: {health.cpu_usage:.1f}%",
                    detected_at=datetime.now(),
                    metrics={"cpu_usage": health.cpu_usage},
                    threshold_exceeded={"cpu_usage_high": self.thresholds['cpu_usage_high']},
                    recommendations=[
                        "Monitor CPU usage trends",
                        "Consider performance optimization"
                    ]
                ))
            
            # 檢測記憶體使用率異常
            if health.memory_limit > 0:
                memory_usage_percent = (health.memory_usage / health.memory_limit) * 100
                
                if memory_usage_percent > self.thresholds['memory_usage_critical']:
                    anomalies.append(ServiceAnomalyDetection(
                        service_name=container_name,
                        anomaly_type="high_memory_usage",
                        severity=ErrorSeverityLevel.CRITICAL,
                        description=f"Container {container_name} has critical memory usage: {memory_usage_percent:.1f}%",
                        detected_at=datetime.now(),
                        metrics={
                            "memory_usage": health.memory_usage,
                            "memory_limit": health.memory_limit,
                            "memory_usage_percent": memory_usage_percent
                        },
                        threshold_exceeded={"memory_usage_critical": self.thresholds['memory_usage_critical']},
                        recommendations=[
                            "Check for memory leaks",
                            "Increase memory limits",
                            "Restart the container"
                        ]
                    ))
                elif memory_usage_percent > self.thresholds['memory_usage_high']:
                    anomalies.append(ServiceAnomalyDetection(
                        service_name=container_name,
                        anomaly_type="high_memory_usage",
                        severity=ErrorSeverityLevel.HIGH,
                        description=f"Container {container_name} has high memory usage: {memory_usage_percent:.1f}%",
                        detected_at=datetime.now(),
                        metrics={
                            "memory_usage": health.memory_usage,
                            "memory_limit": health.memory_limit,
                            "memory_usage_percent": memory_usage_percent
                        },
                        threshold_exceeded={"memory_usage_high": self.thresholds['memory_usage_high']},
                        recommendations=[
                            "Monitor memory usage trends",
                            "Consider memory optimization"
                        ]
                    ))
            
            # 檢測重啟次數異常
            if health.restart_count >= self.thresholds['restart_count_critical']:
                anomalies.append(ServiceAnomalyDetection(
                    service_name=container_name,
                    anomaly_type="frequent_restarts",
                    severity=ErrorSeverityLevel.CRITICAL,
                    description=f"Container {container_name} has restarted {health.restart_count} times",
                    detected_at=datetime.now(),
                    metrics={"restart_count": health.restart_count},
                    threshold_exceeded={"restart_count_critical": self.thresholds['restart_count_critical']},
                    recommendations=[
                        "Check container logs for crash reasons",
                        "Review resource limits",
                        "Check for application bugs"
                    ]
                ))
            elif health.restart_count >= self.thresholds['restart_count_warning']:
                anomalies.append(ServiceAnomalyDetection(
                    service_name=container_name,
                    anomaly_type="frequent_restarts",
                    severity=ErrorSeverityLevel.MEDIUM,
                    description=f"Container {container_name} has restarted {health.restart_count} times",
                    detected_at=datetime.now(),
                    metrics={"restart_count": health.restart_count},
                    threshold_exceeded={"restart_count_warning": self.thresholds['restart_count_warning']},
                    recommendations=[
                        "Monitor restart patterns",
                        "Check for intermittent issues"
                    ]
                ))
        
        return anomalies
    
    async def _detect_service_response_anomalies(self) -> List[ServiceAnomalyDetection]:
        """檢測服務回應異常"""
        anomalies = []
        
        # 定義服務端點
        service_endpoints = {
            'redteam-api': 'http://localhost:8000/api/v1/health',
            'prometheus': 'http://localhost:9090/-/healthy',
            'grafana': 'http://localhost:3000/api/health'
        }
        
        for service_name, endpoint in service_endpoints.items():
            try:
                start_time = time.time()
                
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                    async with session.get(endpoint) as response:
                        response_time = time.time() - start_time
                        
                        # 檢測回應時間異常
                        if response_time > self.thresholds['response_time_critical']:
                            anomalies.append(ServiceAnomalyDetection(
                                service_name=service_name,
                                anomaly_type="slow_response",
                                severity=ErrorSeverityLevel.CRITICAL,
                                description=f"Service {service_name} has critical response time: {response_time:.2f}s",
                                detected_at=datetime.now(),
                                metrics={"response_time": response_time, "status_code": response.status},
                                threshold_exceeded={"response_time_critical": self.thresholds['response_time_critical']},
                                recommendations=[
                                    "Check service performance",
                                    "Review database queries",
                                    "Scale the service"
                                ]
                            ))
                        elif response_time > self.thresholds['response_time_warning']:
                            anomalies.append(ServiceAnomalyDetection(
                                service_name=service_name,
                                anomaly_type="slow_response",
                                severity=ErrorSeverityLevel.MEDIUM,
                                description=f"Service {service_name} has slow response time: {response_time:.2f}s",
                                detected_at=datetime.now(),
                                metrics={"response_time": response_time, "status_code": response.status},
                                threshold_exceeded={"response_time_warning": self.thresholds['response_time_warning']},
                                recommendations=[
                                    "Monitor response time trends",
                                    "Consider performance optimization"
                                ]
                            ))
                        
                        # 檢測HTTP錯誤
                        if response.status >= 500:
                            anomalies.append(ServiceAnomalyDetection(
                                service_name=service_name,
                                anomaly_type="service_error",
                                severity=ErrorSeverityLevel.CRITICAL,
                                description=f"Service {service_name} returned HTTP {response.status}",
                                detected_at=datetime.now(),
                                metrics={"status_code": response.status, "response_time": response_time},
                                recommendations=[
                                    "Check service logs",
                                    "Restart the service",
                                    "Check dependencies"
                                ]
                            ))
                        elif response.status >= 400:
                            anomalies.append(ServiceAnomalyDetection(
                                service_name=service_name,
                                anomaly_type="service_error",
                                severity=ErrorSeverityLevel.HIGH,
                                description=f"Service {service_name} returned HTTP {response.status}",
                                detected_at=datetime.now(),
                                metrics={"status_code": response.status, "response_time": response_time},
                                recommendations=[
                                    "Check service configuration",
                                    "Review request parameters"
                                ]
                            ))
                            
            except asyncio.TimeoutError:
                anomalies.append(ServiceAnomalyDetection(
                    service_name=service_name,
                    anomaly_type="service_timeout",
                    severity=ErrorSeverityLevel.CRITICAL,
                    description=f"Service {service_name} health check timed out",
                    detected_at=datetime.now(),
                    metrics={"timeout": 10},
                    recommendations=[
                        "Check service availability",
                        "Restart the service",
                        "Check network connectivity"
                    ]
                ))
            except Exception as e:
                anomalies.append(ServiceAnomalyDetection(
                    service_name=service_name,
                    anomaly_type="service_unreachable",
                    severity=ErrorSeverityLevel.CRITICAL,
                    description=f"Service {service_name} is unreachable: {str(e)}",
                    detected_at=datetime.now(),
                    metrics={"error": str(e)},
                    recommendations=[
                        "Check service status",
                        "Verify network configuration",
                        "Restart the service"
                    ]
                ))
        
        return anomalies
    
    async def _detect_resource_anomalies(self) -> List[ServiceAnomalyDetection]:
        """檢測系統資源異常"""
        anomalies = []
        
        try:
            # 檢測系統CPU使用率
            cpu_usage = psutil.cpu_percent(interval=1)
            if cpu_usage > 90:
                anomalies.append(ServiceAnomalyDetection(
                    service_name="system",
                    anomaly_type="high_system_cpu",
                    severity=ErrorSeverityLevel.CRITICAL,
                    description=f"System CPU usage is critical: {cpu_usage:.1f}%",
                    detected_at=datetime.now(),
                    metrics={"cpu_usage": cpu_usage},
                    recommendations=[
                        "Check for CPU-intensive processes",
                        "Scale system resources",
                        "Optimize running services"
                    ]
                ))
            
            # 檢測系統記憶體使用率
            memory = psutil.virtual_memory()
            memory_usage_percent = memory.percent
            if memory_usage_percent > 90:
                anomalies.append(ServiceAnomalyDetection(
                    service_name="system",
                    anomaly_type="high_system_memory",
                    severity=ErrorSeverityLevel.CRITICAL,
                    description=f"System memory usage is critical: {memory_usage_percent:.1f}%",
                    detected_at=datetime.now(),
                    metrics={
                        "memory_usage_percent": memory_usage_percent,
                        "memory_available": memory.available,
                        "memory_total": memory.total
                    },
                    recommendations=[
                        "Free up memory",
                        "Restart memory-intensive services",
                        "Add more RAM"
                    ]
                ))
            
            # 檢測磁碟空間
            for partition in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(partition.mountpoint)
                    usage_percent = (usage.used / usage.total) * 100
                    
                    if usage_percent > 95:
                        anomalies.append(ServiceAnomalyDetection(
                            service_name="system",
                            anomaly_type="disk_space_critical",
                            severity=ErrorSeverityLevel.CRITICAL,
                            description=f"Disk space critical on {partition.mountpoint}: {usage_percent:.1f}%",
                            detected_at=datetime.now(),
                            metrics={
                                "mountpoint": partition.mountpoint,
                                "usage_percent": usage_percent,
                                "free_space": usage.free,
                                "total_space": usage.total
                            },
                            recommendations=[
                                "Clean up disk space",
                                "Remove old logs and files",
                                "Add more storage"
                            ]
                        ))
                except PermissionError:
                    continue
                    
        except Exception as e:
            self.logger.error(f"Failed to detect resource anomalies: {e}")
        
        return anomalies
    
    def get_anomaly_history(self, hours: int = 24) -> List[ServiceAnomalyDetection]:
        """獲取異常歷史"""
        cutoff_time = datetime.now() - timedelta(hours=hours)
        return [
            anomaly for anomaly in self.anomaly_history
            if anomaly.detected_at > cutoff_time
        ]
    
    def get_anomaly_statistics(self) -> Dict[str, Any]:
        """獲取異常統計"""
        recent_anomalies = self.get_anomaly_history(24)
        
        stats = {
            "total_anomalies": len(recent_anomalies),
            "anomalies_by_severity": {},
            "anomalies_by_type": {},
            "anomalies_by_service": {},
            "most_common_anomalies": []
        }
        
        # 按嚴重程度統計
        for severity in ErrorSeverityLevel:
            stats["anomalies_by_severity"][severity.value] = len([
                a for a in recent_anomalies if a.severity == severity
            ])
        
        # 按類型統計
        for anomaly in recent_anomalies:
            anomaly_type = anomaly.anomaly_type
            stats["anomalies_by_type"][anomaly_type] = stats["anomalies_by_type"].get(anomaly_type, 0) + 1
        
        # 按服務統計
        for anomaly in recent_anomalies:
            service = anomaly.service_name
            stats["anomalies_by_service"][service] = stats["anomalies_by_service"].get(service, 0) + 1
        
        # 最常見的異常
        anomaly_counts = list(stats["anomalies_by_type"].items())
        anomaly_counts.sort(key=lambda x: x[1], reverse=True)
        stats["most_common_anomalies"] = anomaly_counts[:5]
        
        return stats


class ErrorClassifier:
    """錯誤分類器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 錯誤分類規則
        self.classification_rules = {
            # 容器相關錯誤
            'container_not_running': {
                'category': ErrorCategory.SYSTEM,
                'severity': ErrorSeverityLevel.CRITICAL,
                'keywords': ['container', 'not running', 'stopped', 'exited']
            },
            'container_restart': {
                'category': ErrorCategory.SYSTEM,
                'severity': ErrorSeverityLevel.HIGH,
                'keywords': ['restart', 'restarting', 'crash']
            },
            
            # 網路相關錯誤
            'network_connectivity': {
                'category': ErrorCategory.NETWORK,
                'severity': ErrorSeverityLevel.HIGH,
                'keywords': ['connection', 'network', 'timeout', 'unreachable']
            },
            'dns_resolution': {
                'category': ErrorCategory.NETWORK,
                'severity': ErrorSeverityLevel.MEDIUM,
                'keywords': ['dns', 'resolution', 'hostname']
            },
            
            # 資料庫相關錯誤
            'database_connection': {
                'category': ErrorCategory.SYSTEM,
                'severity': ErrorSeverityLevel.CRITICAL,
                'keywords': ['database', 'mongodb', 'redis', 'connection failed']
            },
            'database_query': {
                'category': ErrorCategory.SYSTEM,
                'severity': ErrorSeverityLevel.HIGH,
                'keywords': ['query', 'sql', 'mongodb query', 'database timeout']
            },
            
            # API相關錯誤
            'api_error': {
                'category': ErrorCategory.SYSTEM,
                'severity': ErrorSeverityLevel.MEDIUM,
                'keywords': ['api', 'http', '500', '404', 'endpoint']
            },
            'authentication': {
                'category': ErrorCategory.SECURITY,
                'severity': ErrorSeverityLevel.HIGH,
                'keywords': ['auth', 'authentication', 'unauthorized', 'token']
            },
            
            # 資源相關錯誤
            'resource_exhaustion': {
                'category': ErrorCategory.RESOURCE,
                'severity': ErrorSeverityLevel.CRITICAL,
                'keywords': ['memory', 'cpu', 'disk', 'exhausted', 'limit']
            },
            'performance': {
                'category': ErrorCategory.SYSTEM,
                'severity': ErrorSeverityLevel.MEDIUM,
                'keywords': ['slow', 'performance', 'latency', 'response time']
            }
        }
    
    def classify_error(
        self, 
        error_message: str, 
        context: Optional[Dict[str, Any]] = None
    ) -> ErrorClassification:
        """分類錯誤"""
        error_id = f"error_{int(time.time())}"
        error_message_lower = error_message.lower()
        
        # 預設分類
        category = ErrorCategory.SYSTEM
        severity = ErrorSeverityLevel.MEDIUM
        error_type = "unknown_error"
        
        # 根據關鍵字匹配分類規則 (按優先級順序)
        # 定義規則優先級：更具體的規則優先
        rule_priorities = [
            'container_not_running',  # 容器相關優先
            'container_restart',
            'authentication',         # 認證相關
            'database_connection',    # 資料庫相關
            'database_query',
            'api_error',             # API相關
            'resource_exhaustion',   # 資源相關
            'performance',           # 效能相關
            'network_connectivity',  # 網路相關（較通用，優先級較低）
            'dns_resolution'
        ]
        
        # 按優先級順序檢查規則
        for rule_name in rule_priorities:
            if rule_name in self.classification_rules:
                rule = self.classification_rules[rule_name]
                if any(keyword in error_message_lower for keyword in rule['keywords']):
                    category = rule['category']
                    severity = rule['severity']
                    error_type = rule_name
                    break
        else:
            # 如果沒有匹配任何規則，檢查剩餘規則
            for rule_name, rule in self.classification_rules.items():
                if rule_name not in rule_priorities:
                    if any(keyword in error_message_lower for keyword in rule['keywords']):
                        category = rule['category']
                        severity = rule['severity']
                        error_type = rule_name
                        break
        
        # 分析受影響的服務
        affected_services = self._identify_affected_services(error_message, context)
        
        # 分析根本原因
        root_cause = self._analyze_root_cause(error_message, error_type, context)
        
        # 評估影響
        impact_assessment = self._assess_impact(severity, affected_services, context)
        
        # 生成恢復建議
        recovery_suggestions = self._generate_recovery_suggestions(error_type, context)
        
        return ErrorClassification(
            error_id=error_id,
            category=category,
            severity=severity,
            error_type=error_type,
            description=error_message,
            affected_services=affected_services,
            root_cause=root_cause,
            impact_assessment=impact_assessment,
            recovery_suggestions=recovery_suggestions
        )
    
    def _identify_affected_services(
        self, 
        error_message: str, 
        context: Optional[Dict[str, Any]]
    ) -> List[str]:
        """識別受影響的服務"""
        affected_services = []
        
        # 從錯誤訊息中提取服務名稱
        service_keywords = [
            'redteam-api', 'mongodb', 'redis', 'prometheus', 
            'grafana', 'alertmanager', 'nginx'
        ]
        
        error_message_lower = error_message.lower()
        for service in service_keywords:
            if service in error_message_lower:
                affected_services.append(service)
        
        # 從上下文中提取服務資訊
        if context:
            if 'service_name' in context:
                affected_services.append(context['service_name'])
            if 'container_name' in context:
                affected_services.append(context['container_name'])
        
        return list(set(affected_services))  # 去重
    
    def _analyze_root_cause(
        self, 
        error_message: str, 
        error_type: str, 
        context: Optional[Dict[str, Any]]
    ) -> Optional[str]:
        """分析根本原因"""
        root_cause_patterns = {
            'container_not_running': [
                "Resource limits exceeded",
                "Application crash",
                "Configuration error",
                "Dependency failure"
            ],
            'network_connectivity': [
                "Network configuration issue",
                "Firewall blocking connection",
                "Service not listening on port",
                "DNS resolution failure"
            ],
            'database_connection': [
                "Database service down",
                "Authentication failure",
                "Connection pool exhausted",
                "Network connectivity issue"
            ],
            'resource_exhaustion': [
                "Insufficient system resources",
                "Memory leak in application",
                "High load causing resource contention",
                "Inadequate resource limits"
            ]
        }
        
        patterns = root_cause_patterns.get(error_type, [])
        if patterns:
            # 簡單的關鍵字匹配來確定最可能的根本原因
            error_message_lower = error_message.lower()
            for pattern in patterns:
                if any(keyword in error_message_lower for keyword in pattern.lower().split()):
                    return pattern
            
            # 如果沒有匹配，返回第一個可能的原因
            return patterns[0]
        
        return None
    
    def _assess_impact(
        self, 
        severity: ErrorSeverityLevel, 
        affected_services: List[str], 
        context: Optional[Dict[str, Any]]
    ) -> str:
        """評估影響"""
        impact_levels = {
            ErrorSeverityLevel.LOW: "Minimal impact on system functionality",
            ErrorSeverityLevel.MEDIUM: "Moderate impact on system performance",
            ErrorSeverityLevel.HIGH: "Significant impact on system availability",
            ErrorSeverityLevel.CRITICAL: "Critical impact on system operations"
        }
        
        base_impact = impact_levels.get(severity, "Unknown impact level")
        
        if affected_services:
            service_impact = f" Affected services: {', '.join(affected_services)}"
            base_impact += service_impact
        
        # 根據服務重要性調整影響評估
        critical_services = ['redteam-api', 'mongodb', 'redis']
        if any(service in critical_services for service in affected_services):
            base_impact += " (Critical services affected)"
        
        return base_impact
    
    def _generate_recovery_suggestions(
        self, 
        error_type: str, 
        context: Optional[Dict[str, Any]]
    ) -> List[str]:
        """生成恢復建議"""
        recovery_suggestions = {
            'container_not_running': [
                "Check container logs for error details",
                "Restart the container",
                "Verify resource limits and availability",
                "Check container configuration"
            ],
            'network_connectivity': [
                "Check network connectivity between services",
                "Verify firewall rules and port accessibility",
                "Test DNS resolution",
                "Restart networking services if necessary"
            ],
            'database_connection': [
                "Check database service status",
                "Verify database credentials and configuration",
                "Test database connectivity",
                "Restart database service if necessary"
            ],
            'api_error': [
                "Check API service logs",
                "Verify API endpoint configuration",
                "Test API endpoints manually",
                "Restart API service if necessary"
            ],
            'resource_exhaustion': [
                "Free up system resources",
                "Increase resource limits",
                "Identify and terminate resource-intensive processes",
                "Scale system resources if needed"
            ],
            'authentication': [
                "Check authentication configuration",
                "Verify user credentials",
                "Review security policies",
                "Check token validity and expiration"
            ]
        }
        
        suggestions = recovery_suggestions.get(error_type, [
            "Check system logs for more details",
            "Restart affected services",
            "Verify system configuration",
            "Contact system administrator if issue persists"
        ])
        
        return suggestions


class RuntimeErrorMonitor:
    """運行時錯誤監控主類"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # 初始化組件
        self.container_monitor = ContainerMonitor()
        self.anomaly_detector = ServiceAnomalyDetector(self.container_monitor)
        self.error_classifier = ErrorClassifier()
        
        # 監控狀態
        self.monitoring_active = False
        self.monitoring_tasks: List[asyncio.Task] = []
        
        # 告警回調
        self.alert_callbacks: List[Callable] = []
    
    async def start_monitoring(self, container_names: Optional[List[str]] = None):
        """開始運行時錯誤監控"""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        
        # 啟動容器監控
        await self.container_monitor.start_monitoring(container_names)
        
        # 啟動異常檢測循環
        self.monitoring_tasks.append(
            asyncio.create_task(self._anomaly_detection_loop())
        )
        
        self.logger.info("Runtime error monitoring started")
    
    async def stop_monitoring(self):
        """停止運行時錯誤監控"""
        self.monitoring_active = False
        
        # 停止容器監控
        await self.container_monitor.stop_monitoring()
        
        # 取消監控任務
        for task in self.monitoring_tasks:
            task.cancel()
        
        if self.monitoring_tasks:
            await asyncio.gather(*self.monitoring_tasks, return_exceptions=True)
        
        self.logger.info("Runtime error monitoring stopped")
    
    async def _anomaly_detection_loop(self):
        """異常檢測循環"""
        while self.monitoring_active:
            try:
                # 檢測異常
                anomalies = await self.anomaly_detector.detect_anomalies()
                
                # 處理檢測到的異常
                for anomaly in anomalies:
                    await self._handle_anomaly(anomaly)
                
                # 等待下一次檢測
                await asyncio.sleep(60)  # 每分鐘檢測一次
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in anomaly detection loop: {e}")
                await asyncio.sleep(60)
    
    async def _handle_anomaly(self, anomaly: ServiceAnomalyDetection):
        """處理檢測到的異常"""
        # 分類錯誤
        classification = self.error_classifier.classify_error(
            anomaly.description,
            context={
                'service_name': anomaly.service_name,
                'anomaly_type': anomaly.anomaly_type,
                'severity': anomaly.severity.value,
                'metrics': anomaly.metrics
            }
        )
        
        # 記錄異常
        self.logger.warning(
            f"Anomaly detected: {anomaly.service_name} - {anomaly.description}",
            extra={
                'anomaly_type': anomaly.anomaly_type,
                'severity': anomaly.severity.value,
                'classification': classification.error_type,
                'affected_services': classification.affected_services
            }
        )
        
        # 觸發告警回調
        for callback in self.alert_callbacks:
            try:
                await callback(anomaly, classification)
            except Exception as e:
                self.logger.error(f"Error in alert callback: {e}")
    
    def add_alert_callback(self, callback: Callable):
        """添加告警回調函數"""
        self.alert_callbacks.append(callback)
    
    def get_monitoring_status(self) -> Dict[str, Any]:
        """獲取監控狀態"""
        return {
            'monitoring_active': self.monitoring_active,
            'container_monitoring': self.container_monitor.monitoring_active,
            'monitored_containers': len(self.container_monitor.monitored_containers),
            'unhealthy_containers': len(self.container_monitor.get_unhealthy_containers()),
            'recent_anomalies': len(self.anomaly_detector.get_anomaly_history(1)),  # 最近1小時
            'anomaly_statistics': self.anomaly_detector.get_anomaly_statistics()
        }
    
    def get_system_health_summary(self) -> Dict[str, Any]:
        """獲取系統健康摘要"""
        container_health = self.container_monitor.get_all_container_health()
        unhealthy_containers = self.container_monitor.get_unhealthy_containers()
        recent_anomalies = self.anomaly_detector.get_anomaly_history(1)
        
        # 計算整體健康狀態
        overall_status = "healthy"
        if any(a.severity == ErrorSeverityLevel.CRITICAL for a in recent_anomalies):
            overall_status = "critical"
        elif any(a.severity == ErrorSeverityLevel.HIGH for a in recent_anomalies):
            overall_status = "warning"
        elif unhealthy_containers:
            overall_status = "warning"
        
        return {
            'overall_status': overall_status,
            'timestamp': datetime.now().isoformat(),
            'containers': {
                'total': len(container_health),
                'healthy': len([c for c in container_health.values() 
                              if c.health_status == ServiceHealthStatus.HEALTHY]),
                'unhealthy': len(unhealthy_containers),
                'degraded': len([c for c in container_health.values() 
                               if c.health_status == ServiceHealthStatus.DEGRADED])
            },
            'anomalies': {
                'last_hour': len(recent_anomalies),
                'critical': len([a for a in recent_anomalies 
                               if a.severity == ErrorSeverityLevel.CRITICAL]),
                'high': len([a for a in recent_anomalies 
                            if a.severity == ErrorSeverityLevel.HIGH])
            },
            'unhealthy_containers': [
                {
                    'name': c.container_name,
                    'status': c.status.value,
                    'health_status': c.health_status.value,
                    'restart_count': c.restart_count
                }
                for c in unhealthy_containers
            ]
        }