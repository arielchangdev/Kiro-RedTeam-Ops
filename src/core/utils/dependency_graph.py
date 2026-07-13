"""
智慧依賴關係圖和啟動順序管理
Smart dependency graph and startup order management
"""
import asyncio
import logging
import time
from typing import Dict, List, Set, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum
from collections import defaultdict, deque

logger = logging.getLogger(__name__)


class ServiceStatus(Enum):
    """服務狀態"""
    PENDING = "pending"
    STARTING = "starting"
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    FAILED = "failed"
    TIMEOUT = "timeout"


@dataclass
class ServiceNode:
    """服務節點"""
    name: str
    dependencies: Set[str] = field(default_factory=set)
    dependents: Set[str] = field(default_factory=set)
    required: bool = True
    startup_timeout: int = 120
    health_check_timeout: int = 30
    max_retries: int = 3
    retry_delay: int = 5
    priority: int = 0  # 優先級，數字越小優先級越高
    
    def __post_init__(self):
        if isinstance(self.dependencies, list):
            self.dependencies = set(self.dependencies)
        if isinstance(self.dependents, list):
            self.dependents = set(self.dependents)


@dataclass
class StartupResult:
    """啟動結果"""
    service: str
    status: ServiceStatus
    start_time: float
    end_time: Optional[float] = None
    error_message: Optional[str] = None
    retry_count: int = 0
    
    @property
    def duration(self) -> Optional[float]:
        if self.end_time:
            return self.end_time - self.start_time
        return None


