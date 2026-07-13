"""
Unit tests for active reconnaissance module.
"""
import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from src.modules.reconnaissance.active_recon import ActiveReconModule
from src.core.interfaces.base_module import ModuleStatus, ExecutionContext, ModuleResult


class TestActiveReconModule:
    """Test cases for ActiveReconModule."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.module = ActiveReconModule("active_recon_test")
    
    def test_init(self):
        """Test module initialization."""
        assert self.module.name == "active_recon_test"
        assert self.module.logger is not None
        assert self.module.active_recon_service is not None
        assert self.module.__version__ == "1.0.0"
        assert self.module.__dependencies__ == []
    
    def test_validate_target_valid_ip(self):
        """Test target validation with valid IP addresses."""
        assert self.module.validate_target("192.168.1.100") is True
        assert self.module.validate_target("10.0.0.1") is True
        assert self.module.validate_target("172.16.1.1") is True
    
    def test_validate_target_valid_domain(self):
        """Test target validation with valid domains."""
        assert self.module.validate_target("example.com") is True
        assert self.module.validate_target("test.example.org") is True
        assert self.module.validate_target("sub.domain.net") is True
    
    def test_validate_target_valid_network_range(self):
        """Test target validation with valid network ranges."""
        assert self.module.validate_target("192.168.1.0/24") is True
        assert self.module.validate_target("10.0.0.0/24") is True
        assert self.module.validate_target("172.16.0.0/28") is True
    
    def test_validate_target_invalid_targets(self):
        """Test target validation with invalid targets."""
        assert self.module.validate_target("") is False
        assert self.module.validate_target("   ") is False
        assert self.module.validate_target("localhost") is False
        assert self.module.validate_target("127.0.0.1") is False
        assert self.module.validate_target("0.0.0.0") is False
        assert self.module.validate_target("::1") is False
    
    def test_validate_target_forbidden_domains(self):
        """Test target validation with forbidden domains."""
        assert self.module.validate_target("government.tw") is False
        assert self.module.validate_target("test.mil.tw") is False
        assert self.module.validate_target("example.gov.tw") is False
        assert self.module.validate_target("test.gov") is False
        assert self.module.validate_target("example.mil") is False
    
    def test_validate_target_large_network_range(self):
        """Test target validation with too large network ranges."""
        assert self.module.validate_target("10.0.0.0/8") is False  # Too large
        assert self.module.validate_target("192.168.0.0/16") is False  # Too large
        assert self.module.validate_target("172.16.0.0/12") is False  # Too large
    
    def test_validate_target_invalid_network_range(self):
        """Test target validation with invalid network range format."""
        assert self.module.validate_target("192.168.1.0/33") is False  # Invalid CIDR
        assert self.module.validate_target("invalid/24") is False  # Invalid IP
        assert self.module.validate_target("192.168.1.0/") is False  # Missing CIDR
    
    def test_validate_target_none(self):
        """Test target validation with None."""
        assert self.module.validate_target(None) is False
    
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService.perform_port_scan')
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService.perform_service_fingerprinting')
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService.perform_os_detection')
    def test_execute_success_domain(self, mock_os_detection, mock_fingerprinting, mock_port_scan):
        """Test successful module execution with domain target."""
        # Mock service responses
        mock_port_scan.return_value = {
            'target': 'example.com',
            'open_ports': [80, 443],
            'closed_ports': [22, 21],
            'services': {
                80: {'name': 'http', 'state': 'open'},
                443: {'name': 'https', 'state': 'open'}
            }
        }
        mock_fingerprinting.side_effect = [
            {
                'target': 'example.com',
                'port': 80,
                'service': 'apache',
                'version': '2.4.41'
            },
            {
                'target': 'example.com',
                'port': 443,
                'service': 'apache',
                'version': '2.4.41'
            }
        ]
        mock_os_detection.return_value = {
            'target': 'example.com',
            'os_family': 'Linux',
            'confidence': 85
        }
        
        context = ExecutionContext(
            exercise_id='test_exercise',
            target_config={'domain': 'example.com'},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        result = self.module.execute(context)
        
        assert isinstance(result, ModuleResult)
        assert result.status == ModuleStatus.COMPLETED
        assert result.module_name == "active_recon_test"
        assert len(result.data['targets_scanned']) == 1
        assert 'example.com' in result.data['targets_scanned']
        assert len(result.data['port_scan_results']) == 1
        assert len(result.data['service_fingerprints']) == 2  # Two open ports
        assert len(result.data['os_detection_results']) == 1
        assert result.metadata['targets_scanned'] == 1
        assert result.metadata['total_open_ports'] == 2
    
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService.perform_port_scan')
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService.perform_os_detection')
    def test_execute_success_ip_targets(self, mock_os_detection, mock_port_scan):
        """Test successful module execution with IP targets."""
        mock_port_scan.side_effect = [
            {
                'target': '192.168.1.1',
                'open_ports': [22, 80],
                'services': {22: {'name': 'ssh'}, 80: {'name': 'http'}}
            },
            {
                'target': '192.168.1.2',
                'open_ports': [443],
                'services': {443: {'name': 'https'}}
            }
        ]
        mock_os_detection.side_effect = [
            {'target': '192.168.1.1', 'os_family': 'Linux'},
            {'target': '192.168.1.2', 'os_family': 'Windows'}
        ]
        
        context = ExecutionContext(
            exercise_id='test_exercise',
            target_config={'target_ips': ['192.168.1.1', '192.168.1.2']},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        result = self.module.execute(context)
        
        assert isinstance(result, ModuleResult)
        assert result.status == ModuleStatus.COMPLETED
        assert len(result.data['targets_scanned']) == 2
        assert '192.168.1.1' in result.data['targets_scanned']
        assert '192.168.1.2' in result.data['targets_scanned']
        assert result.metadata['targets_scanned'] == 2
    
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService.scan_network_range')
    def test_execute_success_network_range(self, mock_network_scan):
        """Test successful module execution with network range."""
        mock_network_scan.return_value = [
            {
                'target': '192.168.1.10',
                'open_ports': [80],
                'services': {80: {'name': 'http'}}
            },
            {
                'target': '192.168.1.11',
                'open_ports': [22, 443],
                'services': {22: {'name': 'ssh'}, 443: {'name': 'https'}}
            }
        ]
        
        context = ExecutionContext(
            exercise_id='test_exercise',
            target_config={'ip_ranges': ['192.168.1.0/28']},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        result = self.module.execute(context)
        
        assert isinstance(result, ModuleResult)
        assert result.status == ModuleStatus.COMPLETED
        assert len(result.data['network_scan_results']) == 2
        assert result.metadata['active_hosts_found'] == 2
        assert result.metadata['total_open_ports'] == 3  # 1 + 2 ports
    
    def test_execute_no_targets(self):
        """Test module execution with no targets specified."""
        context = ExecutionContext(
            exercise_id='test_exercise',
            target_config={},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        result = self.module.execute(context)
        
        assert isinstance(result, ModuleResult)
        assert result.status == ModuleStatus.FAILED
        assert len(result.errors) > 0
        assert "No target specified" in result.errors[0]
    
    def test_execute_unauthorized_domain(self):
        """Test module execution with unauthorized domain."""
        context = ExecutionContext(
            exercise_id='test_exercise',
            target_config={'domain': 'government.tw'},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        result = self.module.execute(context)
        
        assert isinstance(result, ModuleResult)
        assert result.status == ModuleStatus.FAILED
        assert len(result.errors) > 0
        assert "not authorized" in result.errors[0]
    
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService.perform_port_scan')
    def test_execute_service_exception(self, mock_port_scan):
        """Test module execution when service raises exception."""
        mock_port_scan.side_effect = Exception("Port scan failed")
        
        context = ExecutionContext(
            exercise_id='test_exercise',
            target_config={'domain': 'example.com'},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        result = self.module.execute(context)
        
        assert isinstance(result, ModuleResult)
        assert result.status == ModuleStatus.FAILED
        assert len(result.errors) > 0
        assert "Port scan failed" in result.errors[0]
    
    def test_execute_mixed_authorized_unauthorized_targets(self):
        """Test execution with mix of authorized and unauthorized targets."""
        with patch.object(self.module.active_recon_service, 'perform_port_scan') as mock_port_scan, \
             patch.object(self.module.active_recon_service, 'perform_os_detection') as mock_os_detection:
            
            mock_port_scan.return_value = {
                'target': '192.168.1.1',
                'open_ports': [80],
                'services': {80: {'name': 'http'}}
            }
            mock_os_detection.return_value = {
                'target': '192.168.1.1',
                'os_family': 'Linux'
            }
            
            context = ExecutionContext(
                exercise_id='test_exercise',
                target_config={
                    'target_ips': ['192.168.1.1', '127.0.0.1']  # Second is unauthorized
                },
                previous_results={},
                security_constraints={},
                timestamp=datetime.now()
            )
            
            result = self.module.execute(context)
            
            # Should succeed with only authorized target
            assert result.status == ModuleStatus.COMPLETED
            assert len(result.data['targets_scanned']) == 1
            assert '192.168.1.1' in result.data['targets_scanned']
            assert '127.0.0.1' not in result.data['targets_scanned']
    
    def test_cleanup(self):
        """Test module cleanup."""
        context = ExecutionContext(
            exercise_id='test_exercise',
            target_config={'domain': 'example.com'},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        # Should not raise any exceptions
        self.module.cleanup(context)
    
    def test_module_status_transitions(self):
        """Test module status transitions during execution."""
        # Initial status should be PENDING
        assert self.module.status == ModuleStatus.PENDING
        
        # Mock the service to avoid actual network calls
        with patch.object(self.module.active_recon_service, 'perform_port_scan') as mock_port_scan, \
             patch.object(self.module.active_recon_service, 'perform_os_detection') as mock_os_detection:
            
            mock_port_scan.return_value = {
                'target': 'example.com',
                'open_ports': [],
                'services': {}
            }
            mock_os_detection.return_value = {
                'target': 'example.com',
                'os_family': 'unknown'
            }
            
            context = ExecutionContext(
                exercise_id='test_exercise',
                target_config={'domain': 'example.com'},
                previous_results={},
                security_constraints={},
                timestamp=datetime.now()
            )
            
            result = self.module.execute(context)
            
            # Status should be COMPLETED after successful execution
            assert self.module.status == ModuleStatus.COMPLETED
            assert result.status == ModuleStatus.COMPLETED
    
    def test_module_metadata(self):
        """Test module metadata and version information."""
        assert hasattr(self.module, '__version__')
        assert hasattr(self.module, '__dependencies__')
        assert isinstance(self.module.__version__, str)
        assert isinstance(self.module.__dependencies__, list)
    
    def test_calculate_summary_empty_results(self):
        """Test summary calculation with empty results."""
        findings = {
            'targets_scanned': [],
            'port_scan_results': [],
            'service_fingerprints': [],
            'network_scan_results': []
        }
        
        summary = self.module._calculate_summary(findings)
        
        assert summary['total_hosts_scanned'] == 0
        assert summary['active_hosts_found'] == 0
        assert summary['total_open_ports'] == 0
        assert summary['services_identified'] == 0
    
    def test_calculate_summary_with_results(self):
        """Test summary calculation with actual results."""
        findings = {
            'targets_scanned': ['example.com', '192.168.1.1'],
            'port_scan_results': [
                {
                    'target': 'example.com',
                    'open_ports': [80, 443]
                },
                {
                    'target': '192.168.1.1',
                    'open_ports': [22]
                }
            ],
            'service_fingerprints': [
                {'service': 'apache'},
                {'service': 'ssh'},
                {'service': 'unknown'}
            ],
            'network_scan_results': [
                {
                    'target': '192.168.1.10',
                    'open_ports': [80, 8080]
                }
            ]
        }
        
        summary = self.module._calculate_summary(findings)
        
        assert summary['total_hosts_scanned'] == 2
        assert summary['active_hosts_found'] == 3  # example.com, 192.168.1.1, 192.168.1.10
        assert summary['total_open_ports'] == 5  # 2 + 1 + 2
        assert summary['services_identified'] == 2  # apache, ssh (unknown excluded)
    
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService.perform_port_scan')
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService.perform_service_fingerprinting')
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService.perform_os_detection')
    def test_execute_with_empty_results(self, mock_os_detection, mock_fingerprinting, mock_port_scan):
        """Test module execution with empty service results."""
        # Mock empty responses
        mock_port_scan.return_value = {
            'target': 'example.com',
            'open_ports': [],
            'services': {}
        }
        mock_os_detection.return_value = {
            'target': 'example.com',
            'os_family': 'unknown'
        }
        
        context = ExecutionContext(
            exercise_id='test_exercise',
            target_config={'domain': 'example.com'},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        result = self.module.execute(context)
        
        assert isinstance(result, ModuleResult)
        assert result.status == ModuleStatus.COMPLETED
        assert len(result.data['targets_scanned']) == 1
        assert len(result.data['service_fingerprints']) == 0  # No open ports
        assert result.metadata['total_open_ports'] == 0
        assert result.metadata['services_identified'] == 0
    
    def test_execution_time_measurement(self):
        """Test that execution time is properly measured."""
        with patch.object(self.module.active_recon_service, 'perform_port_scan') as mock_port_scan, \
             patch.object(self.module.active_recon_service, 'perform_os_detection') as mock_os_detection:
            
            mock_port_scan.return_value = {
                'target': 'example.com',
                'open_ports': [],
                'services': {}
            }
            mock_os_detection.return_value = {
                'target': 'example.com',
                'os_family': 'unknown'
            }
            
            context = ExecutionContext(
                exercise_id='test_exercise',
                target_config={'domain': 'example.com'},
                previous_results={},
                security_constraints={},
                timestamp=datetime.now()
            )
            
            result = self.module.execute(context)
            
            assert result.execution_time >= 0
            assert isinstance(result.execution_time, float)