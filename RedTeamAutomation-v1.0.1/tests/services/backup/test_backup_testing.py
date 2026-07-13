"""
Unit tests for backup testing service.
"""
import pytest
import asyncio
import tempfile
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, AsyncMock
import json

from src.services.backup.backup_testing import (
    BackupTestingService, TestResult, TestSchedule, TestType, TestStatus
)
from src.services.backup.backup_service import BackupService, BackupMetadata
from src.services.backup.disaster_recovery import DisasterRecoveryService


@pytest.fixture
def temp_test_dir():
    """Create temporary test directory."""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    shutil.rmtree(temp_dir)


@pytest.fixture
def mock_backup_service():
    """Create mock backup service."""
    service = Mock(spec=BackupService)
    
    # Mock successful backup
    test_backup = BackupMetadata(
        backup_id="test_backup_1",
        timestamp=datetime.now() - timedelta(hours=1),
        backup_type="full",
        size_bytes=2048,
        duration_seconds=30.0,
        status="success",
        files=["test_backup.tar.gz"],
        checksum="abc123"
    )
    
    service.list_backups.return_value = [test_backup]
    service.get_backup_info.return_value = test_backup
    service.verify_backup.return_value = asyncio.Future()
    service.verify_backup.return_value.set_result(True)
    
    return service


@pytest.fixture
def mock_recovery_service():
    """Create mock disaster recovery service."""
    service = Mock(spec=DisasterRecoveryService)
    
    service.test_recovery_plan.return_value = asyncio.Future()
    service.test_recovery_plan.return_value.set_result({
        "status": "success",
        "plan_id": "test_plan",
        "plan_name": "Test Plan",
        "prerequisites_check": [{"prerequisite": "test", "status": "pass"}],
        "steps_validation": [{"step": 1, "name": "test", "action": "test", "status": "valid"}],
        "estimated_duration": 15,
        "warnings": [],
        "errors": []
    })
    
    return service


@pytest.fixture
def testing_service(mock_backup_service, mock_recovery_service, temp_test_dir):
    """Create backup testing service instance."""
    service = BackupTestingService(mock_backup_service, mock_recovery_service)
    service.test_results_dir = Path(temp_test_dir)
    service.test_results_file = Path(temp_test_dir) / "test_results.json"
    service.schedules_file = Path(temp_test_dir) / "test_schedules.json"
    service._test_results_cache = []
    service._schedules_cache = []
    service._initialize_default_schedules()
    
    return service


