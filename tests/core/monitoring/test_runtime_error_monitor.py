"""
Unit tests for runtime error monitoring system
運行時錯誤監控系統的單元測試
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime, timedelta

from src.core.monitoring.runtime_error_monitor import (
    RuntimeErrorMonitor, ContainerMonitor, ServiceAnomalyDetector, ErrorClassifier,
    ContainerStatus, ServiceHealthStatus, ErrorSeverityLevel, ContainerHealth,
    ServiceAnomalyDetection, ErrorClassification
)
from src.core.error_handling.error_types import ErrorCategory


class TestContainerMonitor:
    """容器監控器測試"""
    
    @pytest.fixture
    def container_monitor(self):
        """創建容器監控器實例"""
        return ContainerMonitor()
    
    @pytest.fixture
    def mock_docker_client(self):
        """模擬Docker客戶端"""
        mock_client = Mock()
        mock_container = Mock()
        mock_container.name = "test-container"
        mock_container.id = "container123"
        mock_container.status = "running"
        mock_container.stats.return_value = {
            'cpu_stats': {
                'cpu_usage': {'total_usage': 1000000, 'percpu_usage': [500000, 500000]},
                'system_cpu_usage': 10000000
            },
            'precpu_stats': {
                'cpu_usage': {'total_usage': 900000, 'percpu_usage': [450000, 450000]},
                'system_cpu_usage': 9000000
            },
            'memory_stats': {
                'usage': 1073741824,  # 1GB
                'limit': 2147483648   # 2GB
            },
            'networks': {
                'eth0': {
                    'rx_bytes': 1024,
                    'tx_bytes': 2048
                }
            }
        }
        mock_container.attrs = {
            'RestartCount': 2,
            'State': {
                'StartedAt': '2023-01-01T00:00:00Z',
                'ExitCode': 0,
                'Health': {'Status': 'healthy'}
            }
        }
        
        mock_client.containers.get.return_value = mock_container
        mock_client.containers.list.return_value = [mock_container]
        
        return mock_client
    
    def test_get_redteam_containers(self, container_monitor, mock_docker_client):
        """測試獲取Red Team容器"""
        container_monitor.docker_client = mock_docker_client
        
        # 確保mock容器名稱包含redteam關鍵字
        mock_container = mock_docker_client.containers.list.return_value[0]
        mock_container.name = "redteam-api"
        
        containers = container_monitor._get_redteam_containers()
        
        assert "redteam-api" in containers
        mock_docker_client.containers.list.assert_called_once_with(all=True)
    
    @pytest.mark.asyncio
    async def test_check_container_health(self, container_monitor, mock_docker_client):
        """測試檢查容器健康狀態"""
        container_monitor.docker_client = mock_docker_client
        
        health = await container_monitor._check_container_health("test-container")
        
        assert health is not None
        assert health.container_name == "test-container"
        assert health.status == ContainerStatus.RUNNING
        assert health.health_status == ServiceHealthStatus.HEALTHY
        assert health.restart_count == 2
        assert health.cpu_usage > 0
        assert health.memory_usage > 0
    
    def test_calculate_cpu_usage(self, container_monitor):
        """測試CPU使用率計算"""
        stats = {
            'cpu_stats': {
                'cpu_usage': {'total_usage': 1000000, 'percpu_usage': [500000, 500000]},
                'system_cpu_usage': 10000000
            },
            'precpu_stats': {
                'cpu_usage': {'total_usage': 900000, 'percpu_usage': [450000, 450000]},
                'system_cpu_usage': 9000000
            }
        }
        
        cpu_usage = container_monitor._calculate_cpu_usage(stats)
        
        assert cpu_usage > 0
        assert cpu_usage <= 100
    
    def test_calculate_memory_usage(self, container_monitor):
        """測試記憶體使用率計算"""
        stats = {
            'memory_stats': {
                'usage': 1073741824,  # 1GB
                'limit': 2147483648   # 2GB
            }
        }
        
        usage, limit = container_monitor._calculate_memory_usage(stats)
        
        assert usage == 1073741824
        assert limit == 2147483648
    
    def test_determine_health_status(self, container_monitor):
        """測試健康狀態判斷"""
        mock_container = Mock()
        mock_container.attrs = {
            'State': {
                'Health': {'Status': 'healthy'}
            }
        }
        
        status = container_monitor._determine_health_status(
            mock_container, ContainerStatus.RUNNING, 50.0, 1073741824
        )
        
        assert status == ServiceHealthStatus.HEALTHY
    
    def test_determine_health_status_unhealthy(self, container_monitor):
        """測試不健康狀態判斷"""
        mock_container = Mock()
        mock_container.attrs = {'State': {}}
        
        # 容器未運行
        status = container_monitor._determine_health_status(
            mock_container, ContainerStatus.STOPPED, 50.0, 1073741824
        )
        
        assert status == ServiceHealthStatus.UNHEALTHY
        
        # CPU使用率過高
        status = container_monitor._determine_health_status(
            mock_container, ContainerStatus.RUNNING, 95.0, 1073741824
        )
        
        assert status == ServiceHealthStatus.DEGRADED


class TestServiceAnomalyDetector:
    """服務異常檢測器測試"""
    
    @pytest.fixture
    def container_monitor(self):
        """創建容器監控器"""
        monitor = ContainerMonitor()
        monitor.monitored_containers = {
            "test-service": ContainerHealth(
                container_id="container123",
                container_name="test-service",
                status=ContainerStatus.RUNNING,
                health_status=ServiceHealthStatus.HEALTHY,
                cpu_usage=85.0,  # 高CPU使用率
                memory_usage=1073741824,
                memory_limit=2147483648,
                restart_count=5  # 頻繁重啟
            )
        }
        return monitor
    
    @pytest.fixture
    def anomaly_detector(self, container_monitor):
        """創建異常檢測器"""
        return ServiceAnomalyDetector(container_monitor)
    
    @pytest.mark.asyncio
    async def test_detect_container_anomalies(self, anomaly_detector):
        """測試容器異常檢測"""
        anomalies = await anomaly_detector._detect_container_anomalies()
        
        # 應該檢測到高CPU使用率和頻繁重啟
        assert len(anomalies) >= 2
        
        anomaly_types = [a.anomaly_type for a in anomalies]
        assert "high_cpu_usage" in anomaly_types
        assert "frequent_restarts" in anomaly_types
    
    @pytest.mark.asyncio
    @patch('aiohttp.ClientSession')
    async def test_detect_service_response_anomalies(self, mock_session, anomaly_detector):
        """測試服務回應異常檢測"""
        # 模擬慢回應
        mock_response = AsyncMock()
        mock_response.status = 200
        mock_response.__aenter__.return_value = mock_response
        
        mock_session_instance = AsyncMock()
        mock_session_instance.get.return_value = mock_response
        mock_session_instance.__aenter__.return_value = mock_session_instance
        mock_session.return_value = mock_session_instance
        
        # 模擬慢回應時間
        with patch('time.time', side_effect=[0, 3.0]):  # 3秒回應時間
            anomalies = await anomaly_detector._detect_service_response_anomalies()
        
        # 應該檢測到慢回應
        slow_response_anomalies = [a for a in anomalies if a.anomaly_type == "slow_response"]
        assert len(slow_response_anomalies) > 0
    
    @pytest.mark.asyncio
    @patch('psutil.cpu_percent')
    @patch('psutil.virtual_memory')
    async def test_detect_resource_anomalies(self, mock_memory, mock_cpu, anomaly_detector):
        """測試資源異常檢測"""
        # 模擬高CPU和記憶體使用率
        mock_cpu.return_value = 95.0
        mock_memory.return_value = Mock(percent=95.0, available=1024, total=10240)
        
        anomalies = await anomaly_detector._detect_resource_anomalies()
        
        # 應該檢測到系統資源異常
        assert len(anomalies) >= 2
        
        anomaly_types = [a.anomaly_type for a in anomalies]
        assert "high_system_cpu" in anomaly_types
        assert "high_system_memory" in anomaly_types
    
    def test_get_anomaly_history(self, anomaly_detector):
        """測試獲取異常歷史"""
        # 添加一些測試異常
        anomaly1 = ServiceAnomalyDetection(
            service_name="test-service",
            anomaly_type="high_cpu_usage",
            severity=ErrorSeverityLevel.HIGH,
            description="High CPU usage",
            detected_at=datetime.now() - timedelta(hours=1)
        )
        
        anomaly2 = ServiceAnomalyDetection(
            service_name="test-service",
            anomaly_type="high_memory_usage",
            severity=ErrorSeverityLevel.CRITICAL,
            description="High memory usage",
            detected_at=datetime.now() - timedelta(hours=25)  # 超過24小時
        )
        
        anomaly_detector.anomaly_history = [anomaly1, anomaly2]
        
        # 獲取最近24小時的異常
        recent_anomalies = anomaly_detector.get_anomaly_history(24)
        
        assert len(recent_anomalies) == 1
        assert recent_anomalies[0].anomaly_type == "high_cpu_usage"
    
    def test_get_anomaly_statistics(self, anomaly_detector):
        """測試獲取異常統計"""
        # 添加測試異常
        anomalies = [
            ServiceAnomalyDetection(
                service_name="service1",
                anomaly_type="high_cpu_usage",
                severity=ErrorSeverityLevel.HIGH,
                description="High CPU",
                detected_at=datetime.now()
            ),
            ServiceAnomalyDetection(
                service_name="service2",
                anomaly_type="high_cpu_usage",
                severity=ErrorSeverityLevel.CRITICAL,
                description="Critical CPU",
                detected_at=datetime.now()
            ),
            ServiceAnomalyDetection(
                service_name="service1",
                anomaly_type="high_memory_usage",
                severity=ErrorSeverityLevel.MEDIUM,
                description="High memory",
                detected_at=datetime.now()
            )
        ]
        
        anomaly_detector.anomaly_history = anomalies
        
        stats = anomaly_detector.get_anomaly_statistics()
        
        assert stats["total_anomalies"] == 3
        assert stats["anomalies_by_severity"]["high"] == 1
        assert stats["anomalies_by_severity"]["critical"] == 1
        assert stats["anomalies_by_severity"]["medium"] == 1
        assert stats["anomalies_by_type"]["high_cpu_usage"] == 2
        assert stats["anomalies_by_type"]["high_memory_usage"] == 1
        assert stats["anomalies_by_service"]["service1"] == 2
        assert stats["anomalies_by_service"]["service2"] == 1


class TestErrorClassifier:
    """錯誤分類器測試"""
    
    @pytest.fixture
    def error_classifier(self):
        """創建錯誤分類器"""
        return ErrorClassifier()
    
    def test_classify_container_error(self, error_classifier):
        """測試容器錯誤分類"""
        error_message = "Container redis is not running and has stopped"
        
        classification = error_classifier.classify_error(error_message)
        
        assert classification.category == ErrorCategory.SYSTEM
        assert classification.severity == ErrorSeverityLevel.CRITICAL
        assert classification.error_type == "container_not_running"
        assert "redis" in classification.affected_services
    
    def test_classify_network_error(self, error_classifier):
        """測試網路錯誤分類"""
        error_message = "Network timeout when connecting to remote server"
        
        classification = error_classifier.classify_error(error_message)
        
        assert classification.category == ErrorCategory.NETWORK
        assert classification.severity == ErrorSeverityLevel.HIGH
        assert classification.error_type == "network_connectivity"
    
    def test_classify_database_error(self, error_classifier):
        """測試資料庫錯誤分類"""
        error_message = "MongoDB database connection failed due to network issue"
        
        classification = error_classifier.classify_error(error_message)
        
        assert classification.category == ErrorCategory.SYSTEM
        assert classification.severity == ErrorSeverityLevel.CRITICAL
        assert classification.error_type == "database_connection"
        assert "mongodb" in classification.affected_services
    
    def test_classify_api_error(self, error_classifier):
        """測試API錯誤分類"""
        error_message = "API endpoint returned HTTP 500 error"
        
        classification = error_classifier.classify_error(error_message)
        
        assert classification.category == ErrorCategory.SYSTEM
        assert classification.severity == ErrorSeverityLevel.MEDIUM
        assert classification.error_type == "api_error"
    
    def test_classify_authentication_error(self, error_classifier):
        """測試認證錯誤分類"""
        error_message = "Authentication failed: invalid token"
        
        classification = error_classifier.classify_error(error_message)
        
        assert classification.category == ErrorCategory.SECURITY
        assert classification.severity == ErrorSeverityLevel.HIGH
        assert classification.error_type == "authentication"
    
    def test_classify_resource_error(self, error_classifier):
        """測試資源錯誤分類"""
        error_message = "Memory limit exceeded, process killed"
        
        classification = error_classifier.classify_error(error_message)
        
        assert classification.category == ErrorCategory.RESOURCE
        assert classification.severity == ErrorSeverityLevel.CRITICAL
        assert classification.error_type == "resource_exhaustion"
    
    def test_identify_affected_services(self, error_classifier):
        """測試識別受影響的服務"""
        error_message = "Redis connection failed, affecting redteam-api service"
        context = {"service_name": "mongodb"}
        
        affected_services = error_classifier._identify_affected_services(error_message, context)
        
        assert "redis" in affected_services
        assert "redteam-api" in affected_services
        assert "mongodb" in affected_services
    
    def test_generate_recovery_suggestions(self, error_classifier):
        """測試生成恢復建議"""
        suggestions = error_classifier._generate_recovery_suggestions("container_not_running", None)
        
        assert len(suggestions) > 0
        assert any("restart" in suggestion.lower() for suggestion in suggestions)
        assert any("logs" in suggestion.lower() for suggestion in suggestions)


class TestRuntimeErrorMonitor:
    """運行時錯誤監控器測試"""
    
    @pytest.fixture
    def runtime_monitor(self):
        """創建運行時錯誤監控器"""
        return RuntimeErrorMonitor()
    
    @pytest.mark.asyncio
    async def test_start_stop_monitoring(self, runtime_monitor):
        """測試啟動和停止監控"""
        # 模擬容器監控器
        runtime_monitor.container_monitor = Mock()
        runtime_monitor.container_monitor.start_monitoring = AsyncMock()
        runtime_monitor.container_monitor.stop_monitoring = AsyncMock()
        
        # 啟動監控
        await runtime_monitor.start_monitoring(["test-container"])
        
        assert runtime_monitor.monitoring_active is True
        runtime_monitor.container_monitor.start_monitoring.assert_called_once_with(["test-container"])
        
        # 停止監控
        await runtime_monitor.stop_monitoring()
        
        assert runtime_monitor.monitoring_active is False
        runtime_monitor.container_monitor.stop_monitoring.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_handle_anomaly(self, runtime_monitor):
        """測試處理異常"""
        # 創建測試異常
        anomaly = ServiceAnomalyDetection(
            service_name="test-service",
            anomaly_type="high_cpu_usage",
            severity=ErrorSeverityLevel.HIGH,
            description="High CPU usage detected",
            detected_at=datetime.now()
        )
        
        # 模擬告警回調
        callback_called = False
        
        async def test_callback(anomaly_arg, classification_arg):
            nonlocal callback_called
            callback_called = True
            assert anomaly_arg == anomaly
            assert classification_arg is not None
        
        runtime_monitor.add_alert_callback(test_callback)
        
        # 處理異常
        await runtime_monitor._handle_anomaly(anomaly)
        
        assert callback_called
    
    def test_get_monitoring_status(self, runtime_monitor):
        """測試獲取監控狀態"""
        # 模擬組件狀態
        runtime_monitor.monitoring_active = True
        runtime_monitor.container_monitor.monitoring_active = True
        runtime_monitor.container_monitor.monitored_containers = {"test": Mock()}
        runtime_monitor.container_monitor.get_unhealthy_containers = Mock(return_value=[])
        runtime_monitor.anomaly_detector.get_anomaly_history = Mock(return_value=[])
        runtime_monitor.anomaly_detector.get_anomaly_statistics = Mock(return_value={})
        
        status = runtime_monitor.get_monitoring_status()
        
        assert status["monitoring_active"] is True
        assert status["container_monitoring"] is True
        assert status["monitored_containers"] == 1
        assert status["unhealthy_containers"] == 0
    
    def test_get_system_health_summary(self, runtime_monitor):
        """測試獲取系統健康摘要"""
        # 模擬健康容器
        healthy_container = ContainerHealth(
            container_id="container1",
            container_name="healthy-service",
            status=ContainerStatus.RUNNING,
            health_status=ServiceHealthStatus.HEALTHY
        )
        
        # 模擬不健康容器
        unhealthy_container = ContainerHealth(
            container_id="container2",
            container_name="unhealthy-service",
            status=ContainerStatus.STOPPED,
            health_status=ServiceHealthStatus.UNHEALTHY,
            restart_count=3
        )
        
        runtime_monitor.container_monitor.get_all_container_health = Mock(return_value={
            "healthy-service": healthy_container,
            "unhealthy-service": unhealthy_container
        })
        
        runtime_monitor.container_monitor.get_unhealthy_containers = Mock(return_value=[unhealthy_container])
        
        # 模擬異常
        critical_anomaly = ServiceAnomalyDetection(
            service_name="test-service",
            anomaly_type="service_down",
            severity=ErrorSeverityLevel.CRITICAL,
            description="Service is down",
            detected_at=datetime.now()
        )
        
        runtime_monitor.anomaly_detector.get_anomaly_history = Mock(return_value=[critical_anomaly])
        
        summary = runtime_monitor.get_system_health_summary()
        
        assert summary["overall_status"] == "critical"  # 因為有關鍵異常
        assert summary["containers"]["total"] == 2
        assert summary["containers"]["healthy"] == 1
        assert summary["containers"]["unhealthy"] == 1
        assert summary["anomalies"]["last_hour"] == 1
        assert summary["anomalies"]["critical"] == 1
        assert len(summary["unhealthy_containers"]) == 1
        assert summary["unhealthy_containers"][0]["name"] == "unhealthy-service"


@pytest.mark.asyncio
async def test_integration_monitoring_flow():
    """整合測試：完整的監控流程"""
    # 創建運行時監控器
    runtime_monitor = RuntimeErrorMonitor()
    
    # 模擬容器監控器
    runtime_monitor.container_monitor = Mock()
    runtime_monitor.container_monitor.start_monitoring = AsyncMock()
    runtime_monitor.container_monitor.stop_monitoring = AsyncMock()
    runtime_monitor.container_monitor.monitoring_active = True
    runtime_monitor.container_monitor.monitored_containers = {}
    runtime_monitor.container_monitor.get_unhealthy_containers = Mock(return_value=[])
    runtime_monitor.container_monitor.get_all_container_health = Mock(return_value={})
    
    # 模擬異常檢測器
    runtime_monitor.anomaly_detector.get_anomaly_history = Mock(return_value=[])
    runtime_monitor.anomaly_detector.get_anomaly_statistics = Mock(return_value={
        "total_anomalies": 0,
        "anomalies_by_severity": {},
        "anomalies_by_type": {},
        "anomalies_by_service": {},
        "most_common_anomalies": []
    })
    
    # 測試告警回調
    callback_results = []
    
    async def test_callback(anomaly, classification):
        callback_results.append((anomaly, classification))
    
    runtime_monitor.add_alert_callback(test_callback)
    
    # 啟動監控
    await runtime_monitor.start_monitoring()
    
    # 模擬異常
    test_anomaly = ServiceAnomalyDetection(
        service_name="test-service",
        anomaly_type="high_cpu_usage",
        severity=ErrorSeverityLevel.HIGH,
        description="High CPU usage",
        detected_at=datetime.now()
    )
    
    # 處理異常
    await runtime_monitor._handle_anomaly(test_anomaly)
    
    # 驗證回調被調用
    assert len(callback_results) == 1
    assert callback_results[0][0] == test_anomaly
    
    # 獲取狀態
    status = runtime_monitor.get_monitoring_status()
    assert status["monitoring_active"] is True
    
    # 停止監控
    await runtime_monitor.stop_monitoring()
    assert runtime_monitor.monitoring_active is False