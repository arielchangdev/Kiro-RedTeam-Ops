#!/usr/bin/env python3
"""
一鍵修復系統
One-Click Repair System

提供完整的一鍵修復功能，包括：
- 常見問題的自動檢測和修復
- 系統健康檢查和診斷
- 安全確認和驗證機制
- 修復操作的回滾支援

Provides comprehensive one-click repair functionality including:
- Automatic detection and repair of common issues
- System health check and diagnostics
- Safety confirmation and validation mechanisms
- Rollback support for repair operations
"""

import os
import sys
import json
import time
import asyncio
import subprocess
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Callable
from dataclasses import dataclass, field, asdict
from enum import Enum
import logging

# 添加項目根目錄到Python路徑
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

try:
    from src.core.diagnostics.system_diagnostics import SystemDiagnostics, DiagnosticsResult
    from src.core.config.repair import ConfigRepairer, RepairResult as ConfigRepairResult
    from src.core.monitoring.auto_repair_system import AutoRepairSystem, RepairPlan
    from src.core.utils.network_diagnostics import NetworkDiagnostics
    from src.core.utils.service_discovery import ServiceDiscovery
except ImportError as e:
    print(f"警告: 無法導入部分模組: {e}")
    print("某些功能可能不可用")


class RepairCategory(Enum):
    """修復類別"""
    CONFIGURATION = "configuration"
    SERVICES = "services"
    NETWORK = "network"
    RESOURCES = "resources"
    DATABASE = "database"
    MONITORING = "monitoring"
    SYSTEM = "system"


class RepairSeverity(Enum):
    """修復嚴重程度"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class RepairStatus(Enum):
    """修復狀態"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"
    REQUIRES_CONFIRMATION = "requires_confirmation"


@dataclass
class RepairIssue:
    """修復問題"""
    issue_id: str
    category: RepairCategory
    severity: RepairSeverity
    title: str
    description: str
    affected_component: str
    auto_fixable: bool = True
    requires_confirmation: bool = False
    estimated_time: int = 30  # 預估修復時間（秒）
    repair_command: Optional[str] = None
    repair_function: Optional[str] = None
    verification_command: Optional[str] = None
    rollback_command: Optional[str] = None


@dataclass
class RepairAction:
    """修復動作"""
    action_id: str
    issue: RepairIssue
    status: RepairStatus = RepairStatus.PENDING
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    duration: float = 0.0
    success: bool = False
    output: Optional[str] = None
    error_message: Optional[str] = None
    rollback_available: bool = False
    rollback_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class RepairSession:
    """修復會話"""
    session_id: str
    started_at: datetime
    completed_at: Optional[datetime] = None
    total_issues: int = 0
    issues_fixed: int = 0
    issues_failed: int = 0
    issues_skipped: int = 0
    actions: List[RepairAction] = field(default_factory=list)
    requires_reboot: bool = False
    backup_created: bool = False
    backup_location: Optional[str] = None


