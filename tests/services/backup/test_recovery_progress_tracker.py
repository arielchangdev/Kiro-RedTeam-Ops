"""
Unit tests for recovery progress tracker.
"""
import pytest
import tempfile
import json
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock

from src.services.backup.recovery_progress_tracker import (
    RecoveryProgressTracker, RecoveryProgress, ProgressStep, 
    ProgressStatus, VerificationStatus, RecoveryVerificationService
)


@pytest.fixture
def temp_progress_file():
    """Create temporary progress file."""
    with tempfile.NamedTemporaryFile(mode='w', delete=False, suffix='.json') as f:
        yield f.name
    Path(f.name).unlink(missing_ok=True)


@pytest.fixture
def progress_tracker(temp_progress_file):
    """Create progress tracker instance."""
    return RecoveryProgressTracker(temp_progress_file)


@pytest.fixture
def sample_steps():
    """Create sample recovery steps."""
    return [
        {
            "name": "驗證備份",
            "description": "檢查備份檔案完整性"
        },
        {
            "name": "停止服務",
            "description": "停止所有相關服務"
        },
        {
            "name": "恢復資料",
            "description": "從備份恢復資料"
        },
        {
            "name": "啟動服務",
            "description": "重新啟動所有服務"
        },
        {
            "name": "驗證系統",
            "description": "驗證系統功能正常"
        }
    ]