class TestBackupTestingService:
    """Test backup testing service functionality."""
    
    def test_testing_service_initialization(self, testing_service, mock_backup_service, mock_recovery_service):
        """Test testing service initialization."""
        assert testing_service.backup_service == mock_backup_service
        assert testing_service.recovery_service == mock_recovery_service
        assert testing_service.test_results_dir.exists()
        assert len(testing_service._schedules_cache) >= 3  # Default schedules
    
    def test_generate_test_id(self, testing_service):
        """Test test ID generation."""
        test_id = testing_service._generate_test_id(TestType.INTEGRITY_CHECK)
        assert test_id.startswith("test_integrity_check_")
        assert len(test_id) > 20  # Should include timestamp
    
    async def test_run_integrity_check_success(self, testing_service):
        """Test successful integrity check."""
        # Mock Path.exists to return True for backup files
        with patch('pathlib.Path.exists', return_value=True):
            result = await testing_service.run_integrity_check("test_backup_1")
        
        assert isinstance(result, TestResult)
        assert result.test_type == TestType.INTEGRITY_CHECK
        assert result.backup_id == "test_backup_1"
        assert result.status in [TestStatus.PASSED, TestStatus.WARNING]
        assert result.success_rate > 0.0
        assert result.duration_seconds is not None
        assert len(result.details) > 0
    
    async def test_run_integrity_check_no_backups(self, testing_service, mock_backup_service):
        """Test integrity check with no backups available."""
        mock_backup_service.list_backups.return_value = []
        
        result = await testing_service.run_integrity_check()
        
        assert result.status == TestStatus.FAILED
        assert "No backups available" in result.errors[0]
        assert result.success_rate == 0.0
    
    async def test_run_integrity_check_no_successful_backups(self, testing_service, mock_backup_service):
        """Test integrity check with no successful backups."""
        failed_backup = BackupMetadata(
            backup_id="failed_backup",
            timestamp=datetime.now(),
            backup_type="full",
            size_bytes=0,
            duration_seconds=10.0,
            status="failed",
            files=[],
            checksum=None,
            error_message="Backup failed"
        )
        
        mock_backup_service.list_backups.return_value = [failed_backup]
        
        result = await testing_service.run_integrity_check()
        
        assert result.status == TestStatus.FAILED
        assert "No successful backups available" in result.errors[0]
    
    async def test_run_restore_test_success(self, testing_service):
        """Test successful restore test."""
        # Mock tarfile operations
        with patch('tarfile.open') as mock_tarfile, \
             patch('tempfile.mkdtemp') as mock_mkdtemp, \
             patch('shutil.rmtree') as mock_rmtree, \
             patch('pathlib.Path.rglob') as mock_rglob:
            
            # Setup mocks
            mock_mkdtemp.return_value = "/tmp/test_restore"
            mock_tar = Mock()
            mock_tarfile.return_value.__enter__.return_value = mock_tar
            
            # Mock extracted content
            mock_rglob.side_effect = [
                [Path("/tmp/test_restore/mongodb")],  # For expected_dirs check
                [Path("/tmp/test_restore/mongodb")],  # For mongodb_dirs
                [Path("/tmp/test_restore/mongodb/collection1.bson"), 
                 Path("/tmp/test_restore/mongodb/collection2.bson")]  # For bson_files
            ]
            
            result = await testing_service.run_restore_test("test_backup_1")
            
            assert isinstance(result, TestResult)
            assert result.test_type == TestType.RESTORE_TEST
            assert result.backup_id == "test_backup_1"
            assert result.status in [TestStatus.PASSED, TestStatus.WARNING]
            assert result.success_rate > 0.0
            assert "archive_extraction" in result.details
            assert "content_validation" in result.details
            assert "mongodb_validation" in result.details
    
    async def test_run_restore_test_no_backups(self, testing_service, mock_backup_service):
        """Test restore test with no backups available."""
        mock_backup_service.list_backups.return_value = []
        
        result = await testing_service.run_restore_test()
        
        assert result.status == TestStatus.FAILED
        assert "No successful backups available" in result.errors[0]
    
    async def test_run_recovery_plan_test_success(self, testing_service):
        """Test successful recovery plan test."""
        result = await testing_service.run_recovery_plan_test("test_plan")
        
        assert isinstance(result, TestResult)
        assert result.test_type == TestType.RECOVERY_PLAN_TEST
        assert result.status == TestStatus.PASSED
        assert result.success_rate == 1.0
        assert result.details["plan_id"] == "test_plan"
    
    async def test_run_recovery_plan_test_failure(self, testing_service, mock_recovery_service):
        """Test recovery plan test failure."""
        mock_recovery_service.test_recovery_plan.return_value = asyncio.Future()
        mock_recovery_service.test_recovery_plan.return_value.set_result({
            "status": "error",
            "plan_id": "test_plan",
            "plan_name": "Test Plan",
            "prerequisites_check": [],
            "steps_validation": [],
            "estimated_duration": 0,
            "warnings": [],
            "errors": ["Test error"]
        })
        
        result = await testing_service.run_recovery_plan_test("test_plan")
        
        assert result.status == TestStatus.FAILED
        assert result.success_rate == 0.0
        assert len(result.errors) > 0
    
    async def test_run_scheduled_tests(self, testing_service):
        """Test running scheduled tests."""
        # Create a schedule that should run now
        schedule = TestSchedule(
            schedule_id="test_schedule",
            name="Test Schedule",
            test_type=TestType.INTEGRITY_CHECK,
            frequency_hours=1,
            enabled=True,
            last_run=None,
            next_run=datetime.now() - timedelta(minutes=1)  # Should run
        )
        
        testing_service._schedules_cache.append(schedule)
        
        # Mock the test method
        with patch.object(testing_service, 'run_integrity_check') as mock_test:
            mock_result = TestResult(
                test_id="mock_test",
                test_type=TestType.INTEGRITY_CHECK,
                backup_id=None,
                start_time=datetime.now(),
                end_time=datetime.now(),
                status=TestStatus.PASSED,
                duration_seconds=10.0,
                success_rate=1.0,
                details={},
                errors=[],
                warnings=[],
                recommendations=[]
            )
            mock_test.return_value = mock_result
            
            await testing_service.run_scheduled_tests()
            
            mock_test.assert_called_once()
            assert schedule.last_run is not None
            assert schedule.next_run > datetime.now()
    
    async def test_cleanup_old_test_results(self, testing_service):
        """Test cleanup of old test results."""
        # Add old test result
        old_result = TestResult(
            test_id="old_test",
            test_type=TestType.INTEGRITY_CHECK,
            backup_id=None,
            start_time=datetime.now() - timedelta(days=35),  # Older than retention
            end_time=datetime.now() - timedelta(days=35),
            status=TestStatus.PASSED,
            duration_seconds=10.0,
            success_rate=1.0,
            details={},
            errors=[],
            warnings=[],
            recommendations=[]
        )
        
        # Add recent test result
        recent_result = TestResult(
            test_id="recent_test",
            test_type=TestType.INTEGRITY_CHECK,
            backup_id=None,
            start_time=datetime.now() - timedelta(days=1),  # Within retention
            end_time=datetime.now() - timedelta(days=1),
            status=TestStatus.PASSED,
            duration_seconds=10.0,
            success_rate=1.0,
            details={},
            errors=[],
            warnings=[],
            recommendations=[]
        )
        
        testing_service._test_results_cache.extend([old_result, recent_result])
        
        await testing_service._cleanup_old_test_results()
        
        # Old result should be removed
        assert old_result not in testing_service._test_results_cache
        # Recent result should remain
        assert recent_result in testing_service._test_results_cache
    
    def test_get_test_results(self, testing_service):
        """Test getting test results."""
        # Add test results
        result1 = TestResult(
            test_id="test_1",
            test_type=TestType.INTEGRITY_CHECK,
            backup_id=None,
            start_time=datetime.now() - timedelta(hours=2),
            end_time=datetime.now() - timedelta(hours=2),
            status=TestStatus.PASSED,
            duration_seconds=10.0,
            success_rate=1.0,
            details={},
            errors=[],
            warnings=[],
            recommendations=[]
        )
        
        result2 = TestResult(
            test_id="test_2",
            test_type=TestType.RESTORE_TEST,
            backup_id=None,
            start_time=datetime.now() - timedelta(hours=1),
            end_time=datetime.now() - timedelta(hours=1),
            status=TestStatus.FAILED,
            duration_seconds=15.0,
            success_rate=0.0,
            details={},
            errors=["Test error"],
            warnings=[],
            recommendations=[]
        )
        
        testing_service._test_results_cache.extend([result1, result2])
        
        # Test getting all results
        all_results = testing_service.get_test_results()
        assert len(all_results) >= 2
        # Should be sorted by start time, most recent first
        assert all_results[0].test_id == "test_2"
        
        # Test filtering by type
        integrity_results = testing_service.get_test_results(TestType.INTEGRITY_CHECK)
        assert len(integrity_results) >= 1
        assert all(r.test_type == TestType.INTEGRITY_CHECK for r in integrity_results)
        
        # Test limit
        limited_results = testing_service.get_test_results(limit=1)
        assert len(limited_results) == 1
    
    def test_get_test_summary(self, testing_service):
        """Test getting test summary."""
        # Add test results
        passed_result = TestResult(
            test_id="passed_test",
            test_type=TestType.INTEGRITY_CHECK,
            backup_id=None,
            start_time=datetime.now() - timedelta(hours=1),
            end_time=datetime.now() - timedelta(hours=1),
            status=TestStatus.PASSED,
            duration_seconds=10.0,
            success_rate=1.0,
            details={},
            errors=[],
            warnings=[],
            recommendations=[]
        )
        
        failed_result = TestResult(
            test_id="failed_test",
            test_type=TestType.RESTORE_TEST,
            backup_id=None,
            start_time=datetime.now() - timedelta(minutes=30),
            end_time=datetime.now() - timedelta(minutes=30),
            status=TestStatus.FAILED,
            duration_seconds=5.0,
            success_rate=0.0,
            details={},
            errors=["Test failed"],
            warnings=[],
            recommendations=[]
        )
        
        testing_service._test_results_cache.extend([passed_result, failed_result])
        
        summary = testing_service.get_test_summary()
        
        assert summary["total_tests"] >= 2
        assert 0.0 <= summary["success_rate"] <= 1.0
        assert summary["latest_test"] is not None
        assert "test_types" in summary
        assert "recent_failures" in summary
        assert len(summary["recent_failures"]) >= 1
    
    def test_create_test_schedule(self, testing_service):
        """Test creating test schedule."""
        schedule = testing_service.create_test_schedule(
            name="Custom Test",
            test_type=TestType.INTEGRITY_CHECK,
            frequency_hours=12,
            enabled=True
        )
        
        assert isinstance(schedule, TestSchedule)
        assert schedule.name == "Custom Test"
        assert schedule.test_type == TestType.INTEGRITY_CHECK
        assert schedule.frequency_hours == 12
        assert schedule.enabled is True
        assert schedule in testing_service._schedules_cache
    
    def test_update_test_schedule(self, testing_service):
        """Test updating test schedule."""
        # Create schedule
        schedule = testing_service.create_test_schedule(
            name="Test Schedule",
            test_type=TestType.INTEGRITY_CHECK,
            frequency_hours=24
        )
        
        # Update schedule
        success = testing_service.update_test_schedule(
            schedule.schedule_id,
            name="Updated Schedule",
            frequency_hours=12,
            enabled=False
        )
        
        assert success is True
        assert schedule.name == "Updated Schedule"
        assert schedule.frequency_hours == 12
        assert schedule.enabled is False
        
        # Test updating non-existent schedule
        success = testing_service.update_test_schedule("non_existent", name="Test")
        assert success is False
    
    def test_delete_test_schedule(self, testing_service):
        """Test deleting test schedule."""
        # Create schedule
        schedule = testing_service.create_test_schedule(
            name="Test Schedule",
            test_type=TestType.INTEGRITY_CHECK,
            frequency_hours=24
        )
        
        schedule_id = schedule.schedule_id
        
        # Delete schedule
        success = testing_service.delete_test_schedule(schedule_id)
        assert success is True
        assert schedule not in testing_service._schedules_cache
        
        # Test deleting non-existent schedule
        success = testing_service.delete_test_schedule("non_existent")
        assert success is False
    
    def test_get_test_schedules(self, testing_service):
        """Test getting test schedules."""
        schedules = testing_service.get_test_schedules()
        
        # Should have default schedules
        assert len(schedules) >= 3
        
        # Should be a copy, not the original list
        assert schedules is not testing_service._schedules_cache
    
    async def test_run_full_system_test(self, testing_service):
        """Test running full system test."""
        # Mock individual test methods
        with patch.object(testing_service, 'run_integrity_check') as mock_integrity, \
             patch.object(testing_service, 'run_restore_test') as mock_restore, \
             patch.object(testing_service, 'run_recovery_plan_test') as mock_recovery:
            
            # Setup mock results
            mock_integrity.return_value = TestResult(
                test_id="integrity_test",
                test_type=TestType.INTEGRITY_CHECK,
                backup_id=None,
                start_time=datetime.now(),
                end_time=datetime.now(),
                status=TestStatus.PASSED,
                duration_seconds=10.0,
                success_rate=1.0,
                details={},
                errors=[],
                warnings=[],
                recommendations=[]
            )
            
            mock_restore.return_value = TestResult(
                test_id="restore_test",
                test_type=TestType.RESTORE_TEST,
                backup_id=None,
                start_time=datetime.now(),
                end_time=datetime.now(),
                status=TestStatus.WARNING,
                duration_seconds=20.0,
                success_rate=0.8,
                details={},
                errors=[],
                warnings=["Minor issue"],
                recommendations=[]
            )
            
            mock_recovery.return_value = TestResult(
                test_id="recovery_test",
                test_type=TestType.RECOVERY_PLAN_TEST,
                backup_id=None,
                start_time=datetime.now(),
                end_time=datetime.now(),
                status=TestStatus.PASSED,
                duration_seconds=15.0,
                success_rate=1.0,
                details={},
                errors=[],
                warnings=[],
                recommendations=[]
            )
            
            result = await testing_service.run_full_system_test()
            
            assert isinstance(result, TestResult)
            assert result.test_type == TestType.FULL_SYSTEM_TEST
            assert result.status in [TestStatus.PASSED, TestStatus.WARNING]
            assert result.success_rate > 0.0
            assert "integrity_check" in result.details
            assert "restore_test" in result.details
            assert "recovery_plan_test" in result.details
            
            # Verify all individual tests were called
            mock_integrity.assert_called_once()
            mock_restore.assert_called_once()
            mock_recovery.assert_called_once()


