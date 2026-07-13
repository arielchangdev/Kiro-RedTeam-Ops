"""
網路診斷工具模組
提供端口可用性檢查、服務可達性測試和容器間網路連接診斷功能
"""

import socket
import subprocess
import time
import logging
from typing import Dict, List, Optional, Tuple, NamedTuple
from dataclasses import dataclass
from enum import Enum
import asyncio
import aiohttp
import docker
from docker.errors import DockerException


class PortStatus(Enum):
    """端口狀態枚舉"""
    OPEN = "open"
    CLOSED = "closed"
    FILTERED = "filtered"
    TIMEOUT = "timeout"


class ServiceStatus(Enum):
    """服務狀態枚舉"""
    HEALTHY = "healthy"
    UNHEALTHY = "unhealthy"
    UNREACHABLE = "unreachable"
    UNKNOWN = "unknown"


@dataclass
class PortCheckResult:
    """端口檢查結果"""
    host: str
    port: int
    status: PortStatus
    response_time: Optional[float] = None
    error_message: Optional[str] = None


@dataclass
class ServiceCheckResult:
    """服務檢查結果"""
    service_name: str
    endpoint: str
    status: ServiceStatus
    response_time: Optional[float] = None
    status_code: Optional[int] = None
    error_message: Optional[str] = None


@dataclass
class ContainerNetworkResult:
    """容器網路檢查結果"""
    container_name: str
    network_name: str
    ip_address: Optional[str]
    is_connected: bool
    can_reach_others: Dict[str, bool]
    error_message: Optional[str] = None


@dataclass
class NetworkDiagnosisResult:
    """網路診斷結果"""
    timestamp: str
    port_checks: List[PortCheckResult]
    service_checks: List[ServiceCheckResult]
    container_network_checks: List[ContainerNetworkResult]
    overall_status: str
    recommendations: List[str]


