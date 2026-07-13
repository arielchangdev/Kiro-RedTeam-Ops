"""
服務發現和註冊機制測試模組
"""

import pytest
import asyncio
import json
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, AsyncMock
from src.core.utils.service_discovery import (
    ServiceRegistry,
    ServiceEndpoint,
    ServiceRegistration,
    ServiceStatus,
    HealthChecker,
    ServiceDiscovery,
    ConnectionManager,
    create_service_discovery_system
)


class TestServiceEndpoint:
    """服務端點測試類"""
    
    def test_service_endpoint_creation(self):
        """測試服務端點創建"""
        endpoint = ServiceEndpoint(
            service_name="test-service",
            host="localhost",
            port=8000
        )
        
        assert endpoint.service_name == "test-service"
        assert endpoint.host == "localhost"
        assert endpoint.port == 8000
        assert endpoint.protocol == "http"
        assert endpoint.health_check_path == "/health"
    
    def test_service_endpoint_url_properties(self):
        """測試服務端點URL屬性"""
        endpoint = ServiceEndpoint(
            service_name="test-service",
            host="localhost",
            port=8000,
            health_check_path="/status"
        )
        
        assert endpoint.url == "http://localhost:8000"
        assert endpoint.health_check_url == "http://localhost:8000/status"


class TestServiceRegistry:
    """服務註冊表測試類"""
    
    def setup_method(self):
        """測試設置"""
        self.registry = ServiceRegistry()
        self.test_endpoint = ServiceEndpoint(
            service_name="test-service",
            host="localhost",
            port=8000
        )
    
    def test_register_service_success(self):
        """測試服務註冊成功"""
        result = self.registry.register_service(self.test_endpoint)
        
        assert result is True
        assert "test-service" in self.registry._services
        
        registration = self.registry._services["test-service"]
        assert registration.endpoint.service_name == "test-service"
        assert registration.status == ServiceStatus.UNKNOWN   
 
    def test_register_service_with_tags(self):
        """測試帶標籤的服務註冊"""
        tags = ["api", "core"]
        result = self.registry.register_service(self.test_endpoint, tags)
        
        assert result is True
        registration = self.registry._services["test-service"]
        assert registration.tags == tags
    
    def test_unregister_service_success(self):
        """測試服務取消註冊成功"""
        self.registry.register_service(self.test_endpoint)
        result = self.registry.unregister_service("test-service")
        
        assert result is True
        assert "test-service" not in self.registry._services
    
    def test_unregister_nonexistent_service(self):
        """測試取消註冊不存在的服務"""
        result = self.registry.unregister_service("nonexistent-service")
        assert result is False
    
    def test_get_service_exists(self):
        """測試獲取存在的服務"""
        self.registry.register_service(self.test_endpoint)
        registration = self.registry.get_service("test-service")
        
        assert registration is not None
        assert registration.endpoint.service_name == "test-service"
    
    def test_get_service_not_exists(self):
        """測試獲取不存在的服務"""
        registration = self.registry.get_service("nonexistent-service")
        assert registration is None
    
    def test_list_services_no_filter(self):
        """測試列出所有服務"""
        self.registry.register_service(self.test_endpoint)
        
        endpoint2 = ServiceEndpoint("service2", "localhost", 9000)
        self.registry.register_service(endpoint2)
        
        services = self.registry.list_services()
        assert len(services) == 2
    
    def test_list_services_with_status_filter(self):
        """測試按狀態過濾服務列表"""
        self.registry.register_service(self.test_endpoint)
        self.registry.update_service_status("test-service", ServiceStatus.HEALTHY)
        
        healthy_services = self.registry.list_services(status_filter=ServiceStatus.HEALTHY)
        assert len(healthy_services) == 1
        assert healthy_services[0].status == ServiceStatus.HEALTHY
    
    def test_list_services_with_tag_filter(self):
        """測試按標籤過濾服務列表"""
        self.registry.register_service(self.test_endpoint, ["api"])
        
        endpoint2 = ServiceEndpoint("service2", "localhost", 9000)
        self.registry.register_service(endpoint2, ["database"])
        
        api_services = self.registry.list_services(tag_filter="api")
        assert len(api_services) == 1
        assert "api" in api_services[0].tags
    
    def test_update_service_status_success(self):
        """測試更新服務狀態成功"""
        self.registry.register_service(self.test_endpoint)
        result = self.registry.update_service_status("test-service", ServiceStatus.HEALTHY)
        
        assert result is True
        registration = self.registry.get_service("test-service")
        assert registration.status == ServiceStatus.HEALTHY
        assert registration.last_health_check is not None
    
    def test_update_service_status_not_exists(self):
        """測試更新不存在服務的狀態"""
        result = self.registry.update_service_status("nonexistent", ServiceStatus.HEALTHY)
        assert result is False