class DependencyGraph:
    """依賴關係圖管理器"""
    
    def __init__(self):
        self.nodes: Dict[str, ServiceNode] = {}
        self.status: Dict[str, ServiceStatus] = {}
        self.startup_results: Dict[str, StartupResult] = {}
        self.logger = logging.getLogger(__name__)
    
    def add_service(self, service: ServiceNode):
        """添加服務節點"""
        self.nodes[service.name] = service
        self.status[service.name] = ServiceStatus.PENDING
        
        # 更新依賴關係
        for dep in service.dependencies:
            if dep in self.nodes:
                self.nodes[dep].dependents.add(service.name)
        
        # 更新被依賴關係
        for dependent in service.dependents:
            if dependent in self.nodes:
                self.nodes[dependent].dependencies.add(service.name)
        
        self.logger.info(f"Added service: {service.name} with dependencies: {service.dependencies}")
    
    def remove_service(self, service_name: str):
        """移除服務節點"""
        if service_name not in self.nodes:
            return
        
        service = self.nodes[service_name]
        
        # 清理依賴關係
        for dep in service.dependencies:
            if dep in self.nodes:
                self.nodes[dep].dependents.discard(service_name)
        
        for dependent in service.dependents:
            if dependent in self.nodes:
                self.nodes[dependent].dependencies.discard(service_name)
        
        del self.nodes[service_name]
        self.status.pop(service_name, None)
        self.startup_results.pop(service_name, None)
        
        self.logger.info(f"Removed service: {service_name}")
    
    def validate_graph(self) -> Tuple[bool, List[str]]:
        """驗證依賴圖的有效性"""
        errors = []
        
        # 檢查循環依賴
        if self._has_circular_dependency():
            errors.append("Circular dependency detected")
        
        # 檢查未定義的依賴
        for service_name, service in self.nodes.items():
            for dep in service.dependencies:
                if dep not in self.nodes:
                    errors.append(f"Service {service_name} depends on undefined service {dep}")
        
        return len(errors) == 0, errors
    
    def _has_circular_dependency(self) -> bool:
        """檢查是否存在循環依賴"""
        visited = set()
        rec_stack = set()
        
        def dfs(node: str) -> bool:
            visited.add(node)
            rec_stack.add(node)
            
            if node in self.nodes:
                for dep in self.nodes[node].dependencies:
                    if dep not in visited:
                        if dfs(dep):
                            return True
                    elif dep in rec_stack:
                        return True
            
            rec_stack.remove(node)
            return False
        
        for service_name in self.nodes:
            if service_name not in visited:
                if dfs(service_name):
                    return True
        
        return False
    
    def get_startup_order(self) -> List[List[str]]:
        """計算服務啟動順序（拓撲排序）"""
        # 使用Kahn算法進行拓撲排序
        in_degree = defaultdict(int)
        
        # 計算每個節點的入度
        for service_name in self.nodes:
            in_degree[service_name] = len(self.nodes[service_name].dependencies)
        
        # 找到所有入度為0的節點
        queue = deque()
        for service_name, degree in in_degree.items():
            if degree == 0:
                queue.append(service_name)
        
        startup_order = []
        
        while queue:
            # 當前層級的服務（可以並行啟動）
            current_level = []
            level_size = len(queue)
            
            for _ in range(level_size):
                service_name = queue.popleft()
                current_level.append(service_name)
                
                # 更新依賴此服務的其他服務的入度
                if service_name in self.nodes:
                    for dependent in self.nodes[service_name].dependents:
                        in_degree[dependent] -= 1
                        if in_degree[dependent] == 0:
                            queue.append(dependent)
            
            # 按優先級排序當前層級
            current_level.sort(key=lambda x: self.nodes[x].priority)
            startup_order.append(current_level)
        
        return startup_order
    
    def get_shutdown_order(self) -> List[List[str]]:
        """計算服務關閉順序（啟動順序的反向）"""
        startup_order = self.get_startup_order()
        # 反向順序，每層內部也反向
        return [level[::-1] for level in startup_order[::-1]]
    
    def get_service_dependencies(self, service_name: str, recursive: bool = False) -> Set[str]:
        """獲取服務的依賴"""
        if service_name not in self.nodes:
            return set()
        
        dependencies = set(self.nodes[service_name].dependencies)
        
        if recursive:
            # 遞歸獲取所有依賴
            all_deps = set()
            to_visit = list(dependencies)
            
            while to_visit:
                dep = to_visit.pop()
                if dep not in all_deps and dep in self.nodes:
                    all_deps.add(dep)
                    to_visit.extend(self.nodes[dep].dependencies)
            
            dependencies = all_deps
        
        return dependencies
    
    def get_service_dependents(self, service_name: str, recursive: bool = False) -> Set[str]:
        """獲取依賴此服務的其他服務"""
        if service_name not in self.nodes:
            return set()
        
        dependents = set(self.nodes[service_name].dependents)
        
        if recursive:
            # 遞歸獲取所有被依賴者
            all_deps = set()
            to_visit = list(dependents)
            
            while to_visit:
                dep = to_visit.pop()
                if dep not in all_deps and dep in self.nodes:
                    all_deps.add(dep)
                    to_visit.extend(self.nodes[dep].dependents)
            
            dependents = all_deps
        
        return dependents
    
    def update_service_status(self, service_name: str, status: ServiceStatus):
        """更新服務狀態"""
        if service_name in self.nodes:
            old_status = self.status.get(service_name, ServiceStatus.PENDING)
            self.status[service_name] = status
            self.logger.info(f"Service {service_name} status: {old_status.value} -> {status.value}")
    
    def get_ready_services(self) -> List[str]:
        """獲取可以啟動的服務（所有依賴都已就緒）"""
        ready_services = []
        
        for service_name, service in self.nodes.items():
            if self.status[service_name] != ServiceStatus.PENDING:
                continue
            
            # 檢查所有依賴是否都已就緒
            dependencies_ready = True
            for dep in service.dependencies:
                if dep not in self.status or self.status[dep] != ServiceStatus.HEALTHY:
                    # 如果依賴是非必需的且失敗了，可以忽略
                    if dep in self.nodes and not self.nodes[dep].required and \
                       self.status.get(dep) in [ServiceStatus.FAILED, ServiceStatus.UNHEALTHY]:
                        continue
                    dependencies_ready = False
                    break
            
            if dependencies_ready:
                ready_services.append(service_name)
        
        # 按優先級排序
        ready_services.sort(key=lambda x: self.nodes[x].priority)
        return ready_services
    
    def get_critical_path(self) -> List[str]:
        """獲取關鍵路徑（最長依賴鏈）"""
        def get_max_depth(service_name: str, visited: Set[str]) -> int:
            if service_name in visited or service_name not in self.nodes:
                return 0
            
            visited.add(service_name)
            max_dep_depth = 0
            
            for dep in self.nodes[service_name].dependencies:
                depth = get_max_depth(dep, visited.copy())
                max_dep_depth = max(max_dep_depth, depth)
            
            return max_dep_depth + 1
        
        # 找到最深的路徑
        max_depth = 0
        critical_service = None
        
        for service_name in self.nodes:
            depth = get_max_depth(service_name, set())
            if depth > max_depth:
                max_depth = depth
                critical_service = service_name
        
        # 構建關鍵路徑
        if not critical_service:
            return []
        
        path = []
        current = critical_service
        
        while current:
            path.append(current)
            # 找到最深的依賴
            max_dep_depth = -1
            next_service = None
            
            if current in self.nodes:
                for dep in self.nodes[current].dependencies:
                    depth = get_max_depth(dep, set())
                    if depth > max_dep_depth:
                        max_dep_depth = depth
                        next_service = dep
            
            current = next_service
        
        return path[::-1]  # 反向返回，從根依賴開始
    
    def get_graph_summary(self) -> Dict[str, Any]:
        """獲取依賴圖摘要"""
        is_valid, errors = self.validate_graph()
        startup_order = self.get_startup_order()
        critical_path = self.get_critical_path()
        
        return {
            "total_services": len(self.nodes),
            "required_services": sum(1 for s in self.nodes.values() if s.required),
            "optional_services": sum(1 for s in self.nodes.values() if not s.required),
            "is_valid": is_valid,
            "validation_errors": errors,
            "startup_levels": len(startup_order),
            "critical_path_length": len(critical_path),
            "critical_path": critical_path,
            "service_status": {name: status.value for name, status in self.status.items()},
            "startup_order": startup_order
        }


