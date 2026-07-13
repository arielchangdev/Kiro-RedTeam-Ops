"""
Unit tests for ExfiltrationSimulator service.

Tests the safe data exfiltration simulation logic and detection mechanism testing.
"""

import pytest
import tempfile
import os
from datetime import datetime, timedelta
from unittest.mock import Mock, patch, MagicMock

from src.services.exfiltration.exfiltration_simulator import (
    ExfiltrationSimulator,
    ExfiltrationMethod,
    DetectionStatus,
    ExfiltrationAttempt,
    ExfiltrationResult
)


class TestExfiltrationSimulator:
    """Test cases for ExfiltrationSimulator service."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.simulator = ExfiltrationSimulator()
        self.test_data_info = [
            {
                'data_type': 'credit_card',
                'file_path': '/tmp/test_cc.txt',
                'estimated_size': 1024
            },
            {
                'data_type': 'password',
                'file_path': '/tmp/test_pwd.txt',
                'estimated_size': 512
            }
        ]
    
    def test_initialization(self):
        """Test ExfiltrationSimulator initialization."""
        simulator = ExfiltrationSimulator()
        
        assert simulator.logger is not None
        assert simulator._simulation_active is False
        assert simulator._detection_monitor is None
        assert simulator._temp_files == []
    
    def test_simulate_exfiltration_basic(self):
        """Test basic exfiltration simulation."""
        methods = [ExfiltrationMethod.HTTP_POST, ExfiltrationMethod.EMAIL_ATTACHMENT]
        
        with patch.object(self.simulator, '_simulate_method') as mock_simulate:
            # Mock successful attempts
            mock_attempt1 = ExfiltrationAttempt(
                attempt_id="test1",
                method=ExfiltrationMethod.HTTP_POST,
                target_data="credit_card from test_cc.txt",
                data_size=1024,
                start_time=datetime.now(),
                end_time=datetime.now(),
                success=True,
                detection_status=DetectionStatus.NOT_DETECTED
            )
            
            mock_attempt2 = ExfiltrationAttempt(
                attempt_id="test2",
                method=ExfiltrationMethod.EMAIL_ATTACHMENT,
                target_data="password from test_pwd.txt",
                data_size=512,
                start_time=datetime.now(),
                end_time=datetime.now(),
                success=True,
                detection_status=DetectionStatus.DETECTED,
                detection_mechanism="Email Security Gateway"
            )
            
            mock_simulate.side_effect = [mock_attempt1, mock_attempt2]
            
            result = self.simulator.simulate_exfiltration(
                sensitive_data_info=self.test_data_info,
                methods=methods,
                detection_timeout=5
            )
            
            assert result.simulation_id is not None
            assert len(result.attempts) == 2
            assert result.successful_attempts == 2
            assert result.detected_attempts == 1
            assert result.total_data_simulated == 1536
            assert "Email Security Gateway" in result.detection_mechanisms
    
    def test_simulate_exfiltration_empty_data(self):
        """Test exfiltration simulation with empty data."""
        result = self.simulator.simulate_exfiltration(
            sensitive_data_info=[],
            methods=[ExfiltrationMethod.HTTP_POST]
        )
        
        assert len(result.errors) > 0
        assert "No sensitive data information provided" in result.errors[0]
        assert len(result.attempts) == 0
    
    def test_simulate_exfiltration_default_methods(self):
        """Test exfiltration simulation with default methods."""
        with patch.object(self.simulator, '_simulate_method') as mock_simulate:
            mock_simulate.return_value = ExfiltrationAttempt(
                attempt_id="test",
                method=ExfiltrationMethod.HTTP_POST,
                target_data="test",
                data_size=1024,
                start_time=datetime.now(),
                end_time=datetime.now(),
                success=True
            )
            
            result = self.simulator.simulate_exfiltration(
                sensitive_data_info=self.test_data_info[:1]
            )
            
            # Should test all default methods
            assert len(result.attempts) == len(list(ExfiltrationMethod))
    
    def test_simulate_http_post(self):
        """Test HTTP POST exfiltration simulation."""
        data_info = {
            'data_type': 'api_key',
            'file_path': '/tmp/test.txt',
            'estimated_size': 256
        }
        
        success = self.simulator._simulate_http_post(data_info)
        
        assert success is True
        # Check that a temporary file was created
        assert len(self.simulator._temp_files) > 0
        
        # Verify temp file content
        temp_file = self.simulator._temp_files[0]
        assert os.path.exists(temp_file)
        
        with open(temp_file, 'r') as f:
            content = f.read()
            assert "POST /upload HTTP/1.1" in content
            assert "Host: attacker-server.com" in content
            assert "FAKE_API_KEY_DATA" in content
    
    def test_simulate_dns_tunneling(self):
        """Test DNS tunneling exfiltration simulation."""
        data_info = {
            'data_type': 'password',
            'file_path': '/tmp/passwords.txt',
            'estimated_size': 128
        }
        
        success = self.simulator._simulate_dns_tunneling(data_info)
        
        assert success is True
        assert len(self.simulator._temp_files) > 0
        
        # Verify temp file content
        temp_file = self.simulator._temp_files[0]
        with open(temp_file, 'r') as f:
            content = f.read()
            assert "DNS Query:" in content
            assert "attacker-domain.com" in content
    
    def test_simulate_ftp_upload(self):
        """Test FTP upload exfiltration simulation."""
        data_info = {
            'data_type': 'financial_data',
            'file_path': '/tmp/financial.csv',
            'estimated_size': 2048
        }
        
        success = self.simulator._simulate_ftp_upload(data_info)
        
        assert success is True
        assert len(self.simulator._temp_files) > 0
        
        # Verify temp file content
        temp_file = self.simulator._temp_files[0]
        with open(temp_file, 'r') as f:
            content = f.read()
            assert "FTP Session Log:" in content
            assert "ftp.attacker-server.com" in content
            assert "STOR sensitive_data_" in content
    
    def test_simulate_email_attachment(self):
        """Test email attachment exfiltration simulation."""
        data_info = {
            'data_type': 'personal_id',
            'file_path': '/tmp/ids.txt',
            'estimated_size': 512
        }
        
        success = self.simulator._simulate_email_attachment(data_info)
        
        assert success is True
        assert len(self.simulator._temp_files) > 0
        
        # Verify temp file content
        temp_file = self.simulator._temp_files[0]
        with open(temp_file, 'r') as f:
            content = f.read()
            assert "From: insider@company.com" in content
            assert "To: attacker@external.com" in content
            assert "Content-Type: multipart/mixed" in content
            assert "FAKE_PERSONAL_ID_DATA" in content
    
    def test_simulate_network_share(self):
        """Test network share exfiltration simulation."""
        data_info = {
            'data_type': 'database_connection',
            'file_path': '/tmp/db_config.ini',
            'estimated_size': 256
        }
        
        success = self.simulator._simulate_network_share(data_info)
        
        assert success is True
        assert len(self.simulator._temp_files) > 0
        
        # Verify temp file content
        temp_file = self.simulator._temp_files[0]
        with open(temp_file, 'r') as f:
            content = f.read()
            assert "SMB Copy Operation:" in content
            assert "\\\\attacker-server\\share\\" in content
            assert "Transfer completed" in content
    
    def test_simulate_usb_copy(self):
        """Test USB copy exfiltration simulation."""
        data_info = {
            'data_type': 'confidential_document',
            'file_path': '/tmp/secret.doc',
            'estimated_size': 4096
        }
        
        success = self.simulator._simulate_usb_copy(data_info)
        
        assert success is True
        assert len(self.simulator._temp_files) > 0
        
        # Verify temp file content
        temp_file = self.simulator._temp_files[0]
        with open(temp_file, 'r') as f:
            content = f.read()
            assert "USB Copy Operation:" in content
            assert "USB Mass Storage Device (E:)" in content
            assert "Copy completed" in content
    
    def test_simulate_cloud_upload(self):
        """Test cloud upload exfiltration simulation."""
        data_info = {
            'data_type': 'email',
            'file_path': '/tmp/contacts.csv',
            'estimated_size': 1024
        }
        
        success = self.simulator._simulate_cloud_upload(data_info)
        
        assert success is True
        assert len(self.simulator._temp_files) > 0
        
        # Verify temp file content
        temp_file = self.simulator._temp_files[0]
        with open(temp_file, 'r') as f:
            content = f.read()
            assert "Cloud Upload Session:" in content
            assert "Personal Dropbox Account" in content
            assert "api.dropboxapi.com" in content
    
    def test_simulate_steganography(self):
        """Test steganographic exfiltration simulation."""
        data_info = {
            'data_type': 'private_key',
            'file_path': '/tmp/private.key',
            'estimated_size': 2048
        }
        
        success = self.simulator._simulate_steganography(data_info)
        
        assert success is True
        assert len(self.simulator._temp_files) > 0
        
        # Verify temp file content
        temp_file = self.simulator._temp_files[0]
        with open(temp_file, 'r') as f:
            content = f.read()
            assert "Steganography Operation:" in content
            assert "company_logo.png" in content
            assert "LSB (Least Significant Bit)" in content
    
    def test_create_fake_data(self):
        """Test fake data creation."""
        # Test credit card data
        cc_data_info = {'data_type': 'credit_card', 'file_path': '/tmp/cc.txt'}
        fake_data = self.simulator._create_fake_data(cc_data_info)
        assert "FAKE_CREDIT_CARD_DATA" in fake_data
        assert "4111-1111-1111-1111" in fake_data
        
        # Test password data
        pwd_data_info = {'data_type': 'password', 'file_path': '/tmp/pwd.txt'}
        fake_data = self.simulator._create_fake_data(pwd_data_info)
        assert "FAKE_PASSWORD_DATA" in fake_data
        assert "password123" in fake_data
        
        # Test unknown data type
        unknown_data_info = {'data_type': 'unknown', 'file_path': '/tmp/unknown.txt'}
        fake_data = self.simulator._create_fake_data(unknown_data_info)
        assert "FAKE_SENSITIVE_DATA" in fake_data
        assert "UNKNOWN" in fake_data
    
    def test_create_fake_data_with_size_limit(self):
        """Test fake data creation with size limit."""
        data_info = {'data_type': 'api_key', 'file_path': '/tmp/api.txt'}
        fake_data = self.simulator._create_fake_data(data_info, max_size=50)
        
        assert len(fake_data) <= 50
        assert "FAKE_API_KEY_DATA" in fake_data
    
    def test_describe_data(self):
        """Test data description generation."""
        data_info = {
            'data_type': 'credit_card',
            'file_path': '/home/user/documents/financial_data.csv'
        }
        
        description = self.simulator._describe_data(data_info)
        assert description == "credit_card from financial_data.csv"
    
    @patch('random.random')
    def test_wait_for_detection_detected(self, mock_random):
        """Test detection monitoring when detection occurs."""
        # Mock random to trigger detection
        mock_random.return_value = 0.1  # Less than 0.3 detection chance
        
        attempt = ExfiltrationAttempt(
            attempt_id="test",
            method=ExfiltrationMethod.HTTP_POST,
            target_data="test data",
            data_size=1024,
            start_time=datetime.now()
        )
        
        with patch('time.sleep'):  # Speed up the test
            self.simulator._wait_for_detection(attempt, timeout=5)
        
        assert attempt.detection_status == DetectionStatus.DETECTED
        assert attempt.detection_time is not None
        assert attempt.detection_mechanism is not None
        assert attempt.response_time is not None
    
    @patch('random.random')
    def test_wait_for_detection_not_detected(self, mock_random):
        """Test detection monitoring when no detection occurs."""
        # Mock random to avoid detection
        mock_random.return_value = 0.8  # Greater than 0.3 detection chance
        
        attempt = ExfiltrationAttempt(
            attempt_id="test",
            method=ExfiltrationMethod.HTTP_POST,
            target_data="test data",
            data_size=1024,
            start_time=datetime.now()
        )
        
        self.simulator._wait_for_detection(attempt, timeout=1)
        
        assert attempt.detection_status == DetectionStatus.NOT_DETECTED
        assert attempt.detection_time is None
        assert attempt.detection_mechanism is None
        assert attempt.response_time is None
    
    def test_cleanup_temp_files(self):
        """Test temporary file cleanup."""
        # Create some temporary files
        temp_file1 = tempfile.NamedTemporaryFile(delete=False)
        temp_file2 = tempfile.NamedTemporaryFile(delete=False)
        temp_file1.close()
        temp_file2.close()
        
        self.simulator._temp_files = [temp_file1.name, temp_file2.name]
        
        # Verify files exist
        assert os.path.exists(temp_file1.name)
        assert os.path.exists(temp_file2.name)
        
        # Cleanup
        self.simulator._cleanup_temp_files()
        
        # Verify files are deleted
        assert not os.path.exists(temp_file1.name)
        assert not os.path.exists(temp_file2.name)
        assert len(self.simulator._temp_files) == 0
    
    def test_get_supported_methods(self):
        """Test getting supported exfiltration methods."""
        methods = self.simulator.get_supported_methods()
        
        assert isinstance(methods, list)
        assert len(methods) > 0
        assert "http_post" in methods
        assert "email_attachment" in methods
        assert "dns_tunneling" in methods
    
    def test_test_detection_capabilities(self):
        """Test detection capabilities testing."""
        methods = [ExfiltrationMethod.HTTP_POST, ExfiltrationMethod.EMAIL_ATTACHMENT]
        
        with patch.object(self.simulator, 'simulate_exfiltration') as mock_simulate:
            mock_result = ExfiltrationResult(
                simulation_id="test",
                start_time=datetime.now(),
                end_time=datetime.now()
            )
            mock_result.successful_attempts = 1
            mock_result.detected_attempts = 1
            mock_result.blocked_attempts = 0
            mock_result.detection_mechanisms = ["Network DLP"]
            mock_result.average_response_time = 5.2
            mock_result.attempts = [Mock(), Mock()]  # 2 attempts
            
            mock_simulate.return_value = mock_result
            
            result = self.simulator.test_detection_capabilities(methods)
            
            assert "detection_capabilities" in result
            assert "detailed_results" in result
            
            capabilities = result["detection_capabilities"]
            assert capabilities["total_methods_tested"] == 2
            assert capabilities["methods_detected"] == 1
            assert capabilities["methods_blocked"] == 0
            assert capabilities["detection_rate"] == 0.5
            assert capabilities["detection_mechanisms_found"] == ["Network DLP"]
            assert capabilities["average_response_time"] == 5.2


class TestExfiltrationAttempt:
    """Test cases for ExfiltrationAttempt data class."""
    
    def test_exfiltration_attempt_creation(self):
        """Test ExfiltrationAttempt creation."""
        start_time = datetime.now()
        
        attempt = ExfiltrationAttempt(
            attempt_id="test123",
            method=ExfiltrationMethod.HTTP_POST,
            target_data="credit_card from file.txt",
            data_size=1024,
            start_time=start_time
        )
        
        assert attempt.attempt_id == "test123"
        assert attempt.method == ExfiltrationMethod.HTTP_POST
        assert attempt.target_data == "credit_card from file.txt"
        assert attempt.data_size == 1024
        assert attempt.start_time == start_time
        assert attempt.end_time is None
        assert attempt.success is False
        assert attempt.detection_status == DetectionStatus.UNKNOWN
    
    def test_exfiltration_attempt_to_dict(self):
        """Test ExfiltrationAttempt serialization."""
        start_time = datetime.now()
        end_time = start_time + timedelta(seconds=5)
        detection_time = start_time + timedelta(seconds=3)
        
        attempt = ExfiltrationAttempt(
            attempt_id="test123",
            method=ExfiltrationMethod.EMAIL_ATTACHMENT,
            target_data="password from config.ini",
            data_size=512,
            start_time=start_time,
            end_time=end_time,
            success=True,
            detection_status=DetectionStatus.DETECTED,
            detection_time=detection_time,
            detection_mechanism="Email Security Gateway",
            response_time=3.0
        )
        
        data = attempt.to_dict()
        
        assert data["attempt_id"] == "test123"
        assert data["method"] == "email_attachment"
        assert data["target_data"] == "password from config.ini"
        assert data["data_size"] == 512
        assert data["start_time"] == start_time.isoformat()
        assert data["end_time"] == end_time.isoformat()
        assert data["success"] is True
        assert data["detection_status"] == "detected"
        assert data["detection_time"] == detection_time.isoformat()
        assert data["detection_mechanism"] == "Email Security Gateway"
        assert data["response_time"] == 3.0


class TestExfiltrationResult:
    """Test cases for ExfiltrationResult data class."""
    
    def test_exfiltration_result_creation(self):
        """Test ExfiltrationResult creation."""
        start_time = datetime.now()
        
        result = ExfiltrationResult(
            simulation_id="sim123",
            start_time=start_time
        )
        
        assert result.simulation_id == "sim123"
        assert result.start_time == start_time
        assert result.end_time is None
        assert len(result.attempts) == 0
        assert result.total_data_simulated == 0
        assert result.successful_attempts == 0
        assert result.detected_attempts == 0
        assert result.blocked_attempts == 0
    
    def test_add_attempt(self):
        """Test adding attempts to result."""
        result = ExfiltrationResult(
            simulation_id="sim123",
            start_time=datetime.now()
        )
        
        # Add successful attempt
        attempt1 = ExfiltrationAttempt(
            attempt_id="test1",
            method=ExfiltrationMethod.HTTP_POST,
            target_data="test data 1",
            data_size=1024,
            start_time=datetime.now(),
            success=True,
            detection_status=DetectionStatus.NOT_DETECTED
        )
        
        result.add_attempt(attempt1)
        
        assert len(result.attempts) == 1
        assert result.total_data_simulated == 1024
        assert result.successful_attempts == 1
        assert result.detected_attempts == 0
        
        # Add detected attempt
        attempt2 = ExfiltrationAttempt(
            attempt_id="test2",
            method=ExfiltrationMethod.EMAIL_ATTACHMENT,
            target_data="test data 2",
            data_size=512,
            start_time=datetime.now(),
            success=True,
            detection_status=DetectionStatus.DETECTED,
            detection_mechanism="Email DLP"
        )
        
        result.add_attempt(attempt2)
        
        assert len(result.attempts) == 2
        assert result.total_data_simulated == 1536
        assert result.successful_attempts == 2
        assert result.detected_attempts == 1
        assert "Email DLP" in result.detection_mechanisms
    
    def test_calculate_statistics(self):
        """Test statistics calculation."""
        result = ExfiltrationResult(
            simulation_id="sim123",
            start_time=datetime.now()
        )
        
        # Add attempts with response times
        attempt1 = ExfiltrationAttempt(
            attempt_id="test1",
            method=ExfiltrationMethod.HTTP_POST,
            target_data="test data 1",
            data_size=1024,
            start_time=datetime.now(),
            response_time=5.0
        )
        
        attempt2 = ExfiltrationAttempt(
            attempt_id="test2",
            method=ExfiltrationMethod.EMAIL_ATTACHMENT,
            target_data="test data 2",
            data_size=512,
            start_time=datetime.now(),
            response_time=3.0
        )
        
        result.add_attempt(attempt1)
        result.add_attempt(attempt2)
        result.calculate_statistics()
        
        assert result.average_response_time == 4.0
    
    def test_get_summary(self):
        """Test result summary generation."""
        start_time = datetime.now()
        end_time = start_time + timedelta(seconds=30)
        
        result = ExfiltrationResult(
            simulation_id="sim123",
            start_time=start_time,
            end_time=end_time
        )
        
        # Add some attempts
        attempt1 = ExfiltrationAttempt(
            attempt_id="test1",
            method=ExfiltrationMethod.HTTP_POST,
            target_data="test data 1",
            data_size=1024,
            start_time=start_time,
            success=True,
            detection_status=DetectionStatus.DETECTED,
            detection_mechanism="Network DLP"
        )
        
        result.add_attempt(attempt1)
        result.calculate_statistics()
        
        summary = result.get_summary()
        
        assert summary["simulation_id"] == "sim123"
        assert summary["duration_seconds"] == 30.0
        assert summary["total_attempts"] == 1
        assert summary["successful_attempts"] == 1
        assert summary["detected_attempts"] == 1
        assert summary["detection_rate"] == 1.0
        assert summary["total_data_simulated_mb"] == 1024 / (1024 * 1024)
        assert "Network DLP" in summary["detection_mechanisms"]


if __name__ == "__main__":
    pytest.main([__file__])