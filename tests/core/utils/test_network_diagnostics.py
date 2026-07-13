"""
網路診斷工具測試模組
"""

import pytest
import asyncio
import socket
from unittest.mock import Mock, patch, AsyncMock
from src.core.utils.network_diagnostics import (
    NetworkDiagnostics, 
    PortStatus, 
    ServiceStatus,
    PortCheckResult,
    ServiceCheckResult,
    ContainerNetworkResult
)


class TestNetworkDiagnostics:
    """網路診斷工具測試類"""
    
    def setup_method(self):
        """測試設置"""
        self.diagnostics = NetworkDiagnostics()
    
    def test_init(self):
        """測試初始化"""
        assert self.diagnostics.timeout == 5
        assert 'redteam-api' in self.diagnostics.common_ports
        assert self.diagnostics.common_ports['redteam-api'] == 8000
    
    def test_check_port_accessibility_open_port(self):
        """測試開放端口檢查"""
        # 使用一個通常開放的端口進行測試
        with patch('socket.socket') as mock_socket:
            mock_sock = Mock()
            mock_sock.connect_ex.return_value = 0
            mock_socket.return_value = mock_sock
            
            result = self.diagnostics.check_port_accessibility('localhost', 80)
            
            assert result.host == 'localhost'
            assert result.port == 80
            assert result.status == PortStatus.OPEN
            assert result.response_time is not None
            assert result.response_time >= 0
    
    def test_check_port_accessibility_closed_port(self):
        """測試關閉端口檢查"""
        with patch('socket.socket') as mock_socket:
            mock_sock = Mock()
            mock_sock.connect_ex.return_value = 1  # 連接失敗
            mock_socket.return_value = mock_sock
            
            result = self.diagnostics.check_port_accessibility('localhost', 9999)
            
            assert result.host == 'localhost'
            assert result.port == 9999
            assert result.status == PortStatus.CLOSED
    
    def test_check_port_accessibility_timeout(self):
        """測試端口連接超時"""
        with patch('socket.socket') as mock_socket:
            mock_sock = Mock()
            mock_sock.connect_ex.side_effect = socket.timeout()
            mock_socket.return_value = mock_sock
            
            result = self.diagnostics.check_port_accessibility('localhost', 8000)
            
            assert result.status == PortStatus.TIMEOUT
            assert result.error_message == "Connection timeout"
    
    def test_check_port_accessibility_exception(self):
        """測試端口檢查異常"""
        with patch('socket.socket') as mock_socket:
            mock_socket.side_effect = Exception("Network error")
            
            result = self.diagnostics.check_port_accessibility('localhost', 8000)
            
            assert result.status == PortStatus.FILTERED
            assert "Network error" in result.error_message
    
    @pytest.mark.asyncio
    async def test_check_service_health_healthy(self):
        """測試健康服務檢查"""
        with patch('aiohttp.ClientSession') as mock_session:
            # 創建模擬響應
            mock_response = Mock()
            mock_response.status = 200
            
            # 創建模擬會話
            mock_session_instance = AsyncMock()
            mock_session_instance.get.return_value.__aenter__ = AsyncMock(return_value=mock_response)
            mock_session_instance.get.return_value.__aexit__ = AsyncMock(return_value=None)
            mock_session_instance.__aenter__.return_value = mock_session_instance
            mock_session_instance.__aexit__.return_value = None
            
            mock_session.return_value = mock_session_instance
            
            result = await self.diagnostics.check_service_health(
                'test-service', 
                'http://localhost:8000/health'
            )
            
            assert result.service_name == 'test-service'
            assert result.status == ServiceStatus.HEALTHY
            assert result.status_code == 200
    
    @pytest.mark.asyncio
    async def test_check_service_health_unhealthy(self):
        """測試不健康服務檢查"""
        with patch('aiohttp.ClientSession') as mock_session:
            # 創建模擬響應
            mock_response = Mock()
            mock_response.status = 404
            
            # 創建模擬會話
            mock_session_instance = AsyncMock()
            mock_session_instance.get.return_value.__aenter__ = AsyncMock(return_value=mock_response)
            mock_session_instance.get.return_value.__aexit__ = AsyncMock(return_value=None)
            mock_session_instance.__aenter__.return_value = mock_session_instance
            mock_session_instance.__aexit__.return_value = None
            
            mock_session.return_value = mock_session_instance
            
            result = await self.diagnostics.check_service_health(
                'test-service', 
                'http://localhost:8000/health'
            )
            
            assert result.status == ServiceStatus.UNHEALTHY
            assert result.status_code == 404
    
    @pytest.mark.asyncio
    async def test_check_service_health_timeout(self):
        """測試服務檢查超時"""
        with patch('aiohttp.ClientSession') as mock_session:
            mock_session_instance = AsyncMock()
            mock_session_instance.get.side_effect = asyncio.TimeoutError()
            mock_session_instance.__aenter__.return_value = mock_session_instance
            mock_session_instance.__aexit__.return_value = None
            mock_session.return_value = mock_session_instance
            
            result = await self.diagnostics.check_service_health(
                'test-service', 
                'http://localhost:8000/health'
            )
            
            assert result.status == ServiceStatus.UNREACHABLE
            assert result.error_message == "Request timeout"
    
    def test_check_container_network_connectivity_success(self):
        """測試容器網路連接檢查成功"""
        with patch('docker.from_env') as mock_docker:
            mock_client = Mock()
            mock_container = Mock()
            
            # 模擬容器網路資訊
            mock_container.attrs = {
                'NetworkSettings': {
                    'Networks': {
                        'redteam_network': {
                            'IPAddress': '172.20.0.2'
                        }
                    }
                }
            }
            
            # 模擬容器間連接測試
            mock_container.exec_run.return_value = Mock(exit_code=0)
            
            mock_client.containers.get.return_value = mock_container
            mock_docker.return_value = mock_client
            
            results = self.diagnostics.check_container_network_connectivity(['test-container'])
            
            assert len(results) == 1
            assert results[0].container_name == 'test-container'
            assert results[0].network_name == 'redteam_network'
            assert results[0].ip_address == '172.20.0.2'
            assert results[0].is_connected is True
    
    def test_check_container_network_connectivity_not_found(self):
        """測試容器不存在的情況"""
        with patch('docker.from_env') as mock_docker:
            mock_client = Mock()
            mock_client.containers.get.side_effect = Exception("Container not found")
            mock_docker.return_value = mock_client
            
            results = self.diagnostics.check_container_network_connectivity(['nonexistent-container'])
            
            assert len(results) == 1
            assert results[0].container_name == 'nonexistent-container'
            assert results[0].is_connected is False
            assert "Container not found" in results[0].error_message
    
    def test_diagnose_network_configuration(self):
        """測試網路配置診斷"""
        with patch('docker.from_env') as mock_docker:
            mock_client = Mock()
            
            # 模擬網路列表
            mock_network = Mock()
            mock_network.name = 'redteam_network'
            mock_network.attrs = {
                'Driver': 'bridge',
                'Scope': 'local',
                'Containers': {}
            }
            mock_client.networks.list.return_value = [mock_network]
            mock_docker.return_value = mock_client
            
            with patch.object(self.diagnostics, '_detect_port_conflicts', return_value=[]):
                with patch.object(self.diagnostics, '_check_dns_resolution', return_value={'localhost': True}):
                    result = self.diagnostics.diagnose_network_configuration()
            
            assert 'docker_networks' in result
            assert len(result['docker_networks']) == 1
            assert result['docker_networks'][0]['name'] == 'redteam_network'
            assert 'port_conflicts' in result
            assert 'dns_resolution' in result
    
    def test_detect_port_conflicts(self):
        """測試端口衝突檢測"""
        # 修改common_ports以包含衝突
        original_ports = self.diagnostics.common_ports.copy()
        self.diagnostics.common_ports = {
            'service1': 8000,
            'service2': 8000,  # 衝突
            'service3': 9000
        }
        
        conflicts = self.diagnostics._detect_port_conflicts()
        
        # 恢復原始端口配置
        self.diagnostics.common_ports = original_ports
        
        assert len(conflicts) == 1
        assert conflicts[0]['port'] == 8000
        assert 'service1' in conflicts[0]['conflicting_services']
        assert 'service2' in conflicts[0]['conflicting_services']
    
    def test_check_dns_resolution(self):
        """測試DNS解析檢查"""
        with patch('socket.gethostbyname') as mock_gethostbyname:
            mock_gethostbyname.return_value = '127.0.0.1'
            
            result = self.diagnostics._check_dns_resolution()
            
            assert 'localhost' in result
            assert result['localhost'] is True
    
    def test_check_dns_resolution_failure(self):
        """測試DNS解析失敗"""
        with patch('socket.gethostbyname') as mock_gethostbyname:
            mock_gethostbyname.side_effect = socket.gaierror("Name resolution failed")
            
            result = self.diagnostics._check_dns_resolution()
            
            assert 'localhost' in result
            assert result['localhost'] is False
    
    @pytest.mark.asyncio
    async def test_run_comprehensive_diagnosis(self):
        """測試完整診斷流程"""
        # 模擬各種檢查方法
        with patch.object(self.diagnostics, 'check_port_accessibility') as mock_port_check:
            with patch.object(self.diagnostics, 'check_service_health') as mock_service_check:
                with patch.object(self.diagnostics, 'check_container_network_connectivity') as mock_container_check:
                    
                    # 設置模擬返回值
                    mock_port_check.return_value = PortCheckResult(
                        host='localhost', port=8000, status=PortStatus.OPEN, response_time=0.1
                    )
                    
                    mock_service_check.return_value = ServiceCheckResult(
                        service_name='test-service', endpoint='http://localhost:8000/health',
                        status=ServiceStatus.HEALTHY, response_time=0.2, status_code=200
                    )
                    
                    mock_container_check.return_value = [
                        ContainerNetworkResult(
                            container_name='test-container', network_name='test_network',
                            ip_address='172.20.0.2', is_connected=True, can_reach_others={}
                        )
                    ]
                    
                    result = await self.diagnostics.run_comprehensive_diagnosis()
                    
                    assert result.timestamp is not None
                    assert result.overall_status in ['healthy', 'warning', 'critical']
                    assert len(result.port_checks) > 0
                    assert len(result.service_checks) > 0
                    assert len(result.container_network_checks) > 0
                    assert len(result.recommendations) > 0
    
    def test_generate_recommendations_no_issues(self):
        """測試無問題時的建議生成"""
        port_checks = [PortCheckResult('localhost', 8000, PortStatus.OPEN, 0.1)]
        service_checks = [ServiceCheckResult('test', 'http://test', ServiceStatus.HEALTHY, 0.1, 200)]
        container_checks = [ContainerNetworkResult('test', 'net', '1.1.1.1', True, {})]
        
        recommendations = self.diagnostics._generate_recommendations(
            port_checks, service_checks, container_checks
        )
        
        assert len(recommendations) == 1
        assert "未發現明顯問題" in recommendations[0]
    
    def test_generate_recommendations_with_issues(self):
        """測試有問題時的建議生成"""
        port_checks = [PortCheckResult('localhost', 8000, PortStatus.CLOSED)]
        service_checks = [ServiceCheckResult('test', 'http://test', ServiceStatus.UNHEALTHY)]
        container_checks = [ContainerNetworkResult('test', 'net', None, False, {})]
        
        recommendations = self.diagnostics._generate_recommendations(
            port_checks, service_checks, container_checks
        )
        
        assert len(recommendations) == 3
        assert any("端口無法連接" in rec for rec in recommendations)
        assert any("健康檢查失敗" in rec for rec in recommendations)
        assert any("網路連接問題" in rec for rec in recommendations)
    
    def test_calculate_overall_status_healthy(self):
        """測試健康狀態計算"""
        port_checks = [PortCheckResult('localhost', 8000, PortStatus.OPEN)]
        service_checks = [ServiceCheckResult('test', 'http://test', ServiceStatus.HEALTHY)]
        container_checks = [ContainerNetworkResult('test', 'net', '1.1.1.1', True, {})]
        
        status = self.diagnostics._calculate_overall_status(
            port_checks, service_checks, container_checks
        )
        
        assert status == "healthy"
    
    def test_calculate_overall_status_critical(self):
        """測試嚴重狀態計算"""
        port_checks = [PortCheckResult('localhost', 8000, PortStatus.CLOSED)]
        service_checks = [ServiceCheckResult('test', 'http://test', ServiceStatus.UNHEALTHY)]
        container_checks = [ContainerNetworkResult('test', 'net', None, False, {})]
        
        status = self.diagnostics._calculate_overall_status(
            port_checks, service_checks, container_checks
        )
        
        assert status == "critical"
    
    def test_calculate_overall_status_unknown(self):
        """測試未知狀態計算"""
        status = self.diagnostics._calculate_overall_status([], [], [])
        assert status == "unknown"