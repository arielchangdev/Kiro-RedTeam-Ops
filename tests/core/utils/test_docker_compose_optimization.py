"""
測試 Docker Compose 優化功能
Tests for Docker Compose optimization functionality
"""
import pytest
import asyncio
import tempfile
import yaml
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock

from src.core.utils.docker_compose_integration import SmartDockerComposeManager, DockerComposeIntegration
from src.core.utils.compose_optimizer import ComposeOptimizer
from src.core.utils.dependency_graph import ServiceStatus


class TestDockerComposeOptimization:
    """Docker Compose 優化測試"""
    
    @pytest.fixture
    def sample_compose_config(self):
        """示例 Docker Compose 配置"""
        return {
            "version": "3.8",
            "services": {
                "mongodb": {
                    "image": "mongo:7.0",
                    "ports": ["27017:27017"],
                    "healthcheck": {
                        "test": ["CMD", "mongosh", "--eval", "db.adminCommand('ping')"],
                        "interval": "30s",
                        "timeout": "10s",
                        "retries": 3,
                        "start_period": "20s"
                    }
                },
                "redis": {
                    "image": "redis:7.2-alpine",
                    "ports": ["6379:6379"],
                    "healthcheck": {
                        "test": ["CMD", "redis-cli", "ping"],
                        "interval": "30s",
                        "timeout": "5s",
                        "retries": 3,
                        "start_period": "10s"
                    }
                },
                "api": {
                    "build": ".",
                    "ports": ["8000:8000"],
                    "depends_on": {
                        "mongodb": {"condition": "service_healthy"},
                        "redis": {"condition": "service_healthy"}
                    },
                    "healthcheck": {
                        "test": ["CMD", "curl", "-f", "http://localhost:8000/health"],
                        "interval": "30s",
                        "timeout": "15s",
                        "retries": 3,
                        "start_period": "45s"
                    }
                }
            }
        }
    
    @pytest.fixture
    def temp_compose_file(self, sample_compose_config):
        """創建臨時 Docker Compose 文件"""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            yaml.dump(sample_compose_config, f)
            yield f.name
        Path(f.name).unlink()
    
    def test_dependency_graph_extraction(self, temp_compose_file):
        """測試依賴關係圖提取"""
        integration = DockerComposeIntegration(temp_compose_file)
        service_nodes = integration.extract_dependency_graph()
        
        assert len(service_nodes) == 3
        
        # 檢查服務節點
        service_names = {node.name for node in service_nodes}
        assert service_names == {"mongodb", "redis", "api"}
        
        # 檢查依賴關係
        api_node = next(node for node in service_nodes if node.name == "api")
        assert api_node.dependencies == {"mongodb", "redis"}
        
        # 檢查優先級
        mongodb_node = next(node for node in service_nodes if node.name == "mongodb")
        redis_node = next(node for node in service_nodes if node.name == "redis")
        
        assert mongodb_node.priority == 1  # 資料庫服務優先級最高
        assert redis_node.priority == 1
        assert api_node.priority == 2  # API 服務優先級較低
    
    @pytest.mark.asyncio
    async def test_configuration_validation(self, temp_compose_file):
        """測試配置驗證"""
        manager = SmartDockerComposeManager(temp_compose_file)
        
        with patch('asyncio.create_subprocess_exec') as mock_subprocess:
            # 模擬成功的配置驗證
            mock_process = Mock()
            mock_process.returncode = 0
            mock_process.communicate = AsyncMock(return_value=(
                yaml.dump({
                    "services": {
                        "mongodb": {"image": "mongo:7.0"},
                        "redis": {"image": "redis:7.2-alpine"},
                        "api": {"build": "."}
                    }
                }).encode(),
                b""
            ))
            mock_subprocess.return_value = mock_process
            
            validation = await manager.validate_compose_configuration()
            
            assert validation["valid"] is True
            assert len(validation["services"]) == 3
            assert "mongodb" in validation["services"]
            assert "redis" in validation["services"]
            assert "api" in validation["services"]
    
    @pytest.mark.asyncio
    async def test_health_check_optimization(self, temp_compose_file):
        """測試健康檢查優化"""
        manager = SmartDockerComposeManager(temp_compose_file)
        
        optimization = await manager.optimize_health_checks()
        
        assert "recommendations" in optimization
        assert "errors" in optimization
        assert "applied" in optimization
        
        # 應該沒有錯誤，因為配置是有效的
        assert len(optimization["errors"]) == 0
    
    @pytest.mark.asyncio
    async def test_startup_flow_simulation(self, temp_compose_file):
        """測試啟動流程模擬"""
        manager = SmartDockerComposeManager(temp_compose_file)
        
        with patch.object(manager, 'stop_services', return_value={}), \
             patch.object(manager, 'start_services_optimized') as mock_start:
            
            # 模擬成功的啟動結果
            from src.core.utils.dependency_graph import StartupResult
            mock_start.return_value = {
                "mongodb": StartupResult(
                    service="mongodb",
                    status=ServiceStatus.HEALTHY,
                    start_time=1000,
                    end_time=1030,
                    retry_count=0
                ),
                "redis": StartupResult(
                    service="redis", 
                    status=ServiceStatus.HEALTHY,
                    start_time=1000,
                    end_time=1025,
                    retry_count=0
                ),
                "api": StartupResult(
                    service="api",
                    status=ServiceStatus.HEALTHY,
                    start_time=1030,
                    end_time=1060,
                    retry_count=0
                )
            }
            
            test_result = await manager.test_startup_flow()
            
            assert test_result["success"] is True
            assert test_result["startup_time"] > 0
            assert len(test_result["service_results"]) == 3
            assert all(
                result["status"] == "healthy" 
                for result in test_result["service_results"].values()
            )
    
    def test_compose_optimizer_config_recommendation(self):
        """測試配置推薦"""
        optimizer = ComposeOptimizer()
        
        # 測試不同環境的推薦
        assert "minimal" in optimizer.get_recommended_config("testing")
        assert "optimized" in optimizer.get_recommended_config("production")
        assert "dev" in optimizer.get_recommended_config("development")
        assert "optimized" in optimizer.get_recommended_config("staging")
    
    @pytest.mark.asyncio
    async def test_compose_optimizer_analysis(self, temp_compose_file):
        """測試配置分析"""
        optimizer = ComposeOptimizer()
        
        with patch.object(SmartDockerComposeManager, 'validate_compose_configuration') as mock_validate, \
             patch.object(SmartDockerComposeManager, 'optimize_health_checks') as mock_health:
            
            mock_validate.return_value = {
                "valid": True,
                "errors": [],
                "warnings": ["Service api has no resource limits"],
                "services": ["mongodb", "redis", "api"]
            }
            
            mock_health.return_value = {
                "recommendations": ["Consider reducing timeout for api service"],
                "errors": [],
                "applied": []
            }
            
            analysis = await optimizer.analyze_current_config(temp_compose_file)
            
            assert analysis["config_file"] == temp_compose_file
            assert analysis["validation"]["valid"] is True
            assert len(analysis["recommendations"]) > 0
    
    def test_startup_script_generation(self):
        """測試啟動腳本生成"""
        optimizer = ComposeOptimizer()
        
        # 測試生產環境腳本
        script = optimizer.generate_startup_script("docker-compose.yml", "production")
        
        assert "#!/bin/bash" in script
        assert "docker-compose" in script
        assert "mongodb redis" in script  # 核心服務先啟動
        assert "redteam-api" in script
        assert "monitoring" in script  # 生產環境包含監控
        
        # 測試開發環境腳本
        dev_script = optimizer.generate_startup_script("docker-compose.yml", "development")
        
        assert "management" in dev_script  # 開發環境包含管理服務
        assert "MongoDB Express" in dev_script
    
    @pytest.mark.asyncio
    async def test_service_startup_with_profiles(self, temp_compose_file):
        """測試帶 profiles 的服務啟動"""
        integration = DockerComposeIntegration(temp_compose_file)
        
        with patch('asyncio.create_subprocess_exec') as mock_subprocess:
            mock_process = Mock()
            mock_process.returncode = 0
            mock_process.communicate = AsyncMock(return_value=(b"", b""))
            mock_subprocess.return_value = mock_process
            
            # 測試帶 profiles 的啟動
            success = await integration.start_service("api", profiles=["monitoring", "management"])
            
            assert success is True
            
            # 檢查命令是否包含 profiles
            call_args = mock_subprocess.call_args[0]
            full_command_list = list(call_args)
            assert "--profile" in full_command_list
            assert "monitoring" in full_command_list
            assert "management" in full_command_list
    
    @pytest.mark.asyncio
    async def test_error_handling_in_validation(self):
        """測試驗證過程中的錯誤處理"""
        # 測試不存在的文件
        with pytest.raises(FileNotFoundError):
            DockerComposeIntegration("nonexistent.yml")
        
        # 測試無效的配置文件
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
            f.write("invalid: yaml: content: [")
            invalid_file = f.name
        
        try:
            integration = DockerComposeIntegration(invalid_file)
            with pytest.raises(yaml.YAMLError):
                integration.parse_compose_file()
        finally:
            Path(invalid_file).unlink()
    
    def test_service_priority_calculation(self, temp_compose_file):
        """測試服務優先級計算"""
        integration = DockerComposeIntegration(temp_compose_file)
        
        # 測試不同服務類型的優先級
        assert integration._calculate_service_priority("mongodb") == 1
        assert integration._calculate_service_priority("redis") == 1
        assert integration._calculate_service_priority("postgres") == 1
        assert integration._calculate_service_priority("api") == 2
        assert integration._calculate_service_priority("backend") == 2
        assert integration._calculate_service_priority("prometheus") == 3
        assert integration._calculate_service_priority("grafana") == 4
        assert integration._calculate_service_priority("nginx") == 5
        assert integration._calculate_service_priority("unknown-service") == 10
    
    @pytest.mark.asyncio
    async def test_configuration_optimization_workflow(self, temp_compose_file):
        """測試完整的配置優化工作流程"""
        optimizer = ComposeOptimizer()
        
        with patch.object(optimizer, 'analyze_current_config') as mock_analyze:
            mock_analyze.return_value = {
                "config_file": temp_compose_file,
                "validation": {"valid": True, "errors": [], "warnings": []},
                "health_checks": {"recommendations": [], "errors": [], "applied": []},
                "recommendations": []
            }
            
            result = await optimizer.optimize_configuration(temp_compose_file)
            
            assert result["success"] is True
            assert result["source_config"] == temp_compose_file
            assert "target_config" in result
            assert "optimizations_applied" in result