class SystemHealthChecker:
    """系統健康檢查器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
    async def check_system_health(self) -> Dict[str, Any]:
        """檢查系統整體健康狀況"""
        health_status = {
            'overall_healthy': True,
            'issues': [],
            'warnings': [],
            'services': {},
            'resources': {},
            'network': {},
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            # 檢查容器狀態
            container_status = await self._check_containers()
            health_status['services'] = container_status
            
            # 檢查系統資源
            resource_status = await self._check_resources()
            health_status['resources'] = resource_status
            
            # 檢查網路連接
            network_status = await self._check_network()
            health_status['network'] = network_status
            
            # 檢查服務健康
            service_health = await self._check_service_endpoints()
            health_status['service_endpoints'] = service_health
            
            # 評估整體健康狀況
            health_status['overall_healthy'] = self._evaluate_overall_health(health_status)
            
        except Exception as e:
            self.logger.error(f"健康檢查失敗: {e}")
            health_status['overall_healthy'] = False
            health_status['issues'].append(f"健康檢查異常: {str(e)}")
        
        return health_status
    
    async def _check_containers(self) -> Dict[str, Any]:
        """檢查容器狀態"""
        try:
            result = await asyncio.create_subprocess_shell(
                'docker ps --format "{{.Names}}\t{{.Status}}\t{{.Ports}}"',
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await result.communicate()
            
            if result.returncode != 0:
                return {'error': f'Docker命令失敗: {stderr.decode()}'}
            
            containers = {}
            for line in stdout.decode().strip().split('\n'):
                if line:
                    parts = line.split('\t')
                    if len(parts) >= 2:
                        name = parts[0]
                        status = parts[1]
                        ports = parts[2] if len(parts) > 2 else ''
                        
                        containers[name] = {
                            'status': status,
                            'ports': ports,
                            'healthy': 'Up' in status and 'unhealthy' not in status.lower()
                        }
            
            return containers
            
        except Exception as e:
            return {'error': f'容器檢查失敗: {str(e)}'}
    
    async def _check_resources(self) -> Dict[str, Any]:
        """檢查系統資源"""
        resources = {}
        
        try:
            # 檢查磁碟空間
            result = await asyncio.create_subprocess_shell(
                'df -h /',
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await result.communicate()
            
            if result.returncode == 0:
                lines = stdout.decode().strip().split('\n')
                if len(lines) > 1:
                    parts = lines[1].split()
                    if len(parts) >= 5:
                        resources['disk'] = {
                            'total': parts[1],
                            'used': parts[2],
                            'available': parts[3],
                            'usage_percent': parts[4],
                            'healthy': int(parts[4].rstrip('%')) < 90
                        }
            
            # 檢查記憶體使用
            result = await asyncio.create_subprocess_shell(
                'free -h',
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            stdout, stderr = await result.communicate()
            
            if result.returncode == 0:
                lines = stdout.decode().strip().split('\n')
                if len(lines) > 1:
                    parts = lines[1].split()
                    if len(parts) >= 3:
                        total = parts[1]
                        used = parts[2]
                        available = parts[6] if len(parts) > 6 else parts[3]
                        
                        resources['memory'] = {
                            'total': total,
                            'used': used,
                            'available': available,
                            'healthy': True  # 簡化檢查
                        }
            
        except Exception as e:
            resources['error'] = f'資源檢查失敗: {str(e)}'
        
        return resources
    
    async def _check_network(self) -> Dict[str, Any]:
        """檢查網路連接"""
        network_status = {}
        
        try:
            # 檢查關鍵端口
            ports_to_check = [8000, 27017, 6379, 9090, 3000]
            
            for port in ports_to_check:
                try:
                    import socket
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    sock.settimeout(5)
                    result = sock.connect_ex(('localhost', port))
                    sock.close()
                    
                    network_status[f'port_{port}'] = {
                        'accessible': result == 0,
                        'port': port
                    }
                except Exception as e:
                    network_status[f'port_{port}'] = {
                        'accessible': False,
                        'port': port,
                        'error': str(e)
                    }
            
        except Exception as e:
            network_status['error'] = f'網路檢查失敗: {str(e)}'
        
        return network_status
    
    async def _check_service_endpoints(self) -> Dict[str, Any]:
        """檢查服務端點"""
        endpoints = {
            'api': 'http://localhost:8000/health',
            'prometheus': 'http://localhost:9090/-/healthy',
            'grafana': 'http://localhost:3000/api/health'
        }
        
        service_status = {}
        
        for service, url in endpoints.items():
            try:
                import aiohttp
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
                    async with session.get(url) as response:
                        service_status[service] = {
                            'healthy': response.status == 200,
                            'status_code': response.status,
                            'url': url
                        }
            except Exception as e:
                service_status[service] = {
                    'healthy': False,
                    'error': str(e),
                    'url': url
                }
        
        return service_status
    
    def _evaluate_overall_health(self, health_status: Dict[str, Any]) -> bool:
        """評估整體健康狀況"""
        # 檢查關鍵服務
        services = health_status.get('services', {})
        critical_services = ['redteam-api', 'mongodb', 'redis']
        
        for service in critical_services:
            if service in services and not services[service].get('healthy', False):
                return False
        
        # 檢查資源使用
        resources = health_status.get('resources', {})
        if 'disk' in resources and not resources['disk'].get('healthy', True):
            return False
        
        # 檢查服務端點
        service_endpoints = health_status.get('service_endpoints', {})
        if 'api' in service_endpoints and not service_endpoints['api'].get('healthy', False):
            return False
        
        return True


class IssueDetector:
    """問題檢測器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.health_checker = SystemHealthChecker()
    
    async def detect_issues(self) -> List[RepairIssue]:
        """檢測系統問題"""
        issues = []
        
        try:
            # 獲取系統健康狀況
            health_status = await self.health_checker.check_system_health()
            
            # 檢測容器問題
            container_issues = self._detect_container_issues(health_status.get('services', {}))
            issues.extend(container_issues)
            
            # 檢測資源問題
            resource_issues = self._detect_resource_issues(health_status.get('resources', {}))
            issues.extend(resource_issues)
            
            # 檢測網路問題
            network_issues = self._detect_network_issues(health_status.get('network', {}))
            issues.extend(network_issues)
            
            # 檢測服務端點問題
            endpoint_issues = self._detect_endpoint_issues(health_status.get('service_endpoints', {}))
            issues.extend(endpoint_issues)
            
            # 檢測配置問題
            config_issues = await self._detect_config_issues()
            issues.extend(config_issues)
            
        except Exception as e:
            self.logger.error(f"問題檢測失敗: {e}")
            issues.append(RepairIssue(
                issue_id="detection_error",
                category=RepairCategory.SYSTEM,
                severity=RepairSeverity.HIGH,
                title="問題檢測失敗",
                description=f"無法完成系統問題檢測: {str(e)}",
                affected_component="system",
                auto_fixable=False
            ))
        
        return issues
    
    def _detect_container_issues(self, services: Dict[str, Any]) -> List[RepairIssue]:
        """檢測容器問題"""
        issues = []
        
        if 'error' in services:
            issues.append(RepairIssue(
                issue_id="docker_unavailable",
                category=RepairCategory.SYSTEM,
                severity=RepairSeverity.CRITICAL,
                title="Docker服務不可用",
                description=f"無法連接到Docker服務: {services['error']}",
                affected_component="docker",
                auto_fixable=False,
                requires_confirmation=True
            ))
            return issues
        
        critical_services = ['redteam-api', 'mongodb', 'redis']
        
        for service_name in critical_services:
            if service_name not in services:
                issues.append(RepairIssue(
                    issue_id=f"service_missing_{service_name}",
                    category=RepairCategory.SERVICES,
                    severity=RepairSeverity.HIGH,
                    title=f"關鍵服務未運行: {service_name}",
                    description=f"關鍵服務 {service_name} 未在運行中",
                    affected_component=service_name,
                    auto_fixable=True,
                    repair_command=f"docker-compose up -d {service_name}",
                    verification_command=f"docker ps --filter name={service_name} --filter status=running"
                ))
            elif not services[service_name].get('healthy', False):
                issues.append(RepairIssue(
                    issue_id=f"service_unhealthy_{service_name}",
                    category=RepairCategory.SERVICES,
                    severity=RepairSeverity.MEDIUM,
                    title=f"服務狀態異常: {service_name}",
                    description=f"服務 {service_name} 狀態異常: {services[service_name].get('status', 'unknown')}",
                    affected_component=service_name,
                    auto_fixable=True,
                    repair_command=f"docker-compose restart {service_name}",
                    verification_command=f"docker ps --filter name={service_name} --filter status=running"
                ))
        
        return issues
    
    def _detect_resource_issues(self, resources: Dict[str, Any]) -> List[RepairIssue]:
        """檢測資源問題"""
        issues = []
        
        # 檢查磁碟空間
        if 'disk' in resources and not resources['disk'].get('healthy', True):
            usage_percent = resources['disk'].get('usage_percent', '0%')
            issues.append(RepairIssue(
                issue_id="disk_space_low",
                category=RepairCategory.RESOURCES,
                severity=RepairSeverity.HIGH,
                title="磁碟空間不足",
                description=f"磁碟使用率過高: {usage_percent}",
                affected_component="filesystem",
                auto_fixable=True,
                repair_function="cleanup_disk_space",
                requires_confirmation=True
            ))
        
        return issues
    
    def _detect_network_issues(self, network: Dict[str, Any]) -> List[RepairIssue]:
        """檢測網路問題"""
        issues = []
        
        critical_ports = {8000: 'API服務', 27017: 'MongoDB', 6379: 'Redis'}
        
        for port, service_name in critical_ports.items():
            port_key = f'port_{port}'
            if port_key in network and not network[port_key].get('accessible', False):
                issues.append(RepairIssue(
                    issue_id=f"port_inaccessible_{port}",
                    category=RepairCategory.NETWORK,
                    severity=RepairSeverity.HIGH,
                    title=f"{service_name}端口不可達",
                    description=f"無法連接到 {service_name} 端口 {port}",
                    affected_component=service_name.lower(),
                    auto_fixable=True,
                    repair_function=f"restart_service_for_port_{port}"
                ))
        
        return issues
    
    def _detect_endpoint_issues(self, endpoints: Dict[str, Any]) -> List[RepairIssue]:
        """檢測服務端點問題"""
        issues = []
        
        critical_endpoints = {
            'api': ('API服務', RepairSeverity.CRITICAL),
            'prometheus': ('Prometheus監控', RepairSeverity.MEDIUM),
            'grafana': ('Grafana儀表板', RepairSeverity.LOW)
        }
        
        for endpoint, (service_name, severity) in critical_endpoints.items():
            if endpoint in endpoints and not endpoints[endpoint].get('healthy', False):
                issues.append(RepairIssue(
                    issue_id=f"endpoint_unhealthy_{endpoint}",
                    category=RepairCategory.SERVICES,
                    severity=severity,
                    title=f"{service_name}端點異常",
                    description=f"{service_name}健康檢查失敗",
                    affected_component=endpoint,
                    auto_fixable=True,
                    repair_function=f"repair_service_{endpoint}"
                ))
        
        return issues
    
    async def _detect_config_issues(self) -> List[RepairIssue]:
        """檢測配置問題"""
        issues = []
        
        try:
            # 檢查關鍵配置文件
            config_files = {
                'docker-compose.yml': ('Docker Compose配置', RepairSeverity.HIGH),
                '.env': ('環境變數配置', RepairSeverity.MEDIUM),
                'docker/prometheus/prometheus.yml': ('Prometheus配置', RepairSeverity.LOW)
            }
            
            for file_path, (description, severity) in config_files.items():
                if not Path(file_path).exists():
                    issues.append(RepairIssue(
                        issue_id=f"config_missing_{file_path.replace('/', '_').replace('.', '_')}",
                        category=RepairCategory.CONFIGURATION,
                        severity=severity,
                        title=f"配置文件缺失: {description}",
                        description=f"關鍵配置文件不存在: {file_path}",
                        affected_component="configuration",
                        auto_fixable=file_path == '.env',  # 只有.env可以自動修復
                        repair_function=f"create_default_config_{file_path.replace('/', '_').replace('.', '_')}"
                    ))
        
        except Exception as e:
            self.logger.error(f"配置檢測失敗: {e}")
        
        return issues


