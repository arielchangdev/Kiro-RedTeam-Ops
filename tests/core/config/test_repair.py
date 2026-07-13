"""
Unit tests for configuration repair system.
"""
import pytest
import tempfile
import yaml
import json
import os
import shutil
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.core.config.repair import (
    ConfigRepairer, ConfigBackupManager, PrometheusConfigRepairer,
    DockerComposeRepairer, EnvironmentRepairer, RepairAction, RepairResult
)
from src.core.config.validator import ValidationResult, ValidationIssue, ValidationSeverity


class TestRepairAction:
    """Test RepairAction class."""
    
    def test_repair_action_creation(self):
        """Test creating a repair action."""
        action = RepairAction(
            action_type="test_fix",
            component="test",
            description="Test repair",
            target_file="test.yml",
            success=True
        )
        
        assert action.action_type == "test_fix"
        assert action.component == "test"
        assert action.description == "Test repair"
        assert action.target_file == "test.yml"
        assert action.success is True


class TestRepairResult:
    """Test RepairResult class."""
    
    def test_repair_result_creation(self):
        """Test creating a repair result."""
        result = RepairResult(success=True)
        
        assert result.success is True
        assert len(result.actions_performed) == 0
        assert result.issues_fixed == 0
        assert result.issues_remaining == 0
    
    def test_add_successful_action(self):
        """Test adding a successful repair action."""
        result = RepairResult(success=True)
        
        action = RepairAction(
            action_type="test_fix",
            component="test",
            description="Test repair",
            success=True
        )
        
        result.add_action(action)
        
        assert len(result.actions_performed) == 1
        assert result.issues_fixed == 1
    
    def test_add_failed_action(self):
        """Test adding a failed repair action."""
        result = RepairResult(success=True)
        
        action = RepairAction(
            action_type="test_fix",
            component="test",
            description="Test repair",
            success=False
        )
        
        result.add_action(action)
        
        assert len(result.actions_performed) == 1
        assert result.issues_fixed == 0