class TestHealthChecker:
    """健康檢查器測試類"""
    
    def setup_method(self):
        """測試設置"""
        self.registry = ServiceRegistry()
        self.health_checker = HealthChecker(self.registry)
        
        self.test_endpoint = ServiceEndpoint(
            service_name="test-service",
            host="localhost",
            port=8000,
            health_check_path="/health"
        )
        self.registry.register_service(self.test_endpoint)
    
    @pytest.mark.asyncio
    async def test_check_service_health_success(self):
        """測試服務健康檢查成功"""
        with patch('aiohttp.ClientSession') as mock_session:
            # 創建模擬響應
            mock_response = Mock()
            mock_response.status = 200
            
            # 創建模擬會話
            mock_session_instance = AsyncMock()
            mock_session_instance.get.return_value.__aenter__ = AsyncMock(return_value=mock_response)
            mock_session_instance.get.return_value.__aexit__ = AsyncMock(return_value=None)
            mock_session_instance.__aenter__.return_value = mock_session_instance
            mock_session_instance.__aexit__.return_value = None
            
            mock_session.return_value = mock_session_instance
            
            result = await self.health_checker.check_service_health("test-service")
            
            assert result is True
            registration = self.registry.get_service("test-service")
            assert registration.status == ServiceStatus.HEALTHY
            assert registration.failure_count == 0
    
    @pytest.mark.asyncio
    async def test_check_service_health_failure(self):
        """測試服務健康檢查失敗"""
        with patch('aiohttp.ClientSession') as mock_session:
            mock_response = AsyncMock()
            mock_response.status = 500
            mock_response.__aenter__.return_value = mock_response
            
            mock_session_instance = AsyncMock()
            mock_session_instance.get.return_value = mock_response
            mock_session_instance.__aenter__.return_value = mock_session_instance
            mock_session.return_value = mock_session_instance
            
            result = await self.health_checker.check_service_health("test-service")
            
            assert result is False
            registration = self.registry.get_service("test-service")
            assert registration.failure_count == 1
    
    @pytest.mark.asyncio
    async def test_check_service_health_max_failures(self):
        """測試達到最大失敗次數"""
        with patch('aiohttp.ClientSession') as mock_session:
            mock_session_instance = AsyncMock()
            mock_session_instance.get.side_effect = Exception("Connection failed")
            mock_session_instance.__aenter__.return_value = mock_session_instance
            mock_session.return_value = mock_session_instance
            
            # 連續失敗直到達到最大次數
            for _ in range(self.health_checker.max_failures):
                await self.health_checker.check_service_health("test-service")
            
            registration = self.registry.get_service("test-service")
            assert registration.status == ServiceStatus.UNHEALTHY
    
    @pytest.mark.asyncio
    async def test_check_all_services(self):
        """測試檢查所有服務"""
        # 註冊另一個服務
        endpoint2 = ServiceEndpoint("service2", "localhost", 9000)
        self.registry.register_service(endpoint2)
        
        with patch.object(self.health_checker, 'check_service_health') as mock_check:
            mock_check.return_value = True
            
            results = await self.health_checker.check_all_services()
            
            assert len(results) == 2
            assert "test-service" in results
            assert "service2" in results
            assert mock_check.call_count == 2


class TestServiceDiscovery:
    """服務發現測試類"""
    
    def setup_method(self):
        """測試設置"""
        self.registry = ServiceRegistry()
        self.health_checker = HealthChecker(self.registry)
        self.discovery = ServiceDiscovery(self.registry, self.health_checker)
        
        self.test_endpoint = ServiceEndpoint(
            service_name="test-service",
            host="localhost",
            port=8000
        )
        self.registry.register_service(self.test_endpoint, ["api"])
        self.registry.update_service_status("test-service", ServiceStatus.HEALTHY)
    
    def test_discover_service_healthy(self):
        """測試發現健康服務"""
        endpoint = self.discovery.discover_service("test-service")
        
        assert endpoint is not None
        assert endpoint.service_name == "test-service"
    
    def test_discover_service_unhealthy(self):
        """測試發現不健康服務"""
        self.registry.update_service_status("test-service", ServiceStatus.UNHEALTHY)
        
        # 模擬沒有運行的事件循環
        with patch('asyncio.create_task') as mock_create_task:
            mock_create_task.return_value = None
            endpoint = self.discovery.discover_service("test-service")
            assert endpoint is None
    
    def test_discover_service_not_exists(self):
        """測試發現不存在的服務"""
        endpoint = self.discovery.discover_service("nonexistent")
        assert endpoint is None
    
    def test_discover_services_by_tag(self):
        """測試按標籤發現服務"""
        endpoints = self.discovery.discover_services_by_tag("api")
        
        assert len(endpoints) == 1
        assert endpoints[0].service_name == "test-service"
    
    def test_discover_services_by_nonexistent_tag(self):
        """測試按不存在標籤發現服務"""
        endpoints = self.discovery.discover_services_by_tag("nonexistent")
        assert len(endpoints) == 0
    
    @pytest.mark.asyncio
    async def test_start_stop_health_monitoring(self):
        """測試啟動和停止健康監控"""
        # 模擬健康檢查
        with patch.object(self.health_checker, 'check_all_services') as mock_check:
            mock_check.return_value = {}
            
            await self.discovery.start_health_monitoring()
            assert self.discovery._health_check_task is not None
            
            await asyncio.sleep(0.1)  # 讓任務開始執行
            
            await self.discovery.stop_health_monitoring()
            assert self.discovery._health_check_task.done()


