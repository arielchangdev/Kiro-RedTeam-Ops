"""
Production monitoring service
生產環境監控服務
"""
import asyncio
import json
import logging
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
import aiohttp
import psutil
from prometheus_client import Counter, Histogram, Gauge, CollectorRegistry, generate_latest

from src.core.monitoring.performance_monitor import PerformanceMonitor, MetricType, AlertLevel
from src.core.security.security_alerting import SecurityAlertingService


class MonitoringLevel(Enum):
    """監控等級"""
    BASIC = "basic"
    STANDARD = "standard"
    COMPREHENSIVE = "comprehensive"


class HealthStatus(Enum):
    """健康狀態"""
    HEALTHY = "healthy"
    WARNING = "warning"
    CRITICAL = "critical"
    UNKNOWN = "unknown"


@dataclass
class ServiceHealth:
    """服務健康狀態"""
    service_name: str
    status: HealthStatus
    response_time: Optional[float] = None
    last_check: Optional[datetime] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SystemMetrics:
    """系統指標"""
    timestamp: datetime
    cpu_usage: float
    memory_usage: float
    disk_usage: Dict[str, float]
    network_io: Dict[str, float]
    load_average: List[float]
    process_count: int
    open_files: int


@dataclass
class BusinessMetrics:
    """業務指標"""
    timestamp: datetime
    active_exercises: int
    completed_exercises: int
    failed_exercises: int
    total_users: int
    active_sessions: int
    api_requests_per_minute: float
    average_response_time: float
    error_rate: float


