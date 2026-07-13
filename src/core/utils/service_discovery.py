"""
服務發現和註冊機制
提供服務端點自動發現、註冊、健康狀態追蹤和故障轉移功能
"""

import asyncio
import json
import time
import logging
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, asdict
from enum import Enum
from datetime import datetime, timedelta
import aiohttp
import redis
from redis.exceptions import RedisError


class ServiceStatus(Enum):
    """服務狀態枚舉"""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"
    MAINTENANCE = "maintenance"


class DiscoveryMethod(Enum):
    """服務發現方法枚舉"""
    STATIC = "static"
    REDIS = "redis"
    DNS = "dns"
    DOCKER = "docker"


@dataclass
class ServiceEndpoint:
    """服務端點資訊"""
    service_name: str
    host: str
    port: int
    protocol: str = "http"
    health_check_path: str = "/health"
    metadata: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.metadata is None:
            self.metadata = {}
    
    @property
    def url(self) -> str:
        """獲取完整的服務URL"""
        return f"{self.protocol}://{self.host}:{self.port}"
    
    @property
    def health_check_url(self) -> str:
        """獲取健康檢查URL"""
        return f"{self.url}{self.health_check_path}"


@dataclass
class ServiceRegistration:
    """服務註冊資訊"""
    endpoint: ServiceEndpoint
    status: ServiceStatus
    registered_at: datetime
    last_health_check: Optional[datetime] = None
    health_check_count: int = 0
    failure_count: int = 0
    tags: List[str] = None
    
    def __post_init__(self):
        if self.tags is None:
            self.tags = []


