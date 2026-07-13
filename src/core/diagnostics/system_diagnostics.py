"""
系統診斷工具 - 執行完整的系統診斷，識別所有配置和連接問題
System Diagnostics Tool - Performs comprehensive system diagnosis to identify all configuration and connection issues
"""

import os
import json
import yaml
import socket
import subprocess
import requests
from datetime import datetime
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from pathlib import Path
import logging

logger = logging.getLogger(__name__)

@dataclass
class DiagnosticResult:
    """診斷結果數據模型"""
    component: str
    status: str  # 'healthy', 'warning', 'error', 'unknown'
    message: str
    details: Dict[str, Any]
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['timestamp'] = self.timestamp.isoformat()
        return result

@dataclass
class SystemDiagnosticsReport:
    """系統診斷報告"""
    overall_status: str
    total_checks: int
    healthy_count: int
    warning_count: int
    error_count: int
    results: List[DiagnosticResult]
    recommendations: List[str]
    timestamp: datetime
    
    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        result['timestamp'] = self.timestamp.isoformat()
        result['results'] = [r.to_dict() for r in self.results]
        return result

class SystemDiagnostics:
    """系統診斷主類"""
    
    def __init__(self):
        self.results: List[DiagnosticResult] = []
        self.recommendations: List[str] = []
        self.workspace_root = Path.cwd()
        
    def run_full_diagnostics(self) -> SystemDiagnosticsReport:
        """執行完整系統診斷"""
        logger.info("開始執行系統診斷...")
        
        # 清空之前的結果
        self.results = []
        self.recommendations = []
        
        # 執行各項診斷檢查
        self._check_docker_compose_configuration()
        self._check_prometheus_configuration()
        self._check_network_connectivity()
        self._check_container_health()
        self._check_environment_variables()
        self._check_file_permissions()
        self._check_port_availability()
        self._check_dependency_relationships()
        
        # 生成報告
        return self._generate_report()
    
    def _check_docker_compose_configuration(self):
        """檢查Docker Compose配置"""
        logger.info("檢查Docker Compose配置...")
        
        compose_files = [
            'docker-compose.yml',
            'docker-compose.dev.yml', 
            'docker-compose.prod.yml',
            'docker-compose.test.yml'
        ]
        
        for compose_file in compose_files:
            file_path = self.workspace_root / compose_file
            if not file_path.exists():
                if compose_file == 'docker-compose.yml':
                    self._add_result('docker-compose', 'error', 
                                   f'主要Docker Compose文件不存在: {compose_file}', 
                                   {'file_path': str(file_path)})
                continue
                
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    compose_config = yaml.safe_load(f)
                
                # 檢查基本結構
                issues = self._validate_compose_structure(compose_config, compose_file)
                
                if issues:
                    self._add_result('docker-compose', 'warning',
                                   f'{compose_file} 配置存在問題',
                                   {'issues': issues, 'file': compose_file})
                else:
                    self._add_result('docker-compose', 'healthy',
                                   f'{compose_file} 配置正常',
                                   {'file': compose_file})
                    
            except yaml.YAMLError as e:
                self._add_result('docker-compose', 'error',
                               f'{compose_file} YAML語法錯誤: {str(e)}',
                               {'file': compose_file, 'error': str(e)})
            except Exception as e:
                self._add_result('docker-compose', 'error',
                               f'無法讀取 {compose_file}: {str(e)}',
                               {'file': compose_file, 'error': str(e)})
    
    def _validate_compose_structure(self, config: Dict, filename: str) -> List[str]:
        """驗證Docker Compose結構"""
        issues = []
        
        if 'services' not in config:
            issues.append('缺少services定義')
            return issues
        
        services = config['services']
        required_services = ['redteam-api', 'mongodb', 'redis']
        
        # 檢查必要服務
        for service in required_services:
            if service not in services:
                issues.append(f'缺少必要服務: {service}')
        
        # 檢查服務配置
        for service_name, service_config in services.items():
            service_issues = self._validate_service_config(service_name, service_config)
            issues.extend(service_issues)
        
        # 檢查網路配置
        if 'networks' in config:
            network_issues = self._validate_network_config(config['networks'])
            issues.extend(network_issues)
        
        return issues
    
    def _validate_service_config(self, service_name: str, config: Dict) -> List[str]:
        """驗證單個服務配置"""
        issues = []
        
        # 檢查健康檢查配置
        if 'healthcheck' in config:
            hc = config['healthcheck']
            if 'test' not in hc:
                issues.append(f'{service_name}: 健康檢查缺少test命令')
            if 'interval' not in hc:
                issues.append(f'{service_name}: 健康檢查缺少interval設定')
        
        # 檢查依賴關係
        if 'depends_on' in config:
            deps = config['depends_on']
            if isinstance(deps, dict):
                for dep_service, dep_config in deps.items():
                    if isinstance(dep_config, dict) and 'condition' in dep_config:
                        if dep_config['condition'] not in ['service_healthy', 'service_started', 'service_completed_successfully']:
                            issues.append(f'{service_name}: 無效的依賴條件 {dep_config["condition"]}')
        
        # 檢查端口映射
        if 'ports' in config:
            ports = config['ports']
            for port_mapping in ports:
                if ':' not in str(port_mapping):
                    issues.append(f'{service_name}: 無效的端口映射格式 {port_mapping}')
        
        return issues
    
    def _validate_network_config(self, networks: Dict) -> List[str]:
        """驗證網路配置"""
        issues = []
        
        for network_name, network_config in networks.items():
            if isinstance(network_config, dict):
                if 'driver' in network_config:
                    driver = network_config['driver']
                    if driver not in ['bridge', 'host', 'overlay', 'macvlan', 'none']:
                        issues.append(f'網路 {network_name}: 不支援的驅動程式 {driver}')
        
        return issues
    
    def _check_prometheus_configuration(self):
        """檢查Prometheus配置"""
        logger.info("檢查Prometheus配置...")
        
        prometheus_config_path = self.workspace_root / 'docker' / 'prometheus' / 'prometheus.yml'
        
        if not prometheus_config_path.exists():
            self._add_result('prometheus', 'error',
                           'Prometheus配置文件不存在',
                           {'expected_path': str(prometheus_config_path)})
            return
        
        try:
            with open(prometheus_config_path, 'r', encoding='utf-8') as f:
                prometheus_config = yaml.safe_load(f)
            
            # 檢查基本配置結構
            issues = self._validate_prometheus_config(prometheus_config)
            
            if issues:
                self._add_result('prometheus', 'warning',
                               'Prometheus配置存在問題',
                               {'issues': issues, 'config_path': str(prometheus_config_path)})
                self.recommendations.extend([
                    '檢查Prometheus配置中的scrape targets是否可達',
                    '驗證alerting rules語法是否正確',
                    '確認所有監控目標服務已正確啟動'
                ])
            else:
                self._add_result('prometheus', 'healthy',
                               'Prometheus配置正常',
                               {'config_path': str(prometheus_config_path)})
                
        except yaml.YAMLError as e:
            self._add_result('prometheus', 'error',
                           f'Prometheus配置YAML語法錯誤: {str(e)}',
                           {'config_path': str(prometheus_config_path), 'error': str(e)})
        except Exception as e:
            self._add_result('prometheus', 'error',
                           f'無法讀取Prometheus配置: {str(e)}',
                           {'config_path': str(prometheus_config_path), 'error': str(e)})
    
    def _validate_prometheus_config(self, config: Dict) -> List[str]:
        """驗證Prometheus配置"""
        issues = []
        
        # 檢查全局配置
        if 'global' not in config:
            issues.append('缺少global配置段')
        else:
            global_config = config['global']
            if 'scrape_interval' not in global_config:
                issues.append('global配置缺少scrape_interval')
        
        # 檢查scrape配置
        if 'scrape_configs' not in config:
            issues.append('缺少scrape_configs配置')
        else:
            scrape_configs = config['scrape_configs']
            for i, scrape_config in enumerate(scrape_configs):
                if 'job_name' not in scrape_config:
                    issues.append(f'scrape_configs[{i}]: 缺少job_name')
                if 'static_configs' not in scrape_config:
                    issues.append(f'scrape_configs[{i}]: 缺少static_configs')
                else:
                    static_configs = scrape_config['static_configs']
                    for j, static_config in enumerate(static_configs):
                        if 'targets' not in static_config:
                            issues.append(f'scrape_configs[{i}].static_configs[{j}]: 缺少targets')
        
        # 檢查alerting配置
        if 'alerting' in config:
            alerting = config['alerting']
            if 'alertmanagers' in alerting:
                alertmanagers = alerting['alertmanagers']
                for i, am_config in enumerate(alertmanagers):
                    if 'static_configs' not in am_config:
                        issues.append(f'alerting.alertmanagers[{i}]: 缺少static_configs')
        
        return issues
    
    def _check_network_connectivity(self):
        """檢查網路連接性"""
        logger.info("檢查網路連接性...")
        
        # 定義需要檢查的服務端點
        endpoints = {
            'redteam-api': ('localhost', 8000),
            'mongodb': ('localhost', 27017),
            'redis': ('localhost', 6379),
            'prometheus': ('localhost', 9090),
            'grafana': ('localhost', 3000),
            'alertmanager': ('localhost', 9093)
        }
        
        for service_name, (host, port) in endpoints.items():
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(5)
                result = sock.connect_ex((host, port))
                sock.close()
                
                if result == 0:
                    self._add_result('network', 'healthy',
                                   f'{service_name} 端口 {port} 可達',
                                   {'service': service_name, 'host': host, 'port': port})
                else:
                    self._add_result('network', 'warning',
                                   f'{service_name} 端口 {port} 不可達',
                                   {'service': service_name, 'host': host, 'port': port})
                    
            except Exception as e:
                self._add_result('network', 'error',
                               f'檢查 {service_name} 連接時發生錯誤: {str(e)}',
                               {'service': service_name, 'host': host, 'port': port, 'error': str(e)})
    
    def _check_container_health(self):
        """檢查容器健康狀態"""
        logger.info("檢查容器健康狀態...")
        
        try:
            # 使用docker ps檢查容器狀態
            result = subprocess.run(['docker', 'ps', '--format', 'json'], 
                                  capture_output=True, text=True, timeout=30)
            
            if result.returncode != 0:
                self._add_result('containers', 'error',
                               '無法執行docker ps命令',
                               {'error': result.stderr})
                return
            
            if not result.stdout.strip():
                self._add_result('containers', 'warning',
                               '沒有運行中的容器',
                               {'containers': []})
                return
            
            containers = []
            for line in result.stdout.strip().split('\n'):
                if line.strip():
                    try:
                        container_info = json.loads(line)
                        containers.append(container_info)
                    except json.JSONDecodeError:
                        continue
            
            # 檢查預期的容器
            expected_containers = [
                'redteam-api', 'mongodb', 'redis', 'prometheus', 
                'grafana', 'alertmanager', 'node-exporter', 'cadvisor'
            ]
            
            running_containers = [c.get('Names', '') for c in containers]
            
            for expected in expected_containers:
                found = any(expected in name for name in running_containers)
                if found:
                    self._add_result('containers', 'healthy',
                                   f'容器 {expected} 正在運行',
                                   {'container': expected})
                else:
                    self._add_result('containers', 'warning',
                                   f'容器 {expected} 未運行',
                                   {'container': expected})
            
            # 檢查容器健康狀態
            self._check_container_health_status()
            
        except subprocess.TimeoutExpired:
            self._add_result('containers', 'error',
                           'Docker命令執行超時',
                           {'timeout': 30})
        except FileNotFoundError:
            self._add_result('containers', 'error',
                           'Docker命令不存在，請確認Docker已安裝',
                           {})
        except Exception as e:
            self._add_result('containers', 'error',
                           f'檢查容器狀態時發生錯誤: {str(e)}',
                           {'error': str(e)})
    
    def _check_container_health_status(self):
        """檢查容器健康檢查狀態"""
        try:
            result = subprocess.run(['docker', 'ps', '--format', 
                                   'table {{.Names}}\t{{.Status}}'], 
                                  capture_output=True, text=True, timeout=30)
            
            if result.returncode == 0:
                lines = result.stdout.strip().split('\n')[1:]  # 跳過標題行
                for line in lines:
                    if '\t' in line:
                        name, status = line.split('\t', 1)
                        if 'healthy' in status.lower():
                            self._add_result('container-health', 'healthy',
                                           f'容器 {name} 健康檢查通過',
                                           {'container': name, 'status': status})
                        elif 'unhealthy' in status.lower():
                            self._add_result('container-health', 'error',
                                           f'容器 {name} 健康檢查失敗',
                                           {'container': name, 'status': status})
                        elif 'starting' in status.lower():
                            self._add_result('container-health', 'warning',
                                           f'容器 {name} 正在啟動中',
                                           {'container': name, 'status': status})
                        
        except Exception as e:
            logger.warning(f"無法檢查容器健康狀態: {e}")
    
    def _check_environment_variables(self):
        """檢查環境變數配置"""
        logger.info("檢查環境變數配置...")
        
        env_example_path = self.workspace_root / '.env.example'
        env_path = self.workspace_root / '.env'
        
        # 檢查.env.example是否存在
        if not env_example_path.exists():
            self._add_result('environment', 'warning',
                           '.env.example文件不存在',
                           {'expected_path': str(env_example_path)})
        
        # 檢查.env文件
        if not env_path.exists():
            self._add_result('environment', 'warning',
                           '.env文件不存在，將使用預設值',
                           {'expected_path': str(env_path)})
            self.recommendations.append('創建.env文件並設定適當的環境變數')
        else:
            # 檢查關鍵環境變數
            self._validate_env_file(env_path)
    
    def _validate_env_file(self, env_path: Path):
        """驗證.env文件內容"""
        try:
            with open(env_path, 'r', encoding='utf-8') as f:
                env_content = f.read()
            
            # 檢查關鍵變數
            required_vars = [
                'SECRET_KEY', 'MONGODB_URL', 'REDIS_URL',
                'MONGO_ROOT_USERNAME', 'MONGO_ROOT_PASSWORD'
            ]
            
            missing_vars = []
            for var in required_vars:
                if f'{var}=' not in env_content:
                    missing_vars.append(var)
            
            if missing_vars:
                self._add_result('environment', 'warning',
                               f'缺少重要環境變數: {", ".join(missing_vars)}',
                               {'missing_vars': missing_vars})
                self.recommendations.append('在.env文件中設定所有必要的環境變數')
            else:
                self._add_result('environment', 'healthy',
                               '環境變數配置完整',
                               {'env_file': str(env_path)})
                
        except Exception as e:
            self._add_result('environment', 'error',
                           f'無法讀取.env文件: {str(e)}',
                           {'env_file': str(env_path), 'error': str(e)})
    
    def _check_file_permissions(self):
        """檢查文件權限"""
        logger.info("檢查文件權限...")
        
        # 檢查重要目錄和文件的權限
        important_paths = [
            'docker/prometheus/prometheus.yml',
            'docker/alertmanager/alertmanager.yml',
            'docker/mongodb/init',
            'logs',
            'storage',
            'data'
        ]
        
        for path_str in important_paths:
            path = self.workspace_root / path_str
            
            if not path.exists():
                self._add_result('permissions', 'warning',
                               f'路徑不存在: {path_str}',
                               {'path': str(path)})
                continue
            
            try:
                # 檢查讀取權限
                if path.is_file():
                    with open(path, 'r') as f:
                        f.read(1)
                elif path.is_dir():
                    list(path.iterdir())
                
                self._add_result('permissions', 'healthy',
                               f'路徑 {path_str} 權限正常',
                               {'path': str(path)})
                
            except PermissionError:
                self._add_result('permissions', 'error',
                               f'路徑 {path_str} 權限不足',
                               {'path': str(path)})
                self.recommendations.append(f'檢查並修正 {path_str} 的文件權限')
            except Exception as e:
                self._add_result('permissions', 'warning',
                               f'檢查路徑 {path_str} 時發生錯誤: {str(e)}',
                               {'path': str(path), 'error': str(e)})
    
    def _check_port_availability(self):
        """檢查端口可用性"""
        logger.info("檢查端口可用性...")
        
        # 從docker-compose.yml中提取端口映射
        compose_path = self.workspace_root / 'docker-compose.yml'
        
        if not compose_path.exists():
            self._add_result('ports', 'error',
                           'docker-compose.yml不存在，無法檢查端口',
                           {})
            return
        
        try:
            with open(compose_path, 'r', encoding='utf-8') as f:
                compose_config = yaml.safe_load(f)
            
            ports_to_check = []
            
            if 'services' in compose_config:
                for service_name, service_config in compose_config['services'].items():
                    if 'ports' in service_config:
                        for port_mapping in service_config['ports']:
                            if ':' in str(port_mapping):
                                host_port = str(port_mapping).split(':')[0]
                                try:
                                    port_num = int(host_port)
                                    ports_to_check.append((service_name, port_num))
                                except ValueError:
                                    continue
            
            # 檢查端口是否被佔用
            for service_name, port in ports_to_check:
                if self._is_port_in_use(port):
                    self._add_result('ports', 'warning',
                                   f'端口 {port} ({service_name}) 已被佔用',
                                   {'service': service_name, 'port': port})
                else:
                    self._add_result('ports', 'healthy',
                                   f'端口 {port} ({service_name}) 可用',
                                   {'service': service_name, 'port': port})
                    
        except Exception as e:
            self._add_result('ports', 'error',
                           f'檢查端口可用性時發生錯誤: {str(e)}',
                           {'error': str(e)})
    
    def _is_port_in_use(self, port: int) -> bool:
        """檢查端口是否被佔用"""
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                sock.settimeout(1)
                result = sock.connect_ex(('localhost', port))
                return result == 0
        except Exception:
            return False
    
    def _check_dependency_relationships(self):
        """檢查依賴關係"""
        logger.info("檢查服務依賴關係...")
        
        compose_path = self.workspace_root / 'docker-compose.yml'
        
        if not compose_path.exists():
            return
        
        try:
            with open(compose_path, 'r', encoding='utf-8') as f:
                compose_config = yaml.safe_load(f)
            
            if 'services' not in compose_config:
                return
            
            services = compose_config['services']
            dependency_issues = []
            
            # 檢查依賴關係的循環引用
            dependency_graph = {}
            for service_name, service_config in services.items():
                deps = []
                if 'depends_on' in service_config:
                    depends_on = service_config['depends_on']
                    if isinstance(depends_on, list):
                        deps = depends_on
                    elif isinstance(depends_on, dict):
                        deps = list(depends_on.keys())
                dependency_graph[service_name] = deps
            
            # 檢查循環依賴
            cycles = self._find_dependency_cycles(dependency_graph)
            if cycles:
                dependency_issues.append(f'發現循環依賴: {cycles}')
            
            # 檢查依賴的服務是否存在
            for service_name, deps in dependency_graph.items():
                for dep in deps:
                    if dep not in services:
                        dependency_issues.append(f'{service_name} 依賴不存在的服務: {dep}')
            
            if dependency_issues:
                self._add_result('dependencies', 'error',
                               '服務依賴關係存在問題',
                               {'issues': dependency_issues})
                self.recommendations.append('修復服務依賴關係配置')
            else:
                self._add_result('dependencies', 'healthy',
                               '服務依賴關係正常',
                               {'dependency_graph': dependency_graph})
                
        except Exception as e:
            self._add_result('dependencies', 'error',
                           f'檢查依賴關係時發生錯誤: {str(e)}',
                           {'error': str(e)})
    
    def _find_dependency_cycles(self, graph: Dict[str, List[str]]) -> List[List[str]]:
        """查找依賴關係中的循環引用"""
        def dfs(node, path, visited, cycles):
            if node in path:
                cycle_start = path.index(node)
                cycles.append(path[cycle_start:] + [node])
                return
            
            if node in visited:
                return
            
            visited.add(node)
            path.append(node)
            
            for neighbor in graph.get(node, []):
                dfs(neighbor, path, visited, cycles)
            
            path.pop()
        
        cycles = []
        visited = set()
        
        for node in graph:
            if node not in visited:
                dfs(node, [], visited, cycles)
        
        return cycles
    
    def _add_result(self, component: str, status: str, message: str, details: Dict[str, Any]):
        """添加診斷結果"""
        result = DiagnosticResult(
            component=component,
            status=status,
            message=message,
            details=details,
            timestamp=datetime.now()
        )
        self.results.append(result)
    
    def _generate_report(self) -> SystemDiagnosticsReport:
        """生成診斷報告"""
        total_checks = len(self.results)
        healthy_count = len([r for r in self.results if r.status == 'healthy'])
        warning_count = len([r for r in self.results if r.status == 'warning'])
        error_count = len([r for r in self.results if r.status == 'error'])
        
        # 確定整體狀態
        if error_count > 0:
            overall_status = 'error'
        elif warning_count > 0:
            overall_status = 'warning'
        else:
            overall_status = 'healthy'
        
        # 添加通用建議
        if error_count > 0:
            self.recommendations.insert(0, '系統存在嚴重問題，需要立即修復')
        elif warning_count > 0:
            self.recommendations.insert(0, '系統存在一些警告，建議進行優化')
        
        return SystemDiagnosticsReport(
            overall_status=overall_status,
            total_checks=total_checks,
            healthy_count=healthy_count,
            warning_count=warning_count,
            error_count=error_count,
            results=self.results,
            recommendations=self.recommendations,
            timestamp=datetime.now()
        )
    
    def save_report(self, report: SystemDiagnosticsReport, output_path: Optional[str] = None) -> str:
        """保存診斷報告到文件"""
        if output_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = f'system_diagnostics_report_{timestamp}.json'
        
        report_dict = report.to_dict()
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(report_dict, f, ensure_ascii=False, indent=2)
        
        logger.info(f"診斷報告已保存到: {output_path}")
        return output_path