class TestConfigBackupManager:
    """Test ConfigBackupManager class."""
    
    def test_create_backup(self):
        """Test creating a configuration backup."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create a test config file
            config_file = Path(temp_dir) / "test_config.yml"
            config_file.write_text("test: config")
            
            # Create backup manager with temp backup directory
            backup_dir = Path(temp_dir) / "backups"
            backup_manager = ConfigBackupManager(str(backup_dir))
            
            # Create backup
            backup_path = backup_manager.create_backup(
                str(config_file),
                "Test backup"
            )
            
            # Verify backup was created
            assert Path(backup_path).exists()
            assert Path(backup_path).read_text() == "test: config"
            
            # Verify metadata was created
            metadata_path = Path(backup_path).with_suffix('.metadata.json')
            assert metadata_path.exists()
            
            with open(metadata_path, 'r') as f:
                metadata = json.load(f)
            
            assert metadata['original_path'] == str(config_file)
            assert metadata['description'] == "Test backup"
    
    def test_create_backup_missing_file(self):
        """Test creating backup of non-existent file."""
        with tempfile.TemporaryDirectory() as temp_dir:
            backup_manager = ConfigBackupManager(str(Path(temp_dir) / "backups"))
            
            with pytest.raises(FileNotFoundError):
                backup_manager.create_backup("nonexistent.yml", "Test")
    
    def test_restore_backup(self):
        """Test restoring from backup."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create original config file
            config_file = Path(temp_dir) / "test_config.yml"
            config_file.write_text("original: config")
            
            # Create backup manager with separate backup directory
            backup_dir = Path(temp_dir) / "backups"
            backup_manager = ConfigBackupManager(str(backup_dir))
            
            # Create backup
            backup_path = backup_manager.create_backup(
                str(config_file),
                "Test backup"
            )
            
            # Modify original file
            config_file.write_text("modified: config")
            
            # Verify file was modified
            assert config_file.read_text() == "modified: config"
            
            # Create a new backup manager instance to avoid conflicts
            restore_manager = ConfigBackupManager(str(backup_dir))
            restore_manager._skip_pre_restore_backup = True  # Skip pre-restore backup for test
            
            # Restore from backup
            success = restore_manager.restore_backup(backup_path)
            
            assert success is True
            # The restore should restore the original content
            restored_content = config_file.read_text()
            assert restored_content == "original: config"
    
    def test_list_backups(self):
        """Test listing available backups."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create test config file
            config_file = Path(temp_dir) / "test_config.yml"
            config_file.write_text("test: config")
            
            # Create backup manager
            backup_dir = Path(temp_dir) / "backups"
            backup_manager = ConfigBackupManager(str(backup_dir))
            
            # Create multiple backups
            import time
            backup1 = backup_manager.create_backup(str(config_file), "Backup 1")
            time.sleep(1)  # Ensure different timestamps
            backup2 = backup_manager.create_backup(str(config_file), "Backup 2")
            
            # List backups
            backups = backup_manager.list_backups()
            
            assert len(backups) == 2
            assert any(b['description'] == "Backup 1" for b in backups)
            assert any(b['description'] == "Backup 2" for b in backups)


class TestPrometheusConfigRepairer:
    """Test PrometheusConfigRepairer class."""
    
    def test_repair_missing_scrape_configs(self):
        """Test repairing missing scrape configurations."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create config file without scrape configs
            config_file = Path(temp_dir) / "prometheus.yml"
            config = {'global': {'scrape_interval': '15s'}}
            
            with open(config_file, 'w') as f:
                yaml.dump(config, f)
            
            # Create validation result with missing scrape configs issue
            validation_result = ValidationResult(is_valid=False)
            validation_result.add_issue(ValidationIssue(
                severity=ValidationSeverity.WARNING,
                component="prometheus",
                message="No scrape configurations defined",
                auto_fixable=True
            ))
            
            # Create repairer with temp backup directory
            backup_dir = Path(temp_dir) / "backups"
            repairer = PrometheusConfigRepairer(str(config_file))
            repairer.backup_manager = ConfigBackupManager(str(backup_dir))
            
            # Perform repair
            result = repairer.repair_config(validation_result)
            
            assert result.success is True
            assert len(result.actions_performed) == 1
            assert result.actions_performed[0].success is True
            
            # Verify config was updated
            with open(config_file, 'r') as f:
                updated_config = yaml.safe_load(f)
            
            assert 'scrape_configs' in updated_config
            assert len(updated_config['scrape_configs']) > 0
    
    def test_repair_invalid_scrape_interval(self):
        """Test repairing invalid scrape interval."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create config file with invalid scrape interval
            config_file = Path(temp_dir) / "prometheus.yml"
            config = {
                'global': {'scrape_interval': 'invalid'},
                'scrape_configs': [{'job_name': 'test'}]
            }
            
            with open(config_file, 'w') as f:
                yaml.dump(config, f)
            
            # Create validation result with invalid interval issue
            validation_result = ValidationResult(is_valid=False)
            validation_result.add_issue(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                component="prometheus",
                message="Invalid scrape_interval: invalid",
                auto_fixable=True
            ))
            
            # Create repairer
            backup_dir = Path(temp_dir) / "backups"
            repairer = PrometheusConfigRepairer(str(config_file))
            repairer.backup_manager = ConfigBackupManager(str(backup_dir))
            
            # Perform repair
            result = repairer.repair_config(validation_result)
            
            assert result.success is True
            
            # Verify config was updated
            with open(config_file, 'r') as f:
                updated_config = yaml.safe_load(f)
            
            assert updated_config['global']['scrape_interval'] == '15s'


class TestDockerComposeRepairer:
    """Test DockerComposeRepairer class."""
    
    def test_repair_missing_image_config(self):
        """Test repairing missing image configuration."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create Docker Compose file with service missing image
            compose_file = Path(temp_dir) / "docker-compose.yml"
            config = {
                'services': {
                    'web': {
                        'ports': ['80:80']
                    }
                }
            }
            
            with open(compose_file, 'w') as f:
                yaml.dump(config, f)
            
            # Create validation result with missing image issue
            validation_result = ValidationResult(is_valid=False)
            validation_result.add_issue(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                component="docker-compose",
                message="Service web missing 'image' or 'build' field",
                location="services.web",
                auto_fixable=True
            ))
            
            # Create repairer
            backup_dir = Path(temp_dir) / "backups"
            repairer = DockerComposeRepairer(str(compose_file))
            repairer.backup_manager = ConfigBackupManager(str(backup_dir))
            
            # Perform repair
            result = repairer.repair_config(validation_result)
            
            assert result.success is True
            
            # Verify config was updated
            with open(compose_file, 'r') as f:
                updated_config = yaml.safe_load(f)
            
            assert 'image' in updated_config['services']['web']
    
    def test_repair_missing_networks(self):
        """Test repairing missing network definitions."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create Docker Compose file with undefined network reference
            compose_file = Path(temp_dir) / "docker-compose.yml"
            config = {
                'services': {
                    'web': {
                        'image': 'nginx',
                        'networks': ['custom_network']
                    }
                }
            }
            
            with open(compose_file, 'w') as f:
                yaml.dump(config, f)
            
            # Create validation result with undefined network issue
            validation_result = ValidationResult(is_valid=False)
            validation_result.add_issue(ValidationIssue(
                severity=ValidationSeverity.ERROR,
                component="docker-compose",
                message="Service web references undefined network: custom_network",
                auto_fixable=True
            ))
            
            # Create repairer
            backup_dir = Path(temp_dir) / "backups"
            repairer = DockerComposeRepairer(str(compose_file))
            repairer.backup_manager = ConfigBackupManager(str(backup_dir))
            
            # Perform repair
            result = repairer.repair_config(validation_result)
            
            assert result.success is True
            
            # Verify config was updated
            with open(compose_file, 'r') as f:
                updated_config = yaml.safe_load(f)
            
            assert 'networks' in updated_config
            assert 'custom_network' in updated_config['networks']


class TestEnvironmentRepairer:
    """Test EnvironmentRepairer class."""
    
    def test_repair_missing_directories(self):
        """Test repairing missing directories."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create validation result with missing directory issue
            validation_result = ValidationResult(is_valid=False)
            missing_dir = str(Path(temp_dir) / "missing_dir")
            
            validation_result.add_issue(ValidationIssue(
                severity=ValidationSeverity.INFO,
                component="environment",
                message=f"Directory does not exist: {missing_dir}",
                auto_fixable=True
            ))
            
            # Create repairer
            repairer = EnvironmentRepairer()
            
            # Perform repair
            result = repairer.repair_config(validation_result)
            
            assert result.success is True
            assert len(result.actions_performed) == 1
            assert result.actions_performed[0].success is True
            
            # Verify directory was created
            assert Path(missing_dir).exists()
            assert Path(missing_dir).is_dir()
    
    @patch('os.chmod')
    def test_repair_permissions(self, mock_chmod):
        """Test repairing directory permissions."""
        # Create validation result with permission issue
        validation_result = ValidationResult(is_valid=False)
        validation_result.add_issue(ValidationIssue(
            severity=ValidationSeverity.ERROR,
            component="environment",
            message="Insufficient permissions for directory: /test/dir",
            auto_fixable=True
        ))
        
        # Create repairer
        repairer = EnvironmentRepairer()
        
        # Perform repair
        result = repairer.repair_config(validation_result)
        
        assert result.success is True
        mock_chmod.assert_called_once_with("/test/dir", 0o755)


