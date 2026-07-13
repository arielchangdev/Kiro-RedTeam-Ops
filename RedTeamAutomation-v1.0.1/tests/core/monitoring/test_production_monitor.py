"""
Tests for production monitoring system
生產環境監控系統測試
"""
import pytest
import asyncio
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, AsyncMock

from src.core.monitoring.production_monitor import (
    ProductionMonitor, MonitoringLevel, HealthStatus, SystemMetrics, BusinessMetrics
)
from src.core.monitoring.performance_monitor import PerformanceMonitor
from src.core.security.security_alerting import SecurityAlerting


@pytest.fixture
def mock_alerting_service():
    """模擬告警服務"""
    mock_service = Mock(spec=SecurityAlerting)
    mock_service.send_monitoring_alert = AsyncMock()
    return mock_service


@pytest.fixture
def mock_performance_monitor():
    """模擬效能監控器"""
    mock_monitor = Mock(spec=PerformanceMonitor)
    mock_monitor.start_monitoring = AsyncMock()
    mock_monitor.stop_monitoring = AsyncMock()
    mock_monitor.get_system_health_status = Mock(return_value={
        'overall_status': 'healthy',
        'active_alerts': 0
    })
    return mock_monitor


@pytest.fixture
def production_monitor(mock_performance_monitor, mock_alerting_service):
    """建立生產監控器實例"""
    return ProductionMonitor(
        performance_monitor=mock_performance_monitor,
        alerting_service=mock_alerting_service,
        monitoring_level=MonitoringLevel.STANDARD
    )