class TestRecoveryProgressTracker:
    """Test recovery progress tracker functionality."""
    
    def test_initialization(self, progress_tracker, temp_progress_file):
        """Test progress tracker initialization."""
        assert progress_tracker.progress_file == Path(temp_progress_file)
        assert len(progress_tracker._active_recoveries) == 0
        assert len(progress_tracker._progress_callbacks) == 0
        assert len(progress_tracker._verification_callbacks) == 0
    
    def test_start_recovery_tracking(self, progress_tracker, sample_steps):
        """Test starting recovery tracking."""
        recovery_id = "test_recovery_1"
        plan_id = "test_plan"
        
        recovery = progress_tracker.start_recovery_tracking(recovery_id, plan_id, sample_steps)
        
        assert isinstance(recovery, RecoveryProgress)
        assert recovery.recovery_id == recovery_id
        assert recovery.plan_id == plan_id
        assert recovery.overall_status == ProgressStatus.PENDING
        assert recovery.overall_progress == 0.0
        assert len(recovery.steps) == len(sample_steps)
        
        # Check that recovery is stored
        assert recovery_id in progress_tracker._active_recoveries
        
        # Check step initialization
        for i, step in enumerate(recovery.steps):
            assert step.step_id == f"step_{i+1}"
            assert step.name == sample_steps[i]["name"]
            assert step.description == sample_steps[i]["description"]
            assert step.status == ProgressStatus.PENDING
            assert step.progress_percentage == 0.0
    
    def test_update_step_progress_start(self, progress_tracker, sample_steps):
        """Test updating step progress when starting."""
        recovery_id = "test_recovery_1"
        recovery = progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        # Start first step
        success = progress_tracker.update_step_progress(
            recovery_id, "step_1", ProgressStatus.IN_PROGRESS, 25.0
        )
        
        assert success is True
        
        # Check step update
        step = recovery.steps[0]
        assert step.status == ProgressStatus.IN_PROGRESS
        assert step.progress_percentage == 25.0
        assert step.start_time is not None
        assert step.end_time is None
        
        # Check overall progress update
        assert recovery.current_step == "step_1"
        assert recovery.overall_status == ProgressStatus.IN_PROGRESS
        assert recovery.overall_progress > 0
    
    def test_update_step_progress_complete(self, progress_tracker, sample_steps):
        """Test updating step progress when completing."""
        recovery_id = "test_recovery_1"
        recovery = progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        # Start and complete first step
        progress_tracker.update_step_progress(recovery_id, "step_1", ProgressStatus.IN_PROGRESS)
        success = progress_tracker.update_step_progress(recovery_id, "step_1", ProgressStatus.COMPLETED)
        
        assert success is True
        
        # Check step completion
        step = recovery.steps[0]
        assert step.status == ProgressStatus.COMPLETED
        assert step.progress_percentage == 100.0
        assert step.start_time is not None
        assert step.end_time is not None
        
        # Check overall progress
        expected_progress = (1 / len(sample_steps)) * 100
        assert abs(recovery.overall_progress - expected_progress) < 1.0
    
    def test_update_step_progress_with_error(self, progress_tracker, sample_steps):
        """Test updating step progress with error."""
        recovery_id = "test_recovery_1"
        recovery = progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        error_message = "測試錯誤訊息"
        success = progress_tracker.update_step_progress(
            recovery_id, "step_1", ProgressStatus.FAILED, error_message=error_message
        )
        
        assert success is True
        
        # Check error handling
        step = recovery.steps[0]
        assert step.status == ProgressStatus.FAILED
        assert step.error_message == error_message
        assert step.end_time is not None
        
        # Check overall status
        assert recovery.overall_status == ProgressStatus.FAILED
    
    def test_update_nonexistent_recovery(self, progress_tracker):
        """Test updating progress for non-existent recovery."""
        success = progress_tracker.update_step_progress(
            "nonexistent", "step_1", ProgressStatus.IN_PROGRESS
        )
        
        assert success is False
    
    def test_update_nonexistent_step(self, progress_tracker, sample_steps):
        """Test updating progress for non-existent step."""
        recovery_id = "test_recovery_1"
        progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        success = progress_tracker.update_step_progress(
            recovery_id, "nonexistent_step", ProgressStatus.IN_PROGRESS
        )
        
        assert success is False
    
    def test_step_verification(self, progress_tracker, sample_steps):
        """Test step verification functionality."""
        recovery_id = "test_recovery_1"
        recovery = progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        # Start verification
        success = progress_tracker.start_step_verification(recovery_id, "step_1")
        assert success is True
        
        step = recovery.steps[0]
        assert step.verification_status == VerificationStatus.VERIFYING
        
        # Complete verification successfully
        verification_details = {"check1": "passed", "check2": "passed"}
        success = progress_tracker.complete_step_verification(
            recovery_id, "step_1", True, verification_details
        )
        assert success is True
        
        assert step.verification_status == VerificationStatus.PASSED
        assert step.verification_details == verification_details
        
        # Test failed verification
        progress_tracker.start_step_verification(recovery_id, "step_2")
        success = progress_tracker.complete_step_verification(
            recovery_id, "step_2", False, {"error": "驗證失敗"}
        )
        assert success is True
        
        step2 = recovery.steps[1]
        assert step2.verification_status == VerificationStatus.FAILED
        assert step2.verification_details["error"] == "驗證失敗"
    
    def test_complete_recovery_success(self, progress_tracker, sample_steps):
        """Test completing recovery successfully."""
        recovery_id = "test_recovery_1"
        recovery = progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        success = progress_tracker.complete_recovery(recovery_id, True)
        assert success is True
        
        assert recovery.overall_status == ProgressStatus.COMPLETED
        assert recovery.overall_progress == 100.0
        assert recovery.end_time is not None
        assert recovery.current_step is None
    
    def test_complete_recovery_failure(self, progress_tracker, sample_steps):
        """Test completing recovery with failure."""
        recovery_id = "test_recovery_1"
        recovery = progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        # Start a step to test error handling
        progress_tracker.update_step_progress(recovery_id, "step_1", ProgressStatus.IN_PROGRESS)
        
        error_message = "恢復失敗"
        success = progress_tracker.complete_recovery(recovery_id, False, error_message)
        assert success is True
        
        assert recovery.overall_status == ProgressStatus.FAILED
        assert recovery.overall_progress == 100.0
        assert recovery.end_time is not None
        
        # Check that error is added to last active step
        step = recovery.steps[0]
        assert step.status == ProgressStatus.FAILED
        assert step.error_message == error_message
    
    def test_get_recovery_progress(self, progress_tracker, sample_steps):
        """Test getting recovery progress."""
        recovery_id = "test_recovery_1"
        original_recovery = progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        retrieved_recovery = progress_tracker.get_recovery_progress(recovery_id)
        
        assert retrieved_recovery is not None
        assert retrieved_recovery.recovery_id == recovery_id
        assert retrieved_recovery == original_recovery
        
        # Test non-existent recovery
        nonexistent = progress_tracker.get_recovery_progress("nonexistent")
        assert nonexistent is None
    
    def test_list_active_recoveries(self, progress_tracker, sample_steps):
        """Test listing active recoveries."""
        # Create multiple recoveries
        recovery1 = progress_tracker.start_recovery_tracking("recovery_1", "plan_1", sample_steps)
        recovery2 = progress_tracker.start_recovery_tracking("recovery_2", "plan_2", sample_steps)
        recovery3 = progress_tracker.start_recovery_tracking("recovery_3", "plan_3", sample_steps)
        
        # Complete one recovery
        progress_tracker.complete_recovery("recovery_2", True)
        
        active_recoveries = progress_tracker.list_active_recoveries()
        
        assert len(active_recoveries) == 2
        active_ids = [r.recovery_id for r in active_recoveries]
        assert "recovery_1" in active_ids
        assert "recovery_3" in active_ids
        assert "recovery_2" not in active_ids  # Completed, not active
    
    def test_list_all_recoveries(self, progress_tracker, sample_steps):
        """Test listing all recoveries."""
        # Create multiple recoveries
        recovery1 = progress_tracker.start_recovery_tracking("recovery_1", "plan_1", sample_steps)
        recovery2 = progress_tracker.start_recovery_tracking("recovery_2", "plan_2", sample_steps)
        
        # Complete one recovery
        progress_tracker.complete_recovery("recovery_2", True)
        
        all_recoveries = progress_tracker.list_all_recoveries()
        
        assert len(all_recoveries) == 2
        
        # Should be sorted by start time, most recent first
        assert all_recoveries[0].recovery_id == "recovery_2"  # More recent
        assert all_recoveries[1].recovery_id == "recovery_1"
    
    def test_progress_callbacks(self, progress_tracker, sample_steps):
        """Test progress callbacks."""
        recovery_id = "test_recovery_1"
        recovery = progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        # Add callback
        callback_called = []
        def test_callback(step):
            callback_called.append(step.step_id)
        
        progress_tracker.add_progress_callback(recovery_id, test_callback)
        
        # Update progress to trigger callback
        progress_tracker.update_step_progress(recovery_id, "step_1", ProgressStatus.IN_PROGRESS)
        
        assert len(callback_called) == 1
        assert callback_called[0] == "step_1"
    
    def test_verification_callbacks(self, progress_tracker, sample_steps):
        """Test verification callbacks."""
        recovery_id = "test_recovery_1"
        recovery = progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        # Add callback
        callback_called = []
        def test_callback(step):
            callback_called.append((step.step_id, step.verification_status))
        
        progress_tracker.add_verification_callback(recovery_id, test_callback)
        
        # Complete verification to trigger callback
        progress_tracker.start_step_verification(recovery_id, "step_1")
        progress_tracker.complete_step_verification(recovery_id, "step_1", True)
        
        assert len(callback_called) == 1
        assert callback_called[0] == ("step_1", VerificationStatus.PASSED)
    
    def test_remove_callbacks(self, progress_tracker, sample_steps):
        """Test removing callbacks."""
        recovery_id = "test_recovery_1"
        progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        # Add callbacks
        progress_tracker.add_progress_callback(recovery_id, lambda x: None)
        progress_tracker.add_verification_callback(recovery_id, lambda x: None)
        
        assert recovery_id in progress_tracker._progress_callbacks
        assert recovery_id in progress_tracker._verification_callbacks
        
        # Remove callbacks
        progress_tracker.remove_callbacks(recovery_id)
        
        assert recovery_id not in progress_tracker._progress_callbacks
        assert recovery_id not in progress_tracker._verification_callbacks
    
    def test_overall_progress_calculation(self, progress_tracker, sample_steps):
        """Test overall progress calculation."""
        recovery_id = "test_recovery_1"
        recovery = progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        total_steps = len(sample_steps)
        
        # Complete first step
        progress_tracker.update_step_progress(recovery_id, "step_1", ProgressStatus.COMPLETED)
        expected_progress = (1 / total_steps) * 100
        assert abs(recovery.overall_progress - expected_progress) < 1.0
        
        # Start second step with 50% progress
        progress_tracker.update_step_progress(recovery_id, "step_2", ProgressStatus.IN_PROGRESS, 50.0)
        step_weight = 100 / total_steps
        expected_progress = (1 / total_steps) * 100 + (50 / 100) * step_weight
        assert abs(recovery.overall_progress - expected_progress) < 1.0
        
        # Complete second step
        progress_tracker.update_step_progress(recovery_id, "step_2", ProgressStatus.COMPLETED)
        expected_progress = (2 / total_steps) * 100
        assert abs(recovery.overall_progress - expected_progress) < 1.0
    
    def test_persistence(self, progress_tracker, sample_steps, temp_progress_file):
        """Test progress persistence to file."""
        recovery_id = "test_recovery_1"
        recovery = progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        # Update some progress
        progress_tracker.update_step_progress(recovery_id, "step_1", ProgressStatus.COMPLETED)
        progress_tracker.update_step_progress(recovery_id, "step_2", ProgressStatus.IN_PROGRESS, 75.0)
        
        # Create new tracker instance to test loading
        new_tracker = RecoveryProgressTracker(temp_progress_file)
        
        # Check that progress was loaded
        loaded_recovery = new_tracker.get_recovery_progress(recovery_id)
        assert loaded_recovery is not None
        assert loaded_recovery.recovery_id == recovery_id
        assert loaded_recovery.plan_id == "test_plan"
        assert len(loaded_recovery.steps) == len(sample_steps)
        
        # Check step states
        assert loaded_recovery.steps[0].status == ProgressStatus.COMPLETED
        assert loaded_recovery.steps[1].status == ProgressStatus.IN_PROGRESS
        assert loaded_recovery.steps[1].progress_percentage == 75.0
    
    def test_cleanup_old_records(self, progress_tracker, sample_steps):
        """Test cleanup of old recovery records."""
        # Create old recovery
        old_recovery = progress_tracker.start_recovery_tracking("old_recovery", "test_plan", sample_steps)
        old_recovery.start_time = datetime.now() - timedelta(days=35)
        old_recovery.end_time = datetime.now() - timedelta(days=35)
        old_recovery.overall_status = ProgressStatus.COMPLETED
        
        # Create recent recovery
        recent_recovery = progress_tracker.start_recovery_tracking("recent_recovery", "test_plan", sample_steps)
        
        # Run cleanup
        progress_tracker.cleanup_old_records(days=30)
        
        # Check that old recovery was removed
        assert progress_tracker.get_recovery_progress("old_recovery") is None
        assert progress_tracker.get_recovery_progress("recent_recovery") is not None
    
    def test_get_recovery_statistics(self, progress_tracker, sample_steps):
        """Test getting recovery statistics."""
        # Create multiple recoveries with different statuses
        recovery1 = progress_tracker.start_recovery_tracking("recovery_1", "plan_1", sample_steps)
        recovery2 = progress_tracker.start_recovery_tracking("recovery_2", "plan_2", sample_steps)
        recovery3 = progress_tracker.start_recovery_tracking("recovery_3", "plan_3", sample_steps)
        
        # Complete some recoveries
        progress_tracker.complete_recovery("recovery_1", True)
        progress_tracker.complete_recovery("recovery_2", False)
        # recovery_3 remains active
        
        stats = progress_tracker.get_recovery_statistics()
        
        assert stats["total_recoveries"] == 3
        assert stats["successful_recoveries"] == 1
        assert stats["failed_recoveries"] == 1
        assert stats["active_recoveries"] == 1
        assert stats["success_rate"] == (1/3) * 100
        assert stats["average_recovery_time_seconds"] is not None


