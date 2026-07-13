"""
Backup testing service for automated backup verification and recovery testing.
"""
import asyncio
import logging
import tempfile
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import json

from .backup_service import BackupService, BackupMetadata
from .disaster_recovery import DisasterRecoveryService, RecoveryExecution, RecoveryStatus
from src.core.config.database import db_manager


class TestType(Enum):
    """Type of backup test."""
    INTEGRITY_CHECK = "integrity_check"
    RESTORE_TEST = "restore_test"
    RECOVERY_PLAN_TEST = "recovery_plan_test"
    FULL_SYSTEM_TEST = "full_system_test"


class TestStatus(Enum):
    """Status of backup test."""
    NOT_STARTED = "not_started"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"


@dataclass
class TestResult:
    """Result of a backup test."""
    test_id: str
    test_type: TestType
    backup_id: Optional[str]
    start_time: datetime
    end_time: Optional[datetime]
    status: TestStatus
    duration_seconds: Optional[float]
    success_rate: float  # 0.0 to 1.0
    details: Dict[str, Any]
    errors: List[str]
    warnings: List[str]
    recommendations: List[str]


@dataclass
class TestSchedule:
    """Schedule for automated backup testing."""
    schedule_id: str
    name: str
    test_type: TestType
    frequency_hours: int
    enabled: bool
    last_run: Optional[datetime]
    next_run: Optional[datetime]
    retention_days: int = 30


