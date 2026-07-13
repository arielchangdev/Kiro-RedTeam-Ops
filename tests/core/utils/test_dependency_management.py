"""
依賴管理系統整合測試
Dependency management system integration tests
"""
import pytest
import asyncio
import time
from unittest.mock import AsyncMock, MagicMock, patch
from typing import Dict, List

from src.core.utils.smart_dependency_manager import (
    SmartDependencyManager, 
    ManagerConfig, 
    DependencyTimeout, 
    FailureStrategy
)
from src.core.utils.dependency_graph import (
    DependencyGraph, 
    ServiceNode, 
    ServiceStatus, 
    StartupResult,
    create_redteam_dependency_graph
)
from src.core.utils.dependency_waiter import (
    DependencyWaiter, 
    DependencyCheck, 
    DependencyStatus
)


class TestSmartDependencyManager:
    """智慧依賴管理器測試"""
    
    @pytest.fixture
    def manager_config(self):
        """測試用管理器配置"""
        return ManagerConfig(
            max_parallel_starts=2,
            failure_strategy=FailureStrategy.SKIP_OPTIONAL,
            timeout_config=DependencyTimeout(
                service_startup=30,
                health_check=10,
                dependency_wait=60,
                retry_interval=1
            ),
            enable_health_monitoring=True,
            health_check_interval=5
        )
    
    @pytest.fixture
    def dependency_manager(self, manager_config):
        """測試用依賴管理器"""
        return SmartDependencyManager(manager_config)
    
    @pytest.fixture
    def mock_health_checkers(self):
        """模擬健康檢查器"""
        return {
            "mongodb": AsyncMock(return_value=True),
            "redis": AsyncMock(return_value=True),
            "redteam-api": AsyncMock(return_value=True),
            "prometheus": AsyncMock(return_value=True)
        }
    
    def test_manager_initialization(self, dependency_manager):
        """測試管理器初始化"""
        assert dependency_manager.config.max_parallel_starts == 2
        assert dependency_manager.config.failure_strategy == FailureStrategy.SKIP_OPTIONAL
        assert len(dependency_manager.health_checkers) > 0
        assert dependency_manager.dependency_graph is not None
    
    def test_service_registration(self, dependency_manager):
        """測試服務註冊"""
        service = ServiceNode(
            name="test-service",
            dependencies={"mongodb"},
            required=True,
            startup_timeout=60
        )
        
        dependency_manager.register_service(service)
        
        assert "test-service" in dependency_manager.dependency_graph.nodes
        assert dependency_manager.dependency_graph.nodes["test-service"].name == "test-service"
    
    def test_health_checker_registration(self, dependency_manager):
        """測試健康檢查器註冊"""
        mock_checker = AsyncMock(return_value=True)
        
        dependency_manager.register_health_checker("test-service", mock_checker)
        
        assert "test-service" in dependency_manager.health_checkers
        assert dependency_manager.health_checkers["test-service"] == mock_checker
    
    @pytest.mark.asyncio
    async def test_startup_order_calculation(self, dependency_manager):
        """測試啟動順序計算"""
        # 註冊測試服務
        services = [
            ServiceNode("mongodb", dependencies=set(), priority=1),
            ServiceNode("redis", dependencies=set(), priority=1),
            ServiceNode("api", dependencies={"mongodb", "redis"}, priority=2),
            ServiceNode("prometheus", dependencies={"api"}, priority=3)
        ]
        
        for service in services:
            dependency_manager.register_service(service)
        
        startup_order = dependency_manager.dependency_graph.get_startup_order()
        
        # 驗證啟動順序
        assert len(startup_order) == 3
        assert set(startup_order[0]) == {"mongodb", "redis"}
        assert startup_order[1] == ["api"]
        assert startup_order[2] == ["prometheus"]
    
    @pytest.mark.asyncio
    async def test_dependency_waiting(self, dependency_manager, mock_health_checkers):
        """測試依賴等待機制"""
        # 設置模擬健康檢查器
        for service, checker in mock_health_checkers.items():
            dependency_manager.register_health_checker(service, checker)
        
        # 註冊服務
        services = [
            ServiceNode("mongodb", dependencies=set(), required=True),
            ServiceNode("api", dependencies={"mongodb"}, required=True)
        ]
        
        for service in services:
            dependency_manager.register_service(service)
        
        # 模擬服務啟動
        with patch.object(dependency_manager, '_execute_service_startup') as mock_startup:
            mock_startup.return_value = asyncio.sleep(0.1)
            
            results = await dependency_manager.start_services(["mongodb", "api"])
            
            # 驗證結果
            assert len(results) == 2
            assert results["mongodb"].status == ServiceStatus.HEALTHY
            assert results["api"].status == ServiceStatus.HEALTHY
            
            # 驗證啟動順序（mongodb應該先於api啟動）
            assert results["mongodb"].start_time <= results["api"].start_time
    
    @pytest.mark.asyncio
    async def test_failure_handling_skip_optional(self, dependency_manager):
        """測試失敗處理 - 跳過可選服務"""
        # 註冊服務
        services = [
            ServiceNode("mongodb", dependencies=set(), required=True),
            ServiceNode("optional-service", dependencies=set(), required=False),
            ServiceNode("api", dependencies={"mongodb"}, required=True)
        ]
        
        for service in services:
            dependency_manager.register_service(service)
        
        # 設置健康檢查器 - optional-service失敗
        dependency_manager.register_health_checker("mongodb", AsyncMock(return_value=True))
        dependency_manager.register_health_checker("optional-service", AsyncMock(return_value=False))
        dependency_manager.register_health_checker("api", AsyncMock(return_value=True))
        
        with patch.object(dependency_manager, '_execute_service_startup') as mock_startup:
            mock_startup.return_value = asyncio.sleep(0.1)
            
            results = await dependency_manager.start_services()
            
            # 驗證必需服務成功，可選服務失敗
            assert results["mongodb"].status == ServiceStatus.HEALTHY
            assert results["api"].status == ServiceStatus.HEALTHY
            assert results["optional-service"].status in [ServiceStatus.FAILED, ServiceStatus.TIMEOUT]
    
    @pytest.mark.asyncio
    async def test_timeout_handling(self, dependency_manager):
        """測試超時處理"""
        # 設置短超時
        dependency_manager.config.timeout_config.health_check = 1
        
        service = ServiceNode("slow-service", dependencies=set(), required=True)
        dependency_manager.register_service(service)
        
        # 設置慢速健康檢查器
        async def slow_checker():
            await asyncio.sleep(2)  # 超過超時時間
            return True
        
        dependency_manager.register_health_checker("slow-service", slow_checker)
        
        with patch.object(dependency_manager, '_execute_service_startup') as mock_startup:
            mock_startup.return_value = asyncio.sleep(0.1)
            
            results = await dependency_manager.start_services(["slow-service"])
            
            assert results["slow-service"].status == ServiceStatus.FAILED
            assert "timeout" in results["slow-service"].error_message.lower()
    
    @pytest.mark.asyncio
    async def test_parallel_startup_limit(self, dependency_manager):
        """測試並行啟動限制"""
        # 設置並行限制為1
        dependency_manager.config.max_parallel_starts = 1
        
        # 註冊多個獨立服務
        services = [
            ServiceNode("service1", dependencies=set(), required=True),
            ServiceNode("service2", dependencies=set(), required=True),
            ServiceNode("service3", dependencies=set(), required=True)
        ]
        
        for service in services:
            dependency_manager.register_service(service)
            dependency_manager.register_health_checker(service.name, AsyncMock(return_value=True))
        
        startup_times = []
        
        async def track_startup(service_name):
            startup_times.append((service_name, time.time()))
            await asyncio.sleep(0.1)
        
        with patch.object(dependency_manager, '_execute_service_startup', side_effect=track_startup):
            await dependency_manager.start_services()
            
            # 驗證服務是按順序啟動的（由於並行限制為1）
            assert len(startup_times) == 3
            # 由於並行限制，啟動時間應該有明顯間隔
            time_diffs = [startup_times[i+1][1] - startup_times[i][1] for i in range(len(startup_times)-1)]
            assert all(diff >= 0.05 for diff in time_diffs)  # 至少50ms間隔
    
    @pytest.mark.asyncio
    async def test_health_monitoring(self, dependency_manager):
        """測試健康監控"""
        service = ServiceNode("monitored-service", dependencies=set(), required=True)
        dependency_manager.register_service(service)
        
        # 初始健康檢查成功
        health_checker = AsyncMock(return_value=True)
        dependency_manager.register_health_checker("monitored-service", health_checker)
        
        with patch.object(dependency_manager, '_execute_service_startup') as mock_startup:
            mock_startup.return_value = asyncio.sleep(0.1)
            
            # 啟動服務
            await dependency_manager.start_services(["monitored-service"])
            
            # 等待健康監控開始
            await asyncio.sleep(0.1)
            
            # 模擬服務變為不健康
            health_checker.return_value = False
            
            # 等待健康檢查執行
            await asyncio.sleep(dependency_manager.config.health_check_interval + 1)
            
            # 驗證服務狀態更新
            status = dependency_manager.dependency_graph.status.get("monitored-service")
            assert status == ServiceStatus.UNHEALTHY
    
    @pytest.mark.asyncio
    async def test_service_shutdown(self, dependency_manager):
        """測試服務關閉"""
        # 註冊服務
        services = [
            ServiceNode("mongodb", dependencies=set(), required=True),
            ServiceNode("api", dependencies={"mongodb"}, required=True)
        ]
        
        for service in services:
            dependency_manager.register_service(service)
            dependency_manager.register_health_checker(service.name, AsyncMock(return_value=True))
        
        with patch.object(dependency_manager, '_execute_service_startup') as mock_startup:
            mock_startup.return_value = asyncio.sleep(0.1)
            
            # 啟動服務
            await dependency_manager.start_services()
            
            # 關閉服務
            shutdown_results = await dependency_manager.stop_services()
            
            # 驗證關閉結果
            assert len(shutdown_results) == 2
            assert all(shutdown_results.values())  # 所有服務都應該成功關閉
    
    def test_status_summary(self, dependency_manager):
        """測試狀態摘要"""
        service = ServiceNode("test-service", dependencies=set(), required=True)
        dependency_manager.register_service(service)
        
        summary = dependency_manager.get_status_summary()
        
        assert "manager_config" in summary
        assert "dependency_graph" in summary
        assert "health_checkers" in summary
        assert "monitoring_active" in summary
        
        assert summary["manager_config"]["max_parallel_starts"] == dependency_manager.config.max_parallel_starts
        assert "test-service" in summary["dependency_graph"]["service_status"]
    
    def test_configuration_save_load(self, dependency_manager, tmp_path):
        """測試配置保存和加載"""
        service = ServiceNode("test-service", dependencies={"mongodb"}, required=True)
        dependency_manager.register_service(service)
        
        config_file = tmp_path / "test_config.json"
        
        # 保存配置
        dependency_manager.save_configuration(str(config_file))
        
        # 驗證文件存在
        assert config_file.exists()
        
        # 驗證配置內容
        import json
        with open(config_file, 'r', encoding='utf-8') as f:
            config_data = json.load(f)
        
        assert "services" in config_data
        assert "manager_config" in config_data
        assert "test-service" in config_data["services"]
        assert config_data["services"]["test-service"]["dependencies"] == ["mongodb"]