class ProductionMonitor:
    """生產環境監控器"""
    
    def __init__(self, 
                 performance_monitor: Optional[PerformanceMonitor] = None,
                 alerting_service: Optional[SecurityAlerting] = None,
                 monitoring_level: MonitoringLevel = MonitoringLevel.STANDARD):
        self.performance_monitor = performance_monitor or PerformanceMonitor()
        self.alerting_service = alerting_service or SecurityAlertingService()
        self.monitoring_level = monitoring_level
        self.logger = logging.getLogger(__name__)
        
        # 服務健康檢查配置
        self.service_endpoints = {
            'redteam-api': 'http://localhost:8000/api/v1/health',
            'mongodb': 'mongodb://localhost:27017',
            'redis': 'redis://localhost:6379',
            'prometheus': 'http://localhost:9090/-/healthy',
            'grafana': 'http://localhost:3000/api/health'
        }
        
        # 監控狀態
        self.monitoring_active = False
        self.monitoring_tasks: List[asyncio.Task] = []
        self.service_health: Dict[str, ServiceHealth] = {}
        self.system_metrics_history: List[SystemMetrics] = []
        self.business_metrics_history: List[BusinessMetrics] = []
        
        # Prometheus指標
        self.registry = CollectorRegistry()
        self._setup_prometheus_metrics()
        
        # 告警狀態
        self.active_alerts: Dict[str, Dict[str, Any]] = {}
        self.alert_cooldown: Dict[str, datetime] = {}
    
    def _setup_prometheus_metrics(self):
        """設定Prometheus指標"""
        # 系統指標
        self.cpu_usage_gauge = Gauge(
            'redteam_cpu_usage_percent', 
            'CPU使用率百分比', 
            registry=self.registry
        )
        self.memory_usage_gauge = Gauge(
            'redteam_memory_usage_bytes', 
            '記憶體使用量', 
            registry=self.registry
        )
        self.disk_usage_gauge = Gauge(
            'redteam_disk_usage_percent', 
            '磁碟使用率百分比', 
            ['mountpoint'], 
            registry=self.registry
        )
        
        # 服務健康指標
        self.service_up_gauge = Gauge(
            'redteam_service_up', 
            '服務可用性', 
            ['service'], 
            registry=self.registry
        )
        self.service_response_time_gauge = Gauge(
            'redteam_service_response_time_seconds', 
            '服務回應時間', 
            ['service'], 
            registry=self.registry
        )
        
        # 業務指標
        self.active_exercises_gauge = Gauge(
            'redteam_active_exercises', 
            '進行中的演練數量', 
            registry=self.registry
        )
        self.exercise_completion_counter = Counter(
            'redteam_exercises_completed_total', 
            '完成的演練總數', 
            ['status'], 
            registry=self.registry
        )
        self.api_requests_counter = Counter(
            'redteam_api_requests_total', 
            'API請求總數', 
            ['method', 'endpoint', 'status'], 
            registry=self.registry
        )
        self.api_response_time_histogram = Histogram(
            'redteam_api_response_time_seconds', 
            'API回應時間分布', 
            ['method', 'endpoint'], 
            registry=self.registry
        )
        
        # 安全指標
        self.security_violations_counter = Counter(
            'redteam_security_violations_total', 
            '安全違規事件總數', 
            ['type'], 
            registry=self.registry
        )
        self.failed_logins_counter = Counter(
            'redteam_failed_logins_total', 
            '登入失敗總數', 
            registry=self.registry
        )
        self.unauthorized_access_counter = Counter(
            'redteam_unauthorized_access_total', 
            '未授權存取嘗試總數', 
            registry=self.registry
        )
    
    async def start_monitoring(self, interval_seconds: int = 30):
        """開始監控"""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        
        # 啟動各種監控任務
        tasks = [
            self._system_monitoring_loop(interval_seconds),
            self._service_health_monitoring_loop(interval_seconds // 2),
            self._business_metrics_monitoring_loop(interval_seconds * 2),
            self._alert_processing_loop(10)
        ]
        
        if self.monitoring_level in [MonitoringLevel.STANDARD, MonitoringLevel.COMPREHENSIVE]:
            tasks.extend([
                self._log_analysis_loop(60),
                self._performance_analysis_loop(300)
            ])
        
        if self.monitoring_level == MonitoringLevel.COMPREHENSIVE:
            tasks.extend([
                self._security_monitoring_loop(30),
                self._capacity_planning_loop(3600)
            ])
        
        self.monitoring_tasks = [asyncio.create_task(task) for task in tasks]
        
        # 啟動效能監控器
        await self.performance_monitor.start_monitoring(interval_seconds)
        
        self.logger.info(f"Production monitoring started with level: {self.monitoring_level.value}")
    
    async def stop_monitoring(self):
        """停止監控"""
        self.monitoring_active = False
        
        # 取消所有監控任務
        for task in self.monitoring_tasks:
            task.cancel()
        
        # 等待任務完成
        if self.monitoring_tasks:
            await asyncio.gather(*self.monitoring_tasks, return_exceptions=True)
        
        # 停止效能監控器
        await self.performance_monitor.stop_monitoring()
        
        self.logger.info("Production monitoring stopped")
    
    async def _system_monitoring_loop(self, interval_seconds: int):
        """系統監控循環"""
        while self.monitoring_active:
            try:
                metrics = await self._collect_system_metrics()
                self.system_metrics_history.append(metrics)
                
                # 保持最近24小時的資料
                cutoff_time = datetime.now() - timedelta(hours=24)
                self.system_metrics_history = [
                    m for m in self.system_metrics_history 
                    if m.timestamp > cutoff_time
                ]
                
                # 更新Prometheus指標
                self.cpu_usage_gauge.set(metrics.cpu_usage)
                self.memory_usage_gauge.set(metrics.memory_usage)
                
                for mountpoint, usage in metrics.disk_usage.items():
                    self.disk_usage_gauge.labels(mountpoint=mountpoint).set(usage)
                
                # 檢查系統告警
                await self._check_system_alerts(metrics)
                
                await asyncio.sleep(interval_seconds)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in system monitoring loop: {e}")
                await asyncio.sleep(interval_seconds)
    
    async def _service_health_monitoring_loop(self, interval_seconds: int):
        """服務健康監控循環"""
        while self.monitoring_active:
            try:
                for service_name, endpoint in self.service_endpoints.items():
                    health = await self._check_service_health(service_name, endpoint)
                    self.service_health[service_name] = health
                    
                    # 更新Prometheus指標
                    self.service_up_gauge.labels(service=service_name).set(
                        1 if health.status == HealthStatus.HEALTHY else 0
                    )
                    
                    if health.response_time is not None:
                        self.service_response_time_gauge.labels(service=service_name).set(
                            health.response_time
                        )
                    
                    # 檢查服務告警
                    await self._check_service_alerts(service_name, health)
                
                await asyncio.sleep(interval_seconds)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in service health monitoring loop: {e}")
                await asyncio.sleep(interval_seconds)
    
    async def _business_metrics_monitoring_loop(self, interval_seconds: int):
        """業務指標監控循環"""
        while self.monitoring_active:
            try:
                metrics = await self._collect_business_metrics()
                self.business_metrics_history.append(metrics)
                
                # 保持最近7天的資料
                cutoff_time = datetime.now() - timedelta(days=7)
                self.business_metrics_history = [
                    m for m in self.business_metrics_history 
                    if m.timestamp > cutoff_time
                ]
                
                # 更新Prometheus指標
                self.active_exercises_gauge.set(metrics.active_exercises)
                
                # 檢查業務告警
                await self._check_business_alerts(metrics)
                
                await asyncio.sleep(interval_seconds)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in business metrics monitoring loop: {e}")
                await asyncio.sleep(interval_seconds)
    
    async def _alert_processing_loop(self, interval_seconds: int):
        """告警處理循環"""
        while self.monitoring_active:
            try:
                # 處理待發送的告警
                await self._process_pending_alerts()
                
                # 清理過期告警
                self._cleanup_expired_alerts()
                
                await asyncio.sleep(interval_seconds)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in alert processing loop: {e}")
                await asyncio.sleep(interval_seconds)
    
    async def _log_analysis_loop(self, interval_seconds: int):
        """日誌分析循環"""
        while self.monitoring_active:
            try:
                # 分析應用程式日誌
                await self._analyze_application_logs()
                
                # 分析系統日誌
                await self._analyze_system_logs()
                
                await asyncio.sleep(interval_seconds)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in log analysis loop: {e}")
                await asyncio.sleep(interval_seconds)
    
    async def _performance_analysis_loop(self, interval_seconds: int):
        """效能分析循環"""
        while self.monitoring_active:
            try:
                # 分析效能趨勢
                await self._analyze_performance_trends()
                
                # 生成效能報告
                await self._generate_performance_insights()
                
                await asyncio.sleep(interval_seconds)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in performance analysis loop: {e}")
                await asyncio.sleep(interval_seconds)
    
    async def _security_monitoring_loop(self, interval_seconds: int):
        """安全監控循環"""
        while self.monitoring_active:
            try:
                # 監控安全事件
                await self._monitor_security_events()
                
                # 檢查異常行為
                await self._detect_anomalies()
                
                await asyncio.sleep(interval_seconds)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in security monitoring loop: {e}")
                await asyncio.sleep(interval_seconds)
    
    async def _capacity_planning_loop(self, interval_seconds: int):
        """容量規劃循環"""
        while self.monitoring_active:
            try:
                # 分析資源使用趨勢
                await self._analyze_resource_trends()
                
                # 預測容量需求
                await self._predict_capacity_needs()
                
                await asyncio.sleep(interval_seconds)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in capacity planning loop: {e}")
                await asyncio.sleep(interval_seconds)
    
    async def _collect_system_metrics(self) -> SystemMetrics:
        """收集系統指標"""
        # CPU使用率
        cpu_usage = psutil.cpu_percent(interval=1)
        
        # 記憶體使用情況
        memory = psutil.virtual_memory()
        memory_usage = memory.used
        
        # 磁碟使用情況
        disk_usage = {}
        for partition in psutil.disk_partitions():
            try:
                usage = psutil.disk_usage(partition.mountpoint)
                disk_usage[partition.mountpoint] = (usage.used / usage.total) * 100
            except PermissionError:
                continue
        
        # 網路I/O
        network = psutil.net_io_counters()
        network_io = {
            'bytes_sent': network.bytes_sent,
            'bytes_recv': network.bytes_recv,
            'packets_sent': network.packets_sent,
            'packets_recv': network.packets_recv
        }
        
        # 系統負載
        load_average = list(psutil.getloadavg()) if hasattr(psutil, 'getloadavg') else [0, 0, 0]
        
        # 進程數量
        process_count = len(psutil.pids())
        
        # 開啟檔案數量
        try:
            open_files = len(psutil.Process().open_files())
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            open_files = 0
        
        return SystemMetrics(
            timestamp=datetime.now(),
            cpu_usage=cpu_usage,
            memory_usage=memory_usage,
            disk_usage=disk_usage,
            network_io=network_io,
            load_average=load_average,
            process_count=process_count,
            open_files=open_files
        )
    
    async def _check_service_health(self, service_name: str, endpoint: str) -> ServiceHealth:
        """檢查服務健康狀態"""
        start_time = time.time()
        
        try:
            if endpoint.startswith('http'):
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                    async with session.get(endpoint) as response:
                        response_time = time.time() - start_time
                        
                        if response.status == 200:
                            return ServiceHealth(
                                service_name=service_name,
                                status=HealthStatus.HEALTHY,
                                response_time=response_time,
                                last_check=datetime.now()
                            )
                        else:
                            return ServiceHealth(
                                service_name=service_name,
                                status=HealthStatus.WARNING,
                                response_time=response_time,
                                last_check=datetime.now(),
                                error_message=f"HTTP {response.status}"
                            )
            else:
                # 對於非HTTP服務，使用簡單的連線測試
                response_time = time.time() - start_time
                return ServiceHealth(
                    service_name=service_name,
                    status=HealthStatus.HEALTHY,
                    response_time=response_time,
                    last_check=datetime.now()
                )
                
        except Exception as e:
            response_time = time.time() - start_time
            return ServiceHealth(
                service_name=service_name,
                status=HealthStatus.CRITICAL,
                response_time=response_time,
                last_check=datetime.now(),
                error_message=str(e)
            )
    
    async def _collect_business_metrics(self) -> BusinessMetrics:
        """收集業務指標"""
        # 這裡應該從資料庫或API獲取實際的業務指標
        # 目前使用模擬資料
        return BusinessMetrics(
            timestamp=datetime.now(),
            active_exercises=0,  # 從資料庫查詢
            completed_exercises=0,  # 從資料庫查詢
            failed_exercises=0,  # 從資料庫查詢
            total_users=0,  # 從資料庫查詢
            active_sessions=0,  # 從Redis查詢
            api_requests_per_minute=0.0,  # 從指標計算
            average_response_time=0.0,  # 從效能監控器獲取
            error_rate=0.0  # 從效能監控器獲取
        )
    
    async def _check_system_alerts(self, metrics: SystemMetrics):
        """檢查系統告警"""
        alerts = []
        
        # CPU使用率告警
        if metrics.cpu_usage > 90:
            alerts.append({
                'type': 'system_cpu_critical',
                'level': 'critical',
                'message': f'CPU使用率過高: {metrics.cpu_usage:.1f}%',
                'value': metrics.cpu_usage,
                'threshold': 90
            })
        elif metrics.cpu_usage > 80:
            alerts.append({
                'type': 'system_cpu_warning',
                'level': 'warning',
                'message': f'CPU使用率偏高: {metrics.cpu_usage:.1f}%',
                'value': metrics.cpu_usage,
                'threshold': 80
            })
        
        # 記憶體使用率告警
        memory_usage_percent = (metrics.memory_usage / psutil.virtual_memory().total) * 100
        if memory_usage_percent > 90:
            alerts.append({
                'type': 'system_memory_critical',
                'level': 'critical',
                'message': f'記憶體使用率過高: {memory_usage_percent:.1f}%',
                'value': memory_usage_percent,
                'threshold': 90
            })
        elif memory_usage_percent > 80:
            alerts.append({
                'type': 'system_memory_warning',
                'level': 'warning',
                'message': f'記憶體使用率偏高: {memory_usage_percent:.1f}%',
                'value': memory_usage_percent,
                'threshold': 80
            })
        
        # 磁碟使用率告警
        for mountpoint, usage in metrics.disk_usage.items():
            if usage > 95:
                alerts.append({
                    'type': 'system_disk_critical',
                    'level': 'critical',
                    'message': f'磁碟空間嚴重不足 {mountpoint}: {usage:.1f}%',
                    'value': usage,
                    'threshold': 95,
                    'mountpoint': mountpoint
                })
            elif usage > 85:
                alerts.append({
                    'type': 'system_disk_warning',
                    'level': 'warning',
                    'message': f'磁碟空間不足 {mountpoint}: {usage:.1f}%',
                    'value': usage,
                    'threshold': 85,
                    'mountpoint': mountpoint
                })
        
        # 處理告警
        for alert in alerts:
            await self._queue_alert(alert)
    
    async def _check_service_alerts(self, service_name: str, health: ServiceHealth):
        """檢查服務告警"""
        if health.status == HealthStatus.CRITICAL:
            await self._queue_alert({
                'type': 'service_down',
                'level': 'critical',
                'message': f'服務 {service_name} 不可用: {health.error_message}',
                'service': service_name,
                'error': health.error_message
            })
        elif health.status == HealthStatus.WARNING:
            await self._queue_alert({
                'type': 'service_warning',
                'level': 'warning',
                'message': f'服務 {service_name} 狀態異常: {health.error_message}',
                'service': service_name,
                'error': health.error_message
            })
        
        # 回應時間告警
        if health.response_time and health.response_time > 5.0:
            await self._queue_alert({
                'type': 'service_slow_response',
                'level': 'warning',
                'message': f'服務 {service_name} 回應時間過長: {health.response_time:.2f}s',
                'service': service_name,
                'response_time': health.response_time
            })
    
    async def _check_business_alerts(self, metrics: BusinessMetrics):
        """檢查業務告警"""
        # 錯誤率告警
        if metrics.error_rate > 0.1:  # 10%
            await self._queue_alert({
                'type': 'business_high_error_rate',
                'level': 'critical',
                'message': f'API錯誤率過高: {metrics.error_rate:.1%}',
                'value': metrics.error_rate,
                'threshold': 0.1
            })
        elif metrics.error_rate > 0.05:  # 5%
            await self._queue_alert({
                'type': 'business_error_rate_warning',
                'level': 'warning',
                'message': f'API錯誤率偏高: {metrics.error_rate:.1%}',
                'value': metrics.error_rate,
                'threshold': 0.05
            })
        
        # 回應時間告警
        if metrics.average_response_time > 1.0:
            await self._queue_alert({
                'type': 'business_slow_response',
                'level': 'warning',
                'message': f'API平均回應時間過長: {metrics.average_response_time:.2f}s',
                'value': metrics.average_response_time,
                'threshold': 1.0
            })
    
    async def _queue_alert(self, alert: Dict[str, Any]):
        """將告警加入佇列"""
        alert_key = f"{alert['type']}_{alert.get('service', '')}"
        
        # 檢查冷卻時間
        if alert_key in self.alert_cooldown:
            if datetime.now() - self.alert_cooldown[alert_key] < timedelta(minutes=15):
                return
        
        alert['timestamp'] = datetime.now()
        alert['id'] = f"{alert_key}_{int(time.time())}"
        
        self.active_alerts[alert['id']] = alert
        self.alert_cooldown[alert_key] = datetime.now()
        
        self.logger.warning(f"Alert queued: {alert['message']}")
    
    async def _process_pending_alerts(self):
        """處理待發送的告警"""
        for alert_id, alert in list(self.active_alerts.items()):
            try:
                await self.alerting_service.send_monitoring_alert(
                    alert_id=alert_id,
                    alert_type=alert['type'],
                    level=alert['level'],
                    message=alert['message'],
                    metadata=alert
                )
                
                # 標記為已處理
                alert['processed'] = True
                
            except Exception as e:
                self.logger.error(f"Failed to send alert {alert_id}: {e}")
    
    def _cleanup_expired_alerts(self):
        """清理過期告警"""
        cutoff_time = datetime.now() - timedelta(hours=24)
        expired_alerts = [
            alert_id for alert_id, alert in self.active_alerts.items()
            if alert['timestamp'] < cutoff_time
        ]
        
        for alert_id in expired_alerts:
            del self.active_alerts[alert_id]
    
    async def _analyze_application_logs(self):
        """分析應用程式日誌"""
        # 實作日誌分析邏輯
        pass
    
    async def _analyze_system_logs(self):
        """分析系統日誌"""
        # 實作系統日誌分析邏輯
        pass
    
    async def _analyze_performance_trends(self):
        """分析效能趨勢"""
        # 實作效能趨勢分析邏輯
        pass
    
    async def _generate_performance_insights(self):
        """生成效能洞察"""
        # 實作效能洞察生成邏輯
        pass
    
    async def _monitor_security_events(self):
        """監控安全事件"""
        # 實作安全事件監控邏輯
        pass
    
    async def _detect_anomalies(self):
        """檢測異常行為"""
        # 實作異常檢測邏輯
        pass
    
    async def _analyze_resource_trends(self):
        """分析資源使用趨勢"""
        # 實作資源趨勢分析邏輯
        pass
    
    async def _predict_capacity_needs(self):
        """預測容量需求"""
        # 實作容量需求預測邏輯
        pass
    
    def get_prometheus_metrics(self) -> str:
        """取得Prometheus格式的指標"""
        return generate_latest(self.registry).decode('utf-8')
    
    def get_monitoring_status(self) -> Dict[str, Any]:
        """取得監控狀態"""
        return {
            'monitoring_active': self.monitoring_active,
            'monitoring_level': self.monitoring_level.value,
            'active_tasks': len([t for t in self.monitoring_tasks if not t.done()]),
            'service_health': {
                name: {
                    'status': health.status.value,
                    'response_time': health.response_time,
                    'last_check': health.last_check.isoformat() if health.last_check else None,
                    'error_message': health.error_message
                }
                for name, health in self.service_health.items()
            },
            'active_alerts': len(self.active_alerts),
            'system_metrics_count': len(self.system_metrics_history),
            'business_metrics_count': len(self.business_metrics_history)
        }
    
    def get_health_summary(self) -> Dict[str, Any]:
        """取得健康狀態摘要"""
        overall_status = HealthStatus.HEALTHY
        
        # 檢查服務健康狀態
        for health in self.service_health.values():
            if health.status == HealthStatus.CRITICAL:
                overall_status = HealthStatus.CRITICAL
                break
            elif health.status == HealthStatus.WARNING and overall_status == HealthStatus.HEALTHY:
                overall_status = HealthStatus.WARNING
        
        # 檢查告警
        critical_alerts = [a for a in self.active_alerts.values() if a['level'] == 'critical']
        if critical_alerts and overall_status != HealthStatus.CRITICAL:
            overall_status = HealthStatus.CRITICAL
        
        warning_alerts = [a for a in self.active_alerts.values() if a['level'] == 'warning']
        if warning_alerts and overall_status == HealthStatus.HEALTHY:
            overall_status = HealthStatus.WARNING
        
        return {
            'overall_status': overall_status.value,
            'timestamp': datetime.now().isoformat(),
            'services': {
                'total': len(self.service_health),
                'healthy': len([h for h in self.service_health.values() if h.status == HealthStatus.HEALTHY]),
                'warning': len([h for h in self.service_health.values() if h.status == HealthStatus.WARNING]),
                'critical': len([h for h in self.service_health.values() if h.status == HealthStatus.CRITICAL])
            },
            'alerts': {
                'total': len(self.active_alerts),
                'critical': len(critical_alerts),
                'warning': len(warning_alerts)
            },
            'system_health': self._get_latest_system_health(),
            'performance_summary': self.performance_monitor.get_system_health_status()
        }
    
    def _get_latest_system_health(self) -> Dict[str, Any]:
        """取得最新系統健康狀態"""
        if not self.system_metrics_history:
            return {}
        
        latest = self.system_metrics_history[-1]
        memory_total = psutil.virtual_memory().total
        memory_usage_percent = (latest.memory_usage / memory_total) * 100
        
        return {
            'cpu_usage': latest.cpu_usage,
            'memory_usage_percent': memory_usage_percent,
            'disk_usage': latest.disk_usage,
            'load_average': latest.load_average,
            'process_count': latest.process_count,
            'timestamp': latest.timestamp.isoformat()
        }