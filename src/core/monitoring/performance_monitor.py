"""
Performance monitoring system
效能監控系統
"""
import asyncio
import time
import psutil
import statistics
from typing import Dict, List, Any, Optional, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
import logging

from src.core.security.security_alerting import SecurityAlertingService


class MetricType(Enum):
    """效能指標類型"""
    RESPONSE_TIME = "response_time"
    MEMORY_USAGE = "memory_usage"
    CPU_USAGE = "cpu_usage"
    DATABASE_OPERATION = "database_operation"
    THROUGHPUT = "throughput"
    ERROR_RATE = "error_rate"
    CONCURRENT_USERS = "concurrent_users"


class AlertLevel(Enum):
    """告警等級"""
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class PerformanceMetric:
    """效能指標"""
    metric_type: MetricType
    value: float
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PerformanceThreshold:
    """效能閾值"""
    metric_type: MetricType
    warning_threshold: float
    critical_threshold: float
    duration_seconds: int = 60  # 持續時間


@dataclass
class PerformanceAlert:
    """效能告警"""
    alert_id: str
    metric_type: MetricType
    level: AlertLevel
    current_value: float
    threshold_value: float
    message: str
    timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)


class PerformanceMonitor:
    """效能監控器"""
    
    def __init__(self, alerting_service: Optional[SecurityAlertingService] = None):
        self.alerting_service = alerting_service or SecurityAlertingService()
        self.metrics: Dict[MetricType, List[PerformanceMetric]] = {
            metric_type: [] for metric_type in MetricType
        }
        self.thresholds: Dict[MetricType, PerformanceThreshold] = {}
        self.active_alerts: Dict[str, PerformanceAlert] = {}
        self.monitoring_active = False
        self.monitoring_task: Optional[asyncio.Task] = None
        self.logger = logging.getLogger(__name__)
        
        # 設定預設閾值
        self._setup_default_thresholds()
    
    def _setup_default_thresholds(self):
        """設定預設效能閾值"""
        self.thresholds = {
            MetricType.RESPONSE_TIME: PerformanceThreshold(
                MetricType.RESPONSE_TIME,
                warning_threshold=0.2,  # 200ms
                critical_threshold=0.5   # 500ms
            ),
            MetricType.MEMORY_USAGE: PerformanceThreshold(
                MetricType.MEMORY_USAGE,
                warning_threshold=512,   # 512MB
                critical_threshold=1024  # 1GB
            ),
            MetricType.CPU_USAGE: PerformanceThreshold(
                MetricType.CPU_USAGE,
                warning_threshold=70,    # 70%
                critical_threshold=90    # 90%
            ),
            MetricType.DATABASE_OPERATION: PerformanceThreshold(
                MetricType.DATABASE_OPERATION,
                warning_threshold=0.1,   # 100ms
                critical_threshold=0.5   # 500ms
            ),
            MetricType.ERROR_RATE: PerformanceThreshold(
                MetricType.ERROR_RATE,
                warning_threshold=0.05,  # 5%
                critical_threshold=0.1   # 10%
            ),
            MetricType.THROUGHPUT: PerformanceThreshold(
                MetricType.THROUGHPUT,
                warning_threshold=10,    # 10 ops/sec (minimum)
                critical_threshold=5     # 5 ops/sec (minimum)
            )
        }
    
    def record_metric(self, metric_type: MetricType, value: float, metadata: Optional[Dict[str, Any]] = None):
        """記錄效能指標"""
        metric = PerformanceMetric(
            metric_type=metric_type,
            value=value,
            timestamp=datetime.now(),
            metadata=metadata or {}
        )
        
        self.metrics[metric_type].append(metric)
        
        # 保持最近1小時的資料
        cutoff_time = datetime.now() - timedelta(hours=1)
        self.metrics[metric_type] = [
            m for m in self.metrics[metric_type] 
            if m.timestamp > cutoff_time
        ]
        
        # 檢查閾值
        self._check_thresholds(metric_type, value, metadata or {})
    
    def _check_thresholds(self, metric_type: MetricType, value: float, metadata: Dict[str, Any]):
        """檢查效能閾值"""
        if metric_type not in self.thresholds:
            return
        
        threshold = self.thresholds[metric_type]
        alert_level = None
        threshold_value = None
        
        # 對於吞吐量，低於閾值是問題
        if metric_type == MetricType.THROUGHPUT:
            if value < threshold.critical_threshold:
                alert_level = AlertLevel.CRITICAL
                threshold_value = threshold.critical_threshold
            elif value < threshold.warning_threshold:
                alert_level = AlertLevel.WARNING
                threshold_value = threshold.warning_threshold
        else:
            # 對於其他指標，高於閾值是問題
            if value > threshold.critical_threshold:
                alert_level = AlertLevel.CRITICAL
                threshold_value = threshold.critical_threshold
            elif value > threshold.warning_threshold:
                alert_level = AlertLevel.WARNING
                threshold_value = threshold.warning_threshold
        
        if alert_level:
            self._trigger_alert(metric_type, alert_level, value, threshold_value, metadata)
    
    def _trigger_alert(self, metric_type: MetricType, level: AlertLevel, 
                      current_value: float, threshold_value: float, metadata: Dict[str, Any]):
        """觸發效能告警"""
        alert_id = f"{metric_type.value}_{level.value}_{int(time.time())}"
        
        alert = PerformanceAlert(
            alert_id=alert_id,
            metric_type=metric_type,
            level=level,
            current_value=current_value,
            threshold_value=threshold_value,
            message=self._generate_alert_message(metric_type, level, current_value, threshold_value),
            timestamp=datetime.now(),
            metadata=metadata
        )
        
        self.active_alerts[alert_id] = alert
        
        # 發送告警
        asyncio.create_task(self._send_alert(alert))
        
        self.logger.warning(f"Performance alert triggered: {alert.message}")
    
    def _generate_alert_message(self, metric_type: MetricType, level: AlertLevel, 
                               current_value: float, threshold_value: float) -> str:
        """生成告警訊息"""
        metric_name = {
            MetricType.RESPONSE_TIME: "回應時間",
            MetricType.MEMORY_USAGE: "記憶體使用量",
            MetricType.CPU_USAGE: "CPU使用率",
            MetricType.DATABASE_OPERATION: "資料庫操作時間",
            MetricType.ERROR_RATE: "錯誤率",
            MetricType.THROUGHPUT: "系統吞吐量",
            MetricType.CONCURRENT_USERS: "並發使用者數"
        }.get(metric_type, metric_type.value)
        
        level_name = {
            AlertLevel.WARNING: "警告",
            AlertLevel.CRITICAL: "嚴重"
        }.get(level, level.value)
        
        if metric_type == MetricType.THROUGHPUT:
            return f"{level_name}: {metric_name} {current_value:.2f} 低於閾值 {threshold_value:.2f}"
        else:
            return f"{level_name}: {metric_name} {current_value:.2f} 超過閾值 {threshold_value:.2f}"
    
    async def _send_alert(self, alert: PerformanceAlert):
        """發送告警"""
        try:
            await self.alerting_service.send_performance_alert(
                alert_id=alert.alert_id,
                message=alert.message,
                level=alert.level.value,
                metric_type=alert.metric_type.value,
                current_value=alert.current_value,
                threshold_value=alert.threshold_value,
                metadata=alert.metadata
            )
        except Exception as e:
            self.logger.error(f"Failed to send performance alert: {e}")
    
    def get_metrics_summary(self, metric_type: MetricType, 
                           duration_minutes: int = 60) -> Dict[str, Any]:
        """取得效能指標摘要"""
        cutoff_time = datetime.now() - timedelta(minutes=duration_minutes)
        recent_metrics = [
            m for m in self.metrics[metric_type] 
            if m.timestamp > cutoff_time
        ]
        
        if not recent_metrics:
            return {
                'metric_type': metric_type.value,
                'count': 0,
                'duration_minutes': duration_minutes
            }
        
        values = [m.value for m in recent_metrics]
        
        return {
            'metric_type': metric_type.value,
            'count': len(values),
            'duration_minutes': duration_minutes,
            'average': statistics.mean(values),
            'median': statistics.median(values),
            'min': min(values),
            'max': max(values),
            'std_dev': statistics.stdev(values) if len(values) > 1 else 0,
            'latest_value': values[-1],
            'latest_timestamp': recent_metrics[-1].timestamp.isoformat()
        }
    
    def get_system_health_status(self) -> Dict[str, Any]:
        """取得系統健康狀態"""
        health_status = {
            'overall_status': 'healthy',
            'timestamp': datetime.now().isoformat(),
            'active_alerts': len(self.active_alerts),
            'metrics_summary': {}
        }
        
        # 檢查各項指標
        critical_alerts = [a for a in self.active_alerts.values() if a.level == AlertLevel.CRITICAL]
        warning_alerts = [a for a in self.active_alerts.values() if a.level == AlertLevel.WARNING]
        
        if critical_alerts:
            health_status['overall_status'] = 'critical'
        elif warning_alerts:
            health_status['overall_status'] = 'warning'
        
        # 添加各指標摘要
        for metric_type in MetricType:
            health_status['metrics_summary'][metric_type.value] = self.get_metrics_summary(metric_type, 15)
        
        health_status['alerts'] = {
            'critical': len(critical_alerts),
            'warning': len(warning_alerts),
            'recent_alerts': [
                {
                    'alert_id': alert.alert_id,
                    'level': alert.level.value,
                    'message': alert.message,
                    'timestamp': alert.timestamp.isoformat()
                }
                for alert in sorted(self.active_alerts.values(), 
                                  key=lambda x: x.timestamp, reverse=True)[:5]
            ]
        }
        
        return health_status
    
    async def start_monitoring(self, interval_seconds: int = 30):
        """開始效能監控"""
        if self.monitoring_active:
            return
        
        self.monitoring_active = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop(interval_seconds))
        self.logger.info("Performance monitoring started")
    
    async def stop_monitoring(self):
        """停止效能監控"""
        self.monitoring_active = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
            try:
                await self.monitoring_task
            except asyncio.CancelledError:
                pass
        self.logger.info("Performance monitoring stopped")
    
    async def _monitoring_loop(self, interval_seconds: int):
        """監控循環"""
        while self.monitoring_active:
            try:
                # 收集系統指標
                await self._collect_system_metrics()
                
                # 清理過期告警
                self._cleanup_expired_alerts()
                
                await asyncio.sleep(interval_seconds)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(interval_seconds)
    
    async def _collect_system_metrics(self):
        """收集系統指標"""
        try:
            # CPU使用率
            cpu_percent = psutil.cpu_percent(interval=1)
            self.record_metric(MetricType.CPU_USAGE, cpu_percent)
            
            # 記憶體使用量
            memory_info = psutil.virtual_memory()
            memory_mb = memory_info.used / 1024 / 1024
            self.record_metric(MetricType.MEMORY_USAGE, memory_mb)
            
            # 進程特定指標
            process = psutil.Process()
            process_memory = process.memory_info().rss / 1024 / 1024
            self.record_metric(MetricType.MEMORY_USAGE, process_memory, {'source': 'process'})
            
        except Exception as e:
            self.logger.error(f"Error collecting system metrics: {e}")
    
    def _cleanup_expired_alerts(self):
        """清理過期告警"""
        cutoff_time = datetime.now() - timedelta(hours=24)
        expired_alerts = [
            alert_id for alert_id, alert in self.active_alerts.items()
            if alert.timestamp < cutoff_time
        ]
        
        for alert_id in expired_alerts:
            del self.active_alerts[alert_id]
    
    def set_threshold(self, metric_type: MetricType, warning_threshold: float, 
                     critical_threshold: float, duration_seconds: int = 60):
        """設定效能閾值"""
        self.thresholds[metric_type] = PerformanceThreshold(
            metric_type=metric_type,
            warning_threshold=warning_threshold,
            critical_threshold=critical_threshold,
            duration_seconds=duration_seconds
        )
    
    def clear_alerts(self, metric_type: Optional[MetricType] = None):
        """清除告警"""
        if metric_type:
            # 清除特定類型的告警
            alerts_to_remove = [
                alert_id for alert_id, alert in self.active_alerts.items()
                if alert.metric_type == metric_type
            ]
            for alert_id in alerts_to_remove:
                del self.active_alerts[alert_id]
        else:
            # 清除所有告警
            self.active_alerts.clear()
    
    def get_performance_report(self, duration_hours: int = 24) -> Dict[str, Any]:
        """取得效能報告"""
        report = {
            'report_timestamp': datetime.now().isoformat(),
            'duration_hours': duration_hours,
            'system_health': self.get_system_health_status(),
            'metrics_analysis': {},
            'recommendations': []
        }
        
        # 分析各項指標
        for metric_type in MetricType:
            summary = self.get_metrics_summary(metric_type, duration_hours * 60)
            report['metrics_analysis'][metric_type.value] = summary
            
            # 生成建議
            if summary['count'] > 0:
                recommendations = self._generate_recommendations(metric_type, summary)
                if recommendations:
                    report['recommendations'].extend(recommendations)
        
        return report
    
    def _generate_recommendations(self, metric_type: MetricType, 
                                 summary: Dict[str, Any]) -> List[str]:
        """生成效能建議"""
        recommendations = []
        
        if metric_type == MetricType.RESPONSE_TIME and summary['average'] > 0.2:
            recommendations.append("考慮優化API回應時間，目前平均回應時間過高")
        
        if metric_type == MetricType.MEMORY_USAGE and summary['max'] > 1024:
            recommendations.append("記憶體使用量過高，建議檢查記憶體洩漏或優化記憶體使用")
        
        if metric_type == MetricType.CPU_USAGE and summary['average'] > 70:
            recommendations.append("CPU使用率持續偏高，建議檢查系統負載或優化演算法")
        
        if metric_type == MetricType.ERROR_RATE and summary['average'] > 0.05:
            recommendations.append("錯誤率過高，建議檢查系統穩定性和錯誤處理機制")
        
        if metric_type == MetricType.THROUGHPUT and summary['average'] < 10:
            recommendations.append("系統吞吐量偏低，建議檢查效能瓶頸和系統配置")
        
        return recommendations