class ServiceRegistry:
    """服務註冊表"""
    
    def __init__(self, redis_client: Optional[redis.Redis] = None):
        self.logger = logging.getLogger(__name__)
        self._services: Dict[str, ServiceRegistration] = {}
        self._redis_client = redis_client
        self._redis_key_prefix = "redteam:services:"
        
    def register_service(self, endpoint: ServiceEndpoint, tags: List[str] = None) -> bool:
        """
        註冊服務
        
        Args:
            endpoint: 服務端點資訊
            tags: 服務標籤
            
        Returns:
            bool: 註冊是否成功
        """
        try:
            registration = ServiceRegistration(
                endpoint=endpoint,
                status=ServiceStatus.UNKNOWN,
                registered_at=datetime.now(),
                tags=tags or []
            )
            
            self._services[endpoint.service_name] = registration
            
            # 如果有Redis客戶端，同步到Redis
            if self._redis_client:
                self._sync_to_redis(endpoint.service_name, registration)
            
            self.logger.info(f"Service {endpoint.service_name} registered at {endpoint.url}")
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to register service {endpoint.service_name}: {e}")
            return False
    
    def unregister_service(self, service_name: str) -> bool:
        """
        取消註冊服務
        
        Args:
            service_name: 服務名稱
            
        Returns:
            bool: 取消註冊是否成功
        """
        try:
            if service_name in self._services:
                del self._services[service_name]
                
                # 從Redis中移除
                if self._redis_client:
                    self._redis_client.delete(f"{self._redis_key_prefix}{service_name}")
                
                self.logger.info(f"Service {service_name} unregistered")
                return True
            else:
                self.logger.warning(f"Service {service_name} not found for unregistration")
                return False
                
        except Exception as e:
            self.logger.error(f"Failed to unregister service {service_name}: {e}")
            return False
    
    def get_service(self, service_name: str) -> Optional[ServiceRegistration]:
        """
        獲取服務註冊資訊
        
        Args:
            service_name: 服務名稱
            
        Returns:
            Optional[ServiceRegistration]: 服務註冊資訊
        """
        # 首先檢查本地快取
        if service_name in self._services:
            return self._services[service_name]
        
        # 如果本地沒有，嘗試從Redis獲取
        if self._redis_client:
            try:
                data = self._redis_client.get(f"{self._redis_key_prefix}{service_name}")
                if data:
                    registration_data = json.loads(data)
                    registration = self._deserialize_registration(registration_data)
                    self._services[service_name] = registration
                    return registration
            except (RedisError, json.JSONDecodeError) as e:
                self.logger.error(f"Failed to get service from Redis: {e}")
        
        return None
    
    def list_services(self, status_filter: Optional[ServiceStatus] = None, 
                     tag_filter: Optional[str] = None) -> List[ServiceRegistration]:
        """
        列出所有服務
        
        Args:
            status_filter: 狀態過濾器
            tag_filter: 標籤過濾器
            
        Returns:
            List[ServiceRegistration]: 服務註冊列表
        """
        services = list(self._services.values())
        
        if status_filter:
            services = [s for s in services if s.status == status_filter]
        
        if tag_filter:
            services = [s for s in services if tag_filter in s.tags]
        
        return services
    
    def update_service_status(self, service_name: str, status: ServiceStatus) -> bool:
        """
        更新服務狀態
        
        Args:
            service_name: 服務名稱
            status: 新狀態
            
        Returns:
            bool: 更新是否成功
        """
        registration = self.get_service(service_name)
        if registration:
            registration.status = status
            registration.last_health_check = datetime.now()
            
            # 同步到Redis
            if self._redis_client:
                self._sync_to_redis(service_name, registration)
            
            return True
        return False
    
    def _sync_to_redis(self, service_name: str, registration: ServiceRegistration):
        """同步服務資訊到Redis"""
        try:
            data = self._serialize_registration(registration)
            self._redis_client.setex(
                f"{self._redis_key_prefix}{service_name}",
                3600,  # 1小時過期
                json.dumps(data)
            )
        except RedisError as e:
            self.logger.error(f"Failed to sync service to Redis: {e}")
    
    def _serialize_registration(self, registration: ServiceRegistration) -> Dict:
        """序列化服務註冊資訊"""
        return {
            'endpoint': {
                'service_name': registration.endpoint.service_name,
                'host': registration.endpoint.host,
                'port': registration.endpoint.port,
                'protocol': registration.endpoint.protocol,
                'health_check_path': registration.endpoint.health_check_path,
                'metadata': registration.endpoint.metadata
            },
            'status': registration.status.value,
            'registered_at': registration.registered_at.isoformat(),
            'last_health_check': registration.last_health_check.isoformat() if registration.last_health_check else None,
            'health_check_count': registration.health_check_count,
            'failure_count': registration.failure_count,
            'tags': registration.tags
        }
    
    def _deserialize_registration(self, data: Dict) -> ServiceRegistration:
        """反序列化服務註冊資訊"""
        endpoint_data = data['endpoint']
        endpoint = ServiceEndpoint(
            service_name=endpoint_data['service_name'],
            host=endpoint_data['host'],
            port=endpoint_data['port'],
            protocol=endpoint_data.get('protocol', 'http'),
            health_check_path=endpoint_data.get('health_check_path', '/health'),
            metadata=endpoint_data.get('metadata', {})
        )
        
        return ServiceRegistration(
            endpoint=endpoint,
            status=ServiceStatus(data['status']),
            registered_at=datetime.fromisoformat(data['registered_at']),
            last_health_check=datetime.fromisoformat(data['last_health_check']) if data['last_health_check'] else None,
            health_check_count=data.get('health_check_count', 0),
            failure_count=data.get('failure_count', 0),
            tags=data.get('tags', [])
        )


