"""
Unit tests for SensitiveDataScannerModule.

Tests the module interface and integration with the SensitiveDataScanner service.
"""

import os
import tempfile
import shutil
import pytest
from datetime import datetime
from unittest.mock import Mock, patch

from src.modules.exfiltration.sensitive_data_scanner import SensitiveDataScannerModule
from src.core.interfaces.base_module import ExecutionContext, ModuleStatus
from src.core.interfaces.data_models import SecurityFinding, Severity, FindingType
from src.services.exfiltration.sensitive_data_scanner import ScanResult, SensitiveDataType


class TestSensitiveDataScannerModule:
    """Test cases for SensitiveDataScannerModule."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.module = SensitiveDataScannerModule()
        self.temp_dir = tempfile.mkdtemp()
        
    def teardown_method(self):
        """Clean up test fixtures."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def create_test_file(self, filename: str, content: str) -> str:
        """Create a test file with given content."""
        file_path = os.path.join(self.temp_dir, filename)
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        
        return file_path
    
    def test_module_initialization(self):
        """Test module initialization."""
        assert self.module.name == "sensitive_data_scanner"
        assert self.module.status == ModuleStatus.PENDING
        assert hasattr(self.module, 'scanner')
        assert hasattr(self.module, 'scan_results')
    
    def test_execute_with_valid_target(self):
        """Test module execution with valid target configuration."""
        # Create test files with sensitive data
        self.create_test_file("config.txt", "password=secret123\nemail=test@example.com")
        self.create_test_file("keys/private.key", "-----BEGIN RSA PRIVATE KEY-----\nMIIE...")
        
        # Create execution context
        context = ExecutionContext(
            exercise_id="test_exercise_123",
            target_config={
                "scan_paths": [self.temp_dir]
            },
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        # Execute module
        result = self.module.execute(context)
        
        # Verify results
        assert result.module_name == "sensitive_data_scanner"
        assert result.status == ModuleStatus.COMPLETED
        assert "scan_results" in result.data
        assert "security_findings" in result.data
        assert "total_files_scanned" in result.data
        assert result.data["total_files_scanned"] >= 2
        assert result.data["total_matches"] > 0 
   
    def test_execute_with_no_scan_paths(self):
        """Test module execution with no scan paths configured."""
        context = ExecutionContext(
            exercise_id="test_exercise_123",
            target_config={},  # No scan paths
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        # Execute module
        result = self.module.execute(context)
        
        # Should use default path (current directory)
        assert result.status == ModuleStatus.COMPLETED
        assert "scan_results" in result.data
    
    def test_execute_with_invalid_paths(self):
        """Test module execution with invalid scan paths."""
        context = ExecutionContext(
            exercise_id="test_exercise_123",
            target_config={
                "scan_paths": ["/non/existent/path", "/another/invalid/path"]
            },
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        # Execute module
        result = self.module.execute(context)
        
        # Should fail when no valid paths are found
        assert result.status == ModuleStatus.FAILED
        assert "No valid scan paths found" in result.errors[0]
    
    def test_validate_target_valid_path(self):
        """Test target validation with valid path."""
        # Create a test directory
        test_dir = os.path.join(self.temp_dir, "valid_target")
        os.makedirs(test_dir, exist_ok=True)
        
        is_valid = self.module.validate_target(test_dir)
        assert is_valid is True
    
    def test_validate_target_invalid_path(self):
        """Test target validation with invalid path."""
        invalid_path = "/non/existent/path"
        
        is_valid = self.module.validate_target(invalid_path)
        assert is_valid is False
    
    def test_cleanup(self):
        """Test module cleanup."""
        # Add some scan results
        self.module.scan_results = ["dummy_result1", "dummy_result2"]
        
        context = ExecutionContext(
            exercise_id="test_exercise_123",
            target_config={},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        # Perform cleanup
        self.module.cleanup(context)
        
        # Verify cleanup
        assert len(self.module.scan_results) == 0
    
    def test_get_scan_paths_from_config(self):
        """Test extracting scan paths from target configuration."""
        target_config = {
            "scan_paths": ["/path1", "/path2"],
            "file_system_paths": ["/path3", "/path4"]
        }
        
        paths = self.module._get_scan_paths(target_config)
        
        # Should include paths from both sources, but filter non-existent ones
        # Since these paths don't exist, should return empty list or default
        assert isinstance(paths, list)
    
    def test_convert_to_security_findings(self):
        """Test conversion of scan results to security findings."""
        # Create mock scan result with properly configured mock matches
        scan_result = Mock()
        scan_result.scan_id = "test_scan_123"
        
        # Create mock matches with required attributes
        cc_match1 = Mock()
        cc_match1.file_path = "/test/file1.txt"
        cc_match1.line_number = 1
        cc_match1.context = "Credit card: 4532015112830366"
        cc_match1.confidence = 0.9
        
        cc_match2 = Mock()
        cc_match2.file_path = "/test/file2.txt"
        cc_match2.line_number = 2
        cc_match2.context = "Card: 5555555555554444"
        cc_match2.confidence = 0.85
        
        pwd_match = Mock()
        pwd_match.file_path = "/test/config.txt"
        pwd_match.line_number = 5
        pwd_match.context = "password=secret123"
        pwd_match.confidence = 0.8
        
        scan_result.get_matches_by_type.return_value = {
            SensitiveDataType.CREDIT_CARD: [cc_match1, cc_match2],
            SensitiveDataType.PASSWORD: [pwd_match]
        }
        
        findings = self.module._convert_to_security_findings(scan_result, "exercise_123")
        
        assert len(findings) == 2  # One finding per data type
        assert all(isinstance(f, SecurityFinding) for f in findings)
        assert all(f.finding_type == FindingType.INFORMATION_DISCLOSURE for f in findings)
    
    def test_get_severity_for_data_type(self):
        """Test severity assignment for different data types."""
        # High risk types
        assert self.module._get_severity_for_data_type(SensitiveDataType.CREDIT_CARD) == Severity.HIGH
        assert self.module._get_severity_for_data_type(SensitiveDataType.PRIVATE_KEY) == Severity.HIGH
        assert self.module._get_severity_for_data_type(SensitiveDataType.API_KEY) == Severity.HIGH
        
        # Medium risk types
        assert self.module._get_severity_for_data_type(SensitiveDataType.PASSWORD) == Severity.MEDIUM
        assert self.module._get_severity_for_data_type(SensitiveDataType.PERSONAL_ID) == Severity.MEDIUM
        
        # Low risk types
        assert self.module._get_severity_for_data_type(SensitiveDataType.EMAIL) == Severity.LOW
        assert self.module._get_severity_for_data_type(SensitiveDataType.PHONE) == Severity.LOW
    
    def test_calculate_cvss_score(self):
        """Test CVSS score calculation."""
        # High value data types should have higher scores
        cc_score = self.module._calculate_cvss_score(SensitiveDataType.CREDIT_CARD, 5)
        email_score = self.module._calculate_cvss_score(SensitiveDataType.EMAIL, 5)
        
        assert cc_score > email_score
        
        # More matches should increase score
        few_matches_score = self.module._calculate_cvss_score(SensitiveDataType.PASSWORD, 5)
        many_matches_score = self.module._calculate_cvss_score(SensitiveDataType.PASSWORD, 150)
        
        assert many_matches_score > few_matches_score
        
        # Score should not exceed 10.0
        max_score = self.module._calculate_cvss_score(SensitiveDataType.PRIVATE_KEY, 1000)
        assert max_score <= 10.0
    
    def test_generate_finding_description(self):
        """Test security finding description generation."""
        # Create mock matches
        matches = [Mock() for _ in range(3)]
        for i, match in enumerate(matches):
            match.file_path = f"/test/file{i}.txt"
        
        description = self.module._generate_finding_description(SensitiveDataType.CREDIT_CARD, matches)
        
        assert "3 instances" in description
        assert "credit card" in description.lower()
        assert "financial fraud" in description.lower()
    
    def test_generate_exploit_proof(self):
        """Test exploit proof generation."""
        # Create mock matches
        matches = []
        for i in range(5):
            match = Mock()
            match.file_path = f"/test/file{i}.txt"
            match.line_number = i + 1
            match.context = f"Context for match {i}"
            match.confidence = 0.9
            matches.append(match)
        
        proof = self.module._generate_exploit_proof(matches)
        
        assert "Examples of sensitive data found" in proof
        assert "file0.txt" in proof  # Should show first few examples
        assert "file1.txt" in proof
        assert "file2.txt" in proof
        assert "and 2 more instances" in proof  # Should indicate more matches
    
    def test_generate_remediation(self):
        """Test remediation steps generation."""
        remediation = self.module._generate_remediation(SensitiveDataType.CREDIT_CARD)
        
        assert "Remove or encrypt sensitive data" in remediation
        assert "PCI DSS compliance" in remediation
        
        remediation = self.module._generate_remediation(SensitiveDataType.PRIVATE_KEY)
        
        assert "secure key management" in remediation
        assert "file permissions" in remediation
    
    def test_get_unique_data_types(self):
        """Test extraction of unique data types from scan results."""
        # Create mock scan results
        result1 = Mock()
        result1.get_matches_by_type.return_value = {
            SensitiveDataType.EMAIL: [Mock()],
            SensitiveDataType.PASSWORD: [Mock()]
        }
        
        result2 = Mock()
        result2.get_matches_by_type.return_value = {
            SensitiveDataType.EMAIL: [Mock()],  # Duplicate
            SensitiveDataType.CREDIT_CARD: [Mock()]  # New type
        }
        
        unique_types = self.module._get_unique_data_types([result1, result2])
        
        assert len(unique_types) == 3
        assert "email" in unique_types
        assert "password" in unique_types
        assert "credit_card" in unique_types
    
    def test_compile_statistics(self):
        """Test statistics compilation from multiple scan results."""
        # Create mock scan results with statistics
        result1 = Mock()
        result1.get_matches_by_type.return_value = {
            SensitiveDataType.EMAIL: [Mock(), Mock()],  # 2 matches
            SensitiveDataType.PASSWORD: [Mock()]  # 1 match
        }
        result1.scan_statistics = {
            'file_type_distribution': {'.txt': 2, '.conf': 1}
        }
        
        # Mock matches with confidence scores
        email_matches = [Mock(), Mock()]
        email_matches[0].confidence = 0.9
        email_matches[1].confidence = 0.8
        password_matches = [Mock()]
        password_matches[0].confidence = 0.7
        
        result1.get_matches_by_type.return_value = {
            SensitiveDataType.EMAIL: email_matches,
            SensitiveDataType.PASSWORD: password_matches
        }
        
        result2 = Mock()
        result2.get_matches_by_type.return_value = {
            SensitiveDataType.EMAIL: [Mock()]  # 1 more email match
        }
        result2.scan_statistics = {
            'file_type_distribution': {'.txt': 1, '.json': 1}
        }
        
        email_match2 = Mock()
        email_match2.confidence = 0.85
        result2.get_matches_by_type.return_value = {
            SensitiveDataType.EMAIL: [email_match2]
        }
        
        stats = self.module._compile_statistics([result1, result2])
        
        assert stats['matches_by_type']['email'] == 3  # 2 + 1
        assert stats['matches_by_type']['password'] == 1
        assert stats['file_type_distribution']['.txt'] == 3  # 2 + 1
        assert stats['total_scan_results'] == 2
        
        # Check average confidence calculation
        expected_avg = (0.9 + 0.8 + 0.7 + 0.85) / 4
        assert abs(stats['average_confidence'] - expected_avg) < 0.01
    
    @patch('src.modules.exfiltration.sensitive_data_scanner.SensitiveDataScanner')
    def test_execute_with_scanner_exception(self, mock_scanner_class):
        """Test module execution when scanner raises exception."""
        # Configure mock to raise exception
        mock_scanner = Mock()
        mock_scanner.scan_directory.side_effect = Exception("Scanner error")
        mock_scanner.validate_scan_target.return_value = (True, [])  # Valid target
        mock_scanner_class.return_value = mock_scanner
        
        # Create new module instance with mocked scanner
        module = SensitiveDataScannerModule()
        
        context = ExecutionContext(
            exercise_id="test_exercise_123",
            target_config={"scan_paths": [self.temp_dir]},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        result = module.execute(context)
        
        assert result.status == ModuleStatus.FAILED
        assert len(result.errors) > 0
        assert "Scanner error" in result.errors[0]
    
    def test_module_status_transitions(self):
        """Test module status transitions during execution."""
        # Initial status
        assert self.module.get_status() == ModuleStatus.PENDING
        
        # Create simple test case
        self.create_test_file("test.txt", "password=secret")
        
        context = ExecutionContext(
            exercise_id="test_exercise_123",
            target_config={"scan_paths": [self.temp_dir]},
            previous_results={},
            security_constraints={},
            timestamp=datetime.now()
        )
        
        # Execute and check status changes
        result = self.module.execute(context)
        
        # Should be completed after successful execution
        assert self.module.get_status() == ModuleStatus.COMPLETED
        assert result.status == ModuleStatus.COMPLETED