"""
Unit tests for OSINT module.
"""
import pytest
from unittest.mock import Mock, patch
from datetime import datetime

from src.modules.reconnaissance.osint import OSINTModule
from src.core.interfaces.base_module import ModuleStatus, ExecutionContext, ModuleResult


class TestOSINTModule:
    """Test cases for OSINTModule."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.module = OSINTModule("osint_test")
    
    def test_init(self):
        """Test module initialization."""
        assert self.module.name == "osint_test"
        assert self.module.logger is not None
        assert self.module.osint_service is not None
        assert self.module.__version__ == "1.0.0"
        assert self.module.__dependencies__ == []
    
    def test_validate_target_valid_domain(self):
        """Test target validation with valid domains."""
        assert self.module.validate_target("example.com") is True
        assert self.module.validate_target("test.example.org") is True
        assert self.module.validate_target("company-name.net") is True
    
    def test_validate_target_valid_company(self):
        """Test target validation with valid company names."""
        assert self.module.validate_target("Example Corporation") is True
        assert self.module.validate_target("Tech Startup Inc") is True
        assert self.module.validate_target("Local Business LLC") is True
    
    def test_validate_target_invalid_targets(self):
        """Test target validation with invalid targets."""
        assert self.module.validate_target("") is False
        assert self.module.validate_target("   ") is False
        assert self.module.validate_target(None) is False
    
    def test_validate_target_forbidden_domains(self):
        """Test target validation with forbidden domains."""
        assert self.module.validate_target("government.tw") is False
        assert self.module.validate_target("test.mil.tw") is False
        assert self.module.validate_target("example.gov.tw") is False
        assert self.module.validate_target("test.gov") is False
        assert self.module.validate_target("example.mil") is False
    
    def test_validate_target_sensitive_organizations(self):
        """Test target validation with sensitive organizations."""
        assert self.module.validate_target("CIA Corporation") is False
        assert self.module.validate_target("FBI Services") is False
        assert self.module.validate_target("NSA Technologies") is False
        assert self.module.validate_target("Ministry of Defense") is False
        assert self.module.validate_target("National Police") is False
        assert self.module.validate_target("Intelligence Bureau") is False
    
    def test_validate_target_case_insensitive(self):
        """Test target validation is case insensitive."""
        assert self.module.validate_target("GOVERNMENT.TW") is False
        assert self.module.validate_target("cia") is False
        assert self.module.validate_target("Police Department") is False
    
    @patch('src.services.reconnaissance.osint_service.OSINTService.gather_domain_intelligence')
    @patch('src.services.reconnaissance.osint_service.OSINTService.analyze_social_footprint')
    @patch('src.services.reconnaissance.osint_service.OSINTService.search_leaked_data')
    @patch('src.services.reconnaissance.osint_service.OSINTService.detect_data_leaks')
    def test_execute_success_domain_only(self, mock_detect_leaks, mock_search_leaks, mock_social, mock_domain_intel):
        """Test successful module execution with domain only."""
        # Mock service responses
        mock_domain_intel.return_value = {
            'domain': 'example.com',
            'web_presence': {'main_site': {'status': 'active'}},
            'social_media': {'linkedin': {'company_page': 'found'}},
            'sensitive_exposures': {'exposed_files': []},
            'technology_stack': {'web_server': 'Apache', 'frameworks': ['React']},
            'security_headers': {'security_score': 75, 'headers_present': {'HSTS': 'max-age=31536000'}}
        }
        mock_social.return_value = {
            'target': 'example.com',
            'profiles_found': [{'platform': 'linkedin', 'name': 'Example Corp'}],
            'posts_analyzed': [],
            'connections': []
        }
        mock_search_leaks.return_value = [
            {'type': 'breach', 'source': 'example_breach', 'date': '2023-01-01'}
        ]
        mock_detect_leaks.return_value = [
            {'type': 'exposed_directory', 'path': '.git', 'risk': 'critical'}
        ]
        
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
        assert result.module_name == "osint_test"
        assert result.data['target_domain'] == 'example.com'
        assert 'domain_intelligence' in result.data
        assert 'social_footprint' in result.data
        assert 'leaked_data' in result.data
        assert 'data_leaks' in result.data
        assert 'summary' in result.data
        assert result.metadata['target_domain'] == 'example.com'
        assert result.metadata['total_leaks_found'] > 0
    
    @patch('src.services.reconnaissance.osint_service.OSINTService.analyze_social_footprint')
    @patch('src.services.reconnaissance.osint_service.OSINTService.search_leaked_data')
    def test_execute_success_company_only(self, mock_search_leaks, mock_social):
        """Test successful module execution with company name only."""
        mock_social.return_value = {
            'target': 'Example Corp',
            'profiles_found': [{'platform': 'linkedin', 'name': 'Example Corp'}],
            'posts_analyzed': [],
            'connections': []
        }
        mock_search_leaks.return_value = []
        
        context = ExecutionContext(
            exercise_id='test_exercise',
            target_config={'company_name': 'Example Corp'},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        result = self.module.execute(context)
        
        assert isinstance(result, ModuleResult)
        assert result.status == ModuleStatus.COMPLETED
        assert result.data['company_name'] == 'Example Corp'
        assert 'social_footprint' in result.data
        assert 'company' in result.data['social_footprint']
    
    @patch('src.services.reconnaissance.osint_service.OSINTService.gather_domain_intelligence')
    @patch('src.services.reconnaissance.osint_service.OSINTService.search_leaked_data')
    def test_execute_success_with_email_domains(self, mock_search_leaks, mock_domain_intel):
        """Test successful module execution with email domains."""
        mock_domain_intel.return_value = {
            'domain': 'example.com',
            'web_presence': {},
            'social_media': {},
            'sensitive_exposures': {},
            'technology_stack': {},
            'security_headers': {}
        }
        mock_search_leaks.return_value = [
            {'type': 'credential_leak', 'email': 'user@example.com'}
        ]
        
        context = ExecutionContext(
            exercise_id='test_exercise',
            target_config={
                'domain': 'example.com',
                'email_domains': ['example.com', 'subsidiary.com']
            },
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        result = self.module.execute(context)
        
        assert isinstance(result, ModuleResult)
        assert result.status == ModuleStatus.COMPLETED
        # Should have called search_leaked_data for domain + 2 email domains = 3 times
        assert mock_search_leaks.call_count == 3
    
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
        assert "No target domain or company name specified" in result.errors[0]
    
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
    
    @patch('src.services.reconnaissance.osint_service.OSINTService.gather_domain_intelligence')
    def test_execute_service_exception(self, mock_domain_intel):
        """Test module execution when service raises exception."""
        mock_domain_intel.side_effect = Exception("OSINT service failed")
        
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
        assert "OSINT service failed" in result.errors[0]
    
    def test_execute_mixed_authorized_unauthorized_emails(self):
        """Test execution with mix of authorized and unauthorized email domains."""
        with patch.object(self.module.osint_service, 'gather_domain_intelligence') as mock_domain_intel, \
             patch.object(self.module.osint_service, 'search_leaked_data') as mock_search_leaks:
            
            mock_domain_intel.return_value = {
                'domain': 'example.com',
                'web_presence': {},
                'social_media': {},
                'sensitive_exposures': {},
                'technology_stack': {},
                'security_headers': {}
            }
            mock_search_leaks.return_value = []
            
            context = ExecutionContext(
                exercise_id='test_exercise',
                target_config={
                    'domain': 'example.com',
                    'email_domains': ['example.com', 'government.tw']  # Second is unauthorized
                },
                previous_results={},
                security_constraints={},
                timestamp=datetime.now()
            )
            
            result = self.module.execute(context)
            
            # Should succeed with only authorized domains
            assert result.status == ModuleStatus.COMPLETED
            # Should call search_leaked_data for domain + 1 authorized email domain = 2 times
            assert mock_search_leaks.call_count == 2
    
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
        with patch.object(self.module.osint_service, 'gather_domain_intelligence') as mock_domain_intel:
            mock_domain_intel.return_value = {
                'domain': 'example.com',
                'web_presence': {},
                'social_media': {},
                'sensitive_exposures': {},
                'technology_stack': {},
                'security_headers': {}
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
    
    def test_extract_employee_intelligence_empty(self):
        """Test employee intelligence extraction with empty data."""
        findings = {
            'domain_intelligence': {},
            'social_footprint': {}
        }
        
        result = self.module._extract_employee_intelligence(findings)
        
        assert result['total_employees_found'] == 0
        assert result['key_personnel'] == []
        assert result['email_patterns'] == []
        assert result['contact_information'] == []
    
    def test_extract_employee_intelligence_with_data(self):
        """Test employee intelligence extraction with actual data."""
        findings = {
            'domain_intelligence': {
                'employee_information': {
                    'linkedin_employees': [{'name': 'John Doe'}, {'name': 'Jane Smith'}],
                    'key_personnel': [{'name': 'CEO John Doe'}],
                    'email_patterns': ['firstname.lastname@example.com'],
                    'contact_information': ['info@example.com']
                }
            },
            'social_footprint': {
                'profiles_found': [
                    {'platform': 'linkedin', 'name': 'John Doe'},
                    {'platform': 'twitter', 'name': 'Jane Smith'}
                ]
            }
        }
        
        result = self.module._extract_employee_intelligence(findings)
        
        assert result['total_employees_found'] == 2
        assert len(result['key_personnel']) == 1
        assert len(result['email_patterns']) == 1
        assert len(result['contact_information']) == 1
        assert result['social_media_presence']['profiles_count'] == 2
        assert 'linkedin' in result['social_media_presence']['platforms']
        assert 'twitter' in result['social_media_presence']['platforms']
    
    def test_extract_technology_intelligence_empty(self):
        """Test technology intelligence extraction with empty data."""
        findings = {'domain_intelligence': {}}
        
        result = self.module._extract_technology_intelligence(findings)
        
        assert result['web_technologies'] == {}
        assert result['infrastructure'] == {}
        assert result['third_party_services'] == []
        assert result['security_technologies'] == {}
    
    def test_extract_technology_intelligence_with_data(self):
        """Test technology intelligence extraction with actual data."""
        findings = {
            'domain_intelligence': {
                'technology_stack': {
                    'web_server': 'Apache/2.4.41',
                    'programming_languages': ['Python', 'JavaScript'],
                    'frameworks': ['Django', 'React'],
                    'cms': 'WordPress',
                    'third_party_services': ['Google Analytics', 'Cloudflare'],
                    'cdn': ['Cloudflare']
                },
                'web_presence': {
                    'main_site': {
                        'technologies': {'additional_tech': 'value'}
                    }
                },
                'security_headers': {
                    'headers_present': {'HSTS': 'max-age=31536000'},
                    'security_score': 75
                }
            }
        }
        
        result = self.module._extract_technology_intelligence(findings)
        
        assert result['web_technologies']['web_server'] == 'Apache/2.4.41'
        assert 'Python' in result['web_technologies']['programming_languages']
        assert 'Django' in result['web_technologies']['frameworks']
        assert result['web_technologies']['cms'] == 'WordPress'
        assert 'Google Analytics' in result['third_party_services']
        assert 'Cloudflare' in result['cloud_services']
        assert result['security_technologies']['security_score'] == 75
    
    def test_assess_security_posture_low_risk(self):
        """Test security posture assessment with low risk."""
        findings = {
            'data_leaks': [],
            'leaked_data': [],
            'social_footprint': {'profiles_found': []},
            'domain_intelligence': {
                'security_headers': {'security_score': 90},
                'sensitive_exposures': {'exposed_files': []}
            }
        }
        
        result = self.module._assess_security_posture(findings)
        
        assert result['overall_risk'] == 'low'
        assert result['information_leakage_risk'] == 'low'
        assert result['social_engineering_risk'] == 'low'
        assert len(result['critical_issues']) == 0
        assert 'Good security header implementation' in result['security_strengths']
    
    def test_assess_security_posture_high_risk(self):
        """Test security posture assessment with high risk."""
        findings = {
            'data_leaks': [
                {'type': 'configuration_leak', 'risk': 'critical'},
                {'type': 'database_leak', 'risk': 'critical'},
                {'type': 'backup_leak', 'risk': 'high'}
            ],
            'leaked_data': [
                {'type': 'credential_leak', 'email': 'user@example.com'}
            ],
            'social_footprint': {
                'profiles_found': [{'platform': f'platform{i}'} for i in range(10)]  # High exposure
            },
            'domain_intelligence': {
                'security_headers': {'security_score': 25},  # Poor security
                'sensitive_exposures': {
                    'exposed_files': [
                        {'file': '.env', 'type': 'api_key'},
                        {'file': 'config.php', 'type': 'database_credentials'}
                    ]
                }
            }
        }
        
        result = self.module._assess_security_posture(findings)
        
        assert result['overall_risk'] == 'critical'
        assert result['information_leakage_risk'] == 'high'
        assert result['social_engineering_risk'] == 'medium'
        assert len(result['critical_issues']) > 0
        assert 'Critical data leaks detected' in result['risk_factors']
        assert 'Leaked credentials found' in result['risk_factors']
        assert 'High social media exposure' in result['risk_factors']
        assert 'Poor security header implementation' in result['risk_factors']
    
    def test_generate_security_recommendations(self):
        """Test security recommendation generation."""
        assessment = {
            'risk_factors': [
                'Critical data leaks detected',
                'Leaked credentials found',
                'High social media exposure',
                'Poor security header implementation'
            ]
        }
        findings = {
            'domain_intelligence': {
                'web_presence': {
                    'robots_txt': {
                        'interesting_paths': ['/admin', '/private']
                    }
                },
                'certificate_info': {
                    'expired_certificates': ['cert1.pem']
                }
            }
        }
        
        result = self.module._generate_security_recommendations(assessment, findings)
        
        assert 'Immediately secure or remove exposed sensitive files' in result
        assert 'Force password reset for all affected accounts' in result
        assert 'Provide social engineering awareness training to employees' in result
        assert 'Implement proper security headers (HSTS, CSP, X-Frame-Options)' in result
        assert 'Review robots.txt for sensitive path disclosure' in result
        assert 'Update expired SSL certificates' in result
    
    def test_calculate_summary_empty(self):
        """Test summary calculation with empty findings."""
        findings = {
            'data_leaks': [],
            'leaked_data': [],
            'social_footprint': {'profiles_found': []},
            'technology_intelligence': {'web_technologies': {}},
            'security_assessment': {'critical_issues': [], 'risk_factors': []}
        }
        
        result = self.module._calculate_summary(findings)
        
        assert result['total_leaks_found'] == 0
        assert result['critical_exposures'] == 0
        assert result['social_profiles_found'] == 0
        assert result['technologies_identified'] == 0
        assert result['security_issues'] == 0
    
    def test_calculate_summary_with_data(self):
        """Test summary calculation with actual data."""
        findings = {
            'data_leaks': [
                {'risk': 'critical'},
                {'risk': 'high'},
                {'risk': 'medium'}
            ],
            'leaked_data': [
                {'type': 'credential_leak'},
                {'type': 'breach_data'}
            ],
            'social_footprint': {
                'profiles_found': [
                    {'platform': 'linkedin'},
                    {'platform': 'twitter'},
                    {'platform': 'facebook'}
                ]
            },
            'technology_intelligence': {
                'web_technologies': {
                    'frameworks': ['Django', 'React'],
                    'programming_languages': ['Python', 'JavaScript']
                }
            },
            'security_assessment': {
                'critical_issues': ['Critical issue 1', 'Critical issue 2'],
                'risk_factors': ['Risk factor 1', 'Risk factor 2', 'Risk factor 3']
            }
        }
        
        result = self.module._calculate_summary(findings)
        
        assert result['total_leaks_found'] == 5  # 3 data leaks + 2 leaked data
        assert result['critical_exposures'] == 1  # 1 critical risk
        assert result['social_profiles_found'] == 3
        assert result['technologies_identified'] == 4  # 2 frameworks + 2 languages
        assert result['security_issues'] == 5  # 2 critical issues + 3 risk factors
    
    def test_execution_time_measurement(self):
        """Test that execution time is properly measured."""
        with patch.object(self.module.osint_service, 'gather_domain_intelligence') as mock_domain_intel:
            mock_domain_intel.return_value = {
                'domain': 'example.com',
                'web_presence': {},
                'social_media': {},
                'sensitive_exposures': {},
                'technology_stack': {},
                'security_headers': {}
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