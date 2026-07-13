"""
Unit tests for passive reconnaissance module.
"""
import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from src.modules.reconnaissance.passive_recon import PassiveReconModule
from src.core.interfaces.base_module import ModuleStatus, ExecutionContext, ModuleResult


class TestPassiveReconModule:
    """Test cases for PassiveReconModule."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.module = PassiveReconModule("passive_recon_test")
    
    def test_init(self):
        """Test module initialization."""
        assert self.module.name == "passive_recon_test"
        assert self.module.logger is not None
        assert self.module.passive_recon_service is not None
        assert self.module.__version__ == "1.0.0"
        assert self.module.__dependencies__ == []
    
    def test_validate_target_valid_domain(self):
        """Test target validation with valid domain."""
        assert self.module.validate_target("example.com") is True
        assert self.module.validate_target("sub.example.com") is True
        assert self.module.validate_target("test-domain.org") is True
    
    def test_validate_target_invalid_domain(self):
        """Test target validation with invalid domain."""
        assert self.module.validate_target("") is False
        assert self.module.validate_target("   ") is False
        assert self.module.validate_target("localhost") is False
        assert self.module.validate_target("127.0.0.1") is False
        assert self.module.validate_target("government.tw") is False
        assert self.module.validate_target("mil.tw") is False
    
    def test_validate_target_none(self):
        """Test target validation with None."""
        assert self.module.validate_target(None) is False
    
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService.perform_dns_reconnaissance')
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService.discover_subdomains')
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService.perform_whois_lookup')
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService.gather_public_information')
    def test_execute_success(self, mock_public_info, mock_whois, mock_subdomains, mock_dns):
        """Test successful module execution."""
        # Mock service responses
        mock_dns.return_value = {
            'domain': 'example.com',
            'records': {'A': [{'value': '192.168.1.1', 'ttl': 300}]},
            'timestamp': datetime.now().isoformat()
        }
        mock_subdomains.return_value = ['www.example.com', 'mail.example.com']
        mock_whois.return_value = {
            'registrar': 'Example Registrar',
            'creation_date': '2020-01-01T00:00:00'
        }
        mock_public_info.return_value = {
            'technologies': ['Apache', 'PHP'],
            'email_addresses': ['info@example.com']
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
        assert result.module_name == "passive_recon_test"
        assert 'domain' in result.data
        assert result.data['domain'] == 'example.com'
        assert 'dns_info' in result.data
        assert 'subdomains' in result.data
        assert 'whois_info' in result.data
        assert 'public_info' in result.data
        assert result.execution_time >= 0
        assert result.metadata['target_domain'] == 'example.com'
        assert result.metadata['subdomains_found'] == 2
    
    def test_execute_no_domain(self):
        """Test module execution with no domain in context."""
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
        assert result.module_name == "passive_recon_test"
        assert len(result.errors) > 0
        assert "No domain specified" in result.errors[0]
    
    def test_execute_unauthorized_target(self):
        """Test module execution with unauthorized target."""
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
        assert result.module_name == "passive_recon_test"
        assert len(result.errors) > 0
        assert "not authorized" in result.errors[0]
    
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService.perform_dns_reconnaissance')
    def test_execute_service_exception(self, mock_dns):
        """Test module execution when service raises exception."""
        mock_dns.side_effect = Exception("DNS service failed")
        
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
        assert result.module_name == "passive_recon_test"
        assert len(result.errors) > 0
        assert "DNS service failed" in result.errors[0]
    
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
        with patch.object(self.module.passive_recon_service, 'perform_dns_reconnaissance') as mock_dns, \
             patch.object(self.module.passive_recon_service, 'discover_subdomains') as mock_subdomains, \
             patch.object(self.module.passive_recon_service, 'perform_whois_lookup') as mock_whois, \
             patch.object(self.module.passive_recon_service, 'gather_public_information') as mock_public:
            
            mock_dns.return_value = {'domain': 'example.com', 'records': {}}
            mock_subdomains.return_value = []
            mock_whois.return_value = {}
            mock_public.return_value = {}
            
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
    
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService.perform_dns_reconnaissance')
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService.discover_subdomains')
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService.perform_whois_lookup')
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService.gather_public_information')
    def test_execute_with_empty_results(self, mock_public_info, mock_whois, mock_subdomains, mock_dns):
        """Test module execution with empty service results."""
        # Mock empty responses
        mock_dns.return_value = {'domain': 'example.com', 'records': {}}
        mock_subdomains.return_value = []
        mock_whois.return_value = {}
        mock_public_info.return_value = {}
        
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
        assert result.data['domain'] == 'example.com'
        assert result.metadata['subdomains_found'] == 0
        assert result.metadata['dns_records_found'] == 0
    
    def test_forbidden_domain_detection(self):
        """Test detection of forbidden domains."""
        forbidden_domains = [
            'localhost',
            '127.0.0.1',
            'test.government.tw',
            'example.mil.tw',
            'sub.localhost'
        ]
        
        for domain in forbidden_domains:
            assert self.module.validate_target(domain) is False, f"Domain {domain} should be forbidden"
    
    def test_valid_domain_detection(self):
        """Test detection of valid domains."""
        valid_domains = [
            'example.com',
            'test.example.org',
            'my-company.net',
            'subdomain.example.co.uk',
            'test123.example.info'
        ]
        
        for domain in valid_domains:
            assert self.module.validate_target(domain) is True, f"Domain {domain} should be valid"