# 預定義的服務配置
def create_redteam_dependency_graph() -> DependencyGraph:
    """創建Red Team系統的依賴圖"""
    graph = DependencyGraph()
    
    # 核心基礎服務
    graph.add_service(ServiceNode(
        name="mongodb",
        dependencies=set(),
        required=True,
        startup_timeout=60,
        health_check_timeout=20,
        priority=1
    ))
    
    graph.add_service(ServiceNode(
        name="redis",
        dependencies=set(),
        required=True,
        startup_timeout=30,
        health_check_timeout=15,
        priority=1
    ))
    
    # API服務
    graph.add_service(ServiceNode(
        name="redteam-api",
        dependencies={"mongodb", "redis"},
        required=True,
        startup_timeout=90,
        health_check_timeout=30,
        priority=2
    ))
    
    # 監控服務
    graph.add_service(ServiceNode(
        name="prometheus",
        dependencies={"redteam-api"},
        required=False,
        startup_timeout=60,
        health_check_timeout=30,
        priority=3
    ))
    
    graph.add_service(ServiceNode(
        name="grafana",
        dependencies={"prometheus"},
        required=False,
        startup_timeout=45,
        health_check_timeout=10,
        priority=4
    ))
    
    graph.add_service(ServiceNode(
        name="alertmanager",
        dependencies={"prometheus"},
        required=False,
        startup_timeout=30,
        health_check_timeout=10,
        priority=4
    ))
    
    # 導出器服務
    graph.add_service(ServiceNode(
        name="mongodb-exporter",
        dependencies={"mongodb"},
        required=False,
        startup_timeout=30,
        health_check_timeout=10,
        priority=3
    ))
    
    graph.add_service(ServiceNode(
        name="redis-exporter",
        dependencies={"redis"},
        required=False,
        startup_timeout=30,
        health_check_timeout=10,
        priority=3
    ))
    
    graph.add_service(ServiceNode(
        name="node-exporter",
        dependencies=set(),
        required=False,
        startup_timeout=20,
        health_check_timeout=5,
        priority=3
    ))
    
    # 管理工具
    graph.add_service(ServiceNode(
        name="mongo-express",
        dependencies={"mongodb"},
        required=False,
        startup_timeout=30,
        health_check_timeout=10,
        priority=5
    ))
    
    # 日誌和監控
    graph.add_service(ServiceNode(
        name="fluentd",
        dependencies=set(),
        required=False,
        startup_timeout=30,
        health_check_timeout=10,
        priority=3
    ))
    
    graph.add_service(ServiceNode(
        name="cadvisor",
        dependencies=set(),
        required=False,
        startup_timeout=20,
        health_check_timeout=5,
        priority=3
    ))
    
    return graph