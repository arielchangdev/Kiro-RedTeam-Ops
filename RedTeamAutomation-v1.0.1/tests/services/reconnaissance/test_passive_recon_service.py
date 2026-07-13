"""
Unit tests for passive reconnaissance service.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
import dns.resolver
import dns.exception
from datetime import datetime

from src.services.reconnaissance.passive_recon_service import PassiveReconService


class TestPassiveReconService:
    """Test cases for PassiveReconService."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.service = PassiveReconService()
    
    def test_init(self):
        """Test service initialization."""
        assert self.service.logger is not None
        assert self.service.session is not None
        assert 'User-Agent' in self.service.session.headers
    
    @patch('dns.resolver.resolve')
    def test_perform_dns_reconnaissance_success(self, mock_resolve):
        """Test successful DNS reconnaissance."""
        # Mock DNS responses
        mock_a_record = Mock()
        mock_a_record.__str__ = Mock(return_value='192.168.1.1')
        mock_a_record.rrset.ttl = 300
        
        mock_mx_record = Mock()
        mock_mx_record.__str__ = Mock(return_value='mail.example.com')
        mock_mx_record.preference = 10
        mock_mx_record.exchange = 'mail.example.com'
        
        mock_resolve.side_effect = [
            [mock_a_record],  # A record
            dns.resolver.NoAnswer(),  # AAAA record
            [mock_mx_record],  # MX record
            dns.resolver.NoAnswer(),  # NS record
            dns.resolver.NoAnswer(),  # TXT record
            dns.resolver.NoAnswer(),  # CNAME record
            dns.resolver.NoAnswer(),  # SOA record
            dns.resolver.NoAnswer(),  # PTR record
        ]
        
        result = self.service.perform_dns_reconnaissance('example.com')
        
        assert result['domain'] == 'example.com'
        assert 'records' in result
        assert 'A' in result['records']
        assert len(result['records']['A']) == 1
        assert result['records']['A'][0]['value'] == '192.168.1.1'
        assert 'MX' in result['records']
        assert len(result['records']['MX']) == 1
        assert result['records']['MX'][0]['priority'] == 10
    
    @patch('dns.resolver.resolve')
    def test_perform_dns_reconnaissance_nxdomain(self, mock_resolve):
        """Test DNS reconnaissance with NXDOMAIN error."""
        mock_resolve.side_effect = dns.resolver.NXDOMAIN()
        
        result = self.service.perform_dns_reconnaissance('nonexistent.com')
        
        assert result['domain'] == 'nonexistent.com'
        assert 'records' in result
        # All record types should be empty lists
        for record_type in ['A', 'AAAA', 'MX', 'NS', 'TXT', 'CNAME', 'SOA', 'PTR']:
            assert result['records'][record_type] == []
    
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService._query_certificate_transparency')
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService._brute_force_subdomains')
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService._search_engine_subdomains')
    def test_discover_subdomains(self, mock_search, mock_brute, mock_ct):
        """Test subdomain discovery."""
        mock_ct.return_value = ['www.example.com', 'mail.example.com']
        mock_brute.return_value = ['admin.example.com', 'test.example.com']
        mock_search.return_value = ['api.example.com']
        
        result = self.service.discover_subdomains('example.com')
        
        expected_subdomains = [
            'admin.example.com',
            'api.example.com', 
            'mail.example.com',
            'test.example.com',
            'www.example.com'
        ]
        assert result == expected_subdomains
    
    @patch('whois.whois')
    def test_perform_whois_lookup_success(self, mock_whois):
        """Test successful WHOIS lookup."""
        mock_whois_data = {
            'domain_name': 'EXAMPLE.COM',
            'registrar': 'Example Registrar',
            'creation_date': datetime(2020, 1, 1),
            'expiration_date': datetime(2025, 1, 1),
            'name_servers': ['ns1.example.com', 'ns2.example.com']
        }
        mock_whois.return_value = mock_whois_data
        
        result = self.service.perform_whois_lookup('example.com')
        
        assert result['domain_name'] == 'EXAMPLE.COM'
        assert result['registrar'] == 'Example Registrar'
        assert result['creation_date'] == '2020-01-01T00:00:00'
        assert result['expiration_date'] == '2025-01-01T00:00:00'
    
    @patch('whois.whois')
    def test_perform_whois_lookup_failure(self, mock_whois):
        """Test WHOIS lookup failure."""
        mock_whois.side_effect = Exception('WHOIS lookup failed')
        
        result = self.service.perform_whois_lookup('example.com')
        
        assert 'error' in result
        assert result['error'] == 'WHOIS lookup failed'
    
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService._detect_technologies')
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService._analyze_ssl_certificate')
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService._find_email_addresses')
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService._find_social_media')
    @patch('src.services.reconnaissance.passive_recon_service.PassiveReconService._gather_metadata')
    def test_gather_public_information(self, mock_metadata, mock_social, mock_emails, mock_ssl, mock_tech):
        """Test public information gathering."""
        mock_tech.return_value = ['Apache', 'PHP']
        mock_ssl.return_value = {'issuer': 'Let\'s Encrypt'}
        mock_emails.return_value = ['info@example.com']
        mock_social.return_value = {'linkedin': 'https://linkedin.com/company/example'}
        mock_metadata.return_value = {'tld': 'com'}
        
        result = self.service.gather_public_information('example.com')
        
        assert result['domain'] == 'example.com'
        assert result['technologies'] == ['Apache', 'PHP']
        assert result['ssl_certificate'] == {'issuer': 'Let\'s Encrypt'}
        assert result['email_addresses'] == ['info@example.com']
        assert result['social_media'] == {'linkedin': 'https://linkedin.com/company/example'}
        assert result['metadata'] == {'tld': 'com'}
    
    @patch('requests.Session.get')
    def test_query_certificate_transparency_success(self, mock_get):
        """Test successful Certificate Transparency query."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {'name_value': 'www.example.com'},
            {'name_value': 'mail.example.com\napi.example.com'},
            {'name_value': 'test.example.com'}
        ]
        mock_get.return_value = mock_response
        
        result = self.service._query_certificate_transparency('example.com')
        
        expected = ['www.example.com', 'mail.example.com', 'api.example.com', 'test.example.com']
        assert set(result) == set(expected)
    
    @patch('requests.Session.get')
    def test_query_certificate_transparency_failure(self, mock_get):
        """Test Certificate Transparency query failure."""
        mock_get.side_effect = Exception('Connection failed')
        
        result = self.service._query_certificate_transparency('example.com')
        
        assert result == []
    
    @patch('dns.resolver.resolve')
    def test_brute_force_subdomains(self, mock_resolve):
        """Test subdomain brute forcing."""
        # Mock successful resolution for some subdomains
        def resolve_side_effect(domain, record_type):
            if domain in ['www.example.com', 'mail.example.com']:
                return [Mock()]  # Successful resolution
            else:
                raise dns.resolver.NXDOMAIN()
        
        mock_resolve.side_effect = resolve_side_effect
        
        result = self.service._brute_force_subdomains('example.com')
        
        assert 'www.example.com' in result
        assert 'mail.example.com' in result
        assert 'nonexistent.example.com' not in result
    
    @patch('requests.Session.get')
    def test_detect_technologies_success(self, mock_get):
        """Test technology detection."""
        mock_response = Mock()
        mock_response.headers = {
            'Server': 'Apache/2.4.41',
            'X-Powered-By': 'PHP/7.4.3'
        }
        mock_response.text = '<html><head><title>WordPress Site</title></head></html>'
        mock_get.return_value = mock_response
        
        result = self.service._detect_technologies('example.com')
        
        assert 'Server: Apache/2.4.41' in result
        assert 'X-Powered-By: PHP/7.4.3' in result
        assert 'WordPress' in result
    
    @patch('requests.Session.get')
    def test_detect_technologies_failure(self, mock_get):
        """Test technology detection failure."""
        mock_get.side_effect = Exception('Connection failed')
        
        result = self.service._detect_technologies('example.com')
        
        assert result == []
    
    @patch('socket.create_connection')
    @patch('ssl.create_default_context')
    def test_analyze_ssl_certificate_success(self, mock_ssl_context, mock_socket):
        """Test SSL certificate analysis."""
        mock_cert = {
            'subject': (('CN', 'example.com'),),
            'issuer': (('CN', 'Let\'s Encrypt Authority X3'),),
            'version': 3,
            'serialNumber': '12345',
            'notBefore': 'Jan 1 00:00:00 2023 GMT',
            'notAfter': 'Jan 1 00:00:00 2024 GMT',
            'subjectAltName': (('DNS', 'www.example.com'), ('DNS', 'example.com'))
        }
        
        mock_ssl_socket = Mock()
        mock_ssl_socket.getpeercert.return_value = mock_cert
        
        mock_context = Mock()
        mock_wrapped_socket = Mock()
        mock_wrapped_socket.__enter__ = Mock(return_value=mock_ssl_socket)
        mock_wrapped_socket.__exit__ = Mock(return_value=None)
        mock_context.wrap_socket.return_value = mock_wrapped_socket
        mock_ssl_context.return_value = mock_context
        
        mock_connection = Mock()
        mock_connection.__enter__ = Mock(return_value=Mock())
        mock_connection.__exit__ = Mock(return_value=None)
        mock_socket.return_value = mock_connection
        
        result = self.service._analyze_ssl_certificate('example.com')
        
        assert result['subject']['CN'] == 'example.com'
        assert result['issuer']['CN'] == 'Let\'s Encrypt Authority X3'
        assert result['version'] == 3
        assert 'www.example.com' in result['subject_alt_names']
    
    @patch('socket.create_connection')
    def test_analyze_ssl_certificate_failure(self, mock_socket):
        """Test SSL certificate analysis failure."""
        mock_socket.side_effect = Exception('Connection failed')
        
        result = self.service._analyze_ssl_certificate('example.com')
        
        assert 'error' in result
        assert result['error'] == 'Connection failed'
    
    def test_find_email_addresses(self):
        """Test email address discovery."""
        result = self.service._find_email_addresses('example.com')
        
        expected_emails = [
            'info@example.com',
            'admin@example.com',
            'support@example.com',
            'contact@example.com',
            'sales@example.com'
        ]
        assert result == expected_emails
    
    def test_find_social_media(self):
        """Test social media profile discovery."""
        result = self.service._find_social_media('example.com')
        
        assert result['linkedin'] == 'https://linkedin.com/company/example'
        assert result['facebook'] == 'https://facebook.com/example'
        assert result['twitter'] == 'https://twitter.com/example'
        assert result['instagram'] == 'https://instagram.com/example'
    
    def test_gather_metadata(self):
        """Test metadata gathering."""
        result = self.service._gather_metadata('sub.example.com')
        
        assert result['domain_length'] == len('sub.example.com')
        assert result['subdomain_count'] == 1  # 'sub' is the subdomain
        assert result['tld'] == 'com'
        assert 'last_updated' in result
    
    @patch('dns.zone.from_xfr')
    @patch('dns.query.xfr')
    @patch('dns.resolver.resolve')
    def test_attempt_zone_transfer_success(self, mock_resolve, mock_xfr, mock_from_xfr):
        """Test successful zone transfer attempt."""
        mock_ns = Mock()
        mock_ns.__str__ = Mock(return_value='ns1.example.com')
        mock_resolve.return_value = [mock_ns]
        
        mock_zone = Mock()
        mock_zone.nodes = {'example.com': Mock(), 'www.example.com': Mock()}
        mock_from_xfr.return_value = mock_zone
        
        result = self.service._attempt_zone_transfer('example.com')
        
        assert result['success'] is True
        assert result['nameserver'] == 'ns1.example.com'
        assert result['records_count'] == 2
    
    @patch('dns.resolver.resolve')
    def test_attempt_zone_transfer_failure(self, mock_resolve):
        """Test failed zone transfer attempt."""
        mock_resolve.side_effect = Exception('No NS records found')
        
        result = self.service._attempt_zone_transfer('example.com')
        
        assert result is None