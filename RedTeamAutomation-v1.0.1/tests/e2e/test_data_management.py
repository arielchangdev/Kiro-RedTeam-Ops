"""
Test Data Management and Cleanup Mechanisms
Comprehensive test data lifecycle management for E2E tests
Requirements: Test data management and cleanup mechanisms
"""
import pytest
import asyncio
import os
import json
import tempfile
import shutil
from datetime import datetime, timedelta
from typing import Dict, Any, List
from unittest.mock import AsyncMock, MagicMock, patch

from src.core.interfaces.data_models import TargetConfig, ExerciseResult, SecurityFinding, Severity, TestScope, TestScopeType


class TestDataManagement:
    """Test comprehensive data management and cleanup mechanisms"""
    
    @pytest.mark.asyncio
    async def test_test_data_creation_and_tracking(self, test_data_manager):
        """
        Test creation and tracking of test data
        Requirements: Test data lifecycle management
        """
        # Create test data
        target_config = test_data_manager.create_test_target_config("data-mgmt-target")
        exercise_result = test_data_manager.create_test_exercise_result(target_config)
        security_finding = test_data_manager.create_test_security_finding("Test Finding", Severity.HIGH)
        
        # Verify data is tracked
        assert target_config.id in test_data_manager.created_targets
        assert exercise_result.exercise_id in test_data_manager.created_exercises
        assert security_finding.id in test_data_manager.created_findings
        
        # Verify data snapshot
        snapshot = test_data_manager.create_test_data_snapshot()
        assert snapshot["session_id"] == test_data_manager.test_session_id
        assert len(snapshot["created_targets"]) >= 1
        assert len(snapshot["created_exercises"]) >= 1
        assert len(snapshot["created_findings"]) >= 1
    
    @pytest.mark.asyncio
    async def test_temporary_file_management(self, test_data_manager):
        """
        Test temporary file creation and cleanup
        Requirements: File system cleanup
        """
        # Create temporary files
        temp_file1 = test_data_manager.create_temp_file("Test content 1", ".txt")
        temp_file2 = test_data_manager.create_temp_file("Test content 2", ".json")
        temp_dir = test_data_manager.create_temp_dir()
        
        # Verify files exist
        assert os.path.exists(temp_file1)
        assert os.path.exists(temp_file2)
        assert os.path.exists(temp_dir)
        
        # Verify files are tracked
        assert temp_file1 in test_data_manager.temp_files
        assert temp_file2 in test_data_manager.temp_files
        assert temp_dir in test_data_manager.temp_dirs
        
        # Create file in temp directory
        test_file_in_dir = os.path.join(temp_dir, "test_file.txt")
        with open(test_file_in_dir, 'w') as f:
            f.write("Test content in directory")
        
        assert os.path.exists(test_file_in_dir)
    
    @pytest.mark.asyncio
    async def test_database_data_cleanup(self, test_data_manager, test_database):
        """
        Test database data cleanup mechanisms
        Requirements: Database cleanup
        """
        # Create test data
        target_config = test_data_manager.create_test_target_config("db-cleanup-target")
        exercise_result = test_data_manager.create_test_exercise_result(target_config)
        
        # Mock database operations
        test_database.exercises.delete_many = AsyncMock(return_value=MagicMock(deleted_count=1))
        test_database.target_configs.delete_many = AsyncMock(return_value=MagicMock(deleted_count=1))
        test_database.findings.delete_many = AsyncMock(return_value=MagicMock(deleted_count=1))
        test_database.reports.delete_many = AsyncMock(return_value=MagicMock(deleted_count=0))
        
        # Perform cleanup
        await test_data_manager.cleanup()
        
        # Verify database cleanup was called
        test_database.exercises.delete_many.assert_called_once()
        test_database.target_configs.delete_many.assert_called_once()
        test_database.findings.delete_many.assert_called_once()
        test_database.reports.delete_many.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_cleanup_verification(self, test_data_manager):
        """
        Test cleanup verification mechanisms
        Requirements: Cleanup verification
        """
        # Create test data
        temp_file = test_data_manager.create_temp_file("Test content")
        temp_dir = test_data_manager.create_temp_dir()
        
        # Verify data exists before cleanup
        assert os.path.exists(temp_file)
        assert os.path.exists(temp_dir)
        
        # Perform cleanup
        await test_data_manager.cleanup()
        
        # Verify cleanup completion
        cleanup_status = await test_data_manager.verify_cleanup_completion()
        
        assert cleanup_status["temp_files_cleaned"] is True
        assert cleanup_status["temp_dirs_cleaned"] is True
        assert cleanup_status["database_exercises_cleaned"] is True
        assert cleanup_status["database_targets_cleaned"] is True
        assert cleanup_status["database_reports_cleaned"] is True
        assert cleanup_status["database_findings_cleaned"] is True
    
    @pytest.mark.asyncio
    async def test_custom_cleanup_functions(self, test_data_manager):
        """
        Test custom cleanup function registration and execution
        Requirements: Extensible cleanup mechanisms
        """
        # Track custom cleanup execution
        cleanup_executed = {"sync": False, "async": False}
        
        def sync_cleanup():
            cleanup_executed["sync"] = True
        
        async def async_cleanup():
            cleanup_executed["async"] = True
        
        # Register cleanup functions
        test_data_manager.register_cleanup_function("sync_cleanup", sync_cleanup)
        test_data_manager.register_cleanup_function("async_cleanup", async_cleanup)
        
        # Verify registration
        assert "sync_cleanup" in test_data_manager.cleanup_registry
        assert "async_cleanup" in test_data_manager.cleanup_registry
        
        # Perform cleanup
        await test_data_manager.cleanup()
        
        # Verify custom cleanup functions were executed
        assert cleanup_executed["sync"] is True
        assert cleanup_executed["async"] is True
    
    @pytest.mark.asyncio
    async def test_test_data_snapshot_and_restore(self, test_data_manager):
        """
        Test test data snapshot and debugging capabilities
        Requirements: Test debugging and data inspection
        """
        # Create test data
        target_config = test_data_manager.create_test_target_config("snapshot-target")
        exercise_result = test_data_manager.create_test_exercise_result(target_config)
        temp_file = test_data_manager.create_temp_file("Snapshot test content")
        
        # Create snapshot
        snapshot = test_data_manager.create_test_data_snapshot()
        
        # Verify snapshot content
        assert snapshot["session_id"] == test_data_manager.test_session_id
        assert len(snapshot["created_targets"]) >= 1
        assert len(snapshot["created_exercises"]) >= 1
        assert len(snapshot["temp_files"]) >= 1
        assert "timestamp" in snapshot
        
        # Save snapshot to file
        snapshot_file = test_data_manager.create_temp_file()
        test_data_manager.save_test_data_snapshot(snapshot_file)
        
        # Verify snapshot file was created and contains data
        assert os.path.exists(snapshot_file)
        
        with open(snapshot_file, 'r', encoding='utf-8') as f:
            saved_snapshot = json.load(f)
        
        assert saved_snapshot["session_id"] == snapshot["session_id"]
        assert saved_snapshot["created_targets"] == snapshot["created_targets"]
    
    @pytest.mark.asyncio
    async def test_concurrent_data_management(self, test_data_manager):
        """
        Test data management under concurrent operations
        Requirements: Thread-safe data management
        """
        async def create_test_data(suffix: str):
            """Create test data concurrently"""
            target = test_data_manager.create_test_target_config(f"concurrent-{suffix}")
            exercise = test_data_manager.create_test_exercise_result(target)
            finding = test_data_manager.create_test_security_finding(f"Finding {suffix}", Severity.MEDIUM)
            temp_file = test_data_manager.create_temp_file(f"Content {suffix}")
            
            return {
                "target_id": target.id,
                "exercise_id": exercise.exercise_id,
                "finding_id": finding.id,
                "temp_file": temp_file
            }
        
        # Create data concurrently
        tasks = [create_test_data(str(i)) for i in range(5)]
        results = await asyncio.gather(*tasks)
        
        # Verify all data was created and tracked
        assert len(results) == 5
        assert len(test_data_manager.created_targets) >= 5
        assert len(test_data_manager.created_exercises) >= 5
        assert len(test_data_manager.created_findings) >= 5
        assert len(test_data_manager.temp_files) >= 5
        
        # Verify uniqueness
        target_ids = [r["target_id"] for r in results]
        exercise_ids = [r["exercise_id"] for r in results]
        finding_ids = [r["finding_id"] for r in results]
        
        assert len(set(target_ids)) == 5  # All unique
        assert len(set(exercise_ids)) == 5  # All unique
        assert len(set(finding_ids)) == 5  # All unique
    
    @pytest.mark.asyncio
    async def test_data_validation_integration(self, test_data_manager, test_data_validator):
        """
        Test integration with data validation mechanisms
        Requirements: Data integrity validation
        """
        # Create test data
        target_config = test_data_manager.create_test_target_config("validation-target")
        exercise_result = test_data_manager.create_test_exercise_result(target_config)
        security_finding = test_data_manager.create_test_security_finding("Validation Finding", Severity.HIGH)
        
        # Validate created data
        target_errors = test_data_validator["validate_target_config"](target_config)
        exercise_errors = test_data_validator["validate_exercise_result"](exercise_result)
        finding_errors = test_data_validator["validate_security_finding"](security_finding)
        
        # Assert no validation errors
        assert not target_errors, f"Target config validation failed: {target_errors}"
        assert not exercise_errors, f"Exercise result validation failed: {exercise_errors}"
        assert not finding_errors, f"Security finding validation failed: {finding_errors}"
        
        # Test invalid data creation and validation
        invalid_target = TargetConfig(
            id="",  # Invalid: empty ID
            name="",  # Invalid: empty name
            domain="",  # Invalid: empty domain
            ip_ranges=[],  # Invalid: empty IP ranges
            excluded_ips=[],
            authorized_by="",  # Invalid: empty authorization
            authorization_document="",
            test_scope=TestScope(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        invalid_target_errors = test_data_validator["validate_target_config"](invalid_target)
        assert len(invalid_target_errors) > 0, "Invalid target should have validation errors"
    
    @pytest.mark.asyncio
    async def test_large_dataset_management(self, test_data_manager):
        """
        Test management of large test datasets
        Requirements: Scalable data management
        """
        # Create a large dataset
        num_targets = 50
        num_exercises_per_target = 3
        num_findings_per_exercise = 5
        
        targets = []
        exercises = []
        findings = []
        
        for i in range(num_targets):
            target = test_data_manager.create_test_target_config(f"large-dataset-target-{i}")
            targets.append(target)
            
            for j in range(num_exercises_per_target):
                exercise = test_data_manager.create_test_exercise_result(target)
                exercises.append(exercise)
                
                for k in range(num_findings_per_exercise):
                    finding = test_data_manager.create_test_security_finding(
                        f"Finding {i}-{j}-{k}", 
                        Severity.HIGH if k % 3 == 0 else Severity.MEDIUM if k % 3 == 1 else Severity.LOW
                    )
                    findings.append(finding)
        
        # Verify data creation
        expected_targets = num_targets
        expected_exercises = num_targets * num_exercises_per_target
        expected_findings = num_targets * num_exercises_per_target * num_findings_per_exercise
        
        assert len(test_data_manager.created_targets) >= expected_targets
        assert len(test_data_manager.created_exercises) >= expected_exercises
        assert len(test_data_manager.created_findings) >= expected_findings
        
        # Test snapshot creation with large dataset
        snapshot = test_data_manager.create_test_data_snapshot()
        assert len(snapshot["created_targets"]) >= expected_targets
        assert len(snapshot["created_exercises"]) >= expected_exercises
        assert len(snapshot["created_findings"]) >= expected_findings
        
        # Test cleanup performance with large dataset
        import time
        start_time = time.time()
        await test_data_manager.cleanup()
        cleanup_time = time.time() - start_time
        
        # Cleanup should complete within reasonable time (30 seconds for large dataset)
        assert cleanup_time < 30, f"Cleanup took too long: {cleanup_time:.2f} seconds"
    
    @pytest.mark.asyncio
    async def test_error_handling_during_cleanup(self, test_data_manager, test_database):
        """
        Test error handling during cleanup operations
        Requirements: Robust error handling
        """
        # Create test data
        target_config = test_data_manager.create_test_target_config("error-cleanup-target")
        temp_file = test_data_manager.create_temp_file("Error test content")
        temp_dir = test_data_manager.create_temp_dir()
        
        # Mock database errors
        test_database.exercises.delete_many = AsyncMock(side_effect=Exception("Database connection error"))
        test_database.target_configs.delete_many = AsyncMock(return_value=MagicMock(deleted_count=1))
        
        # Mock file system errors by making file read-only
        os.chmod(temp_file, 0o444)  # Read-only
        
        # Perform cleanup (should handle errors gracefully)
        await test_data_manager.cleanup()
        
        # Verify cleanup attempted despite errors
        test_database.exercises.delete_many.assert_called_once()
        test_database.target_configs.delete_many.assert_called_once()
        
        # Cleanup verification should report issues
        cleanup_status = await test_data_manager.verify_cleanup_completion()
        
        # Some cleanup operations may have failed, but the process should complete
        assert isinstance(cleanup_status, dict)
        assert "database_exercises_cleaned" in cleanup_status
        assert "temp_files_cleaned" in cleanup_status
    
    @pytest.mark.asyncio
    async def test_data_retention_policies(self, test_data_manager):
        """
        Test data retention policies and automatic cleanup
        Requirements: Data retention management
        """
        # Create test data with different ages
        old_target = test_data_manager.create_test_target_config("old-target")
        old_target.created_at = datetime.now() - timedelta(hours=25)  # Older than retention policy
        
        recent_target = test_data_manager.create_test_target_config("recent-target")
        recent_target.created_at = datetime.now() - timedelta(minutes=30)  # Within retention policy
        
        # Mock retention policy check
        def should_retain_data(created_at: datetime, retention_hours: int = 24) -> bool:
            age_hours = (datetime.now() - created_at).total_seconds() / 3600
            return age_hours <= retention_hours
        
        # Test retention policy
        assert not should_retain_data(old_target.created_at), "Old data should not be retained"
        assert should_retain_data(recent_target.created_at), "Recent data should be retained"
        
        # In a real implementation, cleanup would respect retention policies
        # For now, we just verify the logic works
    
    @pytest.mark.asyncio
    async def test_test_isolation_and_cleanup(self, test_data_manager, isolated_test_environment):
        """
        Test isolation between tests and proper cleanup
        Requirements: Test isolation and environment cleanup
        """
        # Verify isolated environment
        env_info = isolated_test_environment
        assert env_info["env_id"] is not None
        assert env_info["database_name"] != "red_team_test"  # Should be isolated
        
        # Create test data in isolated environment
        target_config = test_data_manager.create_test_target_config("isolated-target")
        exercise_result = test_data_manager.create_test_exercise_result(target_config)
        
        # Verify data is tracked
        assert len(test_data_manager.created_targets) >= 1
        assert len(test_data_manager.created_exercises) >= 1
        
        # Test environment should be isolated
        assert test_data_manager.test_session_id in target_config.id
        assert test_data_manager.test_session_id in exercise_result.exercise_id
    
    @pytest.mark.asyncio
    async def test_comprehensive_data_lifecycle(self, test_data_manager, comprehensive_test_data_set):
        """
        Test complete data lifecycle from creation to cleanup
        Requirements: Complete data lifecycle management
        """
        # Use comprehensive test data set
        test_data = comprehensive_test_data_set
        
        # Verify comprehensive data was created
        assert len(test_data["targets"]) == 3
        assert len(test_data["exercises"]) == 3
        assert test_data["total_findings"] > 0
        
        # Create additional data
        additional_target = test_data_manager.create_test_target_config("lifecycle-target")
        additional_exercise = test_data_manager.create_test_exercise_result(additional_target)
        temp_file = test_data_manager.create_temp_file("Lifecycle test content")
        
        # Create snapshot before cleanup
        pre_cleanup_snapshot = test_data_manager.create_test_data_snapshot()
        
        # Verify all data is tracked
        total_targets = len(test_data["targets"]) + 1  # +1 for additional_target
        total_exercises = len(test_data["exercises"]) + 1  # +1 for additional_exercise
        
        assert len(test_data_manager.created_targets) >= total_targets
        assert len(test_data_manager.created_exercises) >= total_exercises
        assert len(test_data_manager.temp_files) >= 1
        
        # Perform cleanup
        await test_data_manager.cleanup()
        
        # Verify cleanup completion
        cleanup_status = await test_data_manager.verify_cleanup_completion()
        
        # All cleanup operations should succeed
        assert all(cleanup_status.values()), f"Some cleanup operations failed: {cleanup_status}"
        
        # Create post-cleanup snapshot for comparison
        post_cleanup_snapshot = test_data_manager.create_test_data_snapshot()
        
        # Verify data was cleaned up (lists should be same but files should be gone)
        assert post_cleanup_snapshot["session_id"] == pre_cleanup_snapshot["session_id"]
        assert len(post_cleanup_snapshot["created_targets"]) == len(pre_cleanup_snapshot["created_targets"])
        assert len(post_cleanup_snapshot["created_exercises"]) == len(pre_cleanup_snapshot["created_exercises"])


class TestDataIntegrityAndConsistency:
    """Test data integrity and consistency across test runs"""
    
    @pytest.mark.asyncio
    async def test_data_consistency_across_test_runs(self, test_data_manager):
        """
        Test data consistency across multiple test runs
        Requirements: Data consistency and reliability
        """
        # Create consistent test data
        target_configs = []
        for i in range(3):
            target = test_data_manager.create_test_target_config(f"consistency-target-{i}")
            target_configs.append(target)
        
        # Verify data consistency
        for i, target in enumerate(target_configs):
            assert target.name == f"consistency-target-{i}-{test_data_manager.test_session_id}"
            assert target.domain == f"consistency-target-{i}.test.example.com"
            assert target.ip_ranges == ["192.168.1.0/24", "10.0.0.0/24"]
            assert target.authorized_by == f"test-user-{test_data_manager.test_session_id}"
    
    @pytest.mark.asyncio
    async def test_data_uniqueness_guarantees(self, test_data_manager):
        """
        Test that generated test data maintains uniqueness
        Requirements: Data uniqueness and collision avoidance
        """
        # Create multiple instances of same type
        targets = [test_data_manager.create_test_target_config("unique-test") for _ in range(10)]
        exercises = [test_data_manager.create_test_exercise_result(targets[0]) for _ in range(10)]
        findings = [test_data_manager.create_test_security_finding("Unique Finding", Severity.HIGH) for _ in range(10)]
        
        # Verify uniqueness
        target_ids = [t.id for t in targets]
        exercise_ids = [e.exercise_id for e in exercises]
        finding_ids = [f.id for f in findings]
        
        assert len(set(target_ids)) == len(target_ids), "Target IDs should be unique"
        assert len(set(exercise_ids)) == len(exercise_ids), "Exercise IDs should be unique"
        assert len(set(finding_ids)) == len(finding_ids), "Finding IDs should be unique"
    
    @pytest.mark.asyncio
    async def test_data_relationship_integrity(self, test_data_manager, test_data_validator):
        """
        Test integrity of relationships between test data entities
        Requirements: Relational data integrity
        """
        # Create related test data
        target_config = test_data_manager.create_test_target_config("relationship-target")
        exercise_result = test_data_manager.create_test_exercise_result(target_config)
        
        # Verify relationships
        assert exercise_result.target_config.id == target_config.id
        assert exercise_result.target_config.name == target_config.name
        assert exercise_result.target_config.domain == target_config.domain
        
        # Validate relationship integrity
        target_errors = test_data_validator["validate_target_config"](target_config)
        exercise_errors = test_data_validator["validate_exercise_result"](exercise_result)
        
        assert not target_errors, f"Target validation failed: {target_errors}"
        assert not exercise_errors, f"Exercise validation failed: {exercise_errors}"
        
        # Verify findings belong to exercise
        for finding in exercise_result.findings:
            finding_errors = test_data_validator["validate_security_finding"](finding)
            assert not finding_errors, f"Finding validation failed: {finding_errors}"