class RepairExecutor:
    """修復執行器"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
    
    async def execute_repair(self, action: RepairAction) -> RepairAction:
        """執行修復動作"""
        action.status = RepairStatus.IN_PROGRESS
        action.started_at = datetime.now()
        
        try:
            self.logger.info(f"執行修復: {action.issue.title}")
            
            # 創建備份（如果需要）
            if action.issue.category in [RepairCategory.CONFIGURATION, RepairCategory.SYSTEM]:
                backup_data = await self._create_backup(action)
                if backup_data:
                    action.rollback_available = True
                    action.rollback_data = backup_data
            
            # 執行修復
            if action.issue.repair_command:
                success, output = await self._execute_command(action.issue.repair_command)
            elif action.issue.repair_function:
                success, output = await self._execute_function(action.issue.repair_function, action)
            else:
                success, output = False, "沒有定義修復方法"
            
            action.success = success
            action.output = output
            
            # 驗證修復結果
            if success and action.issue.verification_command:
                verify_success, verify_output = await self._execute_command(action.issue.verification_command)
                if not verify_success:
                    action.success = False
                    action.output += f"\n驗證失敗: {verify_output}"
            
            action.status = RepairStatus.COMPLETED if success else RepairStatus.FAILED
            
        except Exception as e:
            action.success = False
            action.error_message = str(e)
            action.status = RepairStatus.FAILED
            self.logger.error(f"修復執行失敗: {e}")
        
        finally:
            action.completed_at = datetime.now()
            if action.started_at:
                action.duration = (action.completed_at - action.started_at).total_seconds()
        
        return action
    
    async def _create_backup(self, action: RepairAction) -> Optional[Dict[str, Any]]:
        """創建備份"""
        try:
            backup_data = {
                'timestamp': datetime.now().isoformat(),
                'issue_id': action.issue.issue_id,
                'component': action.issue.affected_component
            }
            
            # 根據組件類型創建不同的備份
            if action.issue.affected_component == 'configuration':
                # 備份配置文件
                config_files = ['docker-compose.yml', '.env']
                for config_file in config_files:
                    if Path(config_file).exists():
                        backup_path = f"backups/{config_file}.{int(time.time())}.backup"
                        Path(backup_path).parent.mkdir(parents=True, exist_ok=True)
                        
                        import shutil
                        shutil.copy2(config_file, backup_path)
                        backup_data[config_file] = backup_path
            
            return backup_data
            
        except Exception as e:
            self.logger.warning(f"創建備份失敗: {e}")
            return None
    
    async def _execute_command(self, command: str) -> Tuple[bool, str]:
        """執行命令"""
        try:
            self.logger.debug(f"執行命令: {command}")
            
            process = await asyncio.create_subprocess_shell(
                command,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            
            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=300)
            
            output = stdout.decode() if stdout else ""
            error = stderr.decode() if stderr else ""
            
            if process.returncode == 0:
                return True, output
            else:
                return False, f"命令失敗 (退出碼: {process.returncode}): {error}"
                
        except asyncio.TimeoutError:
            return False, "命令執行超時"
        except Exception as e:
            return False, f"命令執行異常: {str(e)}"
    
    async def _execute_function(self, function_name: str, action: RepairAction) -> Tuple[bool, str]:
        """執行修復函數"""
        try:
            # 根據函數名稱調用相應的修復方法
            if function_name == "cleanup_disk_space":
                return await self._cleanup_disk_space()
            elif function_name.startswith("restart_service_for_port_"):
                port = function_name.split("_")[-1]
                return await self._restart_service_for_port(int(port))
            elif function_name.startswith("repair_service_"):
                service = function_name.split("_")[-1]
                return await self._repair_service(service)
            elif function_name.startswith("create_default_config_"):
                config_type = function_name.replace("create_default_config_", "")
                return await self._create_default_config(config_type)
            else:
                return False, f"未知的修復函數: {function_name}"
                
        except Exception as e:
            return False, f"修復函數執行失敗: {str(e)}"
    
    async def _cleanup_disk_space(self) -> Tuple[bool, str]:
        """清理磁碟空間"""
        try:
            cleanup_commands = [
                "docker system prune -f",
                "docker volume prune -f",
                "find /tmp -type f -mtime +7 -delete 2>/dev/null || true",
                "find /var/log -name '*.log' -mtime +30 -delete 2>/dev/null || true"
            ]
            
            results = []
            for cmd in cleanup_commands:
                success, output = await self._execute_command(cmd)
                results.append(f"{cmd}: {'成功' if success else '失敗'}")
                if not success:
                    results.append(f"  錯誤: {output}")
            
            return True, "\n".join(results)
            
        except Exception as e:
            return False, f"磁碟清理失敗: {str(e)}"
    
    async def _restart_service_for_port(self, port: int) -> Tuple[bool, str]:
        """根據端口重啟對應服務"""
        service_map = {
            8000: 'redteam-api',
            27017: 'mongodb',
            6379: 'redis',
            9090: 'prometheus',
            3000: 'grafana'
        }
        
        service_name = service_map.get(port)
        if not service_name:
            return False, f"未知端口: {port}"
        
        return await self._execute_command(f"docker-compose restart {service_name}")
    
    async def _repair_service(self, service: str) -> Tuple[bool, str]:
        """修復服務"""
        try:
            # 先嘗試重啟服務
            restart_success, restart_output = await self._execute_command(f"docker-compose restart {service}")
            
            if restart_success:
                # 等待服務啟動
                await asyncio.sleep(10)
                
                # 驗證服務健康
                if service == 'api':
                    verify_cmd = "curl -f http://localhost:8000/health"
                elif service == 'prometheus':
                    verify_cmd = "curl -f http://localhost:9090/-/healthy"
                elif service == 'grafana':
                    verify_cmd = "curl -f http://localhost:3000/api/health"
                else:
                    return True, f"服務 {service} 重啟成功"
                
                verify_success, verify_output = await self._execute_command(verify_cmd)
                if verify_success:
                    return True, f"服務 {service} 修復成功"
                else:
                    return False, f"服務 {service} 重啟後仍然異常: {verify_output}"
            else:
                return False, f"服務 {service} 重啟失敗: {restart_output}"
                
        except Exception as e:
            return False, f"服務修復失敗: {str(e)}"
    
    async def _create_default_config(self, config_type: str) -> Tuple[bool, str]:
        """創建預設配置"""
        try:
            if config_type == "_env":
                # 創建預設 .env 文件
                if Path('.env.example').exists():
                    import shutil
                    shutil.copy('.env.example', '.env')
                    return True, "已從 .env.example 創建 .env 文件"
                else:
                    # 創建基本的 .env 文件
                    default_env = """# Red Team Automation Environment Configuration