class NetworkDiagnostics:
    """網路診斷工具類"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.common_ports = {
            'redteam-api': 8000,
            'mongodb': 27017,
            'redis': 6379,
            'prometheus': 9090,
            'grafana': 3000,
            'alertmanager': 9093,
            'mongo-express': 8081
        }
        self.timeout = 5
        
    def check_port_accessibility(self, host: str, port: int, timeout: Optional[int] = None) -> PortCheckResult:
        """
        檢查端口可達性
        
        Args:
            host: 主機地址
            port: 端口號
            timeout: 超時時間（秒）
            
        Returns:
            PortCheckResult: 端口檢查結果
        """
        if timeout is None:
            timeout = self.timeout
            
        start_time = time.time()
        
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(timeout)
            result = sock.connect_ex((host, port))
            sock.close()
            
            response_time = time.time() - start_time
            
            if result == 0:
                return PortCheckResult(
                    host=host,
                    port=port,
                    status=PortStatus.OPEN,
                    response_time=response_time
                )
            else:
                return PortCheckResult(
                    host=host,
                    port=port,
                    status=PortStatus.CLOSED,
                    response_time=response_time
                )
                
        except socket.timeout:
            return PortCheckResult(
                host=host,
                port=port,
                status=PortStatus.TIMEOUT,
                error_message="Connection timeout"
            )
        except Exception as e:
            return PortCheckResult(
                host=host,
                port=port,
                status=PortStatus.FILTERED,
                error_message=str(e)
            )
    
    async def check_service_health(self, service_name: str, endpoint: str) -> ServiceCheckResult:
        """
        檢查服務健康狀態
        
        Args:
            service_name: 服務名稱
            endpoint: 服務端點URL
            
        Returns:
            ServiceCheckResult: 服務檢查結果
        """
        start_time = time.time()
        
        try:
            timeout = aiohttp.ClientTimeout(total=self.timeout)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(endpoint) as response:
                    response_time = time.time() - start_time
                    
                    if response.status == 200:
                        status = ServiceStatus.HEALTHY
                    elif 400 <= response.status < 500:
                        status = ServiceStatus.UNHEALTHY
                    else:
                        status = ServiceStatus.UNREACHABLE
                        
                    return ServiceCheckResult(
                        service_name=service_name,
                        endpoint=endpoint,
                        status=status,
                        response_time=response_time,
                        status_code=response.status
                    )
                    
        except asyncio.TimeoutError:
            return ServiceCheckResult(
                service_name=service_name,
                endpoint=endpoint,
                status=ServiceStatus.UNREACHABLE,
                error_message="Request timeout"
            )
        except Exception as e:
            return ServiceCheckResult(
                service_name=service_name,
                endpoint=endpoint,
                status=ServiceStatus.UNKNOWN,
                error_message=str(e)
            )
    
    def check_container_network_connectivity(self, container_names: List[str]) -> List[ContainerNetworkResult]:
        """
        檢查容器間網路連接
        
        Args:
            container_names: 容器名稱列表
            
        Returns:
            List[ContainerNetworkResult]: 容器網路檢查結果列表
        """
        results = []
        
        try:
            client = docker.from_env()
            
            for container_name in container_names:
                try:
                    container = client.containers.get(container_name)
                    networks = container.attrs['NetworkSettings']['Networks']
                    
                    for network_name, network_info in networks.items():
                        ip_address = network_info.get('IPAddress')
                        
                        # 測試與其他容器的連接
                        can_reach_others = {}
                        for other_container in container_names:
                            if other_container != container_name:
                                can_reach_others[other_container] = self._test_container_connectivity(
                                    container, other_container
                                )
                        
                        results.append(ContainerNetworkResult(
                            container_name=container_name,
                            network_name=network_name,
                            ip_address=ip_address,
                            is_connected=bool(ip_address),
                            can_reach_others=can_reach_others
                        ))
                        
                except docker.errors.NotFound:
                    results.append(ContainerNetworkResult(
                        container_name=container_name,
                        network_name="unknown",
                        ip_address=None,
                        is_connected=False,
                        can_reach_others={},
                        error_message=f"Container {container_name} not found"
                    ))
                except Exception as e:
                    results.append(ContainerNetworkResult(
                        container_name=container_name,
                        network_name="unknown",
                        ip_address=None,
                        is_connected=False,
                        can_reach_others={},
                        error_message=str(e)
                    ))
                    
        except DockerException as e:
            self.logger.error(f"Docker connection error: {e}")
            
        return results
    
    def _test_container_connectivity(self, source_container, target_container_name: str) -> bool:
        """
        測試容器間連接
        
        Args:
            source_container: 源容器對象
            target_container_name: 目標容器名稱
            
        Returns:
            bool: 是否可以連接
        """
        try:
            # 使用ping測試連接
            exec_result = source_container.exec_run(
                f"ping -c 1 -W 2 {target_container_name}",
                stdout=True,
                stderr=True
            )
            return exec_result.exit_code == 0
        except Exception:
            return False
    
    def diagnose_network_configuration(self) -> Dict[str, any]:
        """
        診斷網路配置
        
        Returns:
            Dict: 網路配置診斷結果
        """
        diagnosis = {
            'docker_networks': [],
            'port_conflicts': [],
            'dns_resolution': {},
            'routing_issues': []
        }
        
        try:
            client = docker.from_env()
            
            # 檢查Docker網路
            networks = client.networks.list()
            for network in networks:
                network_info = {
                    'name': network.name,
                    'driver': network.attrs.get('Driver'),
                    'scope': network.attrs.get('Scope'),
                    'containers': len(network.attrs.get('Containers', {}))
                }
                diagnosis['docker_networks'].append(network_info)
            
            # 檢查端口衝突
            diagnosis['port_conflicts'] = self._detect_port_conflicts()
            
            # 檢查DNS解析
            diagnosis['dns_resolution'] = self._check_dns_resolution()
            
        except DockerException as e:
            self.logger.error(f"Failed to diagnose network configuration: {e}")
            
        return diagnosis
    
    def _detect_port_conflicts(self) -> List[Dict[str, any]]:
        """檢測端口衝突"""
        conflicts = []
        used_ports = set()
        
        for service, port in self.common_ports.items():
            if port in used_ports:
                conflicts.append({
                    'port': port,
                    'conflicting_services': [s for s, p in self.common_ports.items() if p == port]
                })
            used_ports.add(port)
            
        return conflicts
    
    def _check_dns_resolution(self) -> Dict[str, bool]:
        """檢查DNS解析"""
        dns_results = {}
        test_hosts = ['localhost', 'host.docker.internal']
        
        for host in test_hosts:
            try:
                socket.gethostbyname(host)
                dns_results[host] = True
            except socket.gaierror:
                dns_results[host] = False
                
        return dns_results
    
    async def run_comprehensive_diagnosis(self) -> NetworkDiagnosisResult:
        """
        執行完整的網路診斷
        
        Returns:
            NetworkDiagnosisResult: 完整的網路診斷結果
        """
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        
        # 端口檢查
        port_checks = []
        for service, port in self.common_ports.items():
            result = self.check_port_accessibility('localhost', port)
            port_checks.append(result)
        
        # 服務健康檢查
        service_checks = []
        service_endpoints = {
            'redteam-api': 'http://localhost:8000/health',
            'prometheus': 'http://localhost:9090/-/healthy',
            'grafana': 'http://localhost:3000/api/health',
            'mongo-express': 'http://localhost:8081'
        }
        
        for service, endpoint in service_endpoints.items():
            result = await self.check_service_health(service, endpoint)
            service_checks.append(result)
        
        # 容器網路檢查
        container_names = list(self.common_ports.keys())
        container_network_checks = self.check_container_network_connectivity(container_names)
        
        # 生成建議
        recommendations = self._generate_recommendations(port_checks, service_checks, container_network_checks)
        
        # 計算整體狀態
        overall_status = self._calculate_overall_status(port_checks, service_checks, container_network_checks)
        
        return NetworkDiagnosisResult(
            timestamp=timestamp,
            port_checks=port_checks,
            service_checks=service_checks,
            container_network_checks=container_network_checks,
            overall_status=overall_status,
            recommendations=recommendations
        )
    
    def _generate_recommendations(self, port_checks: List[PortCheckResult], 
                                service_checks: List[ServiceCheckResult],
                                container_checks: List[ContainerNetworkResult]) -> List[str]:
        """生成修復建議"""
        recommendations = []
        
        # 檢查端口問題
        closed_ports = [pc for pc in port_checks if pc.status == PortStatus.CLOSED]
        if closed_ports:
            recommendations.append(f"發現 {len(closed_ports)} 個端口無法連接，請檢查服務是否正常啟動")
        
        # 檢查服務問題
        unhealthy_services = [sc for sc in service_checks if sc.status != ServiceStatus.HEALTHY]
        if unhealthy_services:
            service_names = [sc.service_name for sc in unhealthy_services]
            recommendations.append(f"服務健康檢查失敗: {', '.join(service_names)}")
        
        # 檢查容器網路問題
        disconnected_containers = [cc for cc in container_checks if not cc.is_connected]
        if disconnected_containers:
            container_names = [cc.container_name for cc in disconnected_containers]
            recommendations.append(f"容器網路連接問題: {', '.join(container_names)}")
        
        if not recommendations:
            recommendations.append("網路診斷未發現明顯問題")
            
        return recommendations
    
    def _calculate_overall_status(self, port_checks: List[PortCheckResult],
                                service_checks: List[ServiceCheckResult],
                                container_checks: List[ContainerNetworkResult]) -> str:
        """計算整體狀態"""
        total_checks = len(port_checks) + len(service_checks) + len(container_checks)
        if total_checks == 0:
            return "unknown"
        
        failed_checks = 0
        failed_checks += len([pc for pc in port_checks if pc.status != PortStatus.OPEN])
        failed_checks += len([sc for sc in service_checks if sc.status != ServiceStatus.HEALTHY])
        failed_checks += len([cc for cc in container_checks if not cc.is_connected])
        
        success_rate = (total_checks - failed_checks) / total_checks
        
        if success_rate >= 0.9:
            return "healthy"
        elif success_rate >= 0.7:
            return "warning"
        else:
            return "critical"