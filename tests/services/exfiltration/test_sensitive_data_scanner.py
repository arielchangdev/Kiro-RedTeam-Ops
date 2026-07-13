"""
Unit tests for SensitiveDataScanner service.

Tests the file system scanning and content analysis functionality
for identifying sensitive data and confidential files.
"""

import os
import tempfile
import shutil
import pytest
from datetime import datetime
from pathlib import Path

from src.services.exfiltration.sensitive_data_scanner import (
    SensitiveDataScanner, 
    SensitiveDataType, 
    SensitiveDataMatch,
    ScanResult
)


class TestSensitiveDataScanner:
    """Test cases for SensitiveDataScanner service."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.scanner = SensitiveDataScanner()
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
    
    def test_scanner_initialization(self):
        """Test scanner initialization."""
        assert self.scanner is not None
        assert hasattr(self.scanner, '_patterns')
        assert hasattr(self.scanner, '_file_extensions')
        
        # Check that patterns are loaded
        assert len(self.scanner._patterns) > 0
        assert SensitiveDataType.CREDIT_CARD in self.scanner._patterns
        assert SensitiveDataType.EMAIL in self.scanner._patterns
    
    def test_credit_card_detection(self):
        """Test credit card number detection."""
        test_content = """
        Customer payment info:
        Visa: 4532015112830366
        MasterCard: 5555555555554444
        American Express: 378282246310005
        Invalid: 1234567890123456
        """
        
        file_path = self.create_test_file("payment.txt", test_content)
        result = self.scanner.scan_file(file_path)
        
        assert result.total_matches >= 3  # Should find at least 3 valid credit cards
        
        # Check for credit card matches
        cc_matches = [m for m in result.matches if m.data_type == SensitiveDataType.CREDIT_CARD]
        assert len(cc_matches) >= 3
        
        # Verify specific card numbers are found
        found_numbers = [m.matched_text for m in cc_matches]
        assert "4532015112830366" in found_numbers
        assert "5555555555554444" in found_numbers
        assert "378282246310005" in found_numbers
    
    def test_email_detection(self):
        """Test email address detection."""
        test_content = """
        Contact information:
        Email: john.doe@example.com
        Support: support@company.org
        Invalid: not-an-email
        Another: user.name+tag@domain.co.uk
        """
        
        file_path = self.create_test_file("contacts.txt", test_content)
        result = self.scanner.scan_file(file_path)
        
        email_matches = [m for m in result.matches if m.data_type == SensitiveDataType.EMAIL]
        assert len(email_matches) >= 3
        
        found_emails = [m.matched_text for m in email_matches]
        assert "john.doe@example.com" in found_emails
        assert "support@company.org" in found_emails
        assert "user.name+tag@domain.co.uk" in found_emails
    
    def test_password_detection(self):
        """Test password detection in configuration files."""
        test_content = """
        # Database configuration
        db_host=localhost
        db_user=admin
        password=secret123
        api_key=abc123def456ghi789
        
        # Another format
        PASSWORD: "MySecretPass"
        pwd = hidden_password
        """
        
        file_path = self.create_test_file("config.ini", test_content)
        result = self.scanner.scan_file(file_path)
        
        password_matches = [m for m in result.matches if m.data_type == SensitiveDataType.PASSWORD]
        assert len(password_matches) >= 2
        
        api_key_matches = [m for m in result.matches if m.data_type == SensitiveDataType.API_KEY]
        assert len(api_key_matches) >= 1
    
    def test_private_key_detection(self):
        """Test private key detection."""
        test_content = """
        -----BEGIN RSA PRIVATE KEY-----
        MIIEpAIBAAKCAQEA4f5wg5l2hKsTeNem/V41fGnJm6gOdrj8ym3rFkEjWT2btNiisUckms0
        -----END RSA PRIVATE KEY-----
        
        -----BEGIN OPENSSH PRIVATE KEY-----
        b3BlbnNzaC1rZXktdjEAAAAABG5vbmUAAAAEbm9uZQAAAAAAAAABAAAAFwAAAAdzc2gtcn
        -----END OPENSSH PRIVATE KEY-----
        """
        
        file_path = self.create_test_file("private.key", test_content)
        result = self.scanner.scan_file(file_path)
        
        key_matches = [m for m in result.matches if m.data_type == SensitiveDataType.PRIVATE_KEY]
        assert len(key_matches) >= 2
    
    def test_phone_number_detection(self):
        """Test phone number detection."""
        test_content = """
        Contact numbers:
        Office: (555) 123-4567
        Mobile: 555-987-6543
        International: +1-555-123-4567
        Formatted: 555.123.4567
        """
        
        file_path = self.create_test_file("phones.txt", test_content)
        result = self.scanner.scan_file(file_path)
        
        phone_matches = [m for m in result.matches if m.data_type == SensitiveDataType.PHONE]
        assert len(phone_matches) >= 3
    
    def test_database_connection_detection(self):
        """Test database connection string detection."""
        test_content = """
        # Database connections
        mongodb://user:pass@localhost:27017/mydb
        mysql://admin:secret@db.example.com:3306/production
        postgresql://user:password@postgres.local/app_db
        jdbc:mysql://localhost:3306/database?user=root&password=secret
        """
        
        file_path = self.create_test_file("db_config.py", test_content)
        result = self.scanner.scan_file(file_path)
        
        db_matches = [m for m in result.matches if m.data_type == SensitiveDataType.DATABASE_CONNECTION]
        assert len(db_matches) >= 4
    
    def test_directory_scanning(self):
        """Test scanning entire directory structure."""
        # Create multiple files with sensitive data
        self.create_test_file("config/database.conf", "password=secret123")
        self.create_test_file("config/api.json", '{"api_key": "abc123def456"}')
        self.create_test_file("data/customers.csv", "john.doe@example.com,4532015112830366")
        self.create_test_file("keys/server.key", "-----BEGIN RSA PRIVATE KEY-----\nMIIE...")
        
        result = self.scanner.scan_directory(self.temp_dir)
        
        assert result.files_scanned >= 4
        assert result.total_matches >= 4
        assert result.files_with_sensitive_data >= 4
        
        # Check that different data types were found
        matches_by_type = result.get_matches_by_type()
        assert len(matches_by_type) >= 3  # Should find at least 3 different types
    
    def test_file_extension_confidence(self):
        """Test that file extensions affect confidence scores."""
        # Same content in different file types
        content = "password=secret123"
        
        txt_file = self.create_test_file("test.txt", content)
        env_file = self.create_test_file("test.env", content)
        
        txt_result = self.scanner.scan_file(txt_file)
        env_result = self.scanner.scan_file(env_file)
        
        # .env files should have higher confidence than .txt files
        txt_confidence = txt_result.matches[0].confidence if txt_result.matches else 0
        env_confidence = env_result.matches[0].confidence if env_result.matches else 0
        
        assert env_confidence > txt_confidence
    
    def test_binary_file_handling(self):
        """Test handling of binary files."""
        # Create a binary file
        binary_path = os.path.join(self.temp_dir, "test.bin")
        with open(binary_path, 'wb') as f:
            f.write(b'\x00\x01\x02\x03\x04\x05')
        
        result = self.scanner.scan_file(binary_path)
        
        # Should handle binary files gracefully
        assert result.files_scanned == 1
        assert len(result.errors) == 0  # Should not error on binary files
    
    def test_large_file_handling(self):
        """Test handling of large files."""
        # Create a file that exceeds the size limit
        large_content = "password=secret\n" * 10000  # Large but not huge
        file_path = self.create_test_file("large.txt", large_content)
        
        result = self.scanner.scan_file(file_path)
        
        # Should handle large files
        assert result.files_scanned == 1
        # Should find multiple password matches
        password_matches = [m for m in result.matches if m.data_type == SensitiveDataType.PASSWORD]
        assert len(password_matches) > 0
    
    def test_scan_result_statistics(self):
        """Test scan result statistics calculation."""
        # Create files with various sensitive data
        self.create_test_file("file1.txt", "email: test@example.com\npassword=secret")
        self.create_test_file("file2.conf", "api_key=abc123def456ghi789")
        
        result = self.scanner.scan_directory(self.temp_dir)
        
        # Check statistics
        stats = result.scan_statistics
        assert 'matches_by_type' in stats
        assert 'confidence_distribution' in stats
        assert 'file_type_distribution' in stats
        assert 'average_confidence' in stats
        
        # Check summary
        summary = result.get_summary()
        assert summary['files_scanned'] >= 2
        assert summary['total_matches'] >= 3
        assert 'matches_by_type' in summary
    
    def test_target_validation(self):
        """Test target path validation."""
        # Valid directory
        is_valid, errors = self.scanner.validate_scan_target(self.temp_dir)
        assert is_valid
        assert len(errors) == 0
        
        # Non-existent path
        is_valid, errors = self.scanner.validate_scan_target("/non/existent/path")
        assert not is_valid
        assert len(errors) > 0
        
        # Empty path
        is_valid, errors = self.scanner.validate_scan_target("")
        assert not is_valid
        assert len(errors) > 0
    
    def test_context_extraction(self):
        """Test that context is properly extracted around matches."""
        test_content = "This is some text before password=secret123 and some text after"
        file_path = self.create_test_file("context.txt", test_content)
        
        result = self.scanner.scan_file(file_path)
        
        assert len(result.matches) > 0
        match = result.matches[0]
        
        # Context should include surrounding text
        assert "before" in match.context
        assert "after" in match.context
        assert "password=secret123" in match.context
    
    def test_confidence_scoring(self):
        """Test confidence scoring system."""
        # High confidence match (private key in .key file)
        key_content = "-----BEGIN RSA PRIVATE KEY-----\nMIIE..."
        key_file = self.create_test_file("server.key", key_content)
        
        # Lower confidence match (password in .txt file)
        txt_content = "password=secret"
        txt_file = self.create_test_file("notes.txt", txt_content)
        
        key_result = self.scanner.scan_file(key_file)
        txt_result = self.scanner.scan_file(txt_file)
        
        # Key file should have higher confidence
        if key_result.matches and txt_result.matches:
            key_confidence = key_result.matches[0].confidence
            txt_confidence = txt_result.matches[0].confidence
            assert key_confidence > txt_confidence
    
    def test_supported_data_types(self):
        """Test getting supported data types."""
        supported_types = self.scanner.get_supported_data_types()
        
        assert isinstance(supported_types, list)
        assert len(supported_types) > 0
        assert 'credit_card' in supported_types
        assert 'email' in supported_types
        assert 'password' in supported_types
    
    def test_scan_depth_limit(self):
        """Test directory scanning depth limit."""
        # Create nested directory structure
        deep_path = os.path.join(self.temp_dir, "level1", "level2", "level3", "level4")
        os.makedirs(deep_path, exist_ok=True)
        
        # Create file at deep level
        deep_file = os.path.join(deep_path, "deep.txt")
        with open(deep_file, 'w') as f:
            f.write("password=deep_secret")
        
        # Scan with limited depth
        result = self.scanner.scan_directory(self.temp_dir, max_depth=2)
        
        # Should not find the deep file
        deep_matches = [m for m in result.matches if "level4" in m.file_path]
        assert len(deep_matches) == 0
    
    def test_error_handling(self):
        """Test error handling during scanning."""
        # Create a file and then remove read permissions (if possible)
        test_file = self.create_test_file("test.txt", "password=secret")
        
        try:
            # Try to remove read permissions (may not work on all systems)
            os.chmod(test_file, 0o000)
            
            result = self.scanner.scan_file(test_file)
            
            # Should handle permission errors gracefully
            assert isinstance(result, ScanResult)
            
        except (OSError, PermissionError):
            # Permission changes may not be supported on all systems
            pass
        finally:
            # Restore permissions for cleanup
            try:
                os.chmod(test_file, 0o644)
            except (OSError, PermissionError):
                pass
    
    def test_match_serialization(self):
        """Test SensitiveDataMatch serialization."""
        test_content = "email: test@example.com"
        file_path = self.create_test_file("test.txt", test_content)
        
        result = self.scanner.scan_file(file_path)
        
        assert len(result.matches) > 0
        match = result.matches[0]
        
        # Test serialization to dict
        match_dict = match.to_dict()
        
        assert isinstance(match_dict, dict)
        assert 'data_type' in match_dict
        assert 'file_path' in match_dict
        assert 'matched_text' in match_dict
        assert 'confidence' in match_dict
        
        # Check that sensitive data is truncated in serialization
        if len(match.matched_text) > 50:
            assert match_dict['matched_text'].endswith('...')


class TestSensitiveDataMatch:
    """Test cases for SensitiveDataMatch class."""
    
    def test_match_creation(self):
        """Test creating a SensitiveDataMatch."""
        match = SensitiveDataMatch(
            data_type=SensitiveDataType.EMAIL,
            file_path="/test/file.txt",
            line_number=1,
            column_start=0,
            column_end=20,
            matched_text="test@example.com",
            confidence=0.9,
            context="Contact: test@example.com for support",
            file_size=1024,
            file_modified=datetime.now()
        )
        
        assert match.data_type == SensitiveDataType.EMAIL
        assert match.file_path == "/test/file.txt"
        assert match.matched_text == "test@example.com"
        assert match.confidence == 0.9
    
    def test_match_serialization(self):
        """Test match serialization to dictionary."""
        match = SensitiveDataMatch(
            data_type=SensitiveDataType.CREDIT_CARD,
            file_path="/test/payment.txt",
            line_number=5,
            column_start=10,
            column_end=26,
            matched_text="4532015112830366",
            confidence=0.95,
            context="Card number: 4532015112830366 expires",
            file_size=2048,
            file_modified=datetime.now()
        )
        
        match_dict = match.to_dict()
        
        assert match_dict['data_type'] == 'credit_card'
        assert match_dict['file_path'] == '/test/payment.txt'
        assert match_dict['line_number'] == 5
        assert match_dict['confidence'] == 0.95
        assert 'file_modified' in match_dict


class TestScanResult:
    """Test cases for ScanResult class."""
    
    def test_scan_result_creation(self):
        """Test creating a ScanResult."""
        result = ScanResult(
            scan_id="test123",
            target_path="/test/path",
            start_time=datetime.now()
        )
        
        assert result.scan_id == "test123"
        assert result.target_path == "/test/path"
        assert result.files_scanned == 0
        assert result.total_matches == 0
        assert len(result.matches) == 0
    
    def test_add_match(self):
        """Test adding matches to scan result."""
        result = ScanResult(
            scan_id="test123",
            target_path="/test/path",
            start_time=datetime.now()
        )
        
        match = SensitiveDataMatch(
            data_type=SensitiveDataType.EMAIL,
            file_path="/test/file.txt",
            line_number=1,
            column_start=0,
            column_end=20,
            matched_text="test@example.com",
            confidence=0.9,
            context="Email: test@example.com",
            file_size=1024,
            file_modified=datetime.now()
        )
        
        result.add_match(match)
        
        assert result.total_matches == 1
        assert len(result.matches) == 1
        assert result.matches[0] == match
    
    def test_matches_by_type(self):
        """Test grouping matches by type."""
        result = ScanResult(
            scan_id="test123",
            target_path="/test/path",
            start_time=datetime.now()
        )
        
        # Add different types of matches
        email_match = SensitiveDataMatch(
            data_type=SensitiveDataType.EMAIL,
            file_path="/test/file1.txt",
            line_number=1,
            column_start=0,
            column_end=20,
            matched_text="test@example.com",
            confidence=0.9,
            context="Email: test@example.com",
            file_size=1024,
            file_modified=datetime.now()
        )
        
        password_match = SensitiveDataMatch(
            data_type=SensitiveDataType.PASSWORD,
            file_path="/test/file2.txt",
            line_number=1,
            column_start=0,
            column_end=15,
            matched_text="password=secret",
            confidence=0.8,
            context="Config: password=secret",
            file_size=512,
            file_modified=datetime.now()
        )
        
        result.add_match(email_match)
        result.add_match(password_match)
        
        matches_by_type = result.get_matches_by_type()
        
        assert SensitiveDataType.EMAIL in matches_by_type
        assert SensitiveDataType.PASSWORD in matches_by_type
        assert len(matches_by_type[SensitiveDataType.EMAIL]) == 1
        assert len(matches_by_type[SensitiveDataType.PASSWORD]) == 1
    
    def test_summary_generation(self):
        """Test scan result summary generation."""
        result = ScanResult(
            scan_id="test123",
            target_path="/test/path",
            start_time=datetime.now(),
            end_time=datetime.now()
        )
        
        result.files_scanned = 10
        result.files_with_sensitive_data = 3
        
        # Add some matches
        for i in range(5):
            match = SensitiveDataMatch(
                data_type=SensitiveDataType.EMAIL,
                file_path=f"/test/file{i}.txt",
                line_number=1,
                column_start=0,
                column_end=20,
                matched_text=f"test{i}@example.com",
                confidence=0.9,
                context=f"Email: test{i}@example.com",
                file_size=1024,
                file_modified=datetime.now()
            )
            result.add_match(match)
        
        summary = result.get_summary()
        
        assert summary['scan_id'] == 'test123'
        assert summary['files_scanned'] == 10
        assert summary['files_with_sensitive_data'] == 3
        assert summary['total_matches'] == 5
        assert 'matches_by_type' in summary
        assert summary['matches_by_type']['email'] == 5