class TestDependencyGraph:
    """依賴圖測試"""
    
    @pytest.fixture
    def dependency_graph(self):
        """測試用依賴圖"""
        return DependencyGraph()
    
    def test_service_addition(self, dependency_graph):
        """測試服務添加"""
        service = ServiceNode("test-service", dependencies={"mongodb"})
        dependency_graph.add_service(service)
        
        assert "test-service" in dependency_graph.nodes
        assert dependency_graph.status["test-service"] == ServiceStatus.PENDING
    
    def test_dependency_validation(self, dependency_graph):
        """測試依賴驗證"""
        # 添加有效依賴
        service1 = ServiceNode("mongodb", dependencies=set())
        service2 = ServiceNode("api", dependencies={"mongodb"})
        
        dependency_graph.add_service(service1)
        dependency_graph.add_service(service2)
        
        is_valid, errors = dependency_graph.validate_graph()
        assert is_valid
        assert len(errors) == 0
        
        # 添加無效依賴
        service3 = ServiceNode("invalid", dependencies={"nonexistent"})
        dependency_graph.add_service(service3)
        
        is_valid, errors = dependency_graph.validate_graph()
        assert not is_valid
        assert len(errors) > 0
    
    def test_circular_dependency_detection(self, dependency_graph):
        """測試循環依賴檢測"""
        # 創建循環依賴
        service1 = ServiceNode("service1", dependencies={"service2"})
        service2 = ServiceNode("service2", dependencies={"service1"})
        
        dependency_graph.add_service(service1)
        dependency_graph.add_service(service2)
        
        is_valid, errors = dependency_graph.validate_graph()
        assert not is_valid
        assert any("circular" in error.lower() for error in errors)
    
    def test_startup_order_calculation(self, dependency_graph):
        """測試啟動順序計算"""
        # 創建依賴鏈
        services = [
            ServiceNode("db", dependencies=set(), priority=1),
            ServiceNode("cache", dependencies=set(), priority=1),
            ServiceNode("api", dependencies={"db", "cache"}, priority=2),
            ServiceNode("web", dependencies={"api"}, priority=3)
        ]
        
        for service in services:
            dependency_graph.add_service(service)
        
        startup_order = dependency_graph.get_startup_order()
        
        # 驗證順序
        assert len(startup_order) == 3
        assert set(startup_order[0]) == {"db", "cache"}
        assert startup_order[1] == ["api"]
        assert startup_order[2] == ["web"]
    
    def test_ready_services_detection(self, dependency_graph):
        """測試就緒服務檢測"""
        services = [
            ServiceNode("db", dependencies=set()),
            ServiceNode("api", dependencies={"db"})
        ]
        
        for service in services:
            dependency_graph.add_service(service)
        
        # 初始狀態 - 只有db可以啟動
        ready = dependency_graph.get_ready_services()
        assert ready == ["db"]
        
        # db啟動完成後 - api可以啟動
        dependency_graph.update_service_status("db", ServiceStatus.HEALTHY)
        ready = dependency_graph.get_ready_services()
        assert ready == ["api"]
    
    def test_critical_path_calculation(self, dependency_graph):
        """測試關鍵路徑計算"""
        services = [
            ServiceNode("db", dependencies=set()),
            ServiceNode("cache", dependencies=set()),
            ServiceNode("api", dependencies={"db"}),
            ServiceNode("web", dependencies={"api"}),
            ServiceNode("monitor", dependencies={"cache"})
        ]
        
        for service in services:
            dependency_graph.add_service(service)
        
        critical_path = dependency_graph.get_critical_path()
        
        # 最長路徑應該是 db -> api -> web
        assert len(critical_path) == 3
        assert critical_path == ["db", "api", "web"]
    
    def test_redteam_dependency_graph_creation(self):
        """測試Red Team依賴圖創建"""
        graph = create_redteam_dependency_graph()
        
        # 驗證核心服務存在
        assert "mongodb" in graph.nodes
        assert "redis" in graph.nodes
        assert "redteam-api" in graph.nodes
        assert "prometheus" in graph.nodes
        
        # 驗證依賴關係
        assert "mongodb" in graph.nodes["redteam-api"].dependencies
        assert "redis" in graph.nodes["redteam-api"].dependencies
        assert "redteam-api" in graph.nodes["prometheus"].dependencies
        
        # 驗證圖的有效性
        is_valid, errors = graph.validate_graph()
        assert is_valid, f"Graph validation failed: {errors}"


