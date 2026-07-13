"""
Unit tests for ExfiltrationSimulatorModule.

Tests the module interface for exfiltration simulation within the red team automation framework.
"""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.modules.exfiltration.exfiltration_simulator import ExfiltrationSimulatorModule
from src.core.interfaces.base_module import ExecutionContext, ModuleStatus
from src.core.interfaces.data_models import SecurityFinding, Severity, FindingType
from src.services.exfiltration.exfiltration_simulator import (
    ExfiltrationResult, ExfiltrationAttempt, ExfiltrationMethod, DetectionStatus
)


class TestExfiltrationSimulatorModule:
    """Test cases for ExfiltrationSimulatorModule."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.module = ExfiltrationSimulatorModule()
        self.mock_context = Mock(spec=ExecutionContext)
        self.mock_context.exercise_id = "test_exercise_123"
        self.mock_context.target_config = {
            "sensitive_data_results": [
                {
                    "matches": [
                        {
                            "data_type": "credit_card",
                            "file_path": "/tmp/test_cc.txt",
                            "file_size": 1024,
                            "confidence": 0.9,
                            "context": "Test credit card data"
                        },
                        {
                            "data_type": "password",
                            "file_path": "/tmp/test_pwd.txt",
                            "file_size": 512,
                            "confidence": 0.8,
                            "context": "Test password data"
                        }
                    ]
                }
            ],
            "detection_timeout": 15
        }
    
    def test_initialization(self):
        """Test ExfiltrationSimulatorModule initialization."""
        module = ExfiltrationSimulatorModule()
        
        assert module.name == "exfiltration_simulator"
        assert module.simulator is not None
        assert module.status == ModuleStatus.PENDING
    
    def test_execute_successful_simulation(self):
        """Test successful exfiltration simulation execution."""
        # Create mock simulation result
        mock_result = ExfiltrationResult(
            simulation_id="sim123",
            start_time=datetime.now(),
            end_time=datetime.now()
        )
        
        # Add successful attempt
        successful_attempt = ExfiltrationAttempt(
            attempt_id="attempt1",
            method=ExfiltrationMethod.HTTP_POST,
            target_data="credit_card from test_cc.txt",
            data_size=1024,
            start_time=datetime.now(),
            end_time=datetime.now(),
            success=True,
            detection_status=DetectionStatus.NOT_DETECTED
        )
        mock_result.add_attempt(successful_attempt)
        
        # Add detected attempt
        detected_attempt = ExfiltrationAttempt(
            attempt_id="attempt2",
            method=ExfiltrationMethod.EMAIL_ATTACHMENT,
            target_data="password from test_pwd.txt",
            data_size=512,
            start_time=datetime.now(),
            end_time=datetime.now(),
            success=True,
            detection_status=DetectionStatus.DETECTED,
            detection_mechanism="Email Security Gateway",
            response_time=5.2
        )
        mock_result.add_attempt(detected_attempt)
        mock_result.calculate_statistics()
        
        with patch.object(self.module.simulator, 'simulate_exfiltration', return_value=mock_result):
            result = self.module.execute(self.mock_context)
        
        assert result.status == ModuleStatus.COMPLETED
        assert result.module_name == "exfiltration_simulator"
        assert "simulation_result" in result.data
        assert "security_findings" in result.data
        assert "exfiltration_attempts" in result.data
        assert "detection_analysis" in result.data
        assert "risk_assessment" in result.data
        
        # Check simulation result
        sim_result = result.data["simulation_result"]
        assert sim_result["total_attempts"] == 2
        assert sim_result["successful_attempts"] == 2
        assert sim_result["detected_attempts"] == 1
        
        # Check security findings
        findings = result.data["security_findings"]
        assert len(findings) >= 1  # At least overall finding
        
        # Check metadata
        assert result.metadata["simulation_id"] == "sim123"
        assert "methods_tested" in result.metadata
    
    def test_execute_no_sensitive_data(self):
        """Test execution with no sensitive data information."""
        self.mock_context.target_config = {}
        
        result = self.module.execute(self.mock_context)
        
        # Should succeed with default test data
        assert result.status == ModuleStatus.COMPLETED
        assert "simulation_result" in result.data
        # Should use default test data
        assert result.data["simulation_result"]["total_attempts"] > 0
    
    def test_execute_validation_failure(self):
        """Test execution with target validation failure."""
        with patch.object(self.module, 'validate_target', return_value=False):
            result = self.module.execute(self.mock_context)
        
        assert result.status == ModuleStatus.FAILED
        assert len(result.errors) > 0
        assert "Target validation failed" in result.errors[0]
    
    def test_execute_simulation_exception(self):
        """Test execution with simulation exception."""
        with patch.object(self.module.simulator, 'simulate_exfiltration', 
                         side_effect=Exception("Simulation error")):
            result = self.module.execute(self.mock_context)
        
        assert result.status == ModuleStatus.FAILED
        assert len(result.errors) > 0
        assert "Exfiltration simulation failed" in result.errors[0]
    
    def test_validate_target(self):
        """Test target validation."""
        # Test valid target
        assert self.module.validate_target("test_config") is True
        
        # Test with exception
        with patch('builtins.print'):  # Suppress print output
            assert self.module.validate_target("") is True  # Currently always returns True
    
    def test_cleanup(self):
        """Test cleanup method."""
        # Should not raise any exceptions
        self.module.cleanup(self.mock_context)
    
    def test_extract_sensitive_data_info_from_results(self):
        """Test extracting sensitive data info from scan results."""
        data_info = self.module._extract_sensitive_data_info(self.mock_context.target_config)
        
        assert len(data_info) == 2
        assert data_info[0]["data_type"] == "credit_card"
        assert data_info[0]["file_path"] == "/tmp/test_cc.txt"
        assert data_info[0]["estimated_size"] == 1024
        assert data_info[1]["data_type"] == "password"
        assert data_info[1]["file_path"] == "/tmp/test_pwd.txt"
    
    def test_extract_sensitive_data_info_from_targets(self):
        """Test extracting sensitive data info from explicit targets."""
        target_config = {
            "exfiltration_targets": [
                {
                    "data_type": "api_key",
                    "file_path": "/tmp/api.txt",
                    "estimated_size": 256
                }
            ]
        }
        
        data_info = self.module._extract_sensitive_data_info(target_config)
        
        assert len(data_info) == 1
        assert data_info[0]["data_type"] == "api_key"
        assert data_info[0]["file_path"] == "/tmp/api.txt"
    
    def test_extract_sensitive_data_info_default(self):
        """Test extracting sensitive data info with default test data."""
        target_config = {}
        
        data_info = self.module._extract_sensitive_data_info(target_config)
        
        assert len(data_info) == 1
        assert data_info[0]["data_type"] == "test_data"
        assert data_info[0]["file_path"] == "/tmp/test_sensitive.txt"
    
    def test_get_exfiltration_methods_configured(self):
        """Test getting configured exfiltration methods."""
        target_config = {
            "exfiltration_methods": ["http_post", "email_attachment", "usb_copy"]
        }
        
        methods = self.module._get_exfiltration_methods(target_config)
        
        assert len(methods) == 3
        assert ExfiltrationMethod.HTTP_POST in methods
        assert ExfiltrationMethod.EMAIL_ATTACHMENT in methods
        assert ExfiltrationMethod.USB_COPY in methods
    
    def test_get_exfiltration_methods_invalid(self):
        """Test getting exfiltration methods with invalid method name."""
        target_config = {
            "exfiltration_methods": ["http_post", "invalid_method", "email_attachment"]
        }
        
        with patch('builtins.print'):  # Suppress print output
            methods = self.module._get_exfiltration_methods(target_config)
        
        assert len(methods) == 2  # Only valid methods
        assert ExfiltrationMethod.HTTP_POST in methods
        assert ExfiltrationMethod.EMAIL_ATTACHMENT in methods
    
    def test_get_exfiltration_methods_default(self):
        """Test getting default exfiltration methods."""
        target_config = {}
        
        methods = self.module._get_exfiltration_methods(target_config)
        
        assert len(methods) == 5  # Default methods
        assert ExfiltrationMethod.HTTP_POST in methods
        assert ExfiltrationMethod.EMAIL_ATTACHMENT in methods
        assert ExfiltrationMethod.NETWORK_SHARE in methods
        assert ExfiltrationMethod.USB_COPY in methods
        assert ExfiltrationMethod.CLOUD_UPLOAD in methods
    
    def test_convert_to_security_findings(self):
        """Test converting simulation results to security findings."""
        # Create mock simulation result
        mock_result = ExfiltrationResult(
            simulation_id="sim123",
            start_time=datetime.now(),
            end_time=datetime.now()
        )
        
        # Add successful undetected attempt
        successful_attempt = ExfiltrationAttempt(
            attempt_id="attempt1",
            method=ExfiltrationMethod.HTTP_POST,
            target_data="credit_card from test_cc.txt",
            data_size=1024,
            start_time=datetime.now(),
            end_time=datetime.now(),
            success=True,
            detection_status=DetectionStatus.NOT_DETECTED
        )
        mock_result.add_attempt(successful_attempt)
        
        # Add detected attempt
        detected_attempt = ExfiltrationAttempt(
            attempt_id="attempt2",
            method=ExfiltrationMethod.EMAIL_ATTACHMENT,
            target_data="password from test_pwd.txt",
            data_size=512,
            start_time=datetime.now(),
            end_time=datetime.now(),
            success=True,
            detection_status=DetectionStatus.DETECTED,
            detection_mechanism="Email Security Gateway",
            response_time=3.0
        )
        mock_result.add_attempt(detected_attempt)
        
        findings = self.module._convert_to_security_findings(mock_result, "test_exercise")
        
        assert len(findings) == 3  # Overall + 2 successful methods
        
        # Check overall finding
        overall_finding = findings[0]
        assert overall_finding.title == "Data Exfiltration Risk Assessment"
        assert overall_finding.finding_type == FindingType.INFORMATION_DISCLOSURE
        assert overall_finding.module_source == "exfiltration_simulator"
        
        # Check method-specific findings
        method_findings = findings[1:]
        assert len(method_findings) == 2
        
        # Check undetected method (should be HIGH severity)
        undetected_finding = next(f for f in method_findings if "Http Post" in f.title)
        assert undetected_finding.severity == Severity.HIGH
        
        # Check detected method (should be lower severity)
        detected_finding = next(f for f in method_findings if "Email Attachment" in f.title)
        assert detected_finding.severity == Severity.LOW  # Detected quickly
    
    def test_generate_overall_description(self):
        """Test generating overall description."""
        mock_result = ExfiltrationResult(
            simulation_id="sim123",
            start_time=datetime.now(),
            end_time=datetime.now()
        )
        mock_result.successful_attempts = 3
        mock_result.detected_attempts = 1
        mock_result.detection_mechanisms = ["Network DLP", "Email Security"]
        mock_result.attempts = [Mock(), Mock(), Mock()]  # 3 attempts
        
        description = self.module._generate_overall_description(mock_result)
        
        assert "tested 3 different methods" in description
        assert "3 methods were successful" in description
        assert "1 attempts were detected" in description
        assert "Network DLP, Email Security" in description
    
    def test_calculate_overall_severity(self):
        """Test calculating overall severity."""
        mock_result = Mock()
        mock_result.attempts = [Mock(), Mock(), Mock(), Mock()]  # 4 attempts
        
        # High risk: high success rate, low detection rate
        mock_result.successful_attempts = 3
        mock_result.detected_attempts = 1
        severity = self.module._calculate_overall_severity(mock_result)
        assert severity == Severity.HIGH
        
        # Medium risk: moderate success rate
        mock_result.successful_attempts = 2
        mock_result.detected_attempts = 2
        severity = self.module._calculate_overall_severity(mock_result)
        assert severity == Severity.MEDIUM
        
        # Low risk: low success rate
        mock_result.successful_attempts = 1
        mock_result.detected_attempts = 3
        severity = self.module._calculate_overall_severity(mock_result)
        assert severity == Severity.LOW
    
    def test_calculate_overall_cvss_score(self):
        """Test calculating overall CVSS score."""
        mock_result = Mock()
        mock_result.attempts = [Mock(), Mock(), Mock(), Mock()]  # 4 attempts
        
        # High success, low detection
        mock_result.successful_attempts = 4
        mock_result.detected_attempts = 0
        score = self.module._calculate_overall_cvss_score(mock_result)
        assert score >= 8.0
        
        # Low success, high detection
        mock_result.successful_attempts = 1
        mock_result.detected_attempts = 3
        score = self.module._calculate_overall_cvss_score(mock_result)
        assert score <= 6.0
    
    def test_get_affected_assets(self):
        """Test getting affected assets."""
        mock_result = Mock()
        
        attempt1 = Mock()
        attempt1.success = True
        attempt1.target_data = "credit_card from file1.txt"
        
        attempt2 = Mock()
        attempt2.success = False
        attempt2.target_data = "password from file2.txt"
        
        attempt3 = Mock()
        attempt3.success = True
        attempt3.target_data = "api_key from file3.txt"
        
        mock_result.attempts = [attempt1, attempt2, attempt3]
        
        assets = self.module._get_affected_assets(mock_result)
        
        assert len(assets) == 2  # Only successful attempts
        assert "credit_card from file1.txt" in assets
        assert "api_key from file3.txt" in assets
        assert "password from file2.txt" not in assets
    
    def test_analyze_detection_capabilities(self):
        """Test analyzing detection capabilities."""
        mock_result = Mock()
        mock_result.detected_attempts = 2
        mock_result.blocked_attempts = 1
        mock_result.detection_mechanisms = ["Network DLP", "Email Security"]
        mock_result.average_response_time = 8.5
        mock_result.attempts = [Mock(), Mock(), Mock(), Mock()]  # 4 attempts
        
        # Add undetected successful attempts
        undetected_attempt = Mock()
        undetected_attempt.success = True
        undetected_attempt.detection_status = DetectionStatus.NOT_DETECTED
        undetected_attempt.method = ExfiltrationMethod.USB_COPY
        
        mock_result.attempts = [undetected_attempt, Mock(), Mock(), Mock()]
        
        analysis = self.module._analyze_detection_capabilities(mock_result)
        
        assert analysis["detection_rate"] == 0.5  # 2/4
        assert analysis["blocking_rate"] == 0.25  # 1/4
        assert analysis["overall_protection_rate"] == 0.75  # (2+1)/4
        assert analysis["detection_mechanisms"] == ["Network DLP", "Email Security"]
        assert analysis["average_response_time"] == 8.5
        assert "usb_copy" in analysis["undetected_methods"]
    
    def test_assess_exfiltration_risk(self):
        """Test assessing exfiltration risk."""
        mock_result = Mock()
        mock_result.successful_attempts = 3
        mock_result.total_data_simulated = 2048 * 1024  # 2MB
        
        with patch.object(self.module, '_analyze_detection_capabilities') as mock_analyze:
            mock_analyze.return_value = {
                "overall_protection_rate": 0.2,  # Low protection
                "undetected_methods": ["http_post", "usb_copy"]
            }
            
            risk_assessment = self.module._assess_exfiltration_risk(mock_result)
        
        assert risk_assessment["risk_level"] == "HIGH"  # Low protection rate
        assert risk_assessment["successful_exfiltration_methods"] == 3
        assert risk_assessment["total_data_at_risk_mb"] == 2.0
        assert risk_assessment["detection_gaps"] == ["http_post", "usb_copy"]
        assert len(risk_assessment["recommendations"]) > 0
    
    def test_generate_risk_recommendations(self):
        """Test generating risk recommendations."""
        detection_analysis = {
            "detection_rate": 0.3,  # Low detection rate
            "average_response_time": 45.0,  # Slow response
            "detection_mechanisms": ["Network Traffic Analysis"],
            "undetected_methods": ["usb_copy", "cloud_upload"]
        }
        
        recommendations = self.module._generate_risk_recommendations(detection_analysis)
        
        assert len(recommendations) > 0
        assert any("data loss prevention" in rec.lower() for rec in recommendations)
        assert any("response time" in rec.lower() for rec in recommendations)
        assert any("endpoint detection" in rec.lower() for rec in recommendations)
        assert any("usb_copy, cloud_upload" in rec for rec in recommendations)
    
    def test_generate_method_remediation(self):
        """Test generating method-specific remediation."""
        # Test HTTP POST remediation
        attempt = Mock()
        attempt.method = ExfiltrationMethod.HTTP_POST
        remediation = self.module._generate_method_remediation(attempt)
        assert "web proxy" in remediation.lower()
        assert "ssl inspection" in remediation.lower()
        
        # Test Email attachment remediation
        attempt.method = ExfiltrationMethod.EMAIL_ATTACHMENT
        remediation = self.module._generate_method_remediation(attempt)
        assert "email security gateway" in remediation.lower()
        assert "attachment scanning" in remediation.lower()
        
        # Test USB copy remediation
        attempt.method = ExfiltrationMethod.USB_COPY
        remediation = self.module._generate_method_remediation(attempt)
        assert "usb" in remediation.lower()
        assert "removable media" in remediation.lower()
        
        # Test unknown method
        attempt.method = ExfiltrationMethod.STEGANOGRAPHY
        remediation = self.module._generate_method_remediation(attempt)
        assert "comprehensive dlp" in remediation.lower()


if __name__ == "__main__":
    pytest.main([__file__])