class HealthChecker:
    """健康狀態檢查器"""
    
    def __init__(self, registry: ServiceRegistry):
        self.registry = registry
        self.logger = logging.getLogger(__name__)
        self.timeout = 5
        self.max_failures = 3
        
    async def check_service_health(self, service_name: str) -> bool:
        """
        檢查單個服務健康狀態
        
        Args:
            service_name: 服務名稱
            
        Returns:
            bool: 服務是否健康
        """
        registration = self.registry.get_service(service_name)
        if not registration:
            return False
        
        try:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(registration.endpoint.health_check_url) as response:
                    is_healthy = response.status == 200
                    
                    # 更新健康檢查統計
                    registration.health_check_count += 1
                    registration.last_health_check = datetime.now()
                    
                    if is_healthy:
                        registration.failure_count = 0
                        self.registry.update_service_status(service_name, ServiceStatus.HEALTHY)
                    else:
                        registration.failure_count += 1
                        if registration.failure_count >= self.max_failures:
                            self.registry.update_service_status(service_name, ServiceStatus.UNHEALTHY)
                    
                    return is_healthy
                    
        except Exception as e:
            self.logger.warning(f"Health check failed for {service_name}: {e}")
            registration.failure_count += 1
            registration.last_health_check = datetime.now()
            
            if registration.failure_count >= self.max_failures:
                self.registry.update_service_status(service_name, ServiceStatus.UNHEALTHY)
            
            return False
    
    async def check_all_services(self) -> Dict[str, bool]:
        """
        檢查所有服務健康狀態
        
        Returns:
            Dict[str, bool]: 服務名稱到健康狀態的映射
        """
        services = self.registry.list_services()
        results = {}
        
        # 並行檢查所有服務
        tasks = []
        for service in services:
            task = asyncio.create_task(
                self.check_service_health(service.endpoint.service_name)
            )
            tasks.append((service.endpoint.service_name, task))
        
        for service_name, task in tasks:
            try:
                results[service_name] = await task
            except Exception as e:
                self.logger.error(f"Failed to check health for {service_name}: {e}")
                results[service_name] = False
        
        return results


