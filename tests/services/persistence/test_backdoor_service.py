"""
Unit tests for BackdoorService.
Tests backdoor establishment functionality with multiple persistence mechanisms.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
import tempfile
import os

from src.services.persistence.backdoor_service import (
    BackdoorService,
    BackdoorConfig,
    BackdoorResult,
    PersistenceType,
    StealthTechnique
)
from src.core.interfaces.data_models import SecurityFinding, Severity, FindingType


class TestBackdoorService:
    """Test cases for BackdoorService."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.service = BackdoorService()
        self.test_config = BackdoorConfig(
            persistence_type=PersistenceType.REGISTRY_KEY,
            stealth_techniques=[StealthTechnique.FILELESS, StealthTechnique.TIMESTOMP],
            target_system="test-target",
            test_mode=True
        )
    
    def test_establish_backdoor_registry_success(self):
        """Test successful registry-based backdoor establishment."""
        result = self.service.establish_backdoor(self.test_config)
        
        assert result.success is True
        assert result.persistence_type == PersistenceType.REGISTRY_KEY
        assert len(result.stealth_techniques) == 2
        assert result.backdoor_id.startswith("bd_")
        assert len(result.registry_keys) > 0
        assert result.detection_evasion_score > 0
        assert result.stability_score > 0
        assert len(result.cleanup_instructions) > 0
    
    def test_establish_backdoor_scheduled_task(self):
        """Test scheduled task persistence establishment."""
        config = BackdoorConfig(
            persistence_type=PersistenceType.SCHEDULED_TASK,
            stealth_techniques=[StealthTechnique.LIVING_OFF_LAND],
            target_system="test-target",
            test_mode=True
        )
        
        result = self.service.establish_backdoor(config)
        
        assert result.success is True
        assert result.persistence_type == PersistenceType.SCHEDULED_TASK
        assert len(result.scheduled_tasks) > 0
        assert len(result.files_created) > 0
    
    def test_establish_backdoor_service_persistence(self):
        """Test Windows service persistence establishment."""
        config = BackdoorConfig(
            persistence_type=PersistenceType.SERVICE,
            stealth_techniques=[StealthTechnique.FILELESS],
            target_system="test-target",
            test_mode=True
        )
        
        result = self.service.establish_backdoor(config)
        
        assert result.success is True
        assert result.persistence_type == PersistenceType.SERVICE
        assert len(result.services) > 0
        assert len(result.registry_keys) > 0  # Services create registry entries
        assert result.stability_score > 0.7  # Services have high stability
    
    def test_establish_backdoor_startup_folder(self):
        """Test startup folder persistence establishment."""
        config = BackdoorConfig(
            persistence_type=PersistenceType.STARTUP_FOLDER,
            stealth_techniques=[StealthTechnique.ALTERNATE_DATA_STREAM],
            target_system="test-target",
            test_mode=True
        )
        
        result = self.service.establish_backdoor(config)
        
        assert result.success is True
        assert result.persistence_type == PersistenceType.STARTUP_FOLDER
        assert len(result.files_created) > 0
        assert "Startup" in result.installation_path
    
    def test_establish_backdoor_wmi_persistence(self):
        """Test WMI event-based persistence establishment."""
        config = BackdoorConfig(
            persistence_type=PersistenceType.WMI_EVENT,
            stealth_techniques=[StealthTechnique.FILELESS, StealthTechnique.LIVING_OFF_LAND],
            target_system="test-target",
            test_mode=True
        )
        
        result = self.service.establish_backdoor(config)
        
        assert result.success is True
        assert result.persistence_type == PersistenceType.WMI_EVENT
        assert len(result.files_created) > 0
    
    def test_establish_backdoor_invalid_config(self):
        """Test backdoor establishment with invalid configuration."""
        invalid_config = BackdoorConfig(
            persistence_type=PersistenceType.REGISTRY_KEY,
            stealth_techniques=[],
            target_system="",  # Invalid empty target
            test_mode=True
        )
        
        result = self.service.establish_backdoor(invalid_config)
        
        assert result.success is False
        assert result.error_message == "Invalid configuration"
    
    def test_establish_multiple_backdoors(self):
        """Test establishing multiple backdoors for redundancy."""
        configs = [
            BackdoorConfig(
                persistence_type=PersistenceType.REGISTRY_KEY,
                stealth_techniques=[StealthTechnique.FILELESS],
                target_system="test-target",
                test_mode=True
            ),
            BackdoorConfig(
                persistence_type=PersistenceType.SCHEDULED_TASK,
                stealth_techniques=[StealthTechnique.LIVING_OFF_LAND],
                target_system="test-target",
                test_mode=True
            )
        ]
        
        with patch('time.sleep'):  # Mock sleep to speed up test
            results = self.service.establish_multiple_backdoors(configs)
        
        assert len(results) == 2
        assert all(result.success for result in results)
        assert results[0].persistence_type != results[1].persistence_type
    
    def test_stealth_techniques_scoring(self):
        """Test that stealth techniques affect evasion scoring."""
        # Test with no stealth techniques
        config_no_stealth = BackdoorConfig(
            persistence_type=PersistenceType.REGISTRY_KEY,
            stealth_techniques=[],
            target_system="test-target",
            test_mode=True
        )
        
        # Test with multiple stealth techniques
        config_high_stealth = BackdoorConfig(
            persistence_type=PersistenceType.REGISTRY_KEY,
            stealth_techniques=[
                StealthTechnique.FILELESS,
                StealthTechnique.LIVING_OFF_LAND,
                StealthTechnique.TIMESTOMP
            ],
            target_system="test-target",
            obfuscation_level=5,
            test_mode=True
        )
        
        result_no_stealth = self.service.establish_backdoor(config_no_stealth)
        result_high_stealth = self.service.establish_backdoor(config_high_stealth)
        
        assert result_high_stealth.detection_evasion_score > result_no_stealth.detection_evasion_score
    
    def test_test_backdoor_stability(self):
        """Test backdoor stability testing functionality."""
        # First establish a backdoor
        result = self.service.establish_backdoor(self.test_config)
        assert result.success is True
        
        # Test its stability
        stability_result = self.service.test_backdoor_stability(result.backdoor_id)
        
        assert stability_result['success'] is True
        assert 'persistence_active' in stability_result
        assert 'stealth_effective' in stability_result
        assert 'callback_working' in stability_result
        assert 'overall_stability' in stability_result
        assert stability_result['backdoor_id'] == result.backdoor_id
    
    def test_test_backdoor_stability_not_found(self):
        """Test stability testing for non-existent backdoor."""
        stability_result = self.service.test_backdoor_stability("nonexistent_id")
        
        assert stability_result['success'] is False
        assert 'error' in stability_result
        assert stability_result['error'] == 'Backdoor not found'
    
    def test_cleanup_backdoor(self):
        """Test backdoor cleanup functionality."""
        # Establish a backdoor
        result = self.service.establish_backdoor(self.test_config)
        assert result.success is True
        backdoor_id = result.backdoor_id
        
        # Verify it's in active backdoors
        assert backdoor_id in self.service.active_backdoors
        
        # Clean it up
        cleanup_success = self.service.cleanup_backdoor(backdoor_id)
        
        assert cleanup_success is True
        assert backdoor_id not in self.service.active_backdoors
    
    def test_cleanup_backdoor_not_found(self):
        """Test cleanup of non-existent backdoor."""
        cleanup_success = self.service.cleanup_backdoor("nonexistent_id")
        assert cleanup_success is False
    
    def test_cleanup_all_backdoors(self):
        """Test cleanup of all active backdoors."""
        # Establish multiple backdoors
        configs = [
            BackdoorConfig(
                persistence_type=PersistenceType.REGISTRY_KEY,
                stealth_techniques=[StealthTechnique.FILELESS],
                target_system="test-target1",
                test_mode=True
            ),
            BackdoorConfig(
                persistence_type=PersistenceType.SERVICE,
                stealth_techniques=[StealthTechnique.LIVING_OFF_LAND],
                target_system="test-target2",
                test_mode=True
            )
        ]
        
        with patch('time.sleep'):
            results = self.service.establish_multiple_backdoors(configs)
        
        assert len(self.service.active_backdoors) == 2
        
        # Clean up all
        cleanup_results = self.service.cleanup_all_backdoors()
        
        assert len(cleanup_results) == 2
        assert all(cleanup_results.values())
        assert len(self.service.active_backdoors) == 0
    
    def test_get_active_backdoors(self):
        """Test getting list of active backdoors."""
        # Initially empty
        active = self.service.get_active_backdoors()
        assert len(active) == 0
        
        # Establish a backdoor
        result = self.service.establish_backdoor(self.test_config)
        assert result.success is True
        
        # Check active backdoors
        active = self.service.get_active_backdoors()
        assert len(active) == 1
        assert active[0].backdoor_id == result.backdoor_id
    
    def test_generate_stealth_payload(self):
        """Test stealth payload generation."""
        payload_path = self.service.generate_stealth_payload(self.test_config)
        
        assert payload_path is not None
        assert os.path.exists(payload_path)
        
        # Verify it's a test payload
        with open(payload_path, 'r') as f:
            content = f.read()
            assert "Test payload" in content
            assert self.test_config.persistence_type.value in content
        
        # Clean up
        os.unlink(payload_path)
    
    def test_create_security_finding_success(self):
        """Test creating security finding from successful backdoor result."""
        result = self.service.establish_backdoor(self.test_config)
        assert result.success is True
        
        finding = self.service.create_security_finding(result)
        
        assert isinstance(finding, SecurityFinding)
        assert finding.severity in [Severity.HIGH, Severity.MEDIUM]
        assert finding.finding_type == FindingType.ACCESS_CONTROL
        assert "Successful Persistence Establishment" in finding.title
        assert result.persistence_type.value in finding.title
        assert "Detection Evasion Score" in finding.description
        assert len(finding.affected_assets) > 0
        assert finding.module_source == "persistence.backdoor_service"
    
    def test_create_security_finding_failure(self):
        """Test creating security finding from failed backdoor result."""
        # Create a failed result
        failed_result = BackdoorResult(
            success=False,
            persistence_type=PersistenceType.REGISTRY_KEY,
            stealth_techniques=[],
            backdoor_id="test_id",
            installation_path="",
            registry_keys=[],
            scheduled_tasks=[],
            services=[],
            files_created=[],
            detection_evasion_score=0.0,
            stability_score=0.0,
            cleanup_instructions=[],
            error_message="Test failure"
        )
        
        finding = self.service.create_security_finding(failed_result)
        
        assert isinstance(finding, SecurityFinding)
        assert finding.severity == Severity.LOW
        assert "Failed Persistence Establishment" in finding.title
        assert "Test failure" in finding.description
        assert len(finding.affected_assets) == 1
        assert finding.affected_assets[0] == "target_system"
    
    def test_cleanup_after_scheduling(self):
        """Test automatic cleanup scheduling."""
        config = BackdoorConfig(
            persistence_type=PersistenceType.REGISTRY_KEY,
            stealth_techniques=[StealthTechnique.FILELESS],
            target_system="test-target",
            cleanup_after=timedelta(hours=1),
            test_mode=True
        )
        
        with patch.object(self.service, '_schedule_cleanup') as mock_schedule:
            result = self.service.establish_backdoor(config)
            
            assert result.success is True
            mock_schedule.assert_called_once_with(result.backdoor_id, config.cleanup_after)
    
    @patch('random.uniform')
    def test_stability_testing_components(self, mock_random):
        """Test individual components of stability testing."""
        # Set up predictable random values
        mock_random.side_effect = [0.8, 0.9, 0.7]  # For the three test components
        
        result = self.service.establish_backdoor(self.test_config)
        backdoor = self.service.active_backdoors[result.backdoor_id]
        
        # Test individual components
        persistence_score = self.service._test_persistence_mechanism(backdoor)
        stealth_score = self.service._test_stealth_effectiveness(backdoor)
        callback_score = self.service._test_callback_functionality(backdoor)
        
        assert 0.7 <= persistence_score <= 1.0
        assert stealth_score <= backdoor.detection_evasion_score
        assert 0.6 <= callback_score <= 0.9
    
    def test_cleanup_instructions_generation(self):
        """Test cleanup instructions generation for different persistence types."""
        # Test registry persistence
        result = self.service.establish_backdoor(self.test_config)
        
        cleanup_instructions = result.cleanup_instructions
        assert len(cleanup_instructions) > 0
        
        # Should have registry key cleanup
        registry_cleanup = [inst for inst in cleanup_instructions if inst.startswith("DELETE_REGISTRY_KEY:")]
        assert len(registry_cleanup) > 0
        
        # Should have file cleanup
        file_cleanup = [inst for inst in cleanup_instructions if inst.startswith("DELETE_FILE:")]
        assert len(file_cleanup) > 0
    
    def test_service_test_mode_enforcement(self):
        """Test that service enforces test mode for safety."""
        # Service should always be in test mode
        assert self.service.test_mode is True
        
        # Even with test_mode=False in config, should still use test mode
        config = BackdoorConfig(
            persistence_type=PersistenceType.REGISTRY_KEY,
            stealth_techniques=[],
            target_system="test-target",
            test_mode=False  # Try to disable test mode
        )
        
        result = self.service.establish_backdoor(config)
        assert result.success is True  # Should still work in test mode
    
    def test_backdoor_id_uniqueness(self):
        """Test that backdoor IDs are unique."""
        ids = set()
        
        for _ in range(10):
            backdoor_id = self.service._generate_backdoor_id()
            assert backdoor_id not in ids
            ids.add(backdoor_id)
            assert backdoor_id.startswith("bd_")
    
    def test_evasion_score_calculation(self):
        """Test evasion score calculation logic."""
        # Test with different stealth techniques
        test_cases = [
            ([], 0, 0.3),  # Base score only
            ([StealthTechnique.FILELESS], 0, 0.5),  # Base + fileless
            ([StealthTechnique.LIVING_OFF_LAND], 0, 0.55),  # Base + living off land
            ([StealthTechnique.FILELESS, StealthTechnique.LIVING_OFF_LAND], 5, 0.95),  # Multiple + obfuscation
        ]
        
        for techniques, obfuscation_level, expected_min in test_cases:
            config = BackdoorConfig(
                persistence_type=PersistenceType.REGISTRY_KEY,
                stealth_techniques=techniques,
                target_system="test-target",
                obfuscation_level=obfuscation_level,
                test_mode=True
            )
            
            persistence_result = {'success': True}
            score = self.service._calculate_evasion_score(config, persistence_result)
            
            assert score >= expected_min
            assert score <= 1.0
    
    def test_stability_score_by_persistence_type(self):
        """Test that different persistence types have different stability scores."""
        persistence_types = [
            PersistenceType.SERVICE,
            PersistenceType.REGISTRY_KEY,
            PersistenceType.SCHEDULED_TASK,
            PersistenceType.STARTUP_FOLDER
        ]
        
        scores = []
        for persistence_type in persistence_types:
            config = BackdoorConfig(
                persistence_type=persistence_type,
                stealth_techniques=[],
                target_system="test-target",
                test_mode=True
            )
            
            persistence_result = {'success': True}
            score = self.service._calculate_stability_score(config, persistence_result)
            scores.append(score)
        
        # Service should have highest stability
        service_score = scores[0]
        assert all(service_score >= score for score in scores[1:])
    
    def test_error_handling_in_establish_backdoor(self):
        """Test error handling during backdoor establishment."""
        with patch.object(self.service, '_establish_persistence', side_effect=Exception("Test error")):
            result = self.service.establish_backdoor(self.test_config)
            
            assert result.success is False
            assert result.error_message == "Test error"
            assert result.backdoor_id not in self.service.active_backdoors
    
    def test_error_handling_in_stability_test(self):
        """Test error handling during stability testing."""
        result = self.service.establish_backdoor(self.test_config)
        
        with patch.object(self.service, '_test_persistence_mechanism', side_effect=Exception("Test error")):
            stability_result = self.service.test_backdoor_stability(result.backdoor_id)
            
            assert stability_result['success'] is False
            assert 'error' in stability_result