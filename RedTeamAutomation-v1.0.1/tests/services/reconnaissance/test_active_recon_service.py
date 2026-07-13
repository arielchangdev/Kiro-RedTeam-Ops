"""
Unit tests for active reconnaissance service.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import subprocess
from datetime import datetime
from ipaddress import ip_network, ip_address

from src.services.reconnaissance.active_recon_service import ActiveReconService


class TestActiveReconService:
    """Test cases for ActiveReconService."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.service = ActiveReconService()
    
    def test_init(self):
        """Test service initialization."""
        assert self.service.logger is not None
        assert isinstance(self.service.common_ports, list)
        assert 80 in self.service.common_ports
        assert 443 in self.service.common_ports
    
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService._nmap_scan')
    def test_perform_port_scan_with_nmap(self, mock_nmap):
        """Test port scanning with Nmap available."""
        mock_nmap.return_value = {
            'open_ports': [80, 443],
            'closed_ports': [22, 21],
            'services': {
                80: {'name': 'http', 'state': 'open'},
                443: {'name': 'https', 'state': 'open'}
            }
        }
        
        result = self.service.perform_port_scan('example.com', [80, 443, 22, 21])
        
        assert result['target'] == 'example.com'
        assert result['open_ports'] == [80, 443]
        assert result['closed_ports'] == [22, 21]
        assert 80 in result['services']
        assert result['services'][80]['name'] == 'http'
    
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService._nmap_scan')
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService._socket_scan')
    def test_perform_port_scan_fallback_to_socket(self, mock_socket, mock_nmap):
        """Test port scanning fallback to socket when Nmap unavailable."""
        mock_nmap.return_value = None  # Nmap not available
        mock_socket.return_value = {
            'open_ports': [80],
            'closed_ports': [443, 22, 21],
            'services': {80: {'name': 'http', 'state': 'open'}}
        }
        
        result = self.service.perform_port_scan('example.com', [80, 443, 22, 21])
        
        assert result['target'] == 'example.com'
        assert result['open_ports'] == [80]
        assert result['closed_ports'] == [443, 22, 21]
        mock_socket.assert_called_once()
    
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService._grab_banner')
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService._nmap_service_detection')
    def test_perform_service_fingerprinting(self, mock_nmap_service, mock_banner):
        """Test service fingerprinting."""
        mock_banner.return_value = "Apache/2.4.41 (Ubuntu)"
        mock_nmap_service.return_value = {
            'name': 'http',
            'product': 'Apache httpd',
            'version': '2.4.41'
        }
        
        result = self.service.perform_service_fingerprinting('example.com', 80)
        
        assert result['target'] == 'example.com'
        assert result['port'] == 80
        assert result['banner'] == "Apache/2.4.41 (Ubuntu)"
        assert 'banner_grab' in result['fingerprint_methods']
        assert 'nmap_service_detection' in result['fingerprint_methods']
    
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService._nmap_os_detection')
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService._ttl_based_os_detection')
    def test_perform_os_detection(self, mock_ttl, mock_nmap_os):
        """Test OS detection."""
        mock_nmap_os.return_value = {
            'os_family': 'Linux',
            'os_version': 'Ubuntu 20.04',
            'confidence': 95
        }
        mock_ttl.return_value = {
            'os_family': 'Linux/Unix',
            'confidence': 70
        }
        
        result = self.service.perform_os_detection('example.com')
        
        assert result['target'] == 'example.com'
        assert result['os_family'] == 'Linux'
        assert result['confidence'] == 95
        assert 'nmap_os_detection' in result['detection_methods']
    
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService._discover_active_hosts')
    @patch('src.services.reconnaissance.active_recon_service.ActiveReconService.perform_port_scan')
    def test_scan_network_range(self, mock_port_scan, mock_discover):
        """Test network range scanning."""
        mock_discover.return_value = [ip_address('192.168.1.1'), ip_address('192.168.1.2')]
        mock_port_scan.side_effect = [
            {'target': '192.168.1.1', 'open_ports': [80]},
            {'target': '192.168.1.2', 'open_ports': [22, 80]}
        ]
        
        result = self.service.scan_network_range('192.168.1.0/24')
        
        assert len(result) == 2
        assert result[0]['target'] == '192.168.1.1'
        assert result[1]['target'] == '192.168.1.2'
        mock_discover.assert_called_once()
    
    @patch('subprocess.run')
    def test_nmap_scan_success(self, mock_subprocess):
        """Test successful Nmap scan."""
        mock_xml = '''<?xml version="1.0" encoding="UTF-8"?>
        <nmaprun>
            <host>
                <ports>
                    <port protocol="tcp" portid="80">
                        <state state="open"/>
                        <service name="http" product="Apache httpd" version="2.4.41"/>
                    </port>
                    <port protocol="tcp" portid="443">
                        <state state="open"/>
                        <service name="https"/>
                    </port>
                </ports>
            </host>
        </nmaprun>'''
        
        mock_subprocess.return_value = Mock(returncode=0, stdout=mock_xml)
        
        result = self.service._nmap_scan('example.com', [80, 443], 'tcp')
        
        assert result is not None
        assert 80 in result['open_ports']
        assert 443 in result['open_ports']
        assert result['services'][80]['name'] == 'http'
    
    @patch('subprocess.run')
    def test_nmap_scan_failure(self, mock_subprocess):
        """Test Nmap scan failure."""
        mock_subprocess.side_effect = FileNotFoundError("nmap not found")
        
        result = self.service._nmap_scan('example.com', [80, 443], 'tcp')
        
        assert result is None
    
    @patch('socket.socket')
    def test_socket_scan(self, mock_socket_class):
        """Test socket-based port scanning."""
        mock_socket = Mock()
        mock_socket_class.return_value = mock_socket
        
        # Mock successful connection for port 80, failed for others
        def mock_connect_ex(address):
            if address[1] == 80:
                return 0  # Success
            else:
                return 1  # Failed
        
        mock_socket.connect_ex = mock_connect_ex
        
        result = self.service._socket_scan('example.com', [80, 443, 22])
        
        assert 80 in result['open_ports']
        assert 443 in result['closed_ports']
        assert 22 in result['closed_ports']
        assert 80 in result['services']
    
    def test_parse_nmap_xml(self):
        """Test Nmap XML parsing."""
        xml_output = '''<?xml version="1.0" encoding="UTF-8"?>
        <nmaprun>
            <host>
                <ports>
                    <port protocol="tcp" portid="80">
                        <state state="open"/>
                        <service name="http" product="Apache httpd" version="2.4.41"/>
                    </port>
                    <port protocol="tcp" portid="22">
                        <state state="closed"/>
                    </port>
                </ports>
                <os>
                    <osmatch name="Linux 3.2 - 4.9" accuracy="95"/>
                </os>
            </host>
        </nmaprun>'''
        
        result = self.service._parse_nmap_xml(xml_output)
        
        assert 80 in result['open_ports']
        assert 22 in result['closed_ports']
        assert result['services'][80]['name'] == 'http'
        assert result['services'][80]['product'] == 'Apache httpd'
        assert result['os_detection']['name'] == 'Linux 3.2 - 4.9'
        assert result['os_detection']['accuracy'] == 95
    
    @patch('socket.socket')
    def test_grab_banner_http(self, mock_socket_class):
        """Test HTTP banner grabbing."""
        mock_socket = Mock()
        mock_socket_class.return_value = mock_socket
        mock_socket.recv.return_value = b"HTTP/1.1 200 OK\r\nServer: Apache/2.4.41\r\n\r\n"
        
        result = self.service._grab_banner('example.com', 80)
        
        assert 'Apache/2.4.41' in result
        mock_socket.send.assert_called_once()
    
    @patch('socket.socket')
    def test_grab_banner_failure(self, mock_socket_class):
        """Test banner grabbing failure."""
        mock_socket = Mock()
        mock_socket_class.return_value = mock_socket
        mock_socket.connect.side_effect = ConnectionRefusedError()
        
        result = self.service._grab_banner('example.com', 80)
        
        assert result == ""
    
    def test_analyze_banner_apache(self):
        """Test banner analysis for Apache."""
        banner = "HTTP/1.1 200 OK\r\nServer: Apache/2.4.41 (Ubuntu)\r\n"
        
        result = self.service._analyze_banner(banner, 80)
        
        assert result['service'] == 'apache'
        assert result['version'] == '2.4.41'
    
    def test_analyze_banner_nginx(self):
        """Test banner analysis for Nginx."""
        banner = "HTTP/1.1 200 OK\r\nServer: nginx/1.18.0\r\n"
        
        result = self.service._analyze_banner(banner, 80)
        
        assert result['service'] == 'nginx'
        assert result['version'] == '1.18.0'
    
    def test_analyze_banner_ssh(self):
        """Test banner analysis for SSH."""
        banner = "SSH-2.0-OpenSSH_8.2p1 Ubuntu-4ubuntu0.2"
        
        result = self.service._analyze_banner(banner, 22)
        
        assert result['service'] == 'ssh'
        assert result['version'] == '8.2p1'
    
    def test_analyze_banner_unknown(self):
        """Test banner analysis for unknown service."""
        banner = "Some unknown service banner"
        
        result = self.service._analyze_banner(banner, 9999)
        
        assert result['service'] == 'unknown'
        assert result['version'] == 'unknown'
    
    @patch('subprocess.run')
    def test_nmap_service_detection(self, mock_subprocess):
        """Test Nmap service detection."""
        mock_xml = '''<?xml version="1.0" encoding="UTF-8"?>
        <nmaprun>
            <host>
                <ports>
                    <port protocol="tcp" portid="80">
                        <state state="open"/>
                        <service name="http" product="Apache httpd" version="2.4.41"/>
                    </port>
                </ports>
            </host>
        </nmaprun>'''
        
        mock_subprocess.return_value = Mock(returncode=0, stdout=mock_xml)
        
        result = self.service._nmap_service_detection('example.com', 80)
        
        assert result is not None
        assert result['name'] == 'http'
        assert result['product'] == 'Apache httpd'
        assert result['version'] == '2.4.41'
    
    @patch('socket.socket')
    def test_http_probe(self, mock_socket_class):
        """Test HTTP-specific probe."""
        mock_socket = Mock()
        mock_socket_class.return_value = mock_socket
        mock_socket.recv.return_value = b"HTTP/1.1 200 OK\r\nServer: Apache/2.4.41\r\nContent-Type: text/html\r\n\r\n"
        
        result = self.service._http_probe('example.com', 80)
        
        assert result['service'] == 'http'
        assert 'status_line' in result
        assert result['server'] == 'Apache/2.4.41'
    
    @patch('socket.socket')
    def test_ftp_probe(self, mock_socket_class):
        """Test FTP-specific probe."""
        mock_socket = Mock()
        mock_socket_class.return_value = mock_socket
        mock_socket.recv.return_value = b"220 Welcome to FTP server\r\n"
        
        result = self.service._ftp_probe('example.com', 21)
        
        assert result['service'] == 'ftp'
        assert result['banner'] == '220 Welcome to FTP server'
    
    @patch('socket.socket')
    def test_test_ftp_anonymous_success(self, mock_socket_class):
        """Test successful FTP anonymous login."""
        mock_socket = Mock()
        mock_socket_class.return_value = mock_socket
        
        # Mock FTP responses
        mock_socket.recv.side_effect = [
            b"220 Welcome to FTP server\r\n",  # Banner
            b"331 Please specify the password\r\n",  # USER response
            b"230 Login successful\r\n"  # PASS response
        ]
        
        result = self.service._test_ftp_anonymous('example.com', 21)
        
        assert result is True
    
    @patch('socket.socket')
    def test_test_ftp_anonymous_failure(self, mock_socket_class):
        """Test failed FTP anonymous login."""
        mock_socket = Mock()
        mock_socket_class.return_value = mock_socket
        
        # Mock FTP responses
        mock_socket.recv.side_effect = [
            b"220 Welcome to FTP server\r\n",  # Banner
            b"331 Please specify the password\r\n",  # USER response
            b"530 Login incorrect\r\n"  # PASS response
        ]
        
        result = self.service._test_ftp_anonymous('example.com', 21)
        
        assert result is False
    
    @patch('subprocess.run')
    def test_nmap_os_detection(self, mock_subprocess):
        """Test Nmap OS detection."""
        mock_xml = '''<?xml version="1.0" encoding="UTF-8"?>
        <nmaprun>
            <host>
                <os>
                    <osmatch name="Linux 3.2 - 4.9" accuracy="95" line="12345"/>
                </os>
            </host>
        </nmaprun>'''
        
        mock_subprocess.return_value = Mock(returncode=0, stdout=mock_xml)
        
        result = self.service._nmap_os_detection('example.com')
        
        assert result is not None
        assert result['name'] == 'Linux 3.2 - 4.9'
        assert result['accuracy'] == 95
    
    @patch('subprocess.run')
    def test_ttl_based_os_detection_linux(self, mock_subprocess):
        """Test TTL-based OS detection for Linux."""
        mock_subprocess.return_value = Mock(
            returncode=0,
            stdout="Reply from 192.168.1.1: bytes=32 time=1ms TTL=64"
        )
        
        result = self.service._ttl_based_os_detection('example.com')
        
        assert result is not None
        assert 'Linux' in result['os_family']
        assert result['confidence'] == 70
    
    @patch('subprocess.run')
    def test_ttl_based_os_detection_windows(self, mock_subprocess):
        """Test TTL-based OS detection for Windows."""
        mock_subprocess.return_value = Mock(
            returncode=0,
            stdout="Reply from 192.168.1.1: bytes=32 time=1ms TTL=128"
        )
        
        result = self.service._ttl_based_os_detection('example.com')
        
        assert result is not None
        assert 'Windows' in result['os_family']
        assert result['confidence'] == 70
    
    @patch('subprocess.run')
    def test_discover_active_hosts(self, mock_subprocess):
        """Test active host discovery."""
        # Mock ping responses - first two succeed, third fails
        mock_subprocess.side_effect = [
            Mock(returncode=0),  # 192.168.1.1 - success
            Mock(returncode=0),  # 192.168.1.2 - success
            Mock(returncode=1),  # 192.168.1.3 - failure
        ]
        
        network = ip_network('192.168.1.0/30')  # Small network for testing
        result = self.service._discover_active_hosts(network)
        
        assert len(result) == 2
        assert ip_address('192.168.1.1') in result
        assert ip_address('192.168.1.2') in result
    
    def test_get_service_name(self):
        """Test service name lookup."""
        assert self.service._get_service_name(80) == 'http'
        assert self.service._get_service_name(443) == 'https'
        assert self.service._get_service_name(22) == 'ssh'
        assert self.service._get_service_name(9999) == 'unknown-9999'
    
    def test_parse_nmap_xml_invalid(self):
        """Test parsing invalid XML."""
        invalid_xml = "This is not valid XML"
        
        result = self.service._parse_nmap_xml(invalid_xml)
        
        # Should return empty results structure
        assert result['open_ports'] == []
        assert result['closed_ports'] == []
        assert result['services'] == {}
    
    @patch('subprocess.run')
    def test_nmap_scan_timeout(self, mock_subprocess):
        """Test Nmap scan timeout."""
        mock_subprocess.side_effect = subprocess.TimeoutExpired('nmap', 300)
        
        result = self.service._nmap_scan('example.com', [80], 'tcp')
        
        assert result is None
    
    def test_perform_port_scan_exception(self):
        """Test port scan with exception."""
        # Mock both nmap and socket scan to raise exceptions
        with patch.object(self.service, '_nmap_scan', side_effect=Exception("Test error")), \
             patch.object(self.service, '_socket_scan', side_effect=Exception("Test error")):
            
            result = self.service.perform_port_scan('example.com')
            
            assert 'error' in result
            assert result['error'] == "Test error"
    
    def test_perform_service_fingerprinting_exception(self):
        """Test service fingerprinting with exception."""
        with patch.object(self.service, '_grab_banner', side_effect=Exception("Test error")):
            
            result = self.service.perform_service_fingerprinting('example.com', 80)
            
            assert 'error' in result
            assert result['error'] == "Test error"
    
    def test_perform_os_detection_exception(self):
        """Test OS detection with exception."""
        with patch.object(self.service, '_nmap_os_detection', side_effect=Exception("Test error")):
            
            result = self.service.perform_os_detection('example.com')
            
            assert 'error' in result
            assert result['error'] == "Test error"