class TestConnectionManager:
    """連接管理器測試類"""
    
    def setup_method(self):
        """測試設置"""
        self.registry = ServiceRegistry()
        self.health_checker = HealthChecker(self.registry)
        self.discovery = ServiceDiscovery(self.registry, self.health_checker)
        self.connection_manager = ConnectionManager(self.discovery)
        
        self.test_endpoint = ServiceEndpoint(
            service_name="test-service",
            host="localhost",
            port=8000
        )
        self.registry.register_service(self.test_endpoint)
        self.registry.update_service_status("test-service", ServiceStatus.HEALTHY)
    
    @pytest.mark.asyncio
    async def test_connect_to_service_success(self):
        """測試成功連接到服務"""
        with patch('aiohttp.ClientSession') as mock_session:
            # 創建模擬響應
            mock_response = Mock()
            mock_response.status = 200
            
            # 創建模擬會話
            mock_session_instance = AsyncMock()
            mock_session_instance.get.return_value.__aenter__ = AsyncMock(return_value=mock_response)
            mock_session_instance.get.return_value.__aexit__ = AsyncMock(return_value=None)
            mock_session_instance.close = AsyncMock()
            
            mock_session.return_value = mock_session_instance
            
            session = await self.connection_manager.connect_to_service("test-service")
            
            assert session is not None
    
    @pytest.mark.asyncio
    async def test_connect_to_service_not_available(self):
        """測試連接到不可用的服務"""
        session = await self.connection_manager.connect_to_service("nonexistent")
        assert session is None
    
    @pytest.mark.asyncio
    async def test_execute_with_failover_success(self):
        """測試故障轉移執行成功"""
        async def test_operation(session):
            return "success"
        
        with patch.object(self.connection_manager, 'connect_to_service') as mock_connect:
            mock_session = AsyncMock()
            mock_connect.return_value = mock_session
            
            result = await self.connection_manager.execute_with_failover(
                "test-service", test_operation
            )
            
            assert result == "success"
            mock_session.close.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_execute_with_failover_no_connection(self):
        """測試故障轉移執行無連接"""
        async def test_operation(session):
            return "success"
        
        with patch.object(self.connection_manager, 'connect_to_service') as mock_connect:
            mock_connect.return_value = None
            
            with pytest.raises(ConnectionError):
                await self.connection_manager.execute_with_failover(
                    "test-service", test_operation
                )


class TestServiceDiscoverySystem:
    """服務發現系統整合測試"""
    
    def test_create_service_discovery_system_without_redis(self):
        """測試創建不帶Redis的服務發現系統"""
        discovery = create_service_discovery_system()
        
        assert discovery is not None
        assert discovery.registry is not None
        assert discovery.health_checker is not None
        
        # 檢查預設服務是否已註冊
        services = discovery.registry.list_services()
        service_names = [s.endpoint.service_name for s in services]
        assert "redteam-api" in service_names
        assert "mongodb" in service_names
        assert "redis" in service_names
    
    def test_create_service_discovery_system_with_redis(self):
        """測試創建帶Redis的服務發現系統"""
        with patch('redis.from_url') as mock_redis:
            mock_redis.return_value = Mock()
            
            discovery = create_service_discovery_system("redis://localhost:6379")
            
            assert discovery is not None
            mock_redis.assert_called_once_with("redis://localhost:6379")
    
    def test_create_service_discovery_system_redis_connection_failed(self):
        """測試Redis連接失敗的情況"""
        with patch('redis.from_url') as mock_redis:
            mock_redis.side_effect = Exception("Connection failed")
            
            # 應該能正常創建，只是沒有Redis支援
            discovery = create_service_discovery_system("redis://localhost:6379")
            assert discovery is not None