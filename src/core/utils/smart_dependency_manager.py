"""
智慧依賴管理器
Smart dependency manager with timeout and failure handling
"""
import asyncio
import logging
import time
from typing import Dict, List, Optional, Callable, Any, Set
from dataclasses import dataclass
from enum import Enum
import json
from pathlib import Path

from .dependency_graph import DependencyGraph, ServiceNode, ServiceStatus, StartupResult
from .dependency_waiter import DependencyCheck, check_mongodb_connection, check_redis_connection, check_port_available

logger = logging.getLogger(__name__)


class FailureStrategy(Enum):
    """失敗處理策略"""
    ABORT = "abort"  # 中止所有操作
    CONTINUE = "continue"  # 繼續其他服務
    RETRY = "retry"  # 重試失敗的服務
    SKIP_OPTIONAL = "skip_optional"  # 跳過可選服務


@dataclass
class DependencyTimeout:
    """依賴超時配置"""
    service_startup: int = 120  # 服務啟動超時
    health_check: int = 30  # 健康檢查超時
    dependency_wait: int = 300  # 依賴等待總超時
    retry_interval: int = 5  # 重試間隔


@dataclass
class ManagerConfig:
    """管理器配置"""
    max_parallel_starts: int = 3  # 最大並行啟動數
    failure_strategy: FailureStrategy = FailureStrategy.SKIP_OPTIONAL
    timeout_config: DependencyTimeout = None
    enable_health_monitoring: bool = True
    health_check_interval: int = 30
    
    def __post_init__(self):
        if self.timeout_config is None:
            self.timeout_config = DependencyTimeout()