class BackupTestingService:
    """Service for automated backup testing and verification."""
    
    def __init__(self, backup_service: Optional[BackupService] = None, 
                 recovery_service: Optional[DisasterRecoveryService] = None):
        self.backup_service = backup_service or BackupService()
        self.recovery_service = recovery_service or DisasterRecoveryService(self.backup_service)
        self.logger = logging.getLogger(__name__)
        
        # Test results storage
        self.test_results_dir = Path("data/backup_tests")
        self.test_results_dir.mkdir(parents=True, exist_ok=True)
        
        self.test_results_file = self.test_results_dir / "test_results.json"
        self._test_results_cache: List[TestResult] = []
        self._load_test_results()
        
        # Test schedules
        self.schedules_file = self.test_results_dir / "test_schedules.json"
        self._schedules_cache: List[TestSchedule] = []
        self._load_schedules()
        
        # Initialize default schedules
        self._initialize_default_schedules()
    
    def _load_test_results(self):
        """Load test results from file."""
        try:
            if self.test_results_file.exists():
                with open(self.test_results_file, 'r') as f:
                    data = json.load(f)
                    self._test_results_cache = [
                        TestResult(
                            test_id=item['test_id'],
                            test_type=TestType(item['test_type']),
                            backup_id=item.get('backup_id'),
                            start_time=datetime.fromisoformat(item['start_time']),
                            end_time=datetime.fromisoformat(item['end_time']) if item.get('end_time') else None,
                            status=TestStatus(item['status']),
                            duration_seconds=item.get('duration_seconds'),
                            success_rate=item.get('success_rate', 0.0),
                            details=item.get('details', {}),
                            errors=item.get('errors', []),
                            warnings=item.get('warnings', []),
                            recommendations=item.get('recommendations', [])
                        )
                        for item in data
                    ]
        except Exception as e:
            self.logger.warning(f"Failed to load test results: {e}")
            self._test_results_cache = []
    
    def _save_test_results(self):
        """Save test results to file."""
        try:
            data = []
            for result in self._test_results_cache:
                item = {
                    'test_id': result.test_id,
                    'test_type': result.test_type.value,
                    'backup_id': result.backup_id,
                    'start_time': result.start_time.isoformat(),
                    'end_time': result.end_time.isoformat() if result.end_time else None,
                    'status': result.status.value,
                    'duration_seconds': result.duration_seconds,
                    'success_rate': result.success_rate,
                    'details': result.details,
                    'errors': result.errors,
                    'warnings': result.warnings,
                    'recommendations': result.recommendations
                }
                data.append(item)
            
            with open(self.test_results_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            self.logger.error(f"Failed to save test results: {e}")
    
    def _load_schedules(self):
        """Load test schedules from file."""
        try:
            if self.schedules_file.exists():
                with open(self.schedules_file, 'r') as f:
                    data = json.load(f)
                    self._schedules_cache = [
                        TestSchedule(
                            schedule_id=item['schedule_id'],
                            name=item['name'],
                            test_type=TestType(item['test_type']),
                            frequency_hours=item['frequency_hours'],
                            enabled=item['enabled'],
                            last_run=datetime.fromisoformat(item['last_run']) if item.get('last_run') else None,
                            next_run=datetime.fromisoformat(item['next_run']) if item.get('next_run') else None,
                            retention_days=item.get('retention_days', 30)
                        )
                        for item in data
                    ]
        except Exception as e:
            self.logger.warning(f"Failed to load test schedules: {e}")
            self._schedules_cache = []
    
    def _save_schedules(self):
        """Save test schedules to file."""
        try:
            data = []
            for schedule in self._schedules_cache:
                item = {
                    'schedule_id': schedule.schedule_id,
                    'name': schedule.name,
                    'test_type': schedule.test_type.value,
                    'frequency_hours': schedule.frequency_hours,
                    'enabled': schedule.enabled,
                    'last_run': schedule.last_run.isoformat() if schedule.last_run else None,
                    'next_run': schedule.next_run.isoformat() if schedule.next_run else None,
                    'retention_days': schedule.retention_days
                }
                data.append(item)
            
            with open(self.schedules_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            self.logger.error(f"Failed to save test schedules: {e}")
    
    def _initialize_default_schedules(self):
        """Initialize default test schedules."""
        default_schedules = [
            TestSchedule(
                schedule_id="daily_integrity_check",
                name="每日備份完整性檢查",
                test_type=TestType.INTEGRITY_CHECK,
                frequency_hours=24,
                enabled=True,
                last_run=None,
                next_run=datetime.now() + timedelta(hours=1)
            ),
            TestSchedule(
                schedule_id="weekly_restore_test",
                name="每週恢復測試",
                test_type=TestType.RESTORE_TEST,
                frequency_hours=168,  # 7 days
                enabled=True,
                last_run=None,
                next_run=datetime.now() + timedelta(days=1)
            ),
            TestSchedule(
                schedule_id="monthly_recovery_plan_test",
                name="每月災難恢復計畫測試",
                test_type=TestType.RECOVERY_PLAN_TEST,
                frequency_hours=720,  # 30 days
                enabled=True,
                last_run=None,
                next_run=datetime.now() + timedelta(days=7)
            )
        ]
        
        # Add schedules that don't exist
        existing_ids = {s.schedule_id for s in self._schedules_cache}
        for schedule in default_schedules:
            if schedule.schedule_id not in existing_ids:
                self._schedules_cache.append(schedule)
        
        self._save_schedules()
    
    def _generate_test_id(self, test_type: TestType) -> str:
        """Generate unique test ID."""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        return f"test_{test_type.value}_{timestamp}"
    
    async def run_integrity_check(self, backup_id: Optional[str] = None) -> TestResult:
        """
        Run backup integrity check.
        
        Args:
            backup_id: Optional specific backup to test, otherwise test latest
            
        Returns:
            TestResult: Test results
        """
        test_id = self._generate_test_id(TestType.INTEGRITY_CHECK)
        start_time = datetime.now()
        
        self.logger.info(f"Starting integrity check: {test_id}")
        
        result = TestResult(
            test_id=test_id,
            test_type=TestType.INTEGRITY_CHECK,
            backup_id=backup_id,
            start_time=start_time,
            end_time=None,
            status=TestStatus.RUNNING,
            duration_seconds=None,
            success_rate=0.0,
            details={},
            errors=[],
            warnings=[],
            recommendations=[]
        )
        
        try:
            # Get backup to test
            if not backup_id:
                backups = self.backup_service.list_backups()
                if not backups:
                    result.status = TestStatus.FAILED
                    result.errors.append("No backups available for testing")
                    return result
                
                # Test the latest successful backup
                successful_backups = [b for b in backups if b.status == "success"]
                if not successful_backups:
                    result.status = TestStatus.FAILED
                    result.errors.append("No successful backups available for testing")
                    return result
                
                backup_to_test = successful_backups[0]
                result.backup_id = backup_to_test.backup_id
            else:
                backup_to_test = self.backup_service.get_backup_info(backup_id)
                if not backup_to_test:
                    result.status = TestStatus.FAILED
                    result.errors.append(f"Backup not found: {backup_id}")
                    return result
            
            # Run integrity verification
            checks_passed = 0
            total_checks = 4
            
            # Check 1: File existence
            backup_files = backup_to_test.files
            if backup_files and all(Path(f).exists() for f in backup_files):
                checks_passed += 1
                result.details["file_existence"] = "passed"
            else:
                result.errors.append("Backup files not found or missing")
                result.details["file_existence"] = "failed"
            
            # Check 2: Backup verification
            try:
                if await self.backup_service.verify_backup(backup_to_test.backup_id):
                    checks_passed += 1
                    result.details["backup_verification"] = "passed"
                else:
                    result.errors.append("Backup verification failed")
                    result.details["backup_verification"] = "failed"
            except Exception as e:
                result.errors.append(f"Backup verification error: {e}")
                result.details["backup_verification"] = "error"
            
            # Check 3: Metadata validation
            if backup_to_test.checksum and backup_to_test.size_bytes > 0:
                checks_passed += 1
                result.details["metadata_validation"] = "passed"
            else:
                result.warnings.append("Backup metadata incomplete")
                result.details["metadata_validation"] = "warning"
            
            # Check 4: Age check
            backup_age = datetime.now() - backup_to_test.timestamp
            if backup_age.days <= 7:
                checks_passed += 1
                result.details["age_check"] = "passed"
            else:
                result.warnings.append(f"Backup is {backup_age.days} days old")
                result.details["age_check"] = "warning"
            
            # Calculate success rate
            result.success_rate = checks_passed / total_checks
            
            # Determine overall status
            if checks_passed == total_checks:
                result.status = TestStatus.PASSED
            elif checks_passed >= total_checks * 0.75:
                result.status = TestStatus.WARNING
            else:
                result.status = TestStatus.FAILED
            
            # Add recommendations
            if result.success_rate < 1.0:
                result.recommendations.append("Consider creating a new backup")
            
            if backup_age.days > 3:
                result.recommendations.append("Backup is getting old, consider more frequent backups")
            
        except Exception as e:
            result.status = TestStatus.FAILED
            result.errors.append(f"Integrity check failed: {e}")
            self.logger.error(f"Integrity check failed: {test_id} - {e}")
        
        finally:
            result.end_time = datetime.now()
            result.duration_seconds = (result.end_time - result.start_time).total_seconds()
            
            self._test_results_cache.append(result)
            self._save_test_results()
            
            self.logger.info(f"Integrity check completed: {test_id} - {result.status.value}")
        
        return result
    
    async def run_restore_test(self, backup_id: Optional[str] = None) -> TestResult:
        """
        Run backup restore test in isolated environment.
        
        Args:
            backup_id: Optional specific backup to test
            
        Returns:
            TestResult: Test results
        """
        test_id = self._generate_test_id(TestType.RESTORE_TEST)
        start_time = datetime.now()
        
        self.logger.info(f"Starting restore test: {test_id}")
        
        result = TestResult(
            test_id=test_id,
            test_type=TestType.RESTORE_TEST,
            backup_id=backup_id,
            start_time=start_time,
            end_time=None,
            status=TestStatus.RUNNING,
            duration_seconds=None,
            success_rate=0.0,
            details={},
            errors=[],
            warnings=[],
            recommendations=[]
        )
        
        temp_dir = None
        
        try:
            # Get backup to test
            if not backup_id:
                backups = self.backup_service.list_backups()
                successful_backups = [b for b in backups if b.status == "success"]
                if not successful_backups:
                    result.status = TestStatus.FAILED
                    result.errors.append("No successful backups available for testing")
                    return result
                
                backup_to_test = successful_backups[0]
                result.backup_id = backup_to_test.backup_id
            else:
                backup_to_test = self.backup_service.get_backup_info(backup_id)
                if not backup_to_test:
                    result.status = TestStatus.FAILED
                    result.errors.append(f"Backup not found: {backup_id}")
                    return result
            
            # Create temporary directory for restore test
            temp_dir = tempfile.mkdtemp(prefix="restore_test_")
            temp_path = Path(temp_dir)
            
            self.logger.info(f"Using temporary directory: {temp_dir}")
            
            # Test restore process
            tests_passed = 0
            total_tests = 3
            
            # Test 1: Extract backup archive
            try:
                import tarfile
                backup_file = Path(backup_to_test.files[0])
                
                with tarfile.open(backup_file, "r:gz") as tar:
                    tar.extractall(temp_path)
                
                tests_passed += 1
                result.details["archive_extraction"] = "passed"
                self.logger.info("Archive extraction: PASSED")
                
            except Exception as e:
                result.errors.append(f"Archive extraction failed: {e}")
                result.details["archive_extraction"] = "failed"
                self.logger.error(f"Archive extraction failed: {e}")
            
            # Test 2: Validate extracted content
            try:
                expected_dirs = ["mongodb", "configuration.tar.gz", "application_data.tar.gz"]
                extracted_items = list(temp_path.rglob("*"))
                
                content_valid = True
                for expected in expected_dirs:
                    if not any(expected in str(item) for item in extracted_items):
                        content_valid = False
                        result.warnings.append(f"Expected content not found: {expected}")
                
                if content_valid:
                    tests_passed += 1
                    result.details["content_validation"] = "passed"
                    self.logger.info("Content validation: PASSED")
                else:
                    result.details["content_validation"] = "warning"
                    self.logger.warning("Content validation: WARNING")
                
            except Exception as e:
                result.errors.append(f"Content validation failed: {e}")
                result.details["content_validation"] = "failed"
                self.logger.error(f"Content validation failed: {e}")
            
            # Test 3: Validate MongoDB backup structure
            try:
                mongodb_dirs = list(temp_path.rglob("mongodb"))
                if mongodb_dirs:
                    mongodb_dir = mongodb_dirs[0]
                    bson_files = list(mongodb_dir.rglob("*.bson"))
                    
                    if bson_files:
                        tests_passed += 1
                        result.details["mongodb_validation"] = "passed"
                        result.details["mongodb_collections"] = len(bson_files)
                        self.logger.info(f"MongoDB validation: PASSED ({len(bson_files)} collections)")
                    else:
                        result.warnings.append("No BSON files found in MongoDB backup")
                        result.details["mongodb_validation"] = "warning"
                else:
                    result.warnings.append("MongoDB backup directory not found")
                    result.details["mongodb_validation"] = "warning"
                
            except Exception as e:
                result.errors.append(f"MongoDB validation failed: {e}")
                result.details["mongodb_validation"] = "failed"
                self.logger.error(f"MongoDB validation failed: {e}")
            
            # Calculate success rate
            result.success_rate = tests_passed / total_tests
            
            # Determine overall status
            if tests_passed == total_tests:
                result.status = TestStatus.PASSED
            elif tests_passed >= total_tests * 0.67:
                result.status = TestStatus.WARNING
            else:
                result.status = TestStatus.FAILED
            
            # Add recommendations
            if result.success_rate < 1.0:
                result.recommendations.append("Review backup process for missing components")
            
            if not result.details.get("mongodb_collections", 0):
                result.recommendations.append("Verify MongoDB backup is capturing all collections")
            
        except Exception as e:
            result.status = TestStatus.FAILED
            result.errors.append(f"Restore test failed: {e}")
            self.logger.error(f"Restore test failed: {test_id} - {e}")
        
        finally:
            # Clean up temporary directory
            if temp_dir and Path(temp_dir).exists():
                shutil.rmtree(temp_dir)
            
            result.end_time = datetime.now()
            result.duration_seconds = (result.end_time - result.start_time).total_seconds()
            
            self._test_results_cache.append(result)
            self._save_test_results()
            
            self.logger.info(f"Restore test completed: {test_id} - {result.status.value}")
        
        return result
    
    async def run_recovery_plan_test(self, plan_id: str = "full_system_recovery") -> TestResult:
        """
        Test a disaster recovery plan.
        
        Args:
            plan_id: ID of the recovery plan to test
            
        Returns:
            TestResult: Test results
        """
        test_id = self._generate_test_id(TestType.RECOVERY_PLAN_TEST)
        start_time = datetime.now()
        
        self.logger.info(f"Starting recovery plan test: {test_id} for plan: {plan_id}")
        
        result = TestResult(
            test_id=test_id,
            test_type=TestType.RECOVERY_PLAN_TEST,
            backup_id=None,
            start_time=start_time,
            end_time=None,
            status=TestStatus.RUNNING,
            duration_seconds=None,
            success_rate=0.0,
            details={"plan_id": plan_id},
            errors=[],
            warnings=[],
            recommendations=[]
        )
        
        try:
            # Test the recovery plan
            plan_test_results = await self.recovery_service.test_recovery_plan(plan_id)
            
            # Analyze test results
            if plan_test_results["status"] == "success":
                result.status = TestStatus.PASSED
                result.success_rate = 1.0
            elif plan_test_results["status"] == "warning":
                result.status = TestStatus.WARNING
                result.success_rate = 0.75
            else:
                result.status = TestStatus.FAILED
                result.success_rate = 0.0
            
            # Copy details from plan test
            result.details.update(plan_test_results)
            result.errors.extend(plan_test_results.get("errors", []))
            result.warnings.extend(plan_test_results.get("warnings", []))
            
            # Add specific recommendations
            if plan_test_results.get("prerequisites_check"):
                failed_prereqs = [
                    p["prerequisite"] for p in plan_test_results["prerequisites_check"]
                    if p["status"] == "fail"
                ]
                if failed_prereqs:
                    result.recommendations.append(f"Address failed prerequisites: {', '.join(failed_prereqs)}")
            
            if plan_test_results.get("steps_validation"):
                invalid_steps = [
                    s["name"] for s in plan_test_results["steps_validation"]
                    if s["status"] == "invalid"
                ]
                if invalid_steps:
                    result.recommendations.append(f"Review invalid steps: {', '.join(invalid_steps)}")
            
        except Exception as e:
            result.status = TestStatus.FAILED
            result.errors.append(f"Recovery plan test failed: {e}")
            self.logger.error(f"Recovery plan test failed: {test_id} - {e}")
        
        finally:
            result.end_time = datetime.now()
            result.duration_seconds = (result.end_time - result.start_time).total_seconds()
            
            self._test_results_cache.append(result)
            self._save_test_results()
            
            self.logger.info(f"Recovery plan test completed: {test_id} - {result.status.value}")
        
        return result
    
    async def run_scheduled_tests(self):
        """Run scheduled backup tests."""
        self.logger.info("Checking for scheduled tests...")
        
        current_time = datetime.now()
        tests_run = 0
        
        for schedule in self._schedules_cache:
            if not schedule.enabled:
                continue
            
            if schedule.next_run and current_time >= schedule.next_run:
                self.logger.info(f"Running scheduled test: {schedule.name}")
                
                try:
                    # Run the appropriate test
                    if schedule.test_type == TestType.INTEGRITY_CHECK:
                        await self.run_integrity_check()
                    elif schedule.test_type == TestType.RESTORE_TEST:
                        await self.run_restore_test()
                    elif schedule.test_type == TestType.RECOVERY_PLAN_TEST:
                        await self.run_recovery_plan_test()
                    
                    # Update schedule
                    schedule.last_run = current_time
                    schedule.next_run = current_time + timedelta(hours=schedule.frequency_hours)
                    tests_run += 1
                    
                except Exception as e:
                    self.logger.error(f"Scheduled test failed: {schedule.name} - {e}")
        
        if tests_run > 0:
            self._save_schedules()
            self.logger.info(f"Completed {tests_run} scheduled tests")
        
        # Clean up old test results
        await self._cleanup_old_test_results()
    
    async def _cleanup_old_test_results(self):
        """Clean up old test results based on retention policy."""
        cutoff_date = datetime.now() - timedelta(days=30)  # Default 30 days retention
        
        old_results = [
            result for result in self._test_results_cache
            if result.start_time < cutoff_date
        ]
        
        for result in old_results:
            self._test_results_cache.remove(result)
        
        if old_results:
            self._save_test_results()
            self.logger.info(f"Cleaned up {len(old_results)} old test results")
    
    def get_test_results(self, test_type: Optional[TestType] = None, 
                        limit: Optional[int] = None) -> List[TestResult]:
        """Get test results, optionally filtered by type."""
        results = self._test_results_cache
        
        if test_type:
            results = [r for r in results if r.test_type == test_type]
        
        # Sort by start time, most recent first
        results = sorted(results, key=lambda x: x.start_time, reverse=True)
        
        if limit:
            results = results[:limit]
        
        return results
    
    def get_test_summary(self) -> Dict[str, Any]:
        """Get summary of test results."""
        total_tests = len(self._test_results_cache)
        
        if total_tests == 0:
            return {
                "total_tests": 0,
                "success_rate": 0.0,
                "last_test": None,
                "test_types": {},
                "recent_failures": []
            }
        
        passed_tests = len([r for r in self._test_results_cache if r.status == TestStatus.PASSED])
        success_rate = passed_tests / total_tests if total_tests > 0 else 0.0
        
        # Get latest test
        latest_test = max(self._test_results_cache, key=lambda x: x.start_time)
        
        # Group by test type
        test_types = {}
        for test_type in TestType:
            type_results = [r for r in self._test_results_cache if r.test_type == test_type]
            if type_results:
                type_passed = len([r for r in type_results if r.status == TestStatus.PASSED])
                test_types[test_type.value] = {
                    "total": len(type_results),
                    "passed": type_passed,
                    "success_rate": type_passed / len(type_results)
                }
        
        # Get recent failures
        recent_failures = [
            {
                "test_id": r.test_id,
                "test_type": r.test_type.value,
                "start_time": r.start_time.isoformat(),
                "errors": r.errors
            }
            for r in sorted(self._test_results_cache, key=lambda x: x.start_time, reverse=True)
            if r.status == TestStatus.FAILED
        ][:5]  # Last 5 failures
        
        return {
            "total_tests": total_tests,
            "success_rate": success_rate,
            "latest_test": latest_test.start_time.isoformat() if latest_test else None,
            "test_types": test_types,
            "recent_failures": recent_failures
        }
    
    def create_test_schedule(self, name: str, test_type: TestType, 
                           frequency_hours: int, enabled: bool = True) -> TestSchedule:
        """Create a new test schedule."""
        schedule_id = f"custom_{test_type.value}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        schedule = TestSchedule(
            schedule_id=schedule_id,
            name=name,
            test_type=test_type,
            frequency_hours=frequency_hours,
            enabled=enabled,
            last_run=None,
            next_run=datetime.now() + timedelta(hours=1)
        )
        
        self._schedules_cache.append(schedule)
        self._save_schedules()
        
        return schedule
    
    def update_test_schedule(self, schedule_id: str, **kwargs) -> bool:
        """Update an existing test schedule."""
        for schedule in self._schedules_cache:
            if schedule.schedule_id == schedule_id:
                for key, value in kwargs.items():
                    if hasattr(schedule, key):
                        setattr(schedule, key, value)
                
                # Recalculate next run if frequency changed
                if 'frequency_hours' in kwargs and schedule.last_run:
                    schedule.next_run = schedule.last_run + timedelta(hours=schedule.frequency_hours)
                
                self._save_schedules()
                return True
        
        return False
    
    def delete_test_schedule(self, schedule_id: str) -> bool:
        """Delete a test schedule."""
        for i, schedule in enumerate(self._schedules_cache):
            if schedule.schedule_id == schedule_id:
                del self._schedules_cache[i]
                self._save_schedules()
                return True
        
        return False
    
    def get_test_schedules(self) -> List[TestSchedule]:
        """Get all test schedules."""
        return self._schedules_cache.copy()
    
    async def run_full_system_test(self) -> TestResult:
        """Run comprehensive system test including all test types."""
        test_id = self._generate_test_id(TestType.FULL_SYSTEM_TEST)
        start_time = datetime.now()
        
        self.logger.info(f"Starting full system test: {test_id}")
        
        result = TestResult(
            test_id=test_id,
            test_type=TestType.FULL_SYSTEM_TEST,
            backup_id=None,
            start_time=start_time,
            end_time=None,
            status=TestStatus.RUNNING,
            duration_seconds=None,
            success_rate=0.0,
            details={},
            errors=[],
            warnings=[],
            recommendations=[]
        )
        
        try:
            tests_passed = 0
            total_tests = 3
            
            # Run integrity check
            self.logger.info("Running integrity check...")
            integrity_result = await self.run_integrity_check()
            result.details["integrity_check"] = {
                "status": integrity_result.status.value,
                "success_rate": integrity_result.success_rate,
                "errors": integrity_result.errors,
                "warnings": integrity_result.warnings
            }
            
            if integrity_result.status == TestStatus.PASSED:
                tests_passed += 1
            elif integrity_result.status == TestStatus.WARNING:
                tests_passed += 0.5
            
            result.errors.extend(integrity_result.errors)
            result.warnings.extend(integrity_result.warnings)
            
            # Run restore test
            self.logger.info("Running restore test...")
            restore_result = await self.run_restore_test()
            result.details["restore_test"] = {
                "status": restore_result.status.value,
                "success_rate": restore_result.success_rate,
                "errors": restore_result.errors,
                "warnings": restore_result.warnings
            }
            
            if restore_result.status == TestStatus.PASSED:
                tests_passed += 1
            elif restore_result.status == TestStatus.WARNING:
                tests_passed += 0.5
            
            result.errors.extend(restore_result.errors)
            result.warnings.extend(restore_result.warnings)
            
            # Run recovery plan test
            self.logger.info("Running recovery plan test...")
            recovery_result = await self.run_recovery_plan_test()
            result.details["recovery_plan_test"] = {
                "status": recovery_result.status.value,
                "success_rate": recovery_result.success_rate,
                "errors": recovery_result.errors,
                "warnings": recovery_result.warnings
            }
            
            if recovery_result.status == TestStatus.PASSED:
                tests_passed += 1
            elif recovery_result.status == TestStatus.WARNING:
                tests_passed += 0.5
            
            result.errors.extend(recovery_result.errors)
            result.warnings.extend(recovery_result.warnings)
            
            # Calculate overall success rate
            result.success_rate = tests_passed / total_tests
            
            # Determine overall status
            if result.success_rate >= 0.9:
                result.status = TestStatus.PASSED
            elif result.success_rate >= 0.6:
                result.status = TestStatus.WARNING
            else:
                result.status = TestStatus.FAILED
            
            # Add comprehensive recommendations
            if result.success_rate < 1.0:
                result.recommendations.append("Review failed test components and address issues")
            
            if len(result.warnings) > 5:
                result.recommendations.append("Multiple warnings detected, consider system maintenance")
            
            if result.success_rate < 0.7:
                result.recommendations.append("System reliability concerns, immediate attention required")
            
        except Exception as e:
            result.status = TestStatus.FAILED
            result.errors.append(f"Full system test failed: {e}")
            self.logger.error(f"Full system test failed: {test_id} - {e}")
        
        finally:
            result.end_time = datetime.now()
            result.duration_seconds = (result.end_time - result.start_time).total_seconds()
            
            self._test_results_cache.append(result)
            self._save_test_results()
            
            self.logger.info(f"Full system test completed: {test_id} - {result.status.value}")
        
        return result
            "last_test": {
                "test_id": latest_test.test_id,
                "test_type": latest_test.test_type.value,
                "status": latest_test.status.value,
                "start_time": latest_test.start_time.isoformat()
            },
            "test_types": test_types,
            "recent_failures": recent_failures
        }
    
    def get_schedules(self) -> List[TestSchedule]:
        """Get all test schedules."""
        return self._schedules_cache.copy()
    
    def update_schedule(self, schedule_id: str, **kwargs) -> bool:
        """Update a test schedule."""
        for schedule in self._schedules_cache:
            if schedule.schedule_id == schedule_id:
                for key, value in kwargs.items():
                    if hasattr(schedule, key):
                        setattr(schedule, key, value)
                
                # Recalculate next run if frequency changed
                if 'frequency_hours' in kwargs and schedule.last_run:
                    schedule.next_run = schedule.last_run + timedelta(hours=schedule.frequency_hours)
                
                self._save_schedules()
                return True
        
        return False