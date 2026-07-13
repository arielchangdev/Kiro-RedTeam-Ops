"""
Monitoring API endpoints
監控API端點
"""
from fastapi import APIRouter, HTTPException, Depends, Response
from typing import Dict, Any, Optional, List
import logging
from datetime import datetime, timedelta

from src.core.monitoring.production_monitor import ProductionMonitor, MonitoringLevel
from src.core.monitoring.performance_monitor import PerformanceMonitor, MetricType
from src.services.security.auth_service import get_current_user
from src.core.interfaces.auth_models import User

router = APIRouter(prefix="/monitoring", tags=["monitoring"])
logger = logging.getLogger(__name__)

# 全域監控實例 (在實際應用中應該通過依賴注入)
production_monitor: Optional[ProductionMonitor] = None
performance_monitor: Optional[PerformanceMonitor] = None


def get_production_monitor() -> ProductionMonitor:
    """取得生產監控實例"""
    global production_monitor
    if production_monitor is None:
        production_monitor = ProductionMonitor(monitoring_level=MonitoringLevel.COMPREHENSIVE)
    return production_monitor


def get_performance_monitor() -> PerformanceMonitor:
    """取得效能監控實例"""
    global performance_monitor
    if performance_monitor is None:
        performance_monitor = PerformanceMonitor()
    return performance_monitor


@router.get("/health")
async def get_system_health():
    """取得系統健康狀態"""
    try:
        monitor = get_production_monitor()
        return monitor.get_health_summary()
    except Exception as e:
        logger.error(f"Error getting system health: {e}")
        raise HTTPException(status_code=500, detail="無法取得系統健康狀態")


@router.get("/status")
async def get_monitoring_status(current_user: User = Depends(get_current_user)):
    """取得監控狀態 (需要認證)"""
    try:
        monitor = get_production_monitor()
        return monitor.get_monitoring_status()
    except Exception as e:
        logger.error(f"Error getting monitoring status: {e}")
        raise HTTPException(status_code=500, detail="無法取得監控狀態")


@router.get("/metrics")
async def get_prometheus_metrics():
    """取得Prometheus格式的指標"""
    try:
        monitor = get_production_monitor()
        metrics = monitor.get_prometheus_metrics()
        return Response(content=metrics, media_type="text/plain")
    except Exception as e:
        logger.error(f"Error getting Prometheus metrics: {e}")
        raise HTTPException(status_code=500, detail="無法取得指標資料")


@router.get("/performance")
async def get_performance_summary(
    duration_minutes: int = 60,
    current_user: User = Depends(get_current_user)
):
    """取得效能摘要"""
    try:
        monitor = get_performance_monitor()
        
        summary = {}
        for metric_type in MetricType:
            summary[metric_type.value] = monitor.get_metrics_summary(
                metric_type, duration_minutes
            )
        
        return {
            'duration_minutes': duration_minutes,
            'timestamp': datetime.now().isoformat(),
            'metrics': summary,
            'system_health': monitor.get_system_health_status()
        }
    except Exception as e:
        logger.error(f"Error getting performance summary: {e}")
        raise HTTPException(status_code=500, detail="無法取得效能摘要")


@router.get("/performance/report")
async def get_performance_report(
    duration_hours: int = 24,
    current_user: User = Depends(get_current_user)
):
    """取得效能報告"""
    try:
        monitor = get_performance_monitor()
        return monitor.get_performance_report(duration_hours)
    except Exception as e:
        logger.error(f"Error getting performance report: {e}")
        raise HTTPException(status_code=500, detail="無法取得效能報告")


@router.get("/alerts")
async def get_active_alerts(current_user: User = Depends(get_current_user)):
    """取得活躍告警"""
    try:
        prod_monitor = get_production_monitor()
        perf_monitor = get_performance_monitor()
        
        return {
            'timestamp': datetime.now().isoformat(),
            'production_alerts': list(prod_monitor.active_alerts.values()),
            'performance_alerts': list(perf_monitor.active_alerts.values()),
            'total_alerts': len(prod_monitor.active_alerts) + len(perf_monitor.active_alerts)
        }
    except Exception as e:
        logger.error(f"Error getting active alerts: {e}")
        raise HTTPException(status_code=500, detail="無法取得告警資訊")


@router.post("/alerts/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    current_user: User = Depends(get_current_user)
):
    """確認告警"""
    try:
        prod_monitor = get_production_monitor()
        perf_monitor = get_performance_monitor()
        
        # 在生產監控中尋找告警
        if alert_id in prod_monitor.active_alerts:
            prod_monitor.active_alerts[alert_id]['acknowledged'] = True
            prod_monitor.active_alerts[alert_id]['acknowledged_by'] = current_user.username
            prod_monitor.active_alerts[alert_id]['acknowledged_at'] = datetime.now().isoformat()
            return {"message": "告警已確認", "alert_id": alert_id}
        
        # 在效能監控中尋找告警
        if alert_id in perf_monitor.active_alerts:
            perf_monitor.active_alerts[alert_id].metadata['acknowledged'] = True
            perf_monitor.active_alerts[alert_id].metadata['acknowledged_by'] = current_user.username
            perf_monitor.active_alerts[alert_id].metadata['acknowledged_at'] = datetime.now().isoformat()
            return {"message": "告警已確認", "alert_id": alert_id}
        
        raise HTTPException(status_code=404, detail="找不到指定的告警")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error acknowledging alert {alert_id}: {e}")
        raise HTTPException(status_code=500, detail="無法確認告警")