class TestRecoveryVerificationService:
    """Test recovery verification service functionality."""
    
    @pytest.fixture
    def verification_service(self, progress_tracker):
        """Create verification service instance."""
        return RecoveryVerificationService(progress_tracker)
    
    async def test_verify_recovery_step_success(self, verification_service, progress_tracker, sample_steps):
        """Test successful recovery step verification."""
        recovery_id = "test_recovery"
        progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        # Mock verification method
        with patch.object(verification_service, '_verify_backup_step', 
                         return_value={"passed": True, "details": {"backup_valid": True}}):
            
            result = await verification_service.verify_recovery_step(
                recovery_id, "step_1", "verify_backup"
            )
            
            assert result is True
            
            # Check that verification was recorded
            recovery = progress_tracker.get_recovery_progress(recovery_id)
            step = recovery.steps[0]
            assert step.verification_status == VerificationStatus.PASSED
            assert step.verification_details["backup_valid"] is True
    
    async def test_verify_recovery_step_failure(self, verification_service, progress_tracker, sample_steps):
        """Test failed recovery step verification."""
        recovery_id = "test_recovery"
        progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        # Mock verification method to fail
        with patch.object(verification_service, '_verify_backup_step', 
                         return_value={"passed": False, "details": {"error": "備份損壞"}}):
            
            result = await verification_service.verify_recovery_step(
                recovery_id, "step_1", "verify_backup"
            )
            
            assert result is False
            
            # Check that verification failure was recorded
            recovery = progress_tracker.get_recovery_progress(recovery_id)
            step = recovery.steps[0]
            assert step.verification_status == VerificationStatus.FAILED
            assert step.verification_details["error"] == "備份損壞"
    
    async def test_verify_recovery_step_unknown_type(self, verification_service, progress_tracker, sample_steps):
        """Test verification with unknown verification type."""
        recovery_id = "test_recovery"
        progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        result = await verification_service.verify_recovery_step(
            recovery_id, "step_1", "unknown_verification_type"
        )
        
        assert result is False
        
        # Check that verification failure was recorded
        recovery = progress_tracker.get_recovery_progress(recovery_id)
        step = recovery.steps[0]
        assert step.verification_status == VerificationStatus.FAILED
    
    async def test_verification_methods(self, verification_service):
        """Test individual verification methods."""
        # Test backup verification
        result = await verification_service._verify_backup_step(backup_id="test_backup")
        assert result["passed"] is True
        assert "backup_verified" in result["details"]
        
        # Test database verification
        result = await verification_service._verify_database_step()
        assert result["passed"] is True
        assert "database_healthy" in result["details"]
        
        # Test services verification
        result = await verification_service._verify_services_step()
        assert result["passed"] is True
        assert "services_running" in result["details"]
        
        # Test network verification
        result = await verification_service._verify_network_step()
        assert result["passed"] is True
        assert "network_connectivity" in result["details"]
        
        # Test config verification
        result = await verification_service._verify_config_step()
        assert result["passed"] is True
        assert "config_valid" in result["details"]
        
        # Test system health verification
        result = await verification_service._verify_system_health_step()
        assert result["passed"] is True
        assert "system_healthy" in result["details"]


