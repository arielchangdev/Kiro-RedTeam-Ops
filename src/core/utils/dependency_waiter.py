"""
Dependency waiting utility for service startup
依賴服務等待工具
"""
import asyncio
import logging
import time
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class DependencyStatus(Enum):
    """依賴狀態"""
    WAITING = "waiting"
    READY = "ready"
    FAILED = "failed"
    TIMEOUT = "timeout"


@dataclass
class DependencyCheck:
    """依賴檢查配置"""
    name: str
    check_function: Callable[[], Any]
    timeout: int = 30
    retry_interval: int = 2
    max_retries: int = 15
    required: bool = True


class DependencyWaiter:
    """依賴等待器"""
    
    def __init__(self):
        self.dependencies: Dict[str, DependencyCheck] = {}
        self.status: Dict[str, DependencyStatus] = {}
        self.logger = logging.getLogger(__name__)
    
    def add_dependency(self, dependency: DependencyCheck):
        """添加依賴檢查"""
        self.dependencies[dependency.name] = dependency
        self.status[dependency.name] = DependencyStatus.WAITING
        self.logger.info(f"Added dependency check: {dependency.name}")
    
    async def wait_for_dependencies(self, timeout: int = 300) -> bool:
        """等待所有依賴準備就緒"""
        self.logger.info("Starting dependency checks...")
        start_time = time.time()
        
        # 創建所有依賴檢查任務
        tasks = []
        for name, dependency in self.dependencies.items():
            task = asyncio.create_task(
                self._check_dependency(dependency),
                name=f"dependency_check_{name}"
            )
            tasks.append(task)
        
        try:
            # 等待所有任務完成或超時
            await asyncio.wait_for(
                asyncio.gather(*tasks, return_exceptions=True),
                timeout=timeout
            )
        except asyncio.TimeoutError:
            self.logger.error(f"Dependency checks timed out after {timeout}s")
            # 取消所有未完成的任務
            for task in tasks:
                if not task.done():
                    task.cancel()
        
        # 檢查結果
        elapsed_time = time.time() - start_time
        ready_count = sum(1 for status in self.status.values() if status == DependencyStatus.READY)
        required_count = sum(1 for dep in self.dependencies.values() if dep.required)
        required_ready = sum(
            1 for name, dep in self.dependencies.items() 
            if dep.required and self.status[name] == DependencyStatus.READY
        )
        
        self.logger.info(
            f"Dependency check completed in {elapsed_time:.1f}s: "
            f"{ready_count}/{len(self.dependencies)} ready, "
            f"{required_ready}/{required_count} required ready"
        )
        
        # 記錄狀態
        for name, status in self.status.items():
            dependency = self.dependencies[name]
            level = logging.ERROR if dependency.required and status != DependencyStatus.READY else logging.WARNING
            self.logger.log(level, f"Dependency {name}: {status.value}")
        
        # 如果所有必需的依賴都準備就緒，返回True
        return required_ready == required_count
    
    async def _check_dependency(self, dependency: DependencyCheck):
        """檢查單個依賴"""
        name = dependency.name
        self.logger.info(f"Checking dependency: {name}")
        
        for attempt in range(dependency.max_retries):
            try:
                # 執行檢查函數
                if asyncio.iscoroutinefunction(dependency.check_function):
                    result = await asyncio.wait_for(
                        dependency.check_function(),
                        timeout=dependency.timeout
                    )
                else:
                    result = await asyncio.wait_for(
                        asyncio.to_thread(dependency.check_function),
                        timeout=dependency.timeout
                    )
                
                # 如果檢查成功
                if result:
                    self.status[name] = DependencyStatus.READY
                    self.logger.info(f"Dependency {name} is ready (attempt {attempt + 1})")
                    return
                
            except asyncio.TimeoutError:
                self.logger.warning(f"Dependency {name} check timeout (attempt {attempt + 1})")
            except Exception as e:
                self.logger.warning(f"Dependency {name} check failed (attempt {attempt + 1}): {e}")
            
            # 如果不是最後一次嘗試，等待重試間隔
            if attempt < dependency.max_retries - 1:
                await asyncio.sleep(dependency.retry_interval)
        
        # 所有嘗試都失敗
        self.status[name] = DependencyStatus.FAILED
        level = logging.ERROR if dependency.required else logging.WARNING
        self.logger.log(level, f"Dependency {name} failed after {dependency.max_retries} attempts")
    
    def get_status_summary(self) -> Dict[str, Any]:
        """取得狀態摘要"""
        return {
            "dependencies": {
                name: {
                    "status": status.value,
                    "required": self.dependencies[name].required
                }
                for name, status in self.status.items()
            },
            "summary": {
                "total": len(self.status),
                "ready": sum(1 for s in self.status.values() if s == DependencyStatus.READY),
                "failed": sum(1 for s in self.status.values() if s == DependencyStatus.FAILED),
                "waiting": sum(1 for s in self.status.values() if s == DependencyStatus.WAITING)
            }
        }


# 預定義的依賴檢查函數
async def check_mongodb_connection(connection_string: str = None) -> bool:
    """檢查MongoDB連接"""
    try:
        from src.core.config.database import get_database
        db = await get_database()
        await db.admin.command('ping')
        return True
    except Exception as e:
        logger.debug(f"MongoDB check failed: {e}")
        return False


async def check_redis_connection(connection_string: str = None) -> bool:
    """檢查Redis連接"""
    try:
        import redis.asyncio as redis
        from src.core.config.settings import settings
        redis_client = redis.from_url(settings.redis_url)
        await redis_client.ping()
        await redis_client.close()
        return True
    except Exception as e:
        logger.debug(f"Redis check failed: {e}")
        return False


def check_file_exists(file_path: str) -> bool:
    """檢查檔案是否存在"""
    import os
    return os.path.exists(file_path)


def check_port_available(host: str, port: int) -> bool:
    """檢查端口是否可用"""
    import socket
    try:
        with socket.create_connection((host, port), timeout=5):
            return True
    except (socket.error, socket.timeout):
        return False


# 預設依賴配置
def get_default_dependencies() -> List[DependencyCheck]:
    """取得預設依賴配置"""
    return [
        DependencyCheck(
            name="mongodb",
            check_function=check_mongodb_connection,
            timeout=15,
            retry_interval=3,
            max_retries=10,
            required=True
        ),
        DependencyCheck(
            name="redis",
            check_function=check_redis_connection,
            timeout=10,
            retry_interval=2,
            max_retries=10,
            required=True
        )
    ]