class SmartDependencyManager:
    """智慧依賴管理器"""
    
    def __init__(self, config: ManagerConfig = None):
        self.config = config or ManagerConfig()
        self.dependency_graph = DependencyGraph()
        self.health_checkers: Dict[str, Callable] = {}
        self.startup_tasks: Dict[str, asyncio.Task] = {}
        self.monitoring_task: Optional[asyncio.Task] = None
        self.logger = logging.getLogger(__name__)
        
        # 註冊預設健康檢查器
        self._register_default_health_checkers()
    
    def _register_default_health_checkers(self):
        """註冊預設健康檢查器"""
        self.health_checkers.update({
            "mongodb": self._check_mongodb_health,
            "redis": self._check_redis_health,
            "redteam-api": self._check_api_health,
            "prometheus": self._check_prometheus_health,
            "grafana": self._check_grafana_health,
            "alertmanager": self._check_alertmanager_health
        })
    
    def register_service(self, service: ServiceNode):
        """註冊服務"""
        self.dependency_graph.add_service(service)
        self.logger.info(f"Registered service: {service.name}")
    
    def register_health_checker(self, service_name: str, checker: Callable):
        """註冊健康檢查器"""
        self.health_checkers[service_name] = checker
        self.logger.info(f"Registered health checker for: {service_name}")
    
    async def start_services(self, services: List[str] = None) -> Dict[str, StartupResult]:
        """啟動服務"""
        # 驗證依賴圖
        is_valid, errors = self.dependency_graph.validate_graph()
        if not is_valid:
            raise ValueError(f"Invalid dependency graph: {errors}")
        
        # 確定要啟動的服務
        if services is None:
            services = list(self.dependency_graph.nodes.keys())
        
        self.logger.info(f"Starting services: {services}")
        
        # 獲取啟動順序
        startup_order = self.dependency_graph.get_startup_order()
        self.logger.info(f"Startup order: {startup_order}")
        
        results = {}
        
        try:
            # 按層級啟動服務
            for level_index, level_services in enumerate(startup_order):
                # 過濾出需要啟動的服務
                services_to_start = [s for s in level_services if s in services]
                if not services_to_start:
                    continue
                
                self.logger.info(f"Starting level {level_index + 1}: {services_to_start}")
                
                # 並行啟動當前層級的服務
                level_results = await self._start_service_level(services_to_start)
                results.update(level_results)
                
                # 檢查是否有關鍵服務失敗
                failed_required = [
                    name for name, result in level_results.items()
                    if result.status == ServiceStatus.FAILED and 
                    self.dependency_graph.nodes[name].required
                ]
                
                if failed_required and self.config.failure_strategy == FailureStrategy.ABORT:
                    self.logger.error(f"Critical services failed: {failed_required}, aborting")
                    break
            
            # 啟動健康監控
            if self.config.enable_health_monitoring:
                await self._start_health_monitoring()
            
        except Exception as e:
            self.logger.error(f"Error during service startup: {e}")
            raise
        
        return results
    
    async def _start_service_level(self, services: List[str]) -> Dict[str, StartupResult]:
        """啟動一個層級的服務"""
        # 限制並行啟動數量
        semaphore = asyncio.Semaphore(self.config.max_parallel_starts)
        
        async def start_single_service(service_name: str) -> StartupResult:
            async with semaphore:
                return await self._start_single_service(service_name)
        
        # 創建啟動任務
        tasks = [start_single_service(service) for service in services]
        
        # 等待所有任務完成
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # 處理結果
        service_results = {}
        for service, result in zip(services, results):
            if isinstance(result, Exception):
                self.logger.error(f"Service {service} startup failed with exception: {result}")
                service_results[service] = StartupResult(
                    service=service,
                    status=ServiceStatus.FAILED,
                    start_time=time.time(),
                    end_time=time.time(),
                    error_message=str(result)
                )
            else:
                service_results[service] = result
        
        return service_results
    
    async def _start_single_service(self, service_name: str) -> StartupResult:
        """啟動單個服務"""
        service = self.dependency_graph.nodes[service_name]
        result = StartupResult(
            service=service_name,
            status=ServiceStatus.STARTING,
            start_time=time.time()
        )
        
        self.logger.info(f"Starting service: {service_name}")
        self.dependency_graph.update_service_status(service_name, ServiceStatus.STARTING)
        
        # 重試邏輯
        max_retries = service.max_retries
        retry_delay = service.retry_delay
        
        for attempt in range(max_retries + 1):
            try:
                if attempt > 0:
                    self.logger.info(f"Retrying service {service_name} (attempt {attempt + 1}/{max_retries + 1})")
                    await asyncio.sleep(retry_delay * attempt)  # 指數退避
                
                # 等待依賴服務
                await self._wait_for_dependencies(service_name)
                
                # 執行服務啟動邏輯
                await self._execute_service_startup(service_name)
                
                # 等待服務健康
                await self._wait_for_service_health(service_name)
                
                result.status = ServiceStatus.HEALTHY
                result.end_time = time.time()
                result.retry_count = attempt
                
                self.dependency_graph.update_service_status(service_name, ServiceStatus.HEALTHY)
                self.logger.info(f"Service {service_name} started successfully in {result.duration:.1f}s (attempt {attempt + 1})")
                
                return result
                
            except asyncio.TimeoutError as e:
                result.error_message = f"Service startup timeout: {str(e)}"
                self.logger.warning(f"Service {service_name} startup timeout (attempt {attempt + 1}): {e}")
                
                if attempt == max_retries:
                    result.status = ServiceStatus.TIMEOUT
                    result.end_time = time.time()
                    result.retry_count = attempt
                    self.dependency_graph.update_service_status(service_name, ServiceStatus.TIMEOUT)
                    self.logger.error(f"Service {service_name} startup timeout after {max_retries + 1} attempts")
                
            except Exception as e:
                result.error_message = str(e)
                self.logger.warning(f"Service {service_name} startup failed (attempt {attempt + 1}): {e}")
                
                # 檢查是否應該重試
                if attempt == max_retries or not self._should_retry_error(e):
                    result.status = ServiceStatus.FAILED
                    result.end_time = time.time()
                    result.retry_count = attempt
                    self.dependency_graph.update_service_status(service_name, ServiceStatus.FAILED)
                    self.logger.error(f"Service {service_name} startup failed after {attempt + 1} attempts: {e}")
                    break
        
        return result
    
    def _should_retry_error(self, error: Exception) -> bool:
        """判斷錯誤是否應該重試"""
        # 定義不應該重試的錯誤類型
        non_retryable_errors = [
            "Configuration error",
            "Invalid dependency",
            "Permission denied",
            "Required dependency.*failed"
        ]
        
        error_message = str(error).lower()
        
        for pattern in non_retryable_errors:
            import re
            if re.search(pattern.lower(), error_message):
                return False
        
        return True
    
    async def _wait_for_dependencies(self, service_name: str):
        """等待依賴服務"""
        service = self.dependency_graph.nodes[service_name]
        
        if not service.dependencies:
            return
        
        self.logger.info(f"Waiting for dependencies of {service_name}: {service.dependencies}")
        
        start_time = time.time()
        timeout = self.config.timeout_config.dependency_wait
        retry_interval = self.config.timeout_config.retry_interval
        
        failed_required_deps = []
        
        while time.time() - start_time < timeout:
            # 檢查所有依賴是否就緒
            dependencies_ready = True
            current_failed_required = []
            
            for dep in service.dependencies:
                dep_status = self.dependency_graph.status.get(dep, ServiceStatus.PENDING)
                
                if dep_status == ServiceStatus.HEALTHY:
                    continue
                elif dep_status in [ServiceStatus.FAILED, ServiceStatus.TIMEOUT]:
                    # 檢查依賴是否為必需
                    if dep in self.dependency_graph.nodes and self.dependency_graph.nodes[dep].required:
                        current_failed_required.append(dep)
                        if self.config.failure_strategy == FailureStrategy.ABORT:
                            raise Exception(f"Required dependency {dep} failed with status {dep_status.value}")
                    else:
                        self.logger.warning(f"Optional dependency {dep} failed with status {dep_status.value}, continuing")
                        continue
                else:
                    dependencies_ready = False
            
            # 如果有必需依賴失敗且策略不是ABORT，記錄但繼續等待其他依賴
            if current_failed_required:
                if self.config.failure_strategy == FailureStrategy.CONTINUE:
                    self.logger.warning(f"Required dependencies failed but continuing: {current_failed_required}")
                    failed_required_deps.extend(current_failed_required)
                elif self.config.failure_strategy == FailureStrategy.RETRY:
                    self.logger.info(f"Required dependencies failed, will retry: {current_failed_required}")
                    # 重置失敗的依賴狀態以便重試
                    for dep in current_failed_required:
                        if dep in self.dependency_graph.nodes:
                            self.dependency_graph.update_service_status(dep, ServiceStatus.PENDING)
                
            if dependencies_ready:
                if failed_required_deps:
                    self.logger.warning(f"Dependencies ready for {service_name} but some required deps failed: {failed_required_deps}")
                else:
                    self.logger.info(f"All dependencies ready for {service_name}")
                return
            
            await asyncio.sleep(retry_interval)
        
        # 超時處理
        pending_deps = [
            dep for dep in service.dependencies 
            if self.dependency_graph.status.get(dep, ServiceStatus.PENDING) not in [ServiceStatus.HEALTHY, ServiceStatus.FAILED, ServiceStatus.TIMEOUT]
        ]
        
        if pending_deps:
            raise asyncio.TimeoutError(f"Dependencies not ready for {service_name} within {timeout}s. Pending: {pending_deps}")
        elif failed_required_deps and self.config.failure_strategy != FailureStrategy.CONTINUE:
            raise Exception(f"Required dependencies failed for {service_name}: {failed_required_deps}")
    
    async def _execute_service_startup(self, service_name: str):
        """執行服務啟動邏輯"""
        # 這裡應該實現實際的服務啟動邏輯
        # 例如調用Docker API、執行命令等
        self.logger.info(f"Executing startup logic for {service_name}")
        
        # 模擬啟動時間
        await asyncio.sleep(2)
    
    async def _wait_for_service_health(self, service_name: str):
        """等待服務健康"""
        service = self.dependency_graph.nodes[service_name]
        health_checker = self.health_checkers.get(service_name)
        
        if not health_checker:
            self.logger.warning(f"No health checker for {service_name}, assuming healthy")
            return
        
        self.logger.info(f"Checking health for {service_name}")
        
        start_time = time.time()
        timeout = service.health_check_timeout
        retry_count = 0
        
        while time.time() - start_time < timeout:
            try:
                if await health_checker():
                    self.logger.info(f"Service {service_name} is healthy")
                    return
            except Exception as e:
                self.logger.debug(f"Health check failed for {service_name}: {e}")
            
            retry_count += 1
            await asyncio.sleep(2)
        
        raise Exception(f"Service {service_name} failed health check after {timeout}s")
    
    async def _start_health_monitoring(self):
        """啟動健康監控"""
        if self.monitoring_task and not self.monitoring_task.done():
            return
        
        self.monitoring_task = asyncio.create_task(self._health_monitoring_loop())
        self.logger.info("Started health monitoring")
    
    async def _health_monitoring_loop(self):
        """健康監控循環"""
        while True:
            try:
                await asyncio.sleep(self.config.health_check_interval)
                
                for service_name in self.dependency_graph.nodes:
                    if self.dependency_graph.status.get(service_name) == ServiceStatus.HEALTHY:
                        health_checker = self.health_checkers.get(service_name)
                        if health_checker:
                            try:
                                is_healthy = await health_checker()
                                if not is_healthy:
                                    self.logger.warning(f"Service {service_name} became unhealthy")
                                    self.dependency_graph.update_service_status(
                                        service_name, ServiceStatus.UNHEALTHY
                                    )
                            except Exception as e:
                                self.logger.error(f"Health check error for {service_name}: {e}")
                                self.dependency_graph.update_service_status(
                                    service_name, ServiceStatus.UNHEALTHY
                                )
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Health monitoring error: {e}")
    
    async def stop_services(self, services: List[str] = None) -> Dict[str, bool]:
        """停止服務"""
        if services is None:
            services = list(self.dependency_graph.nodes.keys())
        
        # 獲取關閉順序
        shutdown_order = self.dependency_graph.get_shutdown_order()
        
        results = {}
        
        for level_services in shutdown_order:
            services_to_stop = [s for s in level_services if s in services]
            if not services_to_stop:
                continue
            
            self.logger.info(f"Stopping services: {services_to_stop}")
            
            # 並行停止服務
            tasks = [self._stop_single_service(service) for service in services_to_stop]
            level_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            for service, result in zip(services_to_stop, level_results):
                results[service] = not isinstance(result, Exception)
        
        # 停止健康監控
        if self.monitoring_task and not self.monitoring_task.done():
            self.monitoring_task.cancel()
        
        return results
    
    async def _stop_single_service(self, service_name: str):
        """停止單個服務"""
        self.logger.info(f"Stopping service: {service_name}")
        
        # 這裡應該實現實際的服務停止邏輯
        await asyncio.sleep(1)
        
        self.dependency_graph.update_service_status(service_name, ServiceStatus.PENDING)
    
    def get_status_summary(self) -> Dict[str, Any]:
        """獲取狀態摘要"""
        graph_summary = self.dependency_graph.get_graph_summary()
        
        return {
            "manager_config": {
                "max_parallel_starts": self.config.max_parallel_starts,
                "failure_strategy": self.config.failure_strategy.value,
                "health_monitoring": self.config.enable_health_monitoring
            },
            "dependency_graph": graph_summary,
            "health_checkers": list(self.health_checkers.keys()),
            "monitoring_active": self.monitoring_task and not self.monitoring_task.done()
        }
    
    def save_configuration(self, file_path: str):
        """保存配置到文件"""
        config_data = {
            "services": {
                name: {
                    "dependencies": list(service.dependencies),
                    "required": service.required,
                    "startup_timeout": service.startup_timeout,
                    "health_check_timeout": service.health_check_timeout,
                    "max_retries": service.max_retries,
                    "priority": service.priority
                }
                for name, service in self.dependency_graph.nodes.items()
            },
            "manager_config": {
                "max_parallel_starts": self.config.max_parallel_starts,
                "failure_strategy": self.config.failure_strategy.value,
                "timeout_config": {
                    "service_startup": self.config.timeout_config.service_startup,
                    "health_check": self.config.timeout_config.health_check,
                    "dependency_wait": self.config.timeout_config.dependency_wait,
                    "retry_interval": self.config.timeout_config.retry_interval
                }
            }
        }
        
        Path(file_path).parent.mkdir(parents=True, exist_ok=True)
        with open(file_path, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=2, ensure_ascii=False)
        
        self.logger.info(f"Configuration saved to {file_path}")
    
    # 健康檢查器實現
    async def _check_mongodb_health(self) -> bool:
        """檢查MongoDB健康狀態"""
        return await check_mongodb_connection()
    
    async def _check_redis_health(self) -> bool:
        """檢查Redis健康狀態"""
        return await check_redis_connection()
    
    async def _check_api_health(self) -> bool:
        """檢查API健康狀態"""
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get('http://localhost:8000/health', timeout=10) as response:
                    return response.status == 200
        except Exception:
            return False
    
    async def _check_prometheus_health(self) -> bool:
        """檢查Prometheus健康狀態"""
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get('http://localhost:9090/-/healthy', timeout=10) as response:
                    return response.status == 200
        except Exception:
            return False
    
    async def _check_grafana_health(self) -> bool:
        """檢查Grafana健康狀態"""
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get('http://localhost:3000/api/health', timeout=10) as response:
                    return response.status == 200
        except Exception:
            return False
    
    async def _check_alertmanager_health(self) -> bool:
        """檢查Alertmanager健康狀態"""
        try:
            import aiohttp
            async with aiohttp.ClientSession() as session:
                async with session.get('http://localhost:9093/-/healthy', timeout=10) as response:
                    return response.status == 200
        except Exception:
            return False