class ServiceDiscovery:
    """服務發現系統"""
    
    def __init__(self, registry: ServiceRegistry, health_checker: HealthChecker):
        self.registry = registry
        self.health_checker = health_checker
        self.logger = logging.getLogger(__name__)
        self._health_check_interval = 30  # 30秒
        self._health_check_task: Optional[asyncio.Task] = None
        self._retry_strategies: Dict[str, Callable] = {}
        
    def discover_service(self, service_name: str) -> Optional[ServiceEndpoint]:
        """
        發現服務端點
        
        Args:
            service_name: 服務名稱
            
        Returns:
            Optional[ServiceEndpoint]: 服務端點資訊
        """
        registration = self.registry.get_service(service_name)
        if registration and registration.status == ServiceStatus.HEALTHY:
            return registration.endpoint
        
        # 如果服務不健康，嘗試重新檢查
        if registration and registration.status != ServiceStatus.HEALTHY:
            asyncio.create_task(self.health_checker.check_service_health(service_name))
        
        return None
    
    def discover_services_by_tag(self, tag: str) -> List[ServiceEndpoint]:
        """
        根據標籤發現服務
        
        Args:
            tag: 服務標籤
            
        Returns:
            List[ServiceEndpoint]: 服務端點列表
        """
        services = self.registry.list_services(
            status_filter=ServiceStatus.HEALTHY,
            tag_filter=tag
        )
        return [service.endpoint for service in services]
    
    def register_retry_strategy(self, service_name: str, strategy: Callable):
        """
        註冊重試策略
        
        Args:
            service_name: 服務名稱
            strategy: 重試策略函數
        """
        self._retry_strategies[service_name] = strategy
    
    async def start_health_monitoring(self):
        """開始健康狀態監控"""
        if self._health_check_task and not self._health_check_task.done():
            return
        
        self._health_check_task = asyncio.create_task(self._health_check_loop())
        self.logger.info("Health monitoring started")
    
    async def stop_health_monitoring(self):
        """停止健康狀態監控"""
        if self._health_check_task and not self._health_check_task.done():
            self._health_check_task.cancel()
            try:
                await self._health_check_task
            except asyncio.CancelledError:
                pass
        self.logger.info("Health monitoring stopped")
    
    async def _health_check_loop(self):
        """健康檢查循環"""
        while True:
            try:
                await self.health_checker.check_all_services()
                await asyncio.sleep(self._health_check_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error(f"Error in health check loop: {e}")
                await asyncio.sleep(5)  # 短暫延遲後重試


class ConnectionManager:
    """連接管理器 - 提供重試和故障轉移功能"""
    
    def __init__(self, service_discovery: ServiceDiscovery):
        self.service_discovery = service_discovery
        self.logger = logging.getLogger(__name__)
        self.default_retry_count = 3
        self.default_retry_delay = 1
        
    async def connect_to_service(self, service_name: str, 
                               retry_count: Optional[int] = None,
                               retry_delay: Optional[float] = None) -> Optional[aiohttp.ClientSession]:
        """
        連接到服務，支援重試和故障轉移
        
        Args:
            service_name: 服務名稱
            retry_count: 重試次數
            retry_delay: 重試延遲（秒）
            
        Returns:
            Optional[aiohttp.ClientSession]: HTTP客戶端會話
        """
        retry_count = retry_count or self.default_retry_count
        retry_delay = retry_delay or self.default_retry_delay
        
        for attempt in range(retry_count):
            endpoint = self.service_discovery.discover_service(service_name)
            if not endpoint:
                self.logger.warning(f"Service {service_name} not available, attempt {attempt + 1}")
                if attempt < retry_count - 1:
                    await asyncio.sleep(retry_delay * (2 ** attempt))  # 指數退避
                continue
            
            try:
                session = aiohttp.ClientSession(
                    base_url=endpoint.url,
                    timeout=aiohttp.ClientTimeout(total=10)
                )
                
                # 測試連接
                async with session.get(endpoint.health_check_path) as response:
                    if response.status == 200:
                        return session
                    else:
                        await session.close()
                        
            except Exception as e:
                self.logger.warning(f"Failed to connect to {service_name}: {e}")
                if 'session' in locals():
                    await session.close()
            
            if attempt < retry_count - 1:
                await asyncio.sleep(retry_delay * (2 ** attempt))
        
        self.logger.error(f"Failed to connect to {service_name} after {retry_count} attempts")
        return None
    
    async def execute_with_failover(self, service_name: str, operation: Callable, 
                                  *args, **kwargs) -> Any:
        """
        執行操作，支援故障轉移
        
        Args:
            service_name: 服務名稱
            operation: 要執行的操作
            *args, **kwargs: 操作參數
            
        Returns:
            Any: 操作結果
        """
        session = await self.connect_to_service(service_name)
        if not session:
            raise ConnectionError(f"Unable to connect to service {service_name}")
        
        try:
            return await operation(session, *args, **kwargs)
        finally:
            await session.close()


# 預設服務配置
DEFAULT_SERVICES = {
    'redteam-api': ServiceEndpoint(
        service_name='redteam-api',
        host='localhost',
        port=8000,
        health_check_path='/health'
    ),
    'mongodb': ServiceEndpoint(
        service_name='mongodb',
        host='localhost',
        port=27017,
        protocol='mongodb',
        health_check_path='/admin'
    ),
    'redis': ServiceEndpoint(
        service_name='redis',
        host='localhost',
        port=6379,
        protocol='redis',
        health_check_path='/ping'
    ),
    'prometheus': ServiceEndpoint(
        service_name='prometheus',
        host='localhost',
        port=9090,
        health_check_path='/-/healthy'
    ),
    'grafana': ServiceEndpoint(
        service_name='grafana',
        host='localhost',
        port=3000,
        health_check_path='/api/health'
    )
}


def create_service_discovery_system(redis_url: Optional[str] = None) -> ServiceDiscovery:
    """
    創建完整的服務發現系統
    
    Args:
        redis_url: Redis連接URL
        
    Returns:
        ServiceDiscovery: 服務發現系統實例
    """
    # 創建Redis客戶端（如果提供了URL）
    redis_client = None
    if redis_url:
        try:
            redis_client = redis.from_url(redis_url)
        except Exception as e:
            logging.getLogger(__name__).warning(f"Failed to connect to Redis: {e}")
    
    # 創建服務註冊表
    registry = ServiceRegistry(redis_client)
    
    # 註冊預設服務
    for service_name, endpoint in DEFAULT_SERVICES.items():
        registry.register_service(endpoint, tags=['core', 'redteam'])
    
    # 創建健康檢查器
    health_checker = HealthChecker(registry)
    
    # 創建服務發現系統
    discovery = ServiceDiscovery(registry, health_checker)
    
    return discovery