class TestDependencyWaiter:
    """依賴等待器測試"""
    
    @pytest.fixture
    def dependency_waiter(self):
        """測試用依賴等待器"""
        return DependencyWaiter()
    
    def test_dependency_addition(self, dependency_waiter):
        """測試依賴添加"""
        check = DependencyCheck(
            name="test-dependency",
            check_function=lambda: True,
            timeout=10,
            required=True
        )
        
        dependency_waiter.add_dependency(check)
        
        assert "test-dependency" in dependency_waiter.dependencies
        assert dependency_waiter.status["test-dependency"] == DependencyStatus.WAITING
    
    @pytest.mark.asyncio
    async def test_successful_dependency_wait(self, dependency_waiter):
        """測試成功的依賴等待"""
        # 添加總是成功的依賴檢查
        check = DependencyCheck(
            name="success-dependency",
            check_function=lambda: True,
            timeout=5,
            max_retries=3,
            required=True
        )
        
        dependency_waiter.add_dependency(check)
        
        result = await dependency_waiter.wait_for_dependencies(timeout=10)
        
        assert result is True
        assert dependency_waiter.status["success-dependency"] == DependencyStatus.READY
    
    @pytest.mark.asyncio
    async def test_failed_dependency_wait(self, dependency_waiter):
        """測試失敗的依賴等待"""
        # 添加總是失敗的依賴檢查
        check = DependencyCheck(
            name="fail-dependency",
            check_function=lambda: False,
            timeout=1,
            max_retries=2,
            retry_interval=0.1,
            required=True
        )
        
        dependency_waiter.add_dependency(check)
        
        result = await dependency_waiter.wait_for_dependencies(timeout=5)
        
        assert result is False
        assert dependency_waiter.status["fail-dependency"] == DependencyStatus.FAILED
    
    @pytest.mark.asyncio
    async def test_optional_dependency_failure(self, dependency_waiter):
        """測試可選依賴失敗"""
        # 添加必需和可選依賴
        required_check = DependencyCheck(
            name="required-dependency",
            check_function=lambda: True,
            required=True
        )
        
        optional_check = DependencyCheck(
            name="optional-dependency",
            check_function=lambda: False,
            timeout=1,
            max_retries=1,
            retry_interval=0.1,
            required=False
        )
        
        dependency_waiter.add_dependency(required_check)
        dependency_waiter.add_dependency(optional_check)
        
        result = await dependency_waiter.wait_for_dependencies(timeout=5)
        
        # 應該成功，因為必需依賴成功了
        assert result is True
        assert dependency_waiter.status["required-dependency"] == DependencyStatus.READY
        assert dependency_waiter.status["optional-dependency"] == DependencyStatus.FAILED
    
    @pytest.mark.asyncio
    async def test_async_dependency_check(self, dependency_waiter):
        """測試異步依賴檢查"""
        async def async_check():
            await asyncio.sleep(0.1)
            return True
        
        check = DependencyCheck(
            name="async-dependency",
            check_function=async_check,
            timeout=5,
            required=True
        )
        
        dependency_waiter.add_dependency(check)
        
        result = await dependency_waiter.wait_for_dependencies(timeout=10)
        
        assert result is True
        assert dependency_waiter.status["async-dependency"] == DependencyStatus.READY
    
    def test_status_summary(self, dependency_waiter):
        """測試狀態摘要"""
        checks = [
            DependencyCheck("dep1", lambda: True, required=True),
            DependencyCheck("dep2", lambda: False, required=False)
        ]
        
        for check in checks:
            dependency_waiter.add_dependency(check)
        
        summary = dependency_waiter.get_status_summary()
        
        assert "dependencies" in summary
        assert "summary" in summary
        assert len(summary["dependencies"]) == 2
        assert summary["summary"]["total"] == 2
        assert summary["summary"]["waiting"] == 2


