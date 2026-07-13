"""
Passive reconnaissance module for red team automation.
Performs DNS queries, WHOIS lookups, and subdomain discovery.
"""
from typing import Dict, Any, List
from datetime import datetime
import logging

from src.core.interfaces.base_module import BaseModule, ModuleResult, ModuleStatus, ExecutionContext
from src.services.reconnaissance.passive_recon_service import PassiveReconService


class PassiveReconModule(BaseModule):
    """
    Passive reconnaissance module that gathers information without directly
    interacting with the target systems.
    """
    
    __version__ = "1.0.0"
    __dependencies__ = []
    
    def __init__(self, name: str):
        super().__init__(name)
        self.logger = logging.getLogger(__name__)
        self.passive_recon_service = PassiveReconService()
    
    def execute(self, context: ExecutionContext) -> ModuleResult:
        """
        Execute passive reconnaissance against target.
        
        Args:
            context: Execution context with target configuration
            
        Returns:
            ModuleResult: Reconnaissance findings
        """
        self.set_status(ModuleStatus.RUNNING)
        start_time = datetime.now()
        
        try:
            target_config = context.target_config
            domain = target_config.get('domain', '')
            
            if not domain:
                raise ValueError("No domain specified in target configuration")
            
            # Validate target authorization
            if not self.validate_target(domain):
                raise ValueError(f"Target {domain} is not authorized for testing")
            
            findings = {
                'domain': domain,
                'dns_info': self.passive_recon_service.perform_dns_reconnaissance(domain),
                'subdomains': self.passive_recon_service.discover_subdomains(domain),
                'whois_info': self.passive_recon_service.perform_whois_lookup(domain),
                'public_info': self.passive_recon_service.gather_public_information(domain)
            }
            
            self.set_status(ModuleStatus.COMPLETED)
            execution_time = (datetime.now() - start_time).total_seconds()
            
            return ModuleResult(
                module_name=self.name,
                status=ModuleStatus.COMPLETED,
                data=findings,
                execution_time=execution_time,
                metadata={
                    'target_domain': domain,
                    'dns_records_found': len(findings.get('dns_info', {}).get('records', {})),
                    'subdomains_found': len(findings.get('subdomains', []))
                }
            )
            
        except Exception as e:
            self.logger.error(f"Passive reconnaissance failed: {str(e)}")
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
        Validate if target is authorized for passive reconnaissance.
        
        Args:
            target: Target domain to validate
            
        Returns:
            bool: True if target is authorized
        """
        # Basic validation - in real implementation, check against authorization database
        if not target or len(target.strip()) == 0:
            return False
        
        # Check for obviously invalid targets
        forbidden_domains = [
            'localhost',
            '127.0.0.1',
            'government.tw',
            'mil.tw'
        ]
        
        for forbidden in forbidden_domains:
            if forbidden in target.lower():
                self.logger.warning(f"Target {target} contains forbidden domain {forbidden}")
                return False
        
        return True
    
    def cleanup(self, context: ExecutionContext) -> None:
        """
        Clean up any artifacts from passive reconnaissance.
        
        Args:
            context: Execution context for cleanup
        """
        # Passive reconnaissance typically doesn't create artifacts to clean up
        self.logger.info(f"Cleanup completed for {self.name}")
    