@pytest.mark.asyncio
class TestRecoveryProgressIntegration:
    """Integration tests for recovery progress tracking."""
    
    async def test_complete_recovery_workflow(self, progress_tracker, sample_steps):
        """Test complete recovery workflow with progress tracking."""
        recovery_id = "integration_test"
        recovery = progress_tracker.start_recovery_tracking(recovery_id, "test_plan", sample_steps)
        
        # Simulate recovery workflow
        for i, step_info in enumerate(sample_steps):
            step_id = f"step_{i+1}"
            
            # Start step
            progress_tracker.update_step_progress(recovery_id, step_id, ProgressStatus.IN_PROGRESS)
            
            # Simulate progress updates
            for progress in [25, 50, 75, 100]:
                progress_tracker.update_step_progress(recovery_id, step_id, ProgressStatus.IN_PROGRESS, progress)
            
            # Complete step
            progress_tracker.update_step_progress(recovery_id, step_id, ProgressStatus.COMPLETED)
            
            # Verify step
            progress_tracker.start_step_verification(recovery_id, step_id)
            progress_tracker.complete_step_verification(recovery_id, step_id, True)
        
        # Complete recovery
        progress_tracker.complete_recovery(recovery_id, True)
        
        # Verify final state
        final_recovery = progress_tracker.get_recovery_progress(recovery_id)
        assert final_recovery.overall_status == ProgressStatus.COMPLETED
        assert final_recovery.overall_progress == 100.0
        assert final_recovery.end_time is not None
        
        # Check all steps are completed and verified
        for step in final_recovery.steps:
            assert step.status == ProgressStatus.COMPLETED
            assert step.verification_status == VerificationStatus.PASSED
            assert step.progress_percentage == 100.0