@pytest.mark.asyncio
class TestBackupTestingIntegration:
    """Integration tests for backup testing service."""
    
    async def test_test_results_persistence(self, testing_service):
        """Test that test results are properly saved and loaded."""
        # Add test result
        test_result = TestResult(
            test_id="persistence_test",
            test_type=TestType.INTEGRITY_CHECK,
            backup_id="test_backup",
            start_time=datetime.now(),
            end_time=datetime.now(),
            status=TestStatus.PASSED,
            duration_seconds=10.0,
            success_rate=1.0,
            details={"test": "data"},
            errors=[],
            warnings=[],
            recommendations=[]
        )
        
        testing_service._test_results_cache.append(test_result)
        testing_service._save_test_results()
        
        # Create new service instance to test loading
        new_service = BackupTestingService(testing_service.backup_service, testing_service.recovery_service)
        new_service.test_results_file = testing_service.test_results_file
        new_service._load_test_results()
        
        # Check that result was loaded
        loaded_results = new_service.get_test_results()
        assert len(loaded_results) >= 1
        
        # Find our test result
        found_result = None
        for result in loaded_results:
            if result.test_id == "persistence_test":
                found_result = result
                break
        
        assert found_result is not None
        assert found_result.test_type == TestType.INTEGRITY_CHECK
        assert found_result.status == TestStatus.PASSED
        assert found_result.success_rate == 1.0
        assert found_result.details["test"] == "data"
    
    async def test_schedules_persistence(self, testing_service):
        """Test that test schedules are properly saved and loaded."""
        # Create custom schedule
        schedule = testing_service.create_test_schedule(
            name="Persistence Test",
            test_type=TestType.RESTORE_TEST,
            frequency_hours=6,
            enabled=False
        )
        
        # Create new service instance to test loading
        new_service = BackupTestingService(testing_service.backup_service, testing_service.recovery_service)
        new_service.schedules_file = testing_service.schedules_file
        new_service._load_schedules()
        
        # Check that schedule was loaded
        loaded_schedules = new_service.get_test_schedules()
        
        # Find our test schedule
        found_schedule = None
        for sched in loaded_schedules:
            if sched.name == "Persistence Test":
                found_schedule = sched
                break
        
        assert found_schedule is not None
        assert found_schedule.test_type == TestType.RESTORE_TEST
        assert found_schedule.frequency_hours == 6
        assert found_schedule.enabled is False