"""
Docker Compose 整合模組
Docker Compose integration module for smart dependency management
"""
import asyncio
import logging
import subprocess
import yaml
import json
import time
from typing import Dict, List, Optional, Any
from pathlib import Path

from .smart_dependency_manager import SmartDependencyManager
from .dependency_graph import ServiceNode, ServiceStatus


logger = logging.getLogger(__name__)


class DockerComposeIntegration:
    """Docker Compose 整合類"""
    
    def __init__(self, compose_file: str = "docker-compose.yml", project_name: str = None):
        self.compose_file = Path(compose_file)
        self.project_name = project_name or "redteam-automation"
        self.logger = logging.getLogger(__name__)
        
        if not self.compose_file.exists():
            raise FileNotFoundError(f"Docker Compose file not found: {compose_file}")
    
    def parse_compose_file(self) -> Dict[str, Any]:
        """解析 Docker Compose 文件"""
        with open(self.compose_file, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    def extract_dependency_graph(self) -> List[ServiceNode]:
        """從 Docker Compose 文件提取依賴關係圖"""
        compose_data = self.parse_compose_file()
        services = compose_data.get('services', {})
        
        service_nodes = []
        
        for service_name, service_config in services.items():
            # 提取依賴關係
            dependencies = set()
            
            # depends_on 依賴
            if 'depends_on' in service_config:
                if isinstance(service_config['depends_on'], list):
                    dependencies.update(service_config['depends_on'])
                elif isinstance(service_config['depends_on'], dict):
                    dependencies.update(service_config['depends_on'].keys())
            
            # 從環境變數或標籤判斷是否為必需服務
            required = True
            if 'labels' in service_config:
                labels = service_config['labels']
                if isinstance(labels, list):
                    for label in labels:
                        if 'required=false' in label.lower():
                            required = False
                elif isinstance(labels, dict):
                    required = labels.get('required', 'true').lower() != 'false'
            
            # 從健康檢查配置提取超時設定
            health_check_timeout = 30
            startup_timeout = 120
            
            if 'healthcheck' in service_config:
                healthcheck = service_config['healthcheck']
                if 'timeout' in healthcheck:
                    timeout_str = healthcheck['timeout']
                    # 解析如 "30s" 格式的超時
                    if timeout_str.endswith('s'):
                        health_check_timeout = int(timeout_str[:-1])
                
                if 'start_period' in healthcheck:
                    start_period_str = healthcheck['start_period']
                    if start_period_str.endswith('s'):
                        startup_timeout = int(start_period_str[:-1])
            
            service_node = ServiceNode(
                name=service_name,
                dependencies=dependencies,
                required=required,
                startup_timeout=startup_timeout,
                health_check_timeout=health_check_timeout,
                priority=self._calculate_service_priority(service_name)
            )
            
            service_nodes.append(service_node)
        
        return service_nodes 
   
    def _calculate_service_priority(self, service_name: str) -> int:
        """計算服務優先級"""
        # 基於服務名稱的優先級規則
        priority_map = {
            'mongodb': 1,
            'redis': 1,
            'postgres': 1,
            'mysql': 1,
            'api': 2,
            'backend': 2,
            'app': 2,
            'prometheus': 3,
            'grafana': 4,
            'alertmanager': 4,
            'nginx': 5,
            'frontend': 5
        }
        
        # 檢查服務名稱中是否包含關鍵字
        for keyword, priority in priority_map.items():
            if keyword in service_name.lower():
                return priority
        
        return 10  # 預設優先級
    
    async def start_service(self, service_name: str, profiles: List[str] = None) -> bool:
        """啟動單個服務"""
        try:
            cmd = [
                'docker-compose',
                '-f', str(self.compose_file),
                '-p', self.project_name
            ]
            
            # 添加 profiles 支援
            if profiles:
                for profile in profiles:
                    cmd.extend(['--profile', profile])
            
            cmd.extend(['up', '-d', '--no-deps', service_name])
            
            self.logger.info(f"Starting service {service_name}: {' '.join(cmd)}")
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                self.logger.info(f"Service {service_name} started successfully")
                return True
            else:
                error_msg = stderr.decode().strip()
                self.logger.error(f"Failed to start service {service_name}: {error_msg}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error starting service {service_name}: {e}")
            return False
    
    async def stop_service(self, service_name: str) -> bool:
        """停止單個服務"""
        try:
            cmd = [
                'docker-compose',
                '-f', str(self.compose_file),
                '-p', self.project_name,
                'stop', service_name
            ]
            
            self.logger.info(f"Stopping service {service_name}: {' '.join(cmd)}")
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                self.logger.info(f"Service {service_name} stopped successfully")
                return True
            else:
                self.logger.error(f"Failed to stop service {service_name}: {stderr.decode()}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error stopping service {service_name}: {e}")
            return False
    
    async def check_service_health(self, service_name: str) -> bool:
        """檢查服務健康狀態"""
        try:
            # 檢查容器狀態
            cmd = [
                'docker-compose',
                '-f', str(self.compose_file),
                '-p', self.project_name,
                'ps', '-q', service_name
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode != 0 or not stdout.strip():
                return False
            
            container_id = stdout.decode().strip()
            
            # 檢查容器健康狀態
            inspect_cmd = ['docker', 'inspect', container_id]
            
            process = await asyncio.create_subprocess_exec(
                *inspect_cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            if process.returncode == 0:
                import json
                container_info = json.loads(stdout.decode())[0]
                
                # 檢查容器狀態
                state = container_info.get('State', {})
                if not state.get('Running', False):
                    return False
                
                # 檢查健康狀態（如果有配置）
                health = state.get('Health', {})
                if health:
                    return health.get('Status') == 'healthy'
                
                # 如果沒有健康檢查，檢查容器是否正在運行
                return True
            
            return False
            
        except Exception as e:
            self.logger.debug(f"Health check failed for {service_name}: {e}")
            return False


class SmartDockerComposeManager:
    """智慧 Docker Compose 管理器"""
    
    def __init__(self, compose_file: str = "docker-compose.yml", project_name: str = None):
        self.docker_integration = DockerComposeIntegration(compose_file, project_name)
        self.dependency_manager = SmartDependencyManager()
        self.logger = logging.getLogger(__name__)
        self.startup_profiles = []  # 啟動時使用的 profiles
        
        # 初始化依賴圖
        self._initialize_dependency_graph()
    
    def _initialize_dependency_graph(self):
        """初始化依賴圖"""
        try:
            service_nodes = self.docker_integration.extract_dependency_graph()
            
            for service_node in service_nodes:
                self.dependency_manager.register_service(service_node)
                
                # 註冊健康檢查器
                self.dependency_manager.register_health_checker(
                    service_node.name,
                    lambda name=service_node.name: self.docker_integration.check_service_health(name)
                )
            
            self.logger.info(f"Initialized dependency graph with {len(service_nodes)} services")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize dependency graph: {e}")
            raise
    
    async def start_services(self, services: List[str] = None) -> Dict[str, Any]:
        """啟動服務"""
        # 重寫服務啟動邏輯以使用 Docker Compose
        original_execute_startup = self.dependency_manager._execute_service_startup
        
        async def docker_execute_startup(service_name: str):
            return await self.docker_integration.start_service(service_name)
        
        self.dependency_manager._execute_service_startup = docker_execute_startup
        
        try:
            return await self.dependency_manager.start_services(services)
        finally:
            # 恢復原始方法
            self.dependency_manager._execute_service_startup = original_execute_startup
    
    async def stop_services(self, services: List[str] = None) -> Dict[str, bool]:
        """停止服務"""
        # 重寫服務停止邏輯以使用 Docker Compose
        original_stop_service = self.dependency_manager._stop_single_service
        
        async def docker_stop_service(service_name: str):
            return await self.docker_integration.stop_service(service_name)
        
        self.dependency_manager._stop_single_service = docker_stop_service
        
        try:
            return await self.dependency_manager.stop_services(services)
        finally:
            # 恢復原始方法
            self.dependency_manager._stop_single_service = original_stop_service
    
    def get_compose_status(self) -> Dict[str, Any]:
        """獲取 Compose 狀態"""
        try:
            compose_data = self.docker_integration.parse_compose_file()
            dependency_summary = self.dependency_manager.get_status_summary()
            
            return {
                "compose_file": str(self.docker_integration.compose_file),
                "project_name": self.docker_integration.project_name,
                "services_count": len(compose_data.get('services', {})),
                "dependency_manager": dependency_summary
            }
            
        except Exception as e:
            self.logger.error(f"Failed to get compose status: {e}")
            return {"error": str(e)}
    
    def set_startup_profiles(self, profiles: List[str]):
        """設定啟動時使用的 profiles"""
        self.startup_profiles = profiles
        self.logger.info(f"Set startup profiles: {profiles}")
    
    async def start_services_optimized(self, services: List[str] = None, 
                                     use_profiles: bool = True) -> Dict[str, Any]:
        """優化的服務啟動流程"""
        # 重寫服務啟動邏輯以使用優化的 Docker Compose
        original_execute_startup = self.dependency_manager._execute_service_startup
        
        async def optimized_docker_startup(service_name: str):
            profiles = self.startup_profiles if use_profiles else None
            success = await self.docker_integration.start_service(service_name, profiles)
            if not success:
                raise Exception(f"Failed to start service {service_name}")
            return success
        
        self.dependency_manager._execute_service_startup = optimized_docker_startup
        
        try:
            return await self.dependency_manager.start_services(services)
        finally:
            # 恢復原始方法
            self.dependency_manager._execute_service_startup = original_execute_startup
    
    async def validate_compose_configuration(self) -> Dict[str, Any]:
        """驗證 Docker Compose 配置"""
        try:
            # 檢查配置文件語法
            cmd = [
                'docker-compose',
                '-f', str(self.docker_integration.compose_file),
                'config'
            ]
            
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await process.communicate()
            
            validation_result = {
                "valid": process.returncode == 0,
                "errors": [],
                "warnings": [],
                "services": []
            }
            
            if process.returncode == 0:
                # 解析配置成功
                try:
                    config_data = yaml.safe_load(stdout.decode())
                    services = config_data.get('services', {})
                    validation_result["services"] = list(services.keys())
                    
                    # 檢查常見問題
                    for service_name, service_config in services.items():
                        # 檢查健康檢查配置
                        if 'healthcheck' not in service_config:
                            validation_result["warnings"].append(
                                f"Service {service_name} has no health check configured"
                            )
                        
                        # 檢查依賴關係
                        if 'depends_on' in service_config:
                            depends_on = service_config['depends_on']
                            if isinstance(depends_on, dict):
                                for dep, condition in depends_on.items():
                                    if dep not in services:
                                        validation_result["errors"].append(
                                            f"Service {service_name} depends on non-existent service {dep}"
                                        )
                            elif isinstance(depends_on, list):
                                for dep in depends_on:
                                    if dep not in services:
                                        validation_result["errors"].append(
                                            f"Service {service_name} depends on non-existent service {dep}"
                                        )
                    
                except Exception as e:
                    validation_result["warnings"].append(f"Could not parse config output: {e}")
            else:
                # 配置錯誤
                error_output = stderr.decode().strip()
                validation_result["errors"].append(error_output)
            
            return validation_result
            
        except Exception as e:
            return {
                "valid": False,
                "errors": [f"Validation failed: {str(e)}"],
                "warnings": [],
                "services": []
            }
    
    async def optimize_health_checks(self) -> Dict[str, Any]:
        """優化健康檢查配置"""
        try:
            compose_data = self.docker_integration.parse_compose_file()
            services = compose_data.get('services', {})
            
            optimizations = {
                "applied": [],
                "recommendations": [],
                "errors": []
            }
            
            for service_name, service_config in services.items():
                if 'healthcheck' in service_config:
                    healthcheck = service_config['healthcheck']
                    
                    # 檢查超時設定
                    timeout = healthcheck.get('timeout', '30s')
                    interval = healthcheck.get('interval', '30s')
                    retries = healthcheck.get('retries', 3)
                    
                    # 建議優化
                    if timeout.endswith('s') and int(timeout[:-1]) > 30:
                        optimizations["recommendations"].append(
                            f"Service {service_name}: Consider reducing health check timeout from {timeout} to 30s"
                        )
                    
                    if interval.endswith('s') and int(interval[:-1]) < 15:
                        optimizations["recommendations"].append(
                            f"Service {service_name}: Consider increasing health check interval from {interval} to 15s"
                        )
                    
                    if retries > 5:
                        optimizations["recommendations"].append(
                            f"Service {service_name}: Consider reducing health check retries from {retries} to 5"
                        )
                else:
                    optimizations["recommendations"].append(
                        f"Service {service_name}: Add health check configuration"
                    )
            
            return optimizations
            
        except Exception as e:
            return {
                "applied": [],
                "recommendations": [],
                "errors": [f"Health check optimization failed: {str(e)}"]
            }
    
    async def test_startup_flow(self, services: List[str] = None) -> Dict[str, Any]:
        """測試完整的容器堆疊啟動流程"""
        test_result = {
            "success": False,
            "startup_time": 0,
            "service_results": {},
            "errors": [],
            "warnings": []
        }
        
        start_time = time.time()
        
        try:
            # 首先驗證配置
            validation = await self.validate_compose_configuration()
            if not validation["valid"]:
                test_result["errors"].extend(validation["errors"])
                return test_result
            
            # 停止所有服務以確保乾淨的測試環境
            await self.stop_services()
            await asyncio.sleep(5)  # 等待服務完全停止
            
            # 啟動服務
            startup_results = await self.start_services_optimized(services)
            
            # 檢查啟動結果
            all_successful = True
            for service, result in startup_results.items():
                test_result["service_results"][service] = {
                    "status": result.status.value,
                    "duration": result.duration,
                    "retry_count": result.retry_count,
                    "error": result.error_message
                }
                
                if result.status != ServiceStatus.HEALTHY:
                    all_successful = False
                    if result.error_message:
                        test_result["errors"].append(f"{service}: {result.error_message}")
            
            test_result["success"] = all_successful
            test_result["startup_time"] = time.time() - start_time
            
            if all_successful:
                self.logger.info(f"Startup flow test completed successfully in {test_result['startup_time']:.1f}s")
            else:
                self.logger.warning(f"Startup flow test completed with errors in {test_result['startup_time']:.1f}s")
            
        except Exception as e:
            test_result["errors"].append(f"Startup flow test failed: {str(e)}")
            test_result["startup_time"] = time.time() - start_time
            self.logger.error(f"Startup flow test failed: {e}")
        
        return test_result