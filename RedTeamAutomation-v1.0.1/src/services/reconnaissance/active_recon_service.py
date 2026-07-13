"""
Active reconnaissance service for port scanning and service fingerprinting.
"""
import subprocess
import json
import logging
import xml.etree.ElementTree as ET
from typing import Dict, Any, List, Optional
from datetime import datetime
import socket
import threading
import concurrent.futures
from ipaddress import ip_address, ip_network
import re


class ActiveReconService:
    """
    Service for performing active reconnaissance operations.
    """
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.common_ports = [
            21, 22, 23, 25, 53, 80, 110, 111, 135, 139, 143, 443, 993, 995, 1723, 3306, 3389, 5432, 5900, 8080
        ]
    
    def perform_port_scan(self, target: str, ports: Optional[List[int]] = None, scan_type: str = 'tcp') -> Dict[str, Any]:
        """
        Perform port scanning using Nmap.
        
        Args:
            target: Target IP address or hostname
            ports: List of ports to scan (default: common ports)
            scan_type: Type of scan (tcp, udp, syn)
            
        Returns:
            Dictionary containing scan results
        """
        if ports is None:
            ports = self.common_ports
        
        scan_results = {
            'target': target,
            'scan_type': scan_type,
            'ports_scanned': ports,
            'open_ports': [],
            'closed_ports': [],
            'filtered_ports': [],
            'services': {},
            'os_detection': {},
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            # Try Nmap first
            nmap_results = self._nmap_scan(target, ports, scan_type)
            if nmap_results:
                scan_results.update(nmap_results)
            else:
                # Fallback to Python socket scanning
                self.logger.info("Nmap not available, using Python socket scanning")
                socket_results = self._socket_scan(target, ports)
                scan_results.update(socket_results)
                
        except Exception as e:
            self.logger.error(f"Port scan failed for {target}: {e}")
            scan_results['error'] = str(e)
        
        return scan_results
    
    def perform_service_fingerprinting(self, target: str, port: int) -> Dict[str, Any]:
        """
        Perform service fingerprinting on a specific port.
        
        Args:
            target: Target IP address or hostname
            port: Port number to fingerprint
            
        Returns:
            Dictionary containing service information
        """
        service_info = {
            'target': target,
            'port': port,
            'service': 'unknown',
            'version': 'unknown',
            'banner': '',
            'fingerprint_methods': [],
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            # Try banner grabbing
            banner = self._grab_banner(target, port)
            if banner:
                service_info['banner'] = banner
                service_info['fingerprint_methods'].append('banner_grab')
                
                # Analyze banner for service identification
                service_analysis = self._analyze_banner(banner, port)
                service_info.update(service_analysis)
            
            # Try Nmap service detection
            nmap_service = self._nmap_service_detection(target, port)
            if nmap_service:
                service_info.update(nmap_service)
                service_info['fingerprint_methods'].append('nmap_service_detection')
            
            # Try protocol-specific probes
            protocol_info = self._protocol_specific_probe(target, port)
            if protocol_info:
                service_info.update(protocol_info)
                service_info['fingerprint_methods'].append('protocol_probe')
                
        except Exception as e:
            self.logger.error(f"Service fingerprinting failed for {target}:{port}: {e}")
            service_info['error'] = str(e)
        
        return service_info
    
    def perform_os_detection(self, target: str) -> Dict[str, Any]:
        """
        Perform operating system detection.
        
        Args:
            target: Target IP address or hostname
            
        Returns:
            Dictionary containing OS detection results
        """
        os_info = {
            'target': target,
            'os_family': 'unknown',
            'os_version': 'unknown',
            'confidence': 0,
            'detection_methods': [],
            'timestamp': datetime.now().isoformat()
        }
        
        try:
            # Try Nmap OS detection
            nmap_os = self._nmap_os_detection(target)
            if nmap_os:
                os_info.update(nmap_os)
                os_info['detection_methods'].append('nmap_os_detection')
            
            # Try TTL-based detection
            ttl_os = self._ttl_based_os_detection(target)
            if ttl_os:
                if not os_info.get('os_family') or os_info['os_family'] == 'unknown':
                    os_info.update(ttl_os)
                os_info['detection_methods'].append('ttl_analysis')
            
            # Try TCP window size analysis
            window_os = self._tcp_window_analysis(target)
            if window_os:
                if not os_info.get('os_family') or os_info['os_family'] == 'unknown':
                    os_info.update(window_os)
                os_info['detection_methods'].append('tcp_window_analysis')
                
        except Exception as e:
            self.logger.error(f"OS detection failed for {target}: {e}")
            os_info['error'] = str(e)
        
        return os_info
    
    def scan_network_range(self, network_range: str, ports: Optional[List[int]] = None) -> List[Dict[str, Any]]:
        """
        Scan a network range for active hosts and open ports.
        
        Args:
            network_range: Network range in CIDR notation (e.g., "192.168.1.0/24")
            ports: List of ports to scan
            
        Returns:
            List of scan results for each active host
        """
        results = []
        
        try:
            network = ip_network(network_range, strict=False)
            active_hosts = self._discover_active_hosts(network)
            
            # Scan each active host
            with concurrent.futures.ThreadPoolExecutor(max_workers=10) as executor:
                future_to_host = {
                    executor.submit(self.perform_port_scan, str(host), ports): host 
                    for host in active_hosts
                }
                
                for future in concurrent.futures.as_completed(future_to_host):
                    host = future_to_host[future]
                    try:
                        result = future.result()
                        results.append(result)
                    except Exception as e:
                        self.logger.error(f"Scan failed for host {host}: {e}")
                        
        except Exception as e:
            self.logger.error(f"Network range scan failed for {network_range}: {e}")
        
        return results
    
    def _nmap_scan(self, target: str, ports: List[int], scan_type: str) -> Optional[Dict[str, Any]]:
        """
        Perform Nmap scan.
        
        Args:
            target: Target to scan
            ports: Ports to scan
            scan_type: Type of scan
            
        Returns:
            Nmap scan results or None if Nmap not available
        """
        try:
            # Build Nmap command
            port_range = ','.join(map(str, ports))
            
            if scan_type == 'syn':
                cmd = ['nmap', '-sS', '-p', port_range, '--open', '-oX', '-', target]
            elif scan_type == 'udp':
                cmd = ['nmap', '-sU', '-p', port_range, '--open', '-oX', '-', target]
            else:  # tcp
                cmd = ['nmap', '-sT', '-p', port_range, '--open', '-oX', '-', target]
            
            # Execute Nmap
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            
            if result.returncode == 0:
                return self._parse_nmap_xml(result.stdout)
            else:
                self.logger.warning(f"Nmap scan failed: {result.stderr}")
                return None
                
        except (subprocess.TimeoutExpired, FileNotFoundError) as e:
            self.logger.debug(f"Nmap not available or timed out: {e}")
            return None
    
    def _socket_scan(self, target: str, ports: List[int]) -> Dict[str, Any]:
        """
        Perform socket-based port scan as fallback.
        
        Args:
            target: Target to scan
            ports: Ports to scan
            
        Returns:
            Socket scan results
        """
        results = {
            'open_ports': [],
            'closed_ports': [],
            'filtered_ports': [],
            'services': {}
        }
        
        def scan_port(port):
            try:
                sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                sock.settimeout(3)
                result = sock.connect_ex((target, port))
                sock.close()
                
                if result == 0:
                    return port, 'open'
                else:
                    return port, 'closed'
            except Exception:
                return port, 'filtered'
        
        # Use threading for faster scanning
        with concurrent.futures.ThreadPoolExecutor(max_workers=50) as executor:
            future_to_port = {executor.submit(scan_port, port): port for port in ports}
            
            for future in concurrent.futures.as_completed(future_to_port):
                port, status = future.result()
                
                if status == 'open':
                    results['open_ports'].append(port)
                    # Try to identify service
                    service_name = self._get_service_name(port)
                    results['services'][port] = {'name': service_name, 'state': 'open'}
                elif status == 'closed':
                    results['closed_ports'].append(port)
                else:
                    results['filtered_ports'].append(port)
        
        return results
    
    def _parse_nmap_xml(self, xml_output: str) -> Dict[str, Any]:
        """
        Parse Nmap XML output.
        
        Args:
            xml_output: Nmap XML output
            
        Returns:
            Parsed scan results
        """
        results = {
            'open_ports': [],
            'closed_ports': [],
            'filtered_ports': [],
            'services': {},
            'os_detection': {}
        }
        
        try:
            root = ET.fromstring(xml_output)
            
            # Parse host information
            for host in root.findall('host'):
                # Parse port information
                for port in host.findall('.//port'):
                    port_id = int(port.get('portid'))
                    protocol = port.get('protocol')
                    
                    state_elem = port.find('state')
                    if state_elem is not None:
                        state = state_elem.get('state')
                        
                        if state == 'open':
                            results['open_ports'].append(port_id)
                        elif state == 'closed':
                            results['closed_ports'].append(port_id)
                        else:
                            results['filtered_ports'].append(port_id)
                    
                    # Parse service information
                    service_elem = port.find('service')
                    if service_elem is not None:
                        service_info = {
                            'name': service_elem.get('name', 'unknown'),
                            'product': service_elem.get('product', ''),
                            'version': service_elem.get('version', ''),
                            'extrainfo': service_elem.get('extrainfo', ''),
                            'state': state
                        }
                        results['services'][port_id] = service_info
                
                # Parse OS detection
                os_elem = host.find('os')
                if os_elem is not None:
                    osmatch = os_elem.find('osmatch')
                    if osmatch is not None:
                        results['os_detection'] = {
                            'name': osmatch.get('name', 'unknown'),
                            'accuracy': int(osmatch.get('accuracy', 0)),
                            'line': osmatch.get('line', '')
                        }
                        
        except ET.ParseError as e:
            self.logger.error(f"Failed to parse Nmap XML: {e}")
        
        return results
    
    def _grab_banner(self, target: str, port: int) -> str:
        """
        Grab banner from a service.
        
        Args:
            target: Target host
            port: Port number
            
        Returns:
            Service banner or empty string
        """
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(5)
            sock.connect((target, port))
            
            # Send appropriate probe based on port
            if port == 80 or port == 8080:
                sock.send(b"GET / HTTP/1.1\r\nHost: " + target.encode() + b"\r\n\r\n")
            elif port == 443:
                # For HTTPS, we'd need SSL context, skip for now
                sock.close()
                return ""
            elif port == 21:
                pass  # FTP sends banner automatically
            elif port == 22:
                pass  # SSH sends banner automatically
            elif port == 25:
                pass  # SMTP sends banner automatically
            else:
                sock.send(b"\r\n")
            
            banner = sock.recv(1024).decode('utf-8', errors='ignore').strip()
            sock.close()
            return banner
            
        except Exception as e:
            self.logger.debug(f"Banner grab failed for {target}:{port}: {e}")
            return ""
    
    def _analyze_banner(self, banner: str, port: int) -> Dict[str, str]:
        """
        Analyze banner to identify service and version.
        
        Args:
            banner: Service banner
            port: Port number
            
        Returns:
            Service analysis results
        """
        analysis = {'service': 'unknown', 'version': 'unknown'}
        
        banner_lower = banner.lower()
        
        # HTTP services
        if 'http' in banner_lower or port in [80, 8080, 443]:
            analysis['service'] = 'http'
            if 'apache' in banner_lower:
                analysis['service'] = 'apache'
                version_match = re.search(r'apache/([0-9.]+)', banner_lower)
                if version_match:
                    analysis['version'] = version_match.group(1)
            elif 'nginx' in banner_lower:
                analysis['service'] = 'nginx'
                version_match = re.search(r'nginx/([0-9.]+)', banner_lower)
                if version_match:
                    analysis['version'] = version_match.group(1)
            elif 'iis' in banner_lower:
                analysis['service'] = 'iis'
                version_match = re.search(r'iis/([0-9.]+)', banner_lower)
                if version_match:
                    analysis['version'] = version_match.group(1)
        
        # SSH
        elif 'ssh' in banner_lower or port == 22:
            analysis['service'] = 'ssh'
            version_match = re.search(r'openssh[_-]([0-9.]+[a-z0-9]*)', banner_lower)
            if version_match:
                analysis['version'] = version_match.group(1)
        
        # FTP
        elif 'ftp' in banner_lower or port == 21:
            analysis['service'] = 'ftp'
            if 'vsftpd' in banner_lower:
                version_match = re.search(r'vsftpd ([0-9.]+)', banner_lower)
                if version_match:
                    analysis['version'] = version_match.group(1)
        
        # SMTP
        elif 'smtp' in banner_lower or port == 25:
            analysis['service'] = 'smtp'
            if 'postfix' in banner_lower:
                analysis['service'] = 'postfix'
            elif 'sendmail' in banner_lower:
                analysis['service'] = 'sendmail'
        
        return analysis
    
    def _nmap_service_detection(self, target: str, port: int) -> Optional[Dict[str, Any]]:
        """
        Use Nmap for service detection on specific port.
        
        Args:
            target: Target host
            port: Port number
            
        Returns:
            Service detection results or None
        """
        try:
            cmd = ['nmap', '-sV', '-p', str(port), '--version-intensity', '5', '-oX', '-', target]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            
            if result.returncode == 0:
                parsed = self._parse_nmap_xml(result.stdout)
                if port in parsed.get('services', {}):
                    return parsed['services'][port]
            
            return None
            
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return None
    
    def _protocol_specific_probe(self, target: str, port: int) -> Optional[Dict[str, Any]]:
        """
        Perform protocol-specific probes.
        
        Args:
            target: Target host
            port: Port number
            
        Returns:
            Protocol-specific information or None
        """
        try:
            if port == 80 or port == 8080:
                return self._http_probe(target, port)
            elif port == 443:
                return self._https_probe(target, port)
            elif port == 21:
                return self._ftp_probe(target, port)
            elif port == 22:
                return self._ssh_probe(target, port)
            elif port == 25:
                return self._smtp_probe(target, port)
            
            return None
            
        except Exception as e:
            self.logger.debug(f"Protocol probe failed for {target}:{port}: {e}")
            return None
    
    def _http_probe(self, target: str, port: int) -> Dict[str, Any]:
        """HTTP-specific probe."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            sock.connect((target, port))
            
            request = f"GET / HTTP/1.1\r\nHost: {target}\r\nUser-Agent: Mozilla/5.0\r\n\r\n"
            sock.send(request.encode())
            
            response = sock.recv(4096).decode('utf-8', errors='ignore')
            sock.close()
            
            # Parse HTTP response
            lines = response.split('\n')
            if lines:
                status_line = lines[0]
                headers = {}
                for line in lines[1:]:
                    if ':' in line:
                        key, value = line.split(':', 1)
                        headers[key.strip().lower()] = value.strip()
                
                return {
                    'service': 'http',
                    'status_line': status_line.strip(),
                    'server': headers.get('server', 'unknown'),
                    'headers': headers
                }
            
            return {'service': 'http'}
            
        except Exception:
            return {'service': 'http'}
    
    def _https_probe(self, target: str, port: int) -> Dict[str, Any]:
        """HTTPS-specific probe."""
        # For HTTPS, we'd need SSL/TLS handling
        # For now, just return basic info
        return {'service': 'https', 'encryption': 'ssl/tls'}
    
    def _ftp_probe(self, target: str, port: int) -> Dict[str, Any]:
        """FTP-specific probe."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            sock.connect((target, port))
            
            banner = sock.recv(1024).decode('utf-8', errors='ignore').strip()
            sock.close()
            
            return {
                'service': 'ftp',
                'banner': banner,
                'anonymous_login': self._test_ftp_anonymous(target, port)
            }
            
        except Exception:
            return {'service': 'ftp'}
    
    def _ssh_probe(self, target: str, port: int) -> Dict[str, Any]:
        """SSH-specific probe."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            sock.connect((target, port))
            
            banner = sock.recv(1024).decode('utf-8', errors='ignore').strip()
            sock.close()
            
            return {
                'service': 'ssh',
                'banner': banner,
                'version': banner.split()[0] if banner else 'unknown'
            }
            
        except Exception:
            return {'service': 'ssh'}
    
    def _smtp_probe(self, target: str, port: int) -> Dict[str, Any]:
        """SMTP-specific probe."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            sock.connect((target, port))
            
            banner = sock.recv(1024).decode('utf-8', errors='ignore').strip()
            sock.close()
            
            return {
                'service': 'smtp',
                'banner': banner
            }
            
        except Exception:
            return {'service': 'smtp'}
    
    def _test_ftp_anonymous(self, target: str, port: int) -> bool:
        """Test for anonymous FTP login."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(10)
            sock.connect((target, port))
            
            # Read banner
            sock.recv(1024)
            
            # Try anonymous login
            sock.send(b"USER anonymous\r\n")
            response = sock.recv(1024).decode('utf-8', errors='ignore')
            
            if '331' in response:  # User name okay, need password
                sock.send(b"PASS anonymous@example.com\r\n")
                response = sock.recv(1024).decode('utf-8', errors='ignore')
                
                if '230' in response:  # User logged in
                    sock.close()
                    return True
            
            sock.close()
            return False
            
        except Exception:
            return False
    
    def _nmap_os_detection(self, target: str) -> Optional[Dict[str, Any]]:
        """Use Nmap for OS detection."""
        try:
            cmd = ['nmap', '-O', '--osscan-guess', '-oX', '-', target]
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
            
            if result.returncode == 0:
                parsed = self._parse_nmap_xml(result.stdout)
                return parsed.get('os_detection')
            
            return None
            
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return None
    
    def _ttl_based_os_detection(self, target: str) -> Optional[Dict[str, Any]]:
        """Detect OS based on TTL values."""
        try:
            # Ping the target to get TTL
            result = subprocess.run(['ping', '-n', '1', target], 
                                  capture_output=True, text=True, timeout=10)
            
            if result.returncode == 0:
                # Extract TTL from ping output
                ttl_match = re.search(r'TTL=(\d+)', result.stdout)
                if ttl_match:
                    ttl = int(ttl_match.group(1))
                    
                    # Common TTL values for different OS
                    if ttl <= 64:
                        if ttl > 60:
                            return {'os_family': 'Linux/Unix', 'confidence': 70}
                        else:
                            return {'os_family': 'Linux/Unix', 'confidence': 50}
                    elif ttl <= 128:
                        if ttl > 120:
                            return {'os_family': 'Windows', 'confidence': 70}
                        else:
                            return {'os_family': 'Windows', 'confidence': 50}
                    elif ttl <= 255:
                        return {'os_family': 'Cisco/Network Device', 'confidence': 60}
            
            return None
            
        except (subprocess.TimeoutExpired, FileNotFoundError):
            return None
    
    def _tcp_window_analysis(self, target: str) -> Optional[Dict[str, Any]]:
        """Analyze TCP window size for OS detection."""
        # This would require raw socket programming for accurate results
        # For now, return None as it's complex to implement properly
        return None
    
    def _discover_active_hosts(self, network: ip_network) -> List[ip_address]:
        """
        Discover active hosts in network range.
        
        Args:
            network: Network range to scan
            
        Returns:
            List of active IP addresses
        """
        active_hosts = []
        
        def ping_host(ip):
            try:
                result = subprocess.run(['ping', '-n', '1', '-w', '1000', str(ip)], 
                                      capture_output=True, timeout=5)
                if result.returncode == 0:
                    return ip
                return None
            except Exception:
                return None
        
        # Limit to reasonable network sizes
        if network.num_addresses > 1024:
            self.logger.warning(f"Network {network} too large, limiting to first 1024 addresses")
            hosts_to_scan = list(network.hosts())[:1024]
        else:
            hosts_to_scan = list(network.hosts())
        
        # Use threading for faster host discovery
        with concurrent.futures.ThreadPoolExecutor(max_workers=50) as executor:
            future_to_ip = {executor.submit(ping_host, ip): ip for ip in hosts_to_scan}
            
            for future in concurrent.futures.as_completed(future_to_ip):
                result = future.result()
                if result:
                    active_hosts.append(result)
        
        return active_hosts
    
    def _get_service_name(self, port: int) -> str:
        """
        Get common service name for port.
        
        Args:
            port: Port number
            
        Returns:
            Service name
        """
        common_services = {
            21: 'ftp',
            22: 'ssh',
            23: 'telnet',
            25: 'smtp',
            53: 'dns',
            80: 'http',
            110: 'pop3',
            111: 'rpcbind',
            135: 'msrpc',
            139: 'netbios-ssn',
            143: 'imap',
            443: 'https',
            993: 'imaps',
            995: 'pop3s',
            1723: 'pptp',
            3306: 'mysql',
            3389: 'rdp',
            5432: 'postgresql',
            5900: 'vnc',
            8080: 'http-proxy'
        }
        
        return common_services.get(port, f'unknown-{port}')