class TestProductionMonitor:
    """生產監控器測試"""
    
    def test_initialization(self, production_monitor):
        """測試初始化"""
        assert production_monitor.monitoring_level == MonitoringLevel.STANDARD
        assert not production_monitor.monitoring_active
        assert len(production_monitor.service_endpoints) > 0
        assert len(production_monitor.monitoring_tasks) == 0
    
    @pytest.mark.asyncio
    async def test_start_stop_monitoring(self, production_monitor):
        """測試啟動和停止監控"""
        # 測試啟動監控
        await production_monitor.start_monitoring(interval_seconds=1)
        assert production_monitor.monitoring_active
        assert len(production_monitor.monitoring_tasks) > 0
        
        # 等待一小段時間讓監控任務運行
        await asyncio.sleep(0.1)
        
        # 測試停止監控
        await production_monitor.stop_monitoring()
        assert not production_monitor.monitoring_active
    
    @patch('psutil.cpu_percent')
    @patch('psutil.virtual_memory')
    @patch('psutil.disk_partitions')
    @patch('psutil.disk_usage')
    @patch('psutil.net_io_counters')
    @patch('psutil.getloadavg')
    @patch('psutil.pids')
    @patch('psutil.Process')
    @pytest.mark.asyncio
    async def test_collect_system_metrics(self, mock_process, mock_pids, mock_loadavg,
                                         mock_net_io, mock_disk_usage, mock_disk_partitions,
                                         mock_virtual_memory, mock_cpu_percent, production_monitor):
        """測試系統指標收集"""
        # 設定模擬資料
        mock_cpu_percent.return_value = 50.0
        
        mock_memory = Mock()
        mock_memory.used = 1024 * 1024 * 1024  # 1GB
        mock_virtual_memory.return_value = mock_memory
        
        mock_partition = Mock()
        mock_partition.mountpoint = '/'
        mock_disk_partitions.return_value = [mock_partition]
        
        mock_usage = Mock()
        mock_usage.used = 50 * 1024 * 1024 * 1024  # 50GB
        mock_usage.total = 100 * 1024 * 1024 * 1024  # 100GB
        mock_disk_usage.return_value = mock_usage
        
        mock_net = Mock()
        mock_net.bytes_sent = 1000
        mock_net.bytes_recv = 2000
        mock_net.packets_sent = 10
        mock_net.packets_recv = 20
        mock_net_io.return_value = mock_net
        
        mock_loadavg.return_value = [1.0, 1.5, 2.0]
        mock_pids.return_value = [1, 2, 3, 4, 5]
        
        mock_proc = Mock()
        mock_proc.open_files.return_value = []
        mock_process.return_value = mock_proc
        
        # 收集指標
        metrics = await production_monitor._collect_system_metrics()
        
        # 驗證結果
        assert isinstance(metrics, SystemMetrics)
        assert metrics.cpu_usage == 50.0
        assert metrics.memory_usage == 1024 * 1024 * 1024
        assert '/' in metrics.disk_usage
        assert metrics.disk_usage['/'] == 50.0
        assert metrics.load_average == [1.0, 1.5, 2.0]
        assert metrics.process_count == 5
    
    @pytest.mark.asyncio
    async def test_check_service_health_http_success(self, production_monitor):
        """測試HTTP服務健康檢查 - 成功"""
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = Mock()
            mock_response.status = 200
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            mock_session_instance = Mock()
            mock_session_instance.get.return_value = mock_response
            mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
            mock_session_instance.__aexit__ = AsyncMock(return_value=None)
            mock_session.return_value = mock_session_instance
            
            health = await production_monitor._check_service_health('test-service', 'http://test:8000/health')
            
            assert health.service_name == 'test-service'
            assert health.status == HealthStatus.HEALTHY
            assert health.response_time is not None
            assert health.error_message is None
    
    @pytest.mark.asyncio
    async def test_check_service_health_http_error(self, production_monitor):
        """測試HTTP服務健康檢查 - 錯誤"""
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = Mock()
            mock_response.status = 500
            mock_response.__aenter__ = AsyncMock(return_value=mock_response)
            mock_response.__aexit__ = AsyncMock(return_value=None)
            
            mock_session_instance = Mock()
            mock_session_instance.get.return_value = mock_response
            mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
            mock_session_instance.__aexit__ = AsyncMock(return_value=None)
            mock_session.return_value = mock_session_instance
            
            health = await production_monitor._check_service_health('test-service', 'http://test:8000/health')
            
            assert health.service_name == 'test-service'
            assert health.status == HealthStatus.WARNING
            assert health.error_message == 'HTTP 500'
    
    @pytest.mark.asyncio
    async def test_check_service_health_connection_error(self, production_monitor):
        """測試服務健康檢查 - 連接錯誤"""
        with patch('aiohttp.ClientSession') as mock_session:
            mock_session_instance = Mock()
            mock_session_instance.get.side_effect = Exception('Connection refused')
            mock_session_instance.__aenter__ = AsyncMock(return_value=mock_session_instance)
            mock_session_instance.__aexit__ = AsyncMock(return_value=None)
            mock_session.return_value = mock_session_instance
            
            health = await production_monitor._check_service_health('test-service', 'http://test:8000/health')
            
            assert health.service_name == 'test-service'
            assert health.status == HealthStatus.CRITICAL
            assert 'Connection refused' in health.error_message
    
    @pytest.mark.asyncio
    async def test_system_alerts_cpu_critical(self, production_monitor):
        """測試系統告警 - CPU嚴重"""
        metrics = SystemMetrics(
            timestamp=datetime.now(),
            cpu_usage=95.0,  # 超過90%閾值
            memory_usage=1024 * 1024 * 1024,
            disk_usage={'/': 50.0},
            network_io={'bytes_sent': 1000, 'bytes_recv': 2000},
            load_average=[1.0, 1.5, 2.0],
            process_count=100,
            open_files=50
        )
        
        await production_monitor._check_system_alerts(metrics)
        
        # 檢查是否產生告警
        assert len(production_monitor.active_alerts) > 0
        
        # 檢查告警內容
        cpu_alerts = [alert for alert in production_monitor.active_alerts.values() 
                     if alert['type'] == 'system_cpu_critical']
        assert len(cpu_alerts) == 1
        assert cpu_alerts[0]['level'] == 'critical'
        assert cpu_alerts[0]['value'] == 95.0
    
    @pytest.mark.asyncio
    async def test_system_alerts_memory_warning(self, production_monitor):
        """測試系統告警 - 記憶體警告"""
        with patch('psutil.virtual_memory') as mock_memory:
            mock_memory.return_value.total = 1024 * 1024 * 1024  # 1GB
            
            metrics = SystemMetrics(
                timestamp=datetime.now(),
                cpu_usage=50.0,
                memory_usage=int(0.85 * 1024 * 1024 * 1024),  # 85%使用率
                disk_usage={'/': 50.0},
                network_io={'bytes_sent': 1000, 'bytes_recv': 2000},
                load_average=[1.0, 1.5, 2.0],
                process_count=100,
                open_files=50
            )
            
            await production_monitor._check_system_alerts(metrics)
            
            # 檢查是否產生告警
            memory_alerts = [alert for alert in production_monitor.active_alerts.values() 
                           if alert['type'] == 'system_memory_warning']
            assert len(memory_alerts) == 1
            assert memory_alerts[0]['level'] == 'warning'
    
    @pytest.mark.asyncio
    async def test_system_alerts_disk_critical(self, production_monitor):
        """測試系統告警 - 磁碟嚴重不足"""
        metrics = SystemMetrics(
            timestamp=datetime.now(),
            cpu_usage=50.0,
            memory_usage=1024 * 1024 * 1024,
            disk_usage={'/': 96.0},  # 超過95%閾值
            network_io={'bytes_sent': 1000, 'bytes_recv': 2000},
            load_average=[1.0, 1.5, 2.0],
            process_count=100,
            open_files=50
        )
        
        await production_monitor._check_system_alerts(metrics)
        
        # 檢查是否產生告警
        disk_alerts = [alert for alert in production_monitor.active_alerts.values() 
                      if alert['type'] == 'system_disk_critical']
        assert len(disk_alerts) == 1
        assert disk_alerts[0]['level'] == 'critical'
        assert disk_alerts[0]['mountpoint'] == '/'
    
    @pytest.mark.asyncio
    async def test_service_alerts_down(self, production_monitor):
        """測試服務告警 - 服務停止"""
        from src.core.monitoring.production_monitor import ServiceHealth
        
        health = ServiceHealth(
            service_name='test-service',
            status=HealthStatus.CRITICAL,
            error_message='Connection refused'
        )
        
        await production_monitor._check_service_alerts('test-service', health)
        
        # 檢查是否產生告警
        service_alerts = [alert for alert in production_monitor.active_alerts.values() 
                         if alert['type'] == 'service_down']
        assert len(service_alerts) == 1
        assert service_alerts[0]['level'] == 'critical'
        assert service_alerts[0]['service'] == 'test-service'
    
    @pytest.mark.asyncio
    async def test_service_alerts_slow_response(self, production_monitor):
        """測試服務告警 - 回應時間過長"""
        from src.core.monitoring.production_monitor import ServiceHealth
        
        health = ServiceHealth(
            service_name='test-service',
            status=HealthStatus.HEALTHY,
            response_time=6.0  # 超過5秒閾值
        )
        
        await production_monitor._check_service_alerts('test-service', health)
        
        # 檢查是否產生告警
        slow_alerts = [alert for alert in production_monitor.active_alerts.values() 
                      if alert['type'] == 'service_slow_response']
        assert len(slow_alerts) == 1
        assert slow_alerts[0]['level'] == 'warning'
        assert slow_alerts[0]['response_time'] == 6.0
    
    @pytest.mark.asyncio
    async def test_business_alerts_high_error_rate(self, production_monitor):
        """測試業務告警 - 錯誤率過高"""
        metrics = BusinessMetrics(
            timestamp=datetime.now(),
            active_exercises=5,
            completed_exercises=100,
            failed_exercises=10,
            total_users=50,
            active_sessions=10,
            api_requests_per_minute=100.0,
            average_response_time=0.2,
            error_rate=0.12  # 12%錯誤率
        )
        
        await production_monitor._check_business_alerts(metrics)
        
        # 檢查是否產生告警
        error_alerts = [alert for alert in production_monitor.active_alerts.values() 
                       if alert['type'] == 'business_high_error_rate']
        assert len(error_alerts) == 1
        assert error_alerts[0]['level'] == 'critical'
        assert error_alerts[0]['value'] == 0.12
    
    @pytest.mark.asyncio
    async def test_alert_cooldown(self, production_monitor):
        """測試告警冷卻機制"""
        # 第一次觸發告警
        alert1 = {
            'type': 'test_alert',
            'level': 'warning',
            'message': 'Test alert'
        }
        await production_monitor._queue_alert(alert1)
        
        # 立即再次觸發相同告警
        alert2 = {
            'type': 'test_alert',
            'level': 'warning',
            'message': 'Test alert again'
        }
        await production_monitor._queue_alert(alert2)
        
        # 應該只有一個告警（因為冷卻機制）
        test_alerts = [alert for alert in production_monitor.active_alerts.values() 
                      if alert['type'] == 'test_alert']
        assert len(test_alerts) == 1
    
    def test_get_monitoring_status(self, production_monitor):
        """測試取得監控狀態"""
        status = production_monitor.get_monitoring_status()
        
        assert 'monitoring_active' in status
        assert 'monitoring_level' in status
        assert 'active_tasks' in status
        assert 'service_health' in status
        assert 'active_alerts' in status
        assert status['monitoring_level'] == MonitoringLevel.STANDARD.value
    
    def test_get_health_summary(self, production_monitor):
        """測試取得健康狀態摘要"""
        # 添加一些模擬的服務健康狀態
        from src.core.monitoring.production_monitor import ServiceHealth
        
        production_monitor.service_health['test-service'] = ServiceHealth(
            service_name='test-service',
            status=HealthStatus.HEALTHY
        )
        
        summary = production_monitor.get_health_summary()
        
        assert 'overall_status' in summary
        assert 'timestamp' in summary
        assert 'services' in summary
        assert 'alerts' in summary
        assert 'system_health' in summary
        assert 'performance_summary' in summary
        
        assert summary['services']['total'] == 1
        assert summary['services']['healthy'] == 1
    
    def test_prometheus_metrics_generation(self, production_monitor):
        """測試Prometheus指標生成"""
        # 設定一些指標值
        production_monitor.cpu_usage_gauge.set(50.0)
        production_monitor.memory_usage_gauge.set(1024 * 1024 * 1024)
        production_monitor.service_up_gauge.labels(service='test').set(1)
        
        metrics = production_monitor.get_prometheus_metrics()
        
        assert isinstance(metrics, str)
        assert 'redteam_cpu_usage_percent' in metrics
        assert 'redteam_memory_usage_bytes' in metrics
        assert 'redteam_service_up' in metrics
    
    def test_cleanup_expired_alerts(self, production_monitor):
        """測試清理過期告警"""
        # 添加一個過期告警
        old_alert = {
            'type': 'old_alert',
            'level': 'warning',
            'message': 'Old alert',
            'timestamp': datetime.now() - timedelta(hours=25)  # 25小時前
        }
        production_monitor.active_alerts['old_alert_123'] = old_alert
        
        # 添加一個新告警
        new_alert = {
            'type': 'new_alert',
            'level': 'warning',
            'message': 'New alert',
            'timestamp': datetime.now()
        }
        production_monitor.active_alerts['new_alert_456'] = new_alert
        
        # 清理過期告警
        production_monitor._cleanup_expired_alerts()
        
        # 檢查結果
        assert 'old_alert_123' not in production_monitor.active_alerts
        assert 'new_alert_456' in production_monitor.active_alerts
    
    @pytest.mark.asyncio
    async def test_alert_processing(self, production_monitor, mock_alerting_service):
        """測試告警處理"""
        # 添加一個待處理的告警
        alert = {
            'type': 'test_alert',
            'level': 'warning',
            'message': 'Test alert for processing',
            'timestamp': datetime.now()
        }
        production_monitor.active_alerts['test_alert_789'] = alert
        
        # 處理告警
        await production_monitor._process_pending_alerts()
        
        # 檢查是否調用了告警服務
        mock_alerting_service.send_monitoring_alert.assert_called_once()
        
        # 檢查告警是否被標記為已處理
        assert production_monitor.active_alerts['test_alert_789']['processed'] is True


@pytest.mark.asyncio
class TestProductionMonitorIntegration:
    """生產監控器整合測試"""
    
    async def test_full_monitoring_cycle(self):
        """測試完整監控週期"""
        # 建立監控器
        monitor = ProductionMonitor(monitoring_level=MonitoringLevel.BASIC)
        
        try:
            # 啟動監控
            await monitor.start_monitoring(interval_seconds=0.1)
            
            # 等待監控運行一段時間
            await asyncio.sleep(0.5)
            
            # 檢查監控狀態
            status = monitor.get_monitoring_status()
            assert status['monitoring_active'] is True
            assert status['active_tasks'] > 0
            
            # 檢查是否收集了系統指標
            assert len(monitor.system_metrics_history) > 0
            
        finally:
            # 停止監控
            await monitor.stop_monitoring()
            
            # 檢查監控已停止
            status = monitor.get_monitoring_status()
            assert status['monitoring_active'] is False