ENVIRONMENT=production
SECRET_KEY=change-this-secret-key
JWT_SECRET_KEY=change-this-jwt-secret
MONGODB_URL=mongodb://mongodb:27017/redteam
REDIS_URL=redis://redis:6379/0
"""
                    with open('.env', 'w') as f:
                        f.write(default_env)
                    return True, "已創建預設 .env 文件"
            else:
                return False, f"不支援的配置類型: {config_type}"
                
        except Exception as e:
            return False, f"創建配置失敗: {str(e)}"


class OneClickRepair:
    """一鍵修復系統"""
    
    def __init__(self, interactive: bool = True, auto_confirm: bool = False):
        self.interactive = interactive
        self.auto_confirm = auto_confirm
        self.logger = logging.getLogger(__name__)
        
        # 初始化組件
        self.issue_detector = IssueDetector()
        self.repair_executor = RepairExecutor()
        self.health_checker = SystemHealthChecker()
        
        # 修復會話
        self.current_session: Optional[RepairSession] = None
    
    def print_colored(self, message: str, color: str = 'white'):
        """打印彩色文字"""
        colors = {
            'red': '\033[91m',
            'green': '\033[92m',
            'yellow': '\033[93m',
            'blue': '\033[94m',
            'purple': '\033[95m',
            'cyan': '\033[96m',
            'white': '\033[97m',
            'reset': '\033[0m'
        }
        
        color_code = colors.get(color.lower(), colors['white'])
        reset_code = colors['reset']
        print(f"{color_code}{message}{reset_code}")
    
    def print_banner(self):
        """打印橫幅"""
        self.print_colored("╔" + "═" * 68 + "╗", 'cyan')
        self.print_colored("║" + " " * 68 + "║", 'cyan')
        self.print_colored("║" + "🔧 Red Team Automation 一鍵修復系統".center(68) + "║", 'cyan')
        self.print_colored("║" + "One-Click Repair System".center(68) + "║", 'cyan')
        self.print_colored("║" + " " * 68 + "║", 'cyan')
        self.print_colored("╚" + "═" * 68 + "╝", 'cyan')
        print()
    
    async def run_repair(self) -> RepairSession:
        """執行一鍵修復"""
        # 創建修復會話
        session_id = f"repair_{int(time.time())}"
        self.current_session = RepairSession(
            session_id=session_id,
            started_at=datetime.now()
        )
        
        try:
            if self.interactive:
                self.print_banner()
                self.print_colored("🔍 開始系統診斷...", 'blue')
            
            # 1. 檢測問題
            issues = await self.issue_detector.detect_issues()
            self.current_session.total_issues = len(issues)
            
            if not issues:
                if self.interactive:
                    self.print_colored("✅ 未發現需要修復的問題", 'green')
                return self.current_session
            
            if self.interactive:
                self.print_colored(f"🔍 發現 {len(issues)} 個問題", 'yellow')
                self._display_issues(issues)
            
            # 2. 確認修復
            if self.interactive and not self.auto_confirm:
                if not self._confirm_repair(issues):
                    self.print_colored("❌ 用戶取消修復", 'yellow')
                    return self.current_session
            
            # 3. 執行修復
            if self.interactive:
                self.print_colored("🔧 開始執行修復...", 'blue')
            
            for i, issue in enumerate(issues, 1):
                if self.interactive:
                    self.print_colored(f"[{i}/{len(issues)}] 修復: {issue.title}", 'blue')
                
                # 檢查是否需要確認
                if issue.requires_confirmation and self.interactive and not self.auto_confirm:
                    if not self._confirm_single_repair(issue):
                        action = RepairAction(
                            action_id=f"{issue.issue_id}_{int(time.time())}",
                            issue=issue,
                            status=RepairStatus.SKIPPED
                        )
                        self.current_session.actions.append(action)
                        self.current_session.issues_skipped += 1
                        continue
                
                # 執行修復
                action = RepairAction(
                    action_id=f"{issue.issue_id}_{int(time.time())}",
                    issue=issue
                )
                
                action = await self.repair_executor.execute_repair(action)
                self.current_session.actions.append(action)
                
                if action.success:
                    self.current_session.issues_fixed += 1
                    if self.interactive:
                        self.print_colored(f"  ✅ 修復成功", 'green')
                else:
                    self.current_session.issues_failed += 1
                    if self.interactive:
                        self.print_colored(f"  ❌ 修復失敗: {action.error_message or '未知錯誤'}", 'red')
                
                # 短暫等待
                await asyncio.sleep(1)
            
            # 4. 驗證修復結果
            if self.interactive:
                self.print_colored("🧪 驗證修復結果...", 'blue')
            
            await self._verify_repairs()
            
            # 5. 顯示摘要
            if self.interactive:
                self._display_summary()
            
        except Exception as e:
            self.logger.error(f"修復過程中發生異常: {e}")
            if self.interactive:
                self.print_colored(f"❌ 修復過程中發生異常: {e}", 'red')
        
        finally:
            self.current_session.completed_at = datetime.now()
        
        return self.current_session
    
    def _display_issues(self, issues: List[RepairIssue]):
        """顯示發現的問題"""
        print()
        self.print_colored("發現的問題:", 'yellow')
        self.print_colored("-" * 50, 'yellow')
        
        for i, issue in enumerate(issues, 1):
            severity_colors = {
                RepairSeverity.LOW: 'blue',
                RepairSeverity.MEDIUM: 'yellow',
                RepairSeverity.HIGH: 'red',
                RepairSeverity.CRITICAL: 'red'
            }
            
            severity_icons = {
                RepairSeverity.LOW: "ℹ️",
                RepairSeverity.MEDIUM: "⚠️",
                RepairSeverity.HIGH: "🚨",
                RepairSeverity.CRITICAL: "💥"
            }
            
            color = severity_colors.get(issue.severity, 'white')
            icon = severity_icons.get(issue.severity, "❓")
            
            self.print_colored(f"{i:2d}. {icon} {issue.title}", color)
            print(f"     類別: {issue.category.value} | 嚴重程度: {issue.severity.value}")
            print(f"     描述: {issue.description}")
            print(f"     組件: {issue.affected_component}")
            print(f"     可自動修復: {'是' if issue.auto_fixable else '否'}")
            if issue.requires_confirmation:
                print(f"     需要確認: 是")
            print()
    
    def _confirm_repair(self, issues: List[RepairIssue]) -> bool:
        """確認是否執行修復"""
        auto_fixable = len([i for i in issues if i.auto_fixable])
        requires_confirmation = len([i for i in issues if i.requires_confirmation])
        
        print()
        self.print_colored("修復摘要:", 'cyan')
        print(f"  總問題數: {len(issues)}")
        print(f"  可自動修復: {auto_fixable}")
        print(f"  需要確認: {requires_confirmation}")
        print()
        
        response = input("是否繼續執行修復？(Y/n): ").strip().lower()
        return response in ['', 'y', 'yes', '是']
    
    def _confirm_single_repair(self, issue: RepairIssue) -> bool:
        """確認單個修復操作"""
        print()
        self.print_colored(f"⚠️ 需要確認的修復操作:", 'yellow')
        print(f"  問題: {issue.title}")
        print(f"  描述: {issue.description}")
        print(f"  嚴重程度: {issue.severity.value}")
        print()
        
        response = input("是否執行此修復？(y/N): ").strip().lower()
        return response in ['y', 'yes', '是']
    
    async def _verify_repairs(self):
        """驗證修復結果"""
        try:
            # 重新檢查系統健康狀況
            health_status = await self.health_checker.check_system_health()
            
            if health_status.get('overall_healthy', False):
                if self.interactive:
                    self.print_colored("✅ 系統健康檢查通過", 'green')
            else:
                if self.interactive:
                    self.print_colored("⚠️ 系統仍有問題需要關注", 'yellow')
                    
                    issues = health_status.get('issues', [])
                    if issues:
                        print("剩餘問題:")
                        for issue in issues[:3]:  # 只顯示前3個
                            print(f"  - {issue}")
        
        except Exception as e:
            self.logger.error(f"驗證修復結果失敗: {e}")
    
    def _display_summary(self):
        """顯示修復摘要"""
        session = self.current_session
        if not session:
            return
        
        duration = (session.completed_at - session.started_at).total_seconds() if session.completed_at else 0
        
        print()
        self.print_colored("=" * 60, 'cyan')
        self.print_colored("🔧 修復完成摘要", 'cyan')
        self.print_colored("=" * 60, 'cyan')
        
        # 整體狀態
        if session.issues_failed == 0:
            self.print_colored("🎉 所有問題修復成功！", 'green')
        elif session.issues_fixed > session.issues_failed:
            self.print_colored("⚠️ 大部分問題已修復", 'yellow')
        else:
            self.print_colored("❌ 修復過程中遇到問題", 'red')
        
        # 統計資訊
        print(f"⏱️ 修復耗時: {duration:.1f} 秒")
        print(f"📊 問題統計:")
        print(f"  總計: {session.total_issues}")
        self.print_colored(f"  ✅ 修復成功: {session.issues_fixed}", 'green')
        if session.issues_failed > 0:
            self.print_colored(f"  ❌ 修復失敗: {session.issues_failed}", 'red')
        if session.issues_skipped > 0:
            self.print_colored(f"  ⏭️ 跳過: {session.issues_skipped}", 'yellow')
        
        # 失敗的修復
        failed_actions = [a for a in session.actions if not a.success and a.status != RepairStatus.SKIPPED]
        if failed_actions:
            print()
            self.print_colored("❌ 修復失敗的問題:", 'red')
            for action in failed_actions:
                print(f"  - {action.issue.title}: {action.error_message or '未知錯誤'}")
        
        # 下一步建議
        print()
        self.print_colored("💡 下一步建議:", 'blue')
        if session.issues_failed == 0:
            print("  ✅ 系統已修復，建議重新啟動服務以確保所有更改生效")
            print("  📊 定期執行系統健康檢查")
        else:
            print("  🔍 檢查失敗的修復項目，可能需要手動處理")
            print("  📋 查看詳細日誌以了解失敗原因")
            print("  🔄 修復問題後可重新執行一鍵修復")
        
        print()
        self.print_colored("📋 常用命令:", 'blue')
        print("  查看服務狀態: docker-compose ps")
        print("  查看服務日誌: docker-compose logs -f")
        print("  重啟所有服務: docker-compose restart")
        print("  重新執行修復: python src/core/repair/repair_cli.py")
    
    def save_session_report(self, output_path: Optional[str] = None) -> str:
        """保存修復會話報告"""
        if not self.current_session:
            raise ValueError("沒有活動的修復會話")
        
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = f"repair_session_{timestamp}.json"
        
        # 轉換為可序列化的字典
        session_data = asdict(self.current_session)
        
        # 處理日期時間序列化
        def serialize_datetime(obj):
            if isinstance(obj, datetime):
                return obj.isoformat()
            return obj
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(session_data, f, indent=2, ensure_ascii=False, default=serialize_datetime)
        
        return output_path
    
    async def rollback_repairs(self, session_id: Optional[str] = None) -> bool:
        """回滾修復操作"""
        try:
            session = self.current_session
            if session_id and session and session.session_id != session_id:
                # 這裡可以實現從文件加載會話的邏輯
                self.logger.warning("暫不支援回滾其他會話的修復")
                return False
            
            if not session:
                self.logger.error("沒有可回滾的修復會話")
                return False
            
            rollback_count = 0
            for action in reversed(session.actions):
                if action.rollback_available and action.rollback_data:
                    try:
                        # 執行回滾操作
                        await self._perform_rollback(action)
                        rollback_count += 1
                    except Exception as e:
                        self.logger.error(f"回滾操作失敗: {action.issue.title} - {e}")
            
            if self.interactive:
                self.print_colored(f"✅ 已回滾 {rollback_count} 個修復操作", 'green')
            
            return rollback_count > 0
            
        except Exception as e:
            self.logger.error(f"回滾過程中發生異常: {e}")
            return False
    
    async def _perform_rollback(self, action: RepairAction):
        """執行單個回滾操作"""
        rollback_data = action.rollback_data
        
        if action.issue.category == RepairCategory.CONFIGURATION:
            # 恢復配置文件
            for original_file, backup_path in rollback_data.items():
                if original_file.startswith('/') or original_file.startswith('backup'):
                    continue
                
                if Path(backup_path).exists():
                    import shutil
                    shutil.copy2(backup_path, original_file)
                    self.logger.info(f"已恢復配置文件: {original_file}")
        
        elif action.issue.rollback_command:
            # 執行回滾命令
            success, output = await self.repair_executor._execute_command(action.issue.rollback_command)
            if not success:
                raise Exception(f"回滾命令失敗: {output}")


# 便利函數
async def quick_repair(interactive: bool = True, auto_confirm: bool = False) -> RepairSession:
    """快速修復函數"""
    repair_system = OneClickRepair(interactive=interactive, auto_confirm=auto_confirm)
    return await repair_system.run_repair()


async def check_system_health() -> Dict[str, Any]:
    """檢查系統健康狀況"""
    health_checker = SystemHealthChecker()
    return await health_checker.check_system_health()


async def detect_issues() -> List[RepairIssue]:
    """檢測系統問題"""
    detector = IssueDetector()
    return await detector.detect_issues()