class TestIntegrationScenarios:
    """整合場景測試"""
    
    @pytest.mark.asyncio
    async def test_full_redteam_startup_scenario(self):
        """測試完整的Red Team啟動場景"""
        # 創建管理器和依賴圖
        config = ManagerConfig(
            max_parallel_starts=3,
            failure_strategy=FailureStrategy.SKIP_OPTIONAL,
            timeout_config=DependencyTimeout(
                service_startup=10,
                health_check=5,
                dependency_wait=30
            )
        )
        
        manager = SmartDependencyManager(config)
        
        # 使用預定義的Red Team依賴圖
        redteam_graph = create_redteam_dependency_graph()
        manager.dependency_graph = redteam_graph
        
        # 設置模擬健康檢查器
        mock_checkers = {
            "mongodb": AsyncMock(return_value=True),
            "redis": AsyncMock(return_value=True),
            "redteam-api": AsyncMock(return_value=True),
            "prometheus": AsyncMock(return_value=True),
            "grafana": AsyncMock(return_value=True)
        }
        
        for service, checker in mock_checkers.items():
            manager.register_health_checker(service, checker)
        
        # 模擬服務啟動
        with patch.object(manager, '_execute_service_startup') as mock_startup:
            mock_startup.return_value = asyncio.sleep(0.1)
            
            # 啟動核心服務
            core_services = ["mongodb", "redis", "redteam-api"]
            results = await manager.start_services(core_services)
            
            # 驗證核心服務啟動成功
            for service in core_services:
                assert results[service].status == ServiceStatus.HEALTHY
            
            # 驗證啟動順序
            assert results["mongodb"].start_time <= results["redteam-api"].start_time
            assert results["redis"].start_time <= results["redteam-api"].start_time
    
    @pytest.mark.asyncio
    async def test_failure_recovery_scenario(self):
        """測試失敗恢復場景"""
        config = ManagerConfig(
            failure_strategy=FailureStrategy.CONTINUE,
            timeout_config=DependencyTimeout(health_check=2)
        )
        
        manager = SmartDependencyManager(config)
        
        # 註冊服務
        services = [
            ServiceNode("stable-service", dependencies=set(), required=True),
            ServiceNode("failing-service", dependencies=set(), required=False),
            ServiceNode("dependent-service", dependencies={"stable-service"}, required=True)
        ]
        
        for service in services:
            manager.register_service(service)
        
        # 設置健康檢查器 - failing-service失敗
        manager.register_health_checker("stable-service", AsyncMock(return_value=True))
        manager.register_health_checker("failing-service", AsyncMock(return_value=False))
        manager.register_health_checker("dependent-service", AsyncMock(return_value=True))
        
        with patch.object(manager, '_execute_service_startup') as mock_startup:
            mock_startup.return_value = asyncio.sleep(0.1)
            
            results = await manager.start_services()
            
            # 驗證穩定服務和依賴服務成功，失敗服務失敗
            assert results["stable-service"].status == ServiceStatus.HEALTHY
            assert results["dependent-service"].status == ServiceStatus.HEALTHY
            assert results["failing-service"].status in [ServiceStatus.FAILED, ServiceStatus.TIMEOUT]