class TestOptimizedConfigurations:
    """測試優化後的配置文件"""
    
    def test_optimized_compose_exists(self):
        """測試優化配置文件是否存在"""
        optimized_file = Path("docker-compose.optimized.yml")
        assert optimized_file.exists(), "Optimized Docker Compose file should exist"
    
    def test_minimal_compose_exists(self):
        """測試最小配置文件是否存在"""
        minimal_file = Path("docker-compose.minimal.yml")
        assert minimal_file.exists(), "Minimal Docker Compose file should exist"
    
    def test_optimized_prometheus_config_exists(self):
        """測試優化的 Prometheus 配置是否存在"""
        prometheus_config = Path("docker/prometheus/prometheus-optimized.yml")
        assert prometheus_config.exists(), "Optimized Prometheus config should exist"
    
    def test_optimized_compose_structure(self):
        """測試優化配置的結構"""
        optimized_file = Path("docker-compose.optimized.yml")
        if optimized_file.exists():
            with open(optimized_file) as f:
                config = yaml.safe_load(f)
            
            services = config.get("services", {})
            
            # 檢查核心服務存在
            assert "mongodb" in services
            assert "redis" in services
            assert "redteam-api" in services
            
            # 檢查依賴關係配置
            api_service = services.get("redteam-api", {})
            depends_on = api_service.get("depends_on", {})
            
            assert "mongodb" in depends_on
            assert "redis" in depends_on
            
            # 檢查健康檢查配置
            for service_name, service_config in services.items():
                if service_name in ["mongodb", "redis", "redteam-api"]:
                    assert "healthcheck" in service_config, f"Service {service_name} should have healthcheck"
    
    def test_minimal_compose_structure(self):
        """測試最小配置的結構"""
        minimal_file = Path("docker-compose.minimal.yml")
        if minimal_file.exists():
            with open(minimal_file) as f:
                config = yaml.safe_load(f)
            
            services = config.get("services", {})
            
            # 最小配置應該只包含核心服務
            expected_services = {"mongodb", "redis", "redteam-api"}
            actual_services = set(services.keys())
            
            assert actual_services == expected_services, f"Minimal config should only have {expected_services}, got {actual_services}"
    
    def test_prometheus_optimized_config_structure(self):
        """測試優化的 Prometheus 配置結構"""
        prometheus_config = Path("docker/prometheus/prometheus-optimized.yml")
        if prometheus_config.exists():
            with open(prometheus_config) as f:
                config = yaml.safe_load(f)
            
            # 檢查基本結構
            assert "global" in config
            assert "scrape_configs" in config
            
            # 檢查抓取配置
            scrape_configs = config["scrape_configs"]
            job_names = {job["job_name"] for job in scrape_configs}
            
            # 應該包含基本的監控目標
            assert "prometheus" in job_names
            assert "redteam-api" in job_names
            
            # 檢查全局配置
            global_config = config["global"]
            assert "scrape_interval" in global_config
            assert "evaluation_interval" in global_config