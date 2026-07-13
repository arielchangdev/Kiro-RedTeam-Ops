"""
Active reconnaissance module for red team automation.
Performs port scanning, service fingerprinting, and OS detection.
"""
from typing import Dict, Any, List
from datetime import datetime
import logging

from src.core.interfaces.base_module import BaseModule, ModuleResult, ModuleStatus, ExecutionContext
from src.services.reconnaissance.active_recon_service import ActiveReconService


class ActiveReconModule(BaseModule):
    """
    Active reconnaissance module that performs port scanning and service detection.
    """
    
    __version__ = "1.0.0"
    __dependencies__ = []
    
    def __init__(self, name: str):
        super().__init__(name)
        self.logger = logging.getLogger(__name__)
        self.active_recon_service = ActiveReconService()
    
    def execute(self, context: ExecutionContext) -> ModuleResult:
        """
        Execute active reconnaissance against target.
        
        Args:
            context: Execution context with target configuration
            
        Returns:
            ModuleResult: Reconnaissance findings
        """
        self.set_status(ModuleStatus.RUNNING)
        start_time = datetime.now()
        
        try:
            target_config = context.target_config
            
            # Extract target information
            domain = target_config.get('domain', '')
            ip_ranges = target_config.get('ip_ranges', [])
            target_ips = target_config.get('target_ips', [])
            
            if not domain and not ip_ranges and not target_ips:
                raise ValueError("No target specified in target configuration")
            
            findings = {
                'targets_scanned': [],
                'port_scan_results': [],
                'service_fingerprints': [],
                'os_detection_results': [],
                'network_scan_results': [],
                'summary': {
                    'total_hosts_scanned': 0,
                    'active_hosts_found': 0,
                    'total_open_ports': 0,
                    'services_identified': 0
                }
            }
            
            # Scan individual targets
            targets_to_scan = []
            
            if domain:
                # Validate and add domain
                if self.validate_target(domain):
                    targets_to_scan.append(domain)
                else:
                    raise ValueError(f"Target {domain} is not authorized for testing")
            
            # Add IP addresses
            for ip in target_ips:
                if self.validate_target(ip):
                    targets_to_scan.append(ip)
                else:
                    self.logger.warning(f"Skipping unauthorized target: {ip}")
            
            # Scan individual targets
            for target in targets_to_scan:
                self.logger.info(f"Scanning target: {target}")
                
                # Port scan
                port_scan = self.active_recon_service.perform_port_scan(target)
                findings['port_scan_results'].append(port_scan)
                findings['targets_scanned'].append(target)
                
                # Service fingerprinting for open ports
                if 'open_ports' in port_scan:
                    for port in port_scan['open_ports']:
                        service_info = self.active_recon_service.perform_service_fingerprinting(target, port)
                        findings['service_fingerprints'].append(service_info)
                
                # OS detection
                os_info = self.active_recon_service.perform_os_detection(target)
                findings['os_detection_results'].append(os_info)
            
            # Scan network ranges
            for network_range in ip_ranges:
                if self.validate_target(network_range):
                    self.logger.info(f"Scanning network range: {network_range}")
                    network_results = self.active_recon_service.scan_network_range(network_range)
                    findings['network_scan_results'].extend(network_results)
                else:
                    self.logger.warning(f"Skipping unauthorized network range: {network_range}")
            
            # Calculate summary statistics
            findings['summary'] = self._calculate_summary(findings)
            
            self.set_status(ModuleStatus.COMPLETED)
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.COMPLETED,
                data=findings,
                execution_time=execution_time,
                metadata={
                    'targets_scanned': len(findings['targets_scanned']),
                    'active_hosts_found': findings['summary']['active_hosts_found'],
                    'total_open_ports': findings['summary']['total_open_ports'],
                    'services_identified': findings['summary']['services_identified']
                }
            )
            
        except Exception as e:
            self.logger.error(f"Active reconnaissance failed: {str(e)}")
            self.set_status(ModuleStatus.FAILED)
            
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.FAILED,
                data={},
                errors=[str(e)],
                execution_time=(datetime.now() - start_time).total_seconds()
            )
    
    def validate_target(self, target: str) -> bool:
        """
        Validate if target is authorized for active reconnaissance.
        
        Args:
            target: Target to validate (IP, domain, or network range)
            
        Returns:
            bool: True if target is authorized
        """
        if not target or len(target.strip()) == 0:
            return False
        
        # Check for obviously invalid targets (but not for network ranges)
        if '/' not in target:  # Only check individual IPs/domains, not network ranges
            forbidden_targets = [
                'localhost',
                '127.0.0.1',
                '0.0.0.0',
                '::1'
            ]
            
            # Check for forbidden domains/IPs
            for forbidden in forbidden_targets:
                if forbidden == target.lower():
                    self.logger.warning(f"Target {target} is forbidden address {forbidden}")
                    return False
        
        # Check for government and military domains
        forbidden_domains = [
            'government.tw',
            'mil.tw',
            'gov.tw',
            '.gov',
            '.mil'
        ]
        
        for forbidden in forbidden_domains:
            if forbidden in target.lower():
                self.logger.warning(f"Target {target} contains forbidden domain {forbidden}")
                return False
        
        # Check for private network ranges that might be problematic
        problematic_ranges = [
            '10.0.0.0/8',
            '172.16.0.0/12',
            '192.168.0.0/16'
        ]
        
        # For network ranges, be more restrictive
        if '/' in target:
            # This is a network range
            try:
                from ipaddress import ip_network
                network = ip_network(target, strict=False)
                
                # Don't allow scanning of very large networks
                if network.num_addresses >= 65536:  # /16 or larger
                    self.logger.warning(f"Network range {target} is too large")
                    return False
                
                # Check if it overlaps with problematic ranges
                for problematic in problematic_ranges:
                    problematic_net = ip_network(problematic)
                    if network.overlaps(problematic_net):
                        self.logger.warning(f"Network range {target} overlaps with private range {problematic}")
                        # Allow but log warning - might be legitimate internal testing
                        pass
                        
            except ValueError:
                self.logger.warning(f"Invalid network range format: {target}")
                return False
        
        return True
    
    def cleanup(self, context: ExecutionContext) -> None:
        """
        Clean up any artifacts from active reconnaissance.
        
        Args:
            context: Execution context for cleanup
        """
        # Active reconnaissance typically doesn't create persistent artifacts
        # but we should log the cleanup for audit purposes
        self.logger.info(f"Cleanup completed for {self.name}")
    
    def _calculate_summary(self, findings: Dict[str, Any]) -> Dict[str, int]:
        """
        Calculate summary statistics from scan results.
        
        Args:
            findings: Scan findings
            
        Returns:
            Summary statistics
        """
        summary = {
            'total_hosts_scanned': 0,
            'active_hosts_found': 0,
            'total_open_ports': 0,
            'services_identified': 0
        }
        
        # Count from individual target scans
        summary['total_hosts_scanned'] = len(findings['targets_scanned'])
        
        # Count active hosts (those with open ports)
        active_hosts = set()
        total_open_ports = 0
        
        for port_scan in findings['port_scan_results']:
            if port_scan.get('open_ports'):
                active_hosts.add(port_scan.get('target', ''))
                total_open_ports += len(port_scan['open_ports'])
        
        # Count from network scans
        for network_scan in findings['network_scan_results']:
            if network_scan.get('open_ports'):
                active_hosts.add(network_scan.get('target', ''))
                total_open_ports += len(network_scan['open_ports'])
        
        summary['active_hosts_found'] = len(active_hosts)
        summary['total_open_ports'] = total_open_ports
        
        # Count identified services
        services_identified = set()
        for service_info in findings['service_fingerprints']:
            service_name = service_info.get('service', 'unknown')
            if service_name != 'unknown':
                services_identified.add(service_name)
        
        summary['services_identified'] = len(services_identified)
        
        return summary