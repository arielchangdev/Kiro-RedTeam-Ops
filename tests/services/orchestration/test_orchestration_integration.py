"""
Integration tests for the orchestration engine with all modules.
Tests complete workflow execution and data passing between modules.
"""
import pytest
import uuid
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock

from src.services.orchestration.orchestration_engine import OrchestrationEngine
from src.services.orchestration.data_passing_manager import DataPassingManager, DataFlow, DataType
from src.core.interfaces.orchestration import TargetConfig, ExerciseStatus
from src.core.interfaces.base_module import ModuleResult, ModuleStatus


class TestOrchestrationIntegration:
    """Test orchestration engine integration with all modules."""
    
    @pytest.fixture
    def target_config(self):
        """Create test target configuration."""
        return TargetConfig(
            id="test-target-1",
            name="Test Target",
            domain="example.com",
            ip_ranges=["192.168.1.0/24"],
            excluded_ips=["192.168.1.1"],
            authorized_by="test-user",
            authorization_document="test-auth.pdf",
            test_scope={
                "include_subdomains": True,
                "max_depth": 3,
                "exclude_paths": ["/admin"]
            },
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    
    @pytest.fixture
    def orchestration_engine(self):
        """Create orchestration engine instance."""
        return OrchestrationEngine()
    
    @pytest.fixture
    def mock_module_results(self):
        """Create mock module results for testing."""
        return {
            'reconnaissance': ModuleResult(
                module_name='reconnaissance',
                status=ModuleStatus.COMPLETED,
                data={
                    'discovered_assets': [
                        {'ip': '192.168.1.10', 'hostname': 'server1.example.com'},
                        {'ip': '192.168.1.20', 'hostname': 'server2.example.com'}
                    ],
                    'services': [
                        {'port': 80, 'service': 'http', 'version': 'Apache 2.4.41'},
                        {'port': 22, 'service': 'ssh', 'version': 'OpenSSH 8.0'}
                    ],
                    'subdomains': ['www.example.com', 'mail.example.com'],
                    'attack_surface': {
                        'total_hosts': 2,
                        'open_ports': 2,
                        'subdomains': 2
                    }
                },
                execution_time=45.2
            ),
            'vulnerability': ModuleResult(
                module_name='vulnerability',
                status=ModuleStatus.COMPLETED,
                data={
                    'vulnerabilities_found': 3,
                    'high_risk_count': 1,
                    'vulnerabilities': [
                        {
                            'id': 'CVE-2021-1234',
                            'name': 'Apache HTTP Server Vulnerability',
                            'cvss_score': 8.5,
                            'risk_level': 'high',
                            'exploitable': True
                        },
                        {
                            'id': 'CVE-2021-5678',
                            'name': 'SSH Configuration Issue',
                            'cvss_score': 5.0,
                            'risk_level': 'medium',
                            'exploitable': False
                        }
                    ],
                    'exploitable_vulns': [
                        {
                            'id': 'CVE-2021-1234',
                            'name': 'Apache HTTP Server Vulnerability',
                            'cvss_score': 8.5,
                            'risk_level': 'high',
                            'exploitable': True
                        }
                    ],
                    'risk_score': 7.2
                },
                execution_time=120.5
            ),
            'exploitation': ModuleResult(
                module_name='exploitation',
                status=ModuleStatus.COMPLETED,
                data={
                    'access_gained': True,
                    'successful_attacks': 1,
                    'attack_results': {
                        'attack_CVE-2021-1234': {
                            'success': True,
                            'target': '192.168.1.10',
                            'method': 'apache_exploit',
                            'access_level': 'user'
                        }
                    },
                    'compromised_systems': [
                        {
                            'target': '192.168.1.10',
                            'access_level': 'user',
                            'method': 'apache_exploit'
                        }
                    ]
                },
                execution_time=180.3
            ),
            'persistence': ModuleResult(
                module_name='persistence',
                status=ModuleStatus.COMPLETED,
                data={
                    'persistence_established': True,
                    'backdoors_created': 1,
                    'persistence_results': {
                        'backdoor_192.168.1.10': {
                            'success': True,
                            'target': '192.168.1.10',
                            'method': 'web_shell',
                            'port': 8080
                        }
                    },
                    'persistent_access_points': [
                        {
                            'target': '192.168.1.10',
                            'method': 'web_shell',
                            'port': 8080,
                            'stability': 'high'
                        }
                    ]
                },
                execution_time=90.1
            ),
            'exfiltration': ModuleResult(
                module_name='exfiltration',
                status=ModuleStatus.COMPLETED,
                data={
                    'data_exfiltrated': True,
                    'sensitive_files_found': 5,
                    'exfiltration_results': {
                        'scan_192.168.1.10': {
                            'sensitive_files_found': 5,
                            'data_types': ['credentials', 'personal_data']
                        }
                    },
                    'data_types_found': ['credentials', 'personal_data']
                },
                execution_time=60.7
            )
        }
    
    def test_orchestration_engine_initialization(self, orchestration_engine):
        """Test orchestration engine initializes correctly."""
        assert orchestration_engine.workflow_manager is not None
        assert orchestration_engine.module_registry is not None
        assert orchestration_engine.data_passing_manager is not None
        assert orchestration_engine.security_controller is not None
        assert isinstance(orchestration_engine.exercises, dict)
    
    def test_module_registration(self, orchestration_engine):
        """Test that all modules are registered correctly."""
        # Check that standard modules are registered
        expected_modules = ['reconnaissance', 'vulnerability', 'exploitation', 'persistence', 'exfiltration']
        
        for module_name in expected_modules:
            assert module_name in orchestration_engine.workflow_manager.registered_modules
    
    @patch('src.services.orchestration.orchestration_engine.ReconnaissanceModule')
    @patch('src.services.orchestration.orchestration_engine.VulnerabilityModule')
    @patch('src.services.orchestration.orchestration_engine.ExploitationModule')
    @patch('src.services.orchestration.orchestration_engine.PersistenceModule')
    @patch('src.services.orchestration.orchestration_engine.ExfiltrationModule')
    def test_complete_workflow_execution(self, mock_exfil, mock_persist, mock_exploit, 
                                       mock_vuln, mock_recon, orchestration_engine, 
                                       target_config, mock_module_results):
        """Test complete workflow execution with all modules."""
        # Setup mock modules
        mock_modules = {
            'reconnaissance': mock_recon.return_value,
            'vulnerability': mock_vuln.return_value,
            'exploitation': mock_exploit.return_value,
            'persistence': mock_persist.return_value,
            'exfiltration': mock_exfil.return_value
        }
        
        # Configure mock module execution
        for module_name, mock_module in mock_modules.items():
            mock_module.name = module_name
            mock_module.execute.return_value = mock_module_results[module_name]
            mock_module.validate_target.return_value = True
        
        # Mock security controller authorization
        orchestration_engine.security_controller.validate_target_authorization = Mock(return_value=True)
        
        # Execute workflow
        result = orchestration_engine.execute_red_team_exercise(target_config)
        
        # Verify exercise result
        assert result is not None
        assert result.status == ExerciseStatus.COMPLETED
        assert result.target_config == target_config
        assert len(result.findings) > 0
        assert len(result.attack_paths) > 0
        assert len(result.recommendations) > 0
        assert result.risk_score > 0
        
        # Verify all modules were executed
        for mock_module in mock_modules.values():
            mock_module.execute.assert_called_once()
    
    def test_data_passing_between_modules(self, orchestration_engine):
        """Test data passing between modules."""
        data_manager = orchestration_engine.data_passing_manager
        
        # Test storing module result
        recon_result = ModuleResult(
            module_name='reconnaissance',
            status=ModuleStatus.COMPLETED,
            data={'discovered_assets': [{'ip': '192.168.1.10'}]},
            execution_time=30.0
        )
        
        packet_id = data_manager.store_module_result('reconnaissance', recon_result)
        assert packet_id is not None
        
        # Test getting data for next module
        data_for_vuln = data_manager.get_data_for_module('vulnerability', ['reconnaissance'])
        assert 'reconnaissance' in data_for_vuln
        assert 'discovered_assets' in data_for_vuln['reconnaissance']
    
    def test_workflow_failure_handling(self, orchestration_engine, target_config):
        """Test workflow handles module failures correctly."""
        # Mock a failing reconnaissance module
        with patch('src.services.orchestration.orchestration_engine.ReconnaissanceModule') as mock_recon:
            mock_recon.return_value.name = 'reconnaissance'
            mock_recon.return_value.execute.side_effect = Exception("Reconnaissance failed")
            mock_recon.return_value.validate_target.return_value = True
            
            # Mock security controller
            orchestration_engine.security_controller.validate_target_authorization = Mock(return_value=True)
            
            # Execute workflow - should handle failure gracefully
            with pytest.raises(Exception):
                orchestration_engine.execute_red_team_exercise(target_config)
    
    def test_authorization_validation(self, orchestration_engine, target_config):
        """Test authorization validation before workflow execution."""
        # Mock security controller to deny authorization
        orchestration_engine.security_controller.validate_target_authorization = Mock(return_value=False)
        
        # Execute workflow - should fail authorization
        with pytest.raises(ValueError, match="not authorized"):
            orchestration_engine.execute_red_team_exercise(target_config)
    
    def test_exercise_status_tracking(self, orchestration_engine, target_config):
        """Test exercise status tracking throughout execution."""
        # Mock all modules for successful execution
        with patch.multiple(
            'src.services.orchestration.orchestration_engine',
            ReconnaissanceModule=Mock(),
            VulnerabilityModule=Mock(),
            ExploitationModule=Mock(),
            PersistenceModule=Mock(),
            ExfiltrationModule=Mock()
        ):
            # Setup mocks
            orchestration_engine.security_controller.validate_target_authorization = Mock(return_value=True)
            
            # Execute workflow
            result = orchestration_engine.execute_red_team_exercise(target_config)
            
            # Verify exercise is tracked
            assert result.exercise_id in orchestration_engine.exercises
            stored_result = orchestration_engine.get_exercise_result(result.exercise_id)
            assert stored_result == result
    
    def test_data_cleanup_after_exercise(self, orchestration_engine, target_config):
        """Test data cleanup after exercise completion."""
        data_manager = orchestration_engine.data_passing_manager
        
        # Store some test data
        test_result = ModuleResult(
            module_name='test',
            status=ModuleStatus.COMPLETED,
            data={'test': 'data'},
            execution_time=1.0
        )
        data_manager.store_module_result('test', test_result)
        
        # Verify data exists
        assert len(data_manager.module_data) > 0
        
        # Clear exercise data
        data_manager.clear_exercise_data('test-exercise')
        
        # Verify data is cleared
        assert len(data_manager.module_data) == 0
    
    def test_risk_score_calculation(self, orchestration_engine):
        """Test overall risk score calculation."""
        findings = [
            {'severity': 'critical', 'cvss_score': 9.5},
            {'severity': 'high', 'cvss_score': 8.0},
            {'severity': 'medium', 'cvss_score': 5.0},
            {'severity': 'low', 'cvss_score': 2.0}
        ]
        
        risk_score = orchestration_engine._calculate_overall_risk_score(findings)
        
        assert isinstance(risk_score, float)
        assert 0.0 <= risk_score <= 10.0
        assert risk_score > 0  # Should be positive with findings
    
    def test_attack_path_extraction(self, orchestration_engine, mock_module_results):
        """Test attack path extraction from exploitation results."""
        exploit_result = mock_module_results['exploitation']
        attack_paths = orchestration_engine._extract_attack_paths(exploit_result)
        
        assert len(attack_paths) > 0
        assert attack_paths[0]['success'] is True
        assert 'method' in attack_paths[0]
        assert 'target' in attack_paths[0]
    
    def test_findings_extraction(self, orchestration_engine, mock_module_results):
        """Test security findings extraction from module results."""
        # Test reconnaissance findings
        recon_findings = orchestration_engine._extract_recon_findings(mock_module_results['reconnaissance'])
        assert len(recon_findings) > 0
        
        # Test vulnerability findings
        vuln_findings = orchestration_engine._extract_vuln_findings(mock_module_results['vulnerability'])
        assert len(vuln_findings) > 0
        
        # Test exploitation findings
        exploit_findings = orchestration_engine._extract_exploit_findings(mock_module_results['exploitation'])
        assert len(exploit_findings) > 0
    
    def test_recommendations_generation(self, orchestration_engine, mock_module_results):
        """Test security recommendations generation."""
        vuln_result = mock_module_results['vulnerability']
        recommendations = orchestration_engine._extract_vuln_recommendations(vuln_result)
        
        assert len(recommendations) > 0
        assert 'priority' in recommendations[0]
        assert 'description' in recommendations[0]
    
    def test_module_continuation_logic(self, orchestration_engine, mock_module_results):
        """Test logic for continuing to next module based on results."""
        # Test reconnaissance continuation
        should_continue = orchestration_engine._should_continue_to_next_module(
            'reconnaissance', mock_module_results['reconnaissance']
        )
        assert should_continue is True
        
        # Test vulnerability continuation
        should_continue = orchestration_engine._should_continue_to_next_module(
            'vulnerability', mock_module_results['vulnerability']
        )
        assert should_continue is True
        
        # Test with no exploitable vulnerabilities
        no_exploit_result = ModuleResult(
            module_name='vulnerability',
            status=ModuleStatus.COMPLETED,
            data={'exploitable_vulns': []},
            execution_time=60.0
        )
        should_continue = orchestration_engine._should_continue_to_next_module(
            'vulnerability', no_exploit_result
        )
        assert should_continue is False
    
    def test_critical_failure_detection(self, orchestration_engine):
        """Test critical failure detection logic."""
        # Test critical modules
        assert orchestration_engine._is_critical_failure('reconnaissance', Mock()) is True
        assert orchestration_engine._is_critical_failure('vulnerability', Mock()) is True
        
        # Test non-critical modules
        assert orchestration_engine._is_critical_failure('exploitation', Mock()) is False
        assert orchestration_engine._is_critical_failure('persistence', Mock()) is False
    
    def test_data_passing_summary(self, orchestration_engine):
        """Test data passing summary functionality."""
        summary = orchestration_engine.get_data_passing_summary()
        
        assert isinstance(summary, dict)
        assert 'total_packets' in summary
        assert 'modules_with_data' in summary
        assert 'data_flows' in summary
    
    def test_enhanced_data_passing_with_transformations(self, orchestration_engine):
        """Test enhanced data passing with transformations."""
        data_manager = orchestration_engine.data_passing_manager
        
        # Test data transformation
        test_data = {
            'discovered_assets': [
                {'ip': '192.168.1.10', 'hostname': 'server1.example.com'},
                {'ip': '192.168.1.20', 'hostname': 'server2.example.com'}
            ]
        }
        
        transformed_data = data_manager.transform_data(test_data, ['normalize_targets'])
        
        assert 'normalized_targets' in transformed_data
        assert len(transformed_data['normalized_targets']) == 2
        assert transformed_data['normalized_targets'][0]['type'] == 'host'
    
    def test_security_filtering(self, orchestration_engine):
        """Test security filtering of sensitive data."""
        data_manager = orchestration_engine.data_passing_manager
        
        # Test data with sensitive information
        sensitive_data = {
            'username': 'admin',
            'password': 'secret123',
            'api_token': 'abc123xyz',
            'normal_data': 'public_info'
        }
        
        filtered_data = data_manager.apply_security_filters(sensitive_data, 'high')
        
        assert filtered_data['username'] == 'admin'  # Username should remain
        assert filtered_data['password'] == '[FILTERED]'  # Password should be filtered
        assert filtered_data['api_token'] == '[FILTERED]'  # Token should be filtered
        assert filtered_data['normal_data'] == 'public_info'  # Normal data unchanged
    
    def test_workflow_metrics(self, orchestration_engine, target_config):
        """Test workflow execution metrics collection."""
        # Mock successful execution
        with patch.multiple(
            'src.services.orchestration.orchestration_engine',
            ReconnaissanceModule=Mock(),
            VulnerabilityModule=Mock(),
            ExploitationModule=Mock(),
            PersistenceModule=Mock(),
            ExfiltrationModule=Mock()
        ):
            orchestration_engine.security_controller.validate_target_authorization = Mock(return_value=True)
            
            # Execute workflow
            result = orchestration_engine.execute_red_team_exercise(target_config)
            
            # Get metrics
            metrics = orchestration_engine.get_workflow_metrics(result.exercise_id)
            
            assert 'exercise_id' in metrics
            assert 'status' in metrics
            assert 'total_execution_time' in metrics
            assert 'modules_executed' in metrics
            assert 'data_passing_summary' in metrics
    
    def test_module_integration_validation(self, orchestration_engine):
        """Test module integration validation."""
        validation_results = orchestration_engine.validate_module_integration()
        
        assert 'modules_registered' in validation_results
        assert 'workflow_modules' in validation_results
        assert 'data_flows_configured' in validation_results
        assert 'security_filters_active' in validation_results
        assert 'integration_status' in validation_results
        
        # Should be healthy with proper integration
        assert validation_results['integration_status'] in ['healthy', 'incomplete', 'inconsistent']
    
    def test_enhanced_execution_context_creation(self, orchestration_engine):
        """Test enhanced execution context creation with transformations."""
        # Create mock previous results
        recon_result = ModuleResult(
            module_name='reconnaissance',
            status=ModuleStatus.COMPLETED,
            data={
                'discovered_assets': [{'ip': '192.168.1.10', 'hostname': 'server1'}],
                'services': [{'port': 80, 'service': 'http'}]
            },
            execution_time=30.0
        )
        
        previous_results = [recon_result]
        
        # Create enhanced context
        context = orchestration_engine._create_enhanced_execution_context(
            'test-exercise',
            {'domain': 'example.com'},
            'vulnerability',
            previous_results
        )
        
        assert context.exercise_id == 'test-exercise'
        assert context.target_config['domain'] == 'example.com'
        # Should have transformed data from reconnaissance
        assert 'reconnaissance' in context.previous_results
    
    def test_data_flow_registration(self, orchestration_engine):
        """Test data flow registration and management."""
        data_manager = orchestration_engine.data_passing_manager
        
        # Check that standard flows are registered
        assert len(data_manager.data_flows) > 0
        
        # Check specific flow exists
        recon_to_vuln_flow = next(
            (flow for flow in data_manager.data_flows 
             if flow.from_module == 'reconnaissance' and flow.to_module == 'vulnerability'),
            None
        )
        assert recon_to_vuln_flow is not None
        assert 'discovered_assets' in recon_to_vuln_flow.data_mappings
    
    def test_error_handling_in_integrated_workflow(self, orchestration_engine, target_config):
        """Test error handling in integrated workflow execution."""
        # Mock modules with mixed success/failure
        with patch('src.services.orchestration.orchestration_engine.ReconnaissanceModule') as mock_recon:
            with patch('src.services.orchestration.orchestration_engine.VulnerabilityModule') as mock_vuln:
                # Setup successful reconnaissance
                mock_recon.return_value.name = 'reconnaissance'
                mock_recon.return_value.execute.return_value = ModuleResult(
                    module_name='reconnaissance',
                    status=ModuleStatus.COMPLETED,
                    data={'discovered_assets': [{'ip': '192.168.1.10'}]},
                    execution_time=30.0
                )
                mock_recon.return_value.validate_target.return_value = True
                
                # Setup failing vulnerability module
                mock_vuln.return_value.name = 'vulnerability'
                mock_vuln.return_value.execute.side_effect = Exception("Vulnerability scan failed")
                mock_vuln.return_value.validate_target.return_value = True
                
                # Mock security controller
                orchestration_engine.security_controller.validate_target_authorization = Mock(return_value=True)
                
                # Execute workflow - should handle partial failure
                with pytest.raises(Exception):
                    orchestration_engine.execute_red_team_exercise(target_config)
    
    def test_data_security_level_determination(self, orchestration_engine):
        """Test security level determination for data."""
        data_manager = orchestration_engine.data_passing_manager
        
        # Test high security data
        high_security_data = {
            'credentials': {'username': 'admin', 'password': 'secret'},
            'tokens': ['jwt_token_123']
        }
        security_level = data_manager._determine_security_level(high_security_data)
        assert security_level == 'high'
        
        # Test standard security data
        standard_data = {
            'hosts': ['192.168.1.10'],
            'ports': [80, 443],
            'services': ['http', 'https']
        }
        security_level = data_manager._determine_security_level(standard_data)
        assert security_level == 'standard'


class TestDataPassingManager:
    """Test data passing manager functionality."""
    
    @pytest.fixture
    def data_manager(self):
        """Create data passing manager instance."""
        return DataPassingManager()
    
    def test_data_manager_initialization(self, data_manager):
        """Test data manager initializes correctly."""
        assert len(data_manager.data_flows) > 0  # Should have standard flows
        assert len(data_manager.security_filters) > 0
        assert isinstance(data_manager.module_data, dict)
    
    def test_data_flow_registration(self, data_manager):
        """Test data flow registration."""
        flow = DataFlow(
            from_module='test_source',
            to_module='test_target',
            data_mappings={'source_key': 'target_key'}
        )
        
        initial_count = len(data_manager.data_flows)
        data_manager.register_data_flow(flow)
        
        assert len(data_manager.data_flows) == initial_count + 1
    
    def test_module_result_storage(self, data_manager):
        """Test storing module results."""
        result = ModuleResult(
            module_name='test_module',
            status=ModuleStatus.COMPLETED,
            data={'test_key': 'test_value'},
            execution_time=30.0
        )
        
        packet_id = data_manager.store_module_result('test_module', result)
        
        assert packet_id is not None
        assert 'test_module' in data_manager.module_data
        assert packet_id in data_manager.data_store
    
    def test_data_retrieval_for_module(self, data_manager):
        """Test data retrieval for target module."""
        # Store test data
        result = ModuleResult(
            module_name='source_module',
            status=ModuleStatus.COMPLETED,
            data={'discovered_assets': [{'ip': '192.168.1.10'}]},
            execution_time=30.0
        )
        data_manager.store_module_result('source_module', result)
        
        # Retrieve data for target module
        data = data_manager.get_data_for_module('target_module', ['source_module'])
        
        assert 'source_module' in data
        assert 'discovered_assets' in data['source_module']
    
    def test_execution_context_creation(self, data_manager):
        """Test execution context creation."""
        # Store some test data
        result = ModuleResult(
            module_name='previous_module',
            status=ModuleStatus.COMPLETED,
            data={'test_data': 'value'},
            execution_time=30.0
        )
        data_manager.store_module_result('previous_module', result)
        
        # Create execution context
        context = data_manager.create_execution_context(
            'test-exercise',
            {'domain': 'example.com'},
            'current_module'
        )
        
        assert context.exercise_id == 'test-exercise'
        assert context.target_config['domain'] == 'example.com'
        assert 'previous_module' in context.previous_results
    
    def test_security_filtering(self, data_manager):
        """Test security filtering of sensitive data."""
        # Test data with credentials
        test_data = {
            'username': 'admin',
            'password': 'secret123',
            'normal_data': 'public_info'
        }
        
        filtered_data = data_manager._filter_credentials(test_data)
        
        assert filtered_data['username'] == 'admin'  # Username should remain
        assert filtered_data['password'] == '[FILTERED]'  # Password should be filtered
        assert filtered_data['normal_data'] == 'public_info'  # Normal data unchanged
    
    def test_data_type_determination(self, data_manager):
        """Test data type determination based on module name."""
        assert data_manager._determine_data_type('reconnaissance') == DataType.RECONNAISSANCE
        assert data_manager._determine_data_type('vulnerability') == DataType.VULNERABILITY
        assert data_manager._determine_data_type('exploitation') == DataType.EXPLOITATION
        assert data_manager._determine_data_type('unknown') == DataType.METADATA
    
    def test_security_level_determination(self, data_manager):
        """Test security level determination."""
        # Test high security data
        high_security_data = {'credentials': 'secret', 'passwords': ['pass1', 'pass2']}
        assert data_manager._determine_security_level(high_security_data) == 'high'
        
        # Test standard security data
        standard_data = {'hosts': ['192.168.1.10'], 'ports': [80, 443]}
        assert data_manager._determine_security_level(standard_data) == 'standard'
    
    def test_data_cleanup(self, data_manager):
        """Test data cleanup functionality."""
        # Store test data
        result = ModuleResult(
            module_name='test_module',
            status=ModuleStatus.COMPLETED,
            data={'test': 'data'},
            execution_time=30.0
        )
        data_manager.store_module_result('test_module', result)
        
        # Verify data exists
        assert len(data_manager.module_data) > 0
        assert len(data_manager.data_store) > 0
        
        # Clear data
        data_manager.clear_exercise_data('test-exercise')
        
        # Verify cleanup
        assert len(data_manager.module_data) == 0
    
    def test_data_transformation_methods(self, data_manager):
        """Test individual data transformation methods."""
        # Test normalize_targets transformation
        test_data = {
            'discovered_assets': [
                {'ip': '192.168.1.10', 'hostname': 'server1.example.com'},
                {'ip': '192.168.1.20', 'hostname': 'server2.example.com'}
            ]
        }
        
        transformed = data_manager._transform_normalize_targets(test_data)
        assert 'normalized_targets' in transformed
        assert len(transformed['normalized_targets']) == 2
        assert transformed['normalized_targets'][0]['type'] == 'host'
        
        # Test prioritize_by_risk transformation
        vuln_data = {
            'vulnerabilities': [
                {'name': 'Low Risk Vuln', 'cvss_score': 3.0},
                {'name': 'High Risk Vuln', 'cvss_score': 9.0},
                {'name': 'Medium Risk Vuln', 'cvss_score': 6.0}
            ]
        }
        
        prioritized = data_manager._transform_prioritize_by_risk(vuln_data)
        assert 'prioritized_vulnerabilities' in prioritized
        assert prioritized['prioritized_vulnerabilities'][0]['cvss_score'] == 9.0  # Highest first
    
    def test_security_filter_methods(self, data_manager):
        """Test individual security filter methods."""
        # Test credential filtering
        cred_data = {
            'username': 'admin',
            'password': 'secret123',
            'user_info': {
                'name': 'John Doe',
                'passwd': 'another_secret'
            }
        }
        
        filtered = data_manager._filter_credentials(cred_data)
        assert filtered['username'] == 'admin'  # Username preserved
        assert filtered['password'] == '[FILTERED]'  # Password filtered
        assert filtered['user_info']['passwd'] == '[FILTERED]'  # Nested password filtered
        
        # Test token filtering
        token_data = {
            'api_key': 'abc123xyz',
            'jwt_token': 'eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9',
            'normal_field': 'normal_value'
        }
        
        filtered_tokens = data_manager._filter_tokens(token_data)
        assert filtered_tokens['api_key'] == '[FILTERED]'
        assert filtered_tokens['jwt_token'] == '[FILTERED]'
        assert filtered_tokens['normal_field'] == 'normal_value'
    
    def test_data_flow_transformations(self, data_manager):
        """Test data flow transformations."""
        # Test complete transformation pipeline
        test_data = {
            'vulnerabilities': [
                {'name': 'SQL Injection', 'cvss_score': 8.5, 'exploitable': True},
                {'name': 'XSS', 'cvss_score': 6.0, 'exploitable': False},
                {'name': 'RCE', 'cvss_score': 9.8, 'exploitable': True}
            ]
        }
        
        transformations = ['prioritize_by_risk', 'filter_exploitable']
        transformed = data_manager.transform_data(test_data, transformations)
        
        # Should have both transformations applied
        assert 'prioritized_vulnerabilities' in transformed
        assert 'exploitable_only' in transformed
        assert len(transformed['exploitable_only']) == 2  # Only exploitable vulns
    
    def test_sensitive_data_detection(self, data_manager):
        """Test sensitive data detection."""
        # Test credential detection
        cred_data = {'username': 'admin', 'password': 'secret'}
        assert data_manager._contains_sensitive_data(cred_data, 'credentials') is True
        
        # Test token detection
        token_data = {'api_key': 'abc123', 'data': 'normal'}
        assert data_manager._contains_sensitive_data(token_data, 'tokens') is True
        
        # Test no sensitive data
        normal_data = {'hosts': ['192.168.1.10'], 'ports': [80, 443]}
        assert data_manager._contains_sensitive_data(normal_data, 'credentials') is False