@router.delete("/alerts/{alert_id}")
async def dismiss_alert(
    alert_id: str,
    current_user: User = Depends(get_current_user)
):
    """解除告警"""
    try:
        prod_monitor = get_production_monitor()
        perf_monitor = get_performance_monitor()
        
        # 在生產監控中尋找並刪除告警
        if alert_id in prod_monitor.active_alerts:
            del prod_monitor.active_alerts[alert_id]
            return {"message": "告警已解除", "alert_id": alert_id}
        
        # 在效能監控中尋找並刪除告警
        if alert_id in perf_monitor.active_alerts:
            del perf_monitor.active_alerts[alert_id]
            return {"message": "告警已解除", "alert_id": alert_id}
        
        raise HTTPException(status_code=404, detail="找不到指定的告警")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error dismissing alert {alert_id}: {e}")
        raise HTTPException(status_code=500, detail="無法解除告警")


@router.post("/alerts/webhook")
async def alertmanager_webhook(alert_data: Dict[str, Any]):
    """Alertmanager Webhook端點"""
    try:
        logger.info(f"Received alert from Alertmanager: {alert_data}")
        
        # 處理來自Alertmanager的告警
        alerts = alert_data.get('alerts', [])
        
        for alert in alerts:
            alert_name = alert.get('labels', {}).get('alertname', 'Unknown')
            status = alert.get('status', 'unknown')
            
            logger.info(f"Processing alert: {alert_name}, status: {status}")
            
            # 這裡可以添加自定義的告警處理邏輯
            # 例如：發送到Slack、更新資料庫等
        
        return {"message": "告警已處理", "processed_alerts": len(alerts)}
        
    except Exception as e:
        logger.error(f"Error processing Alertmanager webhook: {e}")
        raise HTTPException(status_code=500, detail="無法處理告警")


@router.get("/services")
async def get_service_health(current_user: User = Depends(get_current_user)):
    """取得服務健康狀態"""
    try:
        monitor = get_production_monitor()
        
        return {
            'timestamp': datetime.now().isoformat(),
            'services': {
                name: {
                    'status': health.status.value,
                    'response_time': health.response_time,
                    'last_check': health.last_check.isoformat() if health.last_check else None,
                    'error_message': health.error_message
                }
                for name, health in monitor.service_health.items()
            }
        }
    except Exception as e:
        logger.error(f"Error getting service health: {e}")
        raise HTTPException(status_code=500, detail="無法取得服務健康狀態")


@router.get("/system")
async def get_system_metrics(
    duration_minutes: int = 60,
    current_user: User = Depends(get_current_user)
):
    """取得系統指標"""
    try:
        monitor = get_production_monitor()
        
        # 取得指定時間範圍內的系統指標
        cutoff_time = datetime.now() - timedelta(minutes=duration_minutes)
        recent_metrics = [
            {
                'timestamp': m.timestamp.isoformat(),
                'cpu_usage': m.cpu_usage,
                'memory_usage': m.memory_usage,
                'disk_usage': m.disk_usage,
                'network_io': m.network_io,
                'load_average': m.load_average,
                'process_count': m.process_count,
                'open_files': m.open_files
            }
            for m in monitor.system_metrics_history
            if m.timestamp > cutoff_time
        ]
        
        return {
            'duration_minutes': duration_minutes,
            'metrics_count': len(recent_metrics),
            'metrics': recent_metrics
        }
    except Exception as e:
        logger.error(f"Error getting system metrics: {e}")
        raise HTTPException(status_code=500, detail="無法取得系統指標")


@router.post("/start")
async def start_monitoring(
    interval_seconds: int = 30,
    current_user: User = Depends(get_current_user)
):
    """啟動監控"""
    try:
        monitor = get_production_monitor()
        
        if monitor.monitoring_active:
            return {"message": "監控已在運行中"}
        
        await monitor.start_monitoring(interval_seconds)
        
        return {
            "message": "監控已啟動",
            "interval_seconds": interval_seconds,
            "monitoring_level": monitor.monitoring_level.value
        }
    except Exception as e:
        logger.error(f"Error starting monitoring: {e}")
        raise HTTPException(status_code=500, detail="無法啟動監控")


@router.post("/stop")
async def stop_monitoring(current_user: User = Depends(get_current_user)):
    """停止監控"""
    try:
        monitor = get_production_monitor()
        
        if not monitor.monitoring_active:
            return {"message": "監控未在運行"}
        
        await monitor.stop_monitoring()
        
        return {"message": "監控已停止"}
    except Exception as e:
        logger.error(f"Error stopping monitoring: {e}")
        raise HTTPException(status_code=500, detail="無法停止監控")


@router.get("/dashboard")
async def get_dashboard_data(current_user: User = Depends(get_current_user)):
    """取得儀表板資料"""
    try:
        prod_monitor = get_production_monitor()
        perf_monitor = get_performance_monitor()
        
        # 取得各種監控資料
        health_summary = prod_monitor.get_health_summary()
        performance_summary = perf_monitor.get_system_health_status()
        
        # 取得最近的系統指標
        latest_system_metrics = None
        if prod_monitor.system_metrics_history:
            latest = prod_monitor.system_metrics_history[-1]
            latest_system_metrics = {
                'timestamp': latest.timestamp.isoformat(),
                'cpu_usage': latest.cpu_usage,
                'memory_usage': latest.memory_usage,
                'disk_usage': latest.disk_usage,
                'load_average': latest.load_average
            }
        
        return {
            'timestamp': datetime.now().isoformat(),
            'health_summary': health_summary,
            'performance_summary': performance_summary,
            'latest_system_metrics': latest_system_metrics,
            'monitoring_status': prod_monitor.get_monitoring_status(),
            'active_alerts_count': len(prod_monitor.active_alerts) + len(perf_monitor.active_alerts)
        }
    except Exception as e:
        logger.error(f"Error getting dashboard data: {e}")
        raise HTTPException(status_code=500, detail="無法取得儀表板資料")