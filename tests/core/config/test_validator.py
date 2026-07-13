"""
Unit tests for configuration validation system.
"""
import pytest
import tempfile
import yaml
import os
from pathlib import Path
from unittest.mock import patch, mock_open, MagicMock
from contextlib import contextmanager

from src.core.config.validator import (
    ConfigValidator, PrometheusConfigValidator, DockerComposeValidator,
    EnvironmentValidator, ValidationResult, ValidationIssue, ValidationSeverity
)


@contextmanager
def temp_yaml_file(content):
    """Context manager for creating temporary YAML files that handles Windows cleanup issues."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yml', delete=False) as f:
        if isinstance(content, dict):
            yaml.dump(content, f)
        else:
            f.write(content)
        f.flush()
        temp_name = f.name
    
    try:
        yield temp_name
    finally:
        try:
            os.unlink(temp_name)
        except (OSError, PermissionError):
            pass  # Ignore cleanup errors on Windows


class TestValidationIssue:
    """Test ValidationIssue class."""
    
    def test_validation_issue_creation(self):
        """Test creating a validation issue."""
        issue = ValidationIssue(
            severity=ValidationSeverity.ERROR,
            component="test",
            message="Test error",
            location="test.yml",
            suggestion="Fix the error",
            auto_fixable=True
        )
        
        assert issue.severity == ValidationSeverity.ERROR
        assert issue.component == "test"
        assert issue.message == "Test error"
        assert issue.location == "test.yml"
        assert issue.suggestion == "Fix the error"
        assert issue.auto_fixable is True


class TestValidationResult:
    """Test ValidationResult class."""
    
    def test_validation_result_creation(self):
        """Test creating a validation result."""
        result = ValidationResult(is_valid=True)
        
        assert result.is_valid is True
        assert len(result.issues) == 0
        assert len(result.warnings) == 0
        assert len(result.errors) == 0
    
    def test_add_error_issue(self):
        """Test adding an error issue."""
        result = ValidationResult(is_valid=True)
        
        issue = ValidationIssue(
            severity=ValidationSeverity.ERROR,
            component="test",
            message="Test error"
        )
        
        result.add_issue(issue)
        
        assert result.is_valid is False
        assert len(result.issues) == 1
        assert len(result.errors) == 1
        assert len(result.warnings) == 0
    
    def test_add_warning_issue(self):
        """Test adding a warning issue."""
        result = ValidationResult(is_valid=True)
        
        issue = ValidationIssue(
            severity=ValidationSeverity.WARNING,
            component="test",
            message="Test warning"
        )
        
        result.add_issue(issue)
        
        assert result.is_valid is True
        assert len(result.issues) == 1
        assert len(result.errors) == 0
        assert len(result.warnings) == 1


class TestPrometheusConfigValidator:
    """Test PrometheusConfigValidator class."""
    
    def test_missing_config_file(self):
        """Test validation with missing config file."""
        validator = PrometheusConfigValidator("nonexistent.yml")
        result = validator.validate()
        
        assert result.is_valid is False
        assert len(result.errors) > 0
        assert any("not found" in issue.message for issue in result.errors)
    
    def test_invalid_yaml_syntax(self):
        """Test validation with invalid YAML syntax."""
        invalid_yaml = """
        global:
          scrape_interval: 15s
        scrape_configs:
          - job_name: test
            static_configs
              - targets: ['localhost:9090']
        """
        
        with temp_yaml_file(invalid_yaml) as temp_name:
            validator = PrometheusConfigValidator(temp_name)
            result = validator.validate()
            
            assert result.is_valid is False
            assert any("Invalid YAML syntax" in issue.message for issue in result.errors)
    
    def test_valid_prometheus_config(self):
        """Test validation with valid Prometheus config."""
        valid_config = {
            'global': {
                'scrape_interval': '15s',
                'evaluation_interval': '15s'
            },
            'scrape_configs': [
                {
                    'job_name': 'prometheus',
                    'static_configs': [
                        {'targets': ['localhost:9090']}
                    ]
                }
            ]
        }
        
        with temp_yaml_file(valid_config) as temp_name:
            validator = PrometheusConfigValidator(temp_name)
            result = validator.validate()
            
            # Should have minimal issues (maybe warnings about unreachable targets)
            assert len(result.errors) == 0
    
    def test_invalid_scrape_interval(self):
        """Test validation with invalid scrape interval."""
        invalid_config = {
            'global': {
                'scrape_interval': 'invalid',
                'evaluation_interval': '15s'
            },
            'scrape_configs': [
                {
                    'job_name': 'test',
                    'static_configs': [{'targets': ['localhost:9090']}]
                }
            ]
        }
        
        with temp_yaml_file(invalid_config) as temp_name:
            validator = PrometheusConfigValidator(temp_name)
            result = validator.validate()
            
            assert result.is_valid is False
            assert any("Invalid scrape_interval" in issue.message for issue in result.errors)
    
    def test_duplicate_job_names(self):
        """Test validation with duplicate job names."""
        config_with_duplicates = {
            'global': {
                'scrape_interval': '15s'
            },
            'scrape_configs': [
                {
                    'job_name': 'duplicate',
                    'static_configs': [{'targets': ['localhost:9090']}]
                },
                {
                    'job_name': 'duplicate',
                    'static_configs': [{'targets': ['localhost:9091']}]
                }
            ]
        }
        
        with temp_yaml_file(config_with_duplicates) as temp_name:
            validator = PrometheusConfigValidator(temp_name)
            result = validator.validate()
            
            assert result.is_valid is False
            assert any("Duplicate job_name" in issue.message for issue in result.errors)
    
    @patch('socket.socket')
    def test_target_reachability_check(self, mock_socket):
        """Test target reachability checking."""
        # Mock socket to simulate unreachable target
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 1  # Connection failed
        mock_socket.return_value = mock_sock
        
        config = {
            'global': {'scrape_interval': '15s'},
            'scrape_configs': [
                {
                    'job_name': 'test',
                    'static_configs': [{'targets': ['unreachable:9090']}]
                }
            ]
        }
        
        with temp_yaml_file(config) as temp_name:
            validator = PrometheusConfigValidator(temp_name)
            result = validator.validate()
            
            assert any("Target unreachable" in issue.message for issue in result.warnings)


class TestDockerComposeValidator:
    """Test DockerComposeValidator class."""
    
    def test_missing_config_file(self):
        """Test validation with missing Docker Compose file."""
        validator = DockerComposeValidator("nonexistent.yml")
        result = validator.validate()
        
        assert result.is_valid is False
        assert len(result.errors) > 0
        assert any("not found" in issue.message for issue in result.errors)
    
    def test_valid_docker_compose_config(self):
        """Test validation with valid Docker Compose config."""
        valid_config = {
            'version': '3.8',
            'services': {
                'web': {
                    'image': 'nginx:latest',
                    'ports': ['80:80']
                },
                'db': {
                    'image': 'postgres:13',
                    'environment': ['POSTGRES_DB=test']
                }
            }
        }
        
        with temp_yaml_file(valid_config) as temp_name:
            validator = DockerComposeValidator(temp_name)
            result = validator.validate()
            
            # Should have minimal issues
            assert len(result.errors) == 0
    
    def test_missing_image_and_build(self):
        """Test validation with service missing image and build."""
        invalid_config = {
            'services': {
                'web': {
                    'ports': ['80:80']
                }
            }
        }
        
        with temp_yaml_file(invalid_config) as temp_name:
            validator = DockerComposeValidator(temp_name)
            result = validator.validate()
            
            assert result.is_valid is False
            assert any("missing 'image' or 'build'" in issue.message for issue in result.errors)
    
    def test_port_conflicts(self):
        """Test validation with port conflicts."""
        config_with_conflicts = {
            'services': {
                'web1': {
                    'image': 'nginx:latest',
                    'ports': ['80:80']
                },
                'web2': {
                    'image': 'nginx:latest',
                    'ports': ['80:8080']
                }
            }
        }
        
        with temp_yaml_file(config_with_conflicts) as temp_name:
            validator = DockerComposeValidator(temp_name)
            result = validator.validate()
            
            assert result.is_valid is False
            assert any("Port conflict" in issue.message for issue in result.errors)
    
    def test_undefined_network_reference(self):
        """Test validation with undefined network reference."""
        config_with_undefined_network = {
            'services': {
                'web': {
                    'image': 'nginx:latest',
                    'networks': ['undefined_network']
                }
            }
        }
        
        with temp_yaml_file(config_with_undefined_network) as temp_name:
            validator = DockerComposeValidator(temp_name)
            result = validator.validate()
            
            assert result.is_valid is False
            assert any("references undefined network" in issue.message for issue in result.errors)


class TestEnvironmentValidator:
    """Test EnvironmentValidator class."""
    
    @patch.dict(os.environ, {}, clear=True)
    def test_missing_required_env_vars(self):
        """Test validation with missing required environment variables."""
        validator = EnvironmentValidator()
        result = validator.validate()
        
        assert result.is_valid is False
        assert any("SECRET_KEY" in issue.message for issue in result.errors)
        assert any("MONGODB_URL" in issue.message for issue in result.errors)
    
    @patch.dict(os.environ, {'SECRET_KEY': 'short', 'MONGODB_URL': 'mongodb://localhost'})
    def test_weak_secret_key(self):
        """Test validation with weak secret key."""
        validator = EnvironmentValidator()
        result = validator.validate()
        
        assert any("SECRET_KEY is too short" in issue.message for issue in result.warnings)
    
    @patch('socket.socket')
    def test_port_conflict_detection(self, mock_socket):
        """Test port conflict detection."""
        # Mock socket to simulate port in use
        mock_sock = MagicMock()
        mock_sock.connect_ex.return_value = 0  # Connection successful (port in use)
        mock_socket.return_value = mock_sock
        
        validator = EnvironmentValidator()
        result = validator.validate()
        
        # Should detect port conflicts
        assert any("Port" in issue.message and "already in use" in issue.message 
                  for issue in result.warnings)
    
    @patch('os.path.exists')
    @patch('os.access')
    def test_file_permissions_check(self, mock_access, mock_exists):
        """Test file permissions checking."""
        # Mock directory exists but no permissions
        mock_exists.return_value = True
        mock_access.return_value = False
        
        validator = EnvironmentValidator()
        result = validator.validate()
        
        assert any("Insufficient permissions" in issue.message for issue in result.errors)


class TestConfigValidator:
    """Test main ConfigValidator class."""
    
    def test_validate_all_components(self):
        """Test validating all configuration components."""
        validator = ConfigValidator()
        
        # Mock the individual validators to avoid file system dependencies
        with patch.object(validator.prometheus_validator, 'validate') as mock_prom, \
             patch.object(validator.docker_compose_validator, 'validate') as mock_docker, \
             patch.object(validator.environment_validator, 'validate') as mock_env:
            
            # Setup mock returns
            mock_prom.return_value = ValidationResult(is_valid=True)
            mock_docker.return_value = ValidationResult(is_valid=True)
            mock_env.return_value = ValidationResult(is_valid=True)
            
            results = validator.validate_all()
            
            assert 'prometheus' in results
            assert 'docker_compose' in results
            assert 'environment' in results
            
            # Verify all validators were called
            mock_prom.assert_called_once()
            mock_docker.assert_called_once()
            mock_env.assert_called_once()
    
    def test_get_summary_with_issues(self):
        """Test getting summary with validation issues."""
        validator = ConfigValidator()
        
        # Create mock results with issues
        prom_result = ValidationResult(is_valid=False)
        prom_result.add_issue(ValidationIssue(
            severity=ValidationSeverity.ERROR,
            component="prometheus",
            message="Test error"
        ))
        
        docker_result = ValidationResult(is_valid=True)
        docker_result.add_issue(ValidationIssue(
            severity=ValidationSeverity.WARNING,
            component="docker-compose",
            message="Test warning"
        ))
        
        env_result = ValidationResult(is_valid=True)
        
        results = {
            'prometheus': prom_result,
            'docker_compose': docker_result,
            'environment': env_result
        }
        
        summary = validator.get_summary(results)
        
        assert summary['overall_valid'] is False
        assert summary['total_issues'] == 2
        assert summary['total_errors'] == 1
        assert summary['total_warnings'] == 1
        assert summary['critical_issues'] == 0
        assert summary['components_validated'] == 3
    
    def test_get_summary_all_valid(self):
        """Test getting summary when all configurations are valid."""
        validator = ConfigValidator()
        
        results = {
            'prometheus': ValidationResult(is_valid=True),
            'docker_compose': ValidationResult(is_valid=True),
            'environment': ValidationResult(is_valid=True)
        }
        
        summary = validator.get_summary(results)
        
        assert summary['overall_valid'] is True
        assert summary['total_issues'] == 0
        assert summary['total_errors'] == 0
        assert summary['total_warnings'] == 0
        assert summary['critical_issues'] == 0
        assert summary['components_validated'] == 3


if __name__ == '__main__':
    pytest.main([__file__])