class TestConfigRepairer:
    """Test main ConfigRepairer class."""
    
    def test_repair_all_components(self):
        """Test repairing all configuration components."""
        repairer = ConfigRepairer()
        
        # Mock validation results
        validation_results = {
            'prometheus': ValidationResult(is_valid=True),
            'docker_compose': ValidationResult(is_valid=True),
            'environment': ValidationResult(is_valid=True)
        }
        
        # Mock individual repairers
        with patch.object(repairer.prometheus_repairer, 'repair_config') as mock_prom, \
             patch.object(repairer.docker_compose_repairer, 'repair_config') as mock_docker, \
             patch.object(repairer.environment_repairer, 'repair_config') as mock_env:
            
            # Setup mock returns
            mock_prom.return_value = RepairResult(success=True)
            mock_docker.return_value = RepairResult(success=True)
            mock_env.return_value = RepairResult(success=True)
            
            results = repairer.repair_all(validation_results)
            
            assert 'prometheus' in results
            assert 'docker_compose' in results
            assert 'environment' in results
            
            # Verify all repairers were called
            mock_prom.assert_called_once()
            mock_docker.assert_called_once()
            mock_env.assert_called_once()
    
    def test_generate_repair_suggestions(self):
        """Test generating repair suggestions for manual fixes."""
        repairer = ConfigRepairer()
        
        # Create validation results with non-auto-fixable issues
        validation_results = {
            'prometheus': ValidationResult(is_valid=False),
            'docker_compose': ValidationResult(is_valid=False)
        }
        
        validation_results['prometheus'].add_issue(ValidationIssue(
            severity=ValidationSeverity.ERROR,
            component="prometheus",
            message="Complex issue requiring manual fix",
            suggestion="Manually edit the configuration",
            auto_fixable=False
        ))
        
        validation_results['docker_compose'].add_issue(ValidationIssue(
            severity=ValidationSeverity.WARNING,
            component="docker-compose",
            message="Another manual issue",
            suggestion="Check the documentation",
            auto_fixable=False
        ))
        
        suggestions = repairer.generate_repair_suggestions(validation_results)
        
        assert len(suggestions) == 2
        assert suggestions[0]['component'] == 'prometheus'
        assert suggestions[0]['suggestion'] == 'Manually edit the configuration'
        assert suggestions[1]['component'] == 'docker_compose'
        assert suggestions[1]['suggestion'] == 'Check the documentation'
    
    def test_get_repair_summary(self):
        """Test getting repair operation summary."""
        repairer = ConfigRepairer()
        
        # Create mock repair results
        repair_results = {
            'prometheus': RepairResult(success=True, issues_fixed=2),
            'docker_compose': RepairResult(success=False, issues_fixed=1),
            'environment': RepairResult(success=True, issues_fixed=0)
        }
        
        # Add some actions
        repair_results['prometheus'].actions_performed = [
            RepairAction("fix1", "prometheus", "Fixed issue 1", success=True),
            RepairAction("fix2", "prometheus", "Fixed issue 2", success=True)
        ]
        
        repair_results['docker_compose'].actions_performed = [
            RepairAction("fix3", "docker-compose", "Failed fix", success=False)
        ]
        
        summary = repairer.get_repair_summary(repair_results)
        
        assert summary['total_components'] == 3
        assert summary['successful_repairs'] == 2
        assert summary['failed_repairs'] == 1
        assert summary['total_actions'] == 3
        assert summary['total_issues_fixed'] == 3


if __name__ == '__main__':
    pytest.main([__file__])