#!/usr/bin/env python3
"""
Backup and Recovery Flow Testing Script
Comprehensive testing of backup and disaster recovery functionality.
"""

import asyncio
import sys
import json
import tempfile
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
import logging
import traceback

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.services.backup.backup_service import BackupService, BackupConfig
from src.services.backup.disaster_recovery import DisasterRecoveryService
from src.services.backup.backup_testing import BackupTestingService, TestType, TestStatus
from src.core.config.settings import get_settings


class BackupRecoveryFlowTester:
    """Comprehensive backup and recovery flow tester."""
    
    def __init__(self):
        self.settings = get_settings()
        self.setup_logging()
        
        # Initialize services
        self.backup_config = BackupConfig(
            backup_dir=self.settings.backup_dir or "data/backups",
            retention_days=self.settings.backup_retention_days or 7,
            max_backups=self.settings.backup_max_count or 30,
            compression_level=6,
            enable_encryption=False,
            mongodb_host=self.settings.mongodb_host or "localhost",
            mongodb_port=self.settings.mongodb_port or 27017,
            mongodb_database=self.settings.mongodb_database or "redteam_automation"
        )
        
        self.backup_service = BackupService(self.backup_config)
        self.recovery_service = DisasterRecoveryService(self.backup_service)
        self.testing_service = BackupTestingService(self.backup_service, self.recovery_service)
        
        self.test_results = []
        self.logger = logging.getLogger(__name__)
    
    def setup_logging(self):
        """Setup logging configuration."""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler('data/backup_tests/flow_test.log')
            ]
        )
    
    def log_test_result(self, test_name: str, success: bool, message: str, details: Dict[str, Any] = None):
        """Log test result."""
        result = {
            "test_name": test_name,
            "success": success,
            "message": message,
            "timestamp": datetime.now().isoformat(),
            "details": details or {}
        }
        
        self.test_results.append(result)
        
        status = "✅ PASS" if success else "❌ FAIL"
        self.logger.info(f"{status} - {test_name}: {message}")
        
        if details:
            for key, value in details.items():
                self.logger.info(f"  {key}: {value}")
    
    async def test_backup_creation(self) -> bool:
        """Test backup creation functionality."""
        self.logger.info("Testing backup creation...")
        
        try:
            # Test full backup creation
            result = await self.backup_service.create_full_backup()
            
            if result.status == "success":
                self.log_test_result(
                    "Backup Creation",
                    True,
                    f"Full backup created successfully: {result.backup_id}",
                    {
                        "backup_id": result.backup_id,
                        "size_mb": result.size_bytes / 1024 / 1024,
                        "duration_seconds": result.duration_seconds,
                        "files": result.files
                    }
                )
                return True
            else:
                self.log_test_result(
                    "Backup Creation",
                    False,
                    f"Backup creation failed: {result.error_message}",
                    {"backup_id": result.backup_id}
                )
                return False
                
        except Exception as e:
            self.log_test_result(
                "Backup Creation",
                False,
                f"Exception during backup creation: {str(e)}",
                {"exception": traceback.format_exc()}
            )
            return False
    
    async def test_backup_verification(self, backup_id: str) -> bool:
        """Test backup verification functionality."""
        self.logger.info(f"Testing backup verification for {backup_id}...")
        
        try:
            is_valid = await self.backup_service.verify_backup(backup_id)
            
            if is_valid:
                self.log_test_result(
                    "Backup Verification",
                    True,
                    f"Backup {backup_id} verified successfully"
                )
                return True
            else:
                self.log_test_result(
                    "Backup Verification",
                    False,
                    f"Backup {backup_id} verification failed"
                )
                return False
                
        except Exception as e:
            self.log_test_result(
                "Backup Verification",
                False,
                f"Exception during backup verification: {str(e)}",
                {"exception": traceback.format_exc()}
            )
            return False
    
    async def test_backup_listing(self) -> bool:
        """Test backup listing functionality."""
        self.logger.info("Testing backup listing...")
        
        try:
            backups = self.backup_service.list_backups()
            
            if backups:
                self.log_test_result(
                    "Backup Listing",
                    True,
                    f"Found {len(backups)} backups",
                    {
                        "backup_count": len(backups),
                        "latest_backup": backups[0].backup_id if backups else None,
                        "successful_backups": len([b for b in backups if b.status == "success"])
                    }
                )
                return True
            else:
                self.log_test_result(
                    "Backup Listing",
                    False,
                    "No backups found"
                )
                return False
                
        except Exception as e:
            self.log_test_result(
                "Backup Listing",
                False,
                f"Exception during backup listing: {str(e)}",
                {"exception": traceback.format_exc()}
            )
            return False
    
    async def test_integrity_check(self, backup_id: Optional[str] = None) -> bool:
        """Test backup integrity check."""
        self.logger.info("Testing backup integrity check...")
        
        try:
            result = await self.testing_service.run_integrity_check(backup_id)
            
            success = result.status in [TestStatus.PASSED, TestStatus.WARNING]
            
            self.log_test_result(
                "Integrity Check",
                success,
                f"Integrity check completed with status: {result.status.value}",
                {
                    "test_id": result.test_id,
                    "success_rate": result.success_rate,
                    "duration_seconds": result.duration_seconds,
                    "errors": result.errors,
                    "warnings": result.warnings,
                    "details": result.details
                }
            )
            
            return success
            
        except Exception as e:
            self.log_test_result(
                "Integrity Check",
                False,
                f"Exception during integrity check: {str(e)}",
                {"exception": traceback.format_exc()}
            )
            return False
    
    async def test_restore_test(self, backup_id: Optional[str] = None) -> bool:
        """Test backup restore functionality."""
        self.logger.info("Testing backup restore test...")
        
        try:
            result = await self.testing_service.run_restore_test(backup_id)
            
            success = result.status in [TestStatus.PASSED, TestStatus.WARNING]
            
            self.log_test_result(
                "Restore Test",
                success,
                f"Restore test completed with status: {result.status.value}",
                {
                    "test_id": result.test_id,
                    "success_rate": result.success_rate,
                    "duration_seconds": result.duration_seconds,
                    "errors": result.errors,
                    "warnings": result.warnings,
                    "details": result.details
                }
            )
            
            return success
            
        except Exception as e:
            self.log_test_result(
                "Restore Test",
                False,
                f"Exception during restore test: {str(e)}",
                {"exception": traceback.format_exc()}
            )
            return False
    
    async def test_recovery_plans(self) -> bool:
        """Test disaster recovery plans."""
        self.logger.info("Testing disaster recovery plans...")
        
        try:
            plans = self.recovery_service.list_recovery_plans()
            
            if not plans:
                self.log_test_result(
                    "Recovery Plans",
                    False,
                    "No recovery plans found"
                )
                return False
            
            all_tests_passed = True
            
            for plan in plans:
                try:
                    test_result = await self.recovery_service.test_recovery_plan(plan.plan_id)
                    
                    plan_success = test_result["status"] in ["success", "warning"]
                    
                    self.log_test_result(
                        f"Recovery Plan Test - {plan.name}",
                        plan_success,
                        f"Plan test status: {test_result['status']}",
                        {
                            "plan_id": plan.plan_id,
                            "estimated_duration": test_result.get("estimated_duration", 0),
                            "prerequisites_passed": len([p for p in test_result.get("prerequisites_check", []) if p.get("status") == "pass"]),
                            "steps_valid": len([s for s in test_result.get("steps_validation", []) if s.get("status") == "valid"]),
                            "warnings": test_result.get("warnings", []),
                            "errors": test_result.get("errors", [])
                        }
                    )
                    
                    if not plan_success:
                        all_tests_passed = False
                        
                except Exception as e:
                    self.log_test_result(
                        f"Recovery Plan Test - {plan.name}",
                        False,
                        f"Exception during plan test: {str(e)}"
                    )
                    all_tests_passed = False
            
            return all_tests_passed
            
        except Exception as e:
            self.log_test_result(
                "Recovery Plans",
                False,
                f"Exception during recovery plans test: {str(e)}",
                {"exception": traceback.format_exc()}
            )
            return False
    
    async def test_backup_cleanup(self) -> bool:
        """Test backup cleanup functionality."""
        self.logger.info("Testing backup cleanup...")
        
        try:
            # Get initial backup count
            initial_backups = self.backup_service.list_backups()
            initial_count = len(initial_backups)
            
            # Run cleanup
            deleted_count = await self.backup_service.cleanup_old_backups()
            
            # Get final backup count
            final_backups = self.backup_service.list_backups()
            final_count = len(final_backups)
            
            self.log_test_result(
                "Backup Cleanup",
                True,
                f"Cleanup completed successfully",
                {
                    "initial_backup_count": initial_count,
                    "final_backup_count": final_count,
                    "deleted_count": deleted_count,
                    "expected_deleted": initial_count - final_count
                }
            )
            
            return True
            
        except Exception as e:
            self.log_test_result(
                "Backup Cleanup",
                False,
                f"Exception during backup cleanup: {str(e)}",
                {"exception": traceback.format_exc()}
            )
            return False
    
    async def test_backup_status(self) -> bool:
        """Test backup system status."""
        self.logger.info("Testing backup system status...")
        
        try:
            status = await self.backup_service.get_backup_status()
            
            self.log_test_result(
                "Backup Status",
                True,
                "Backup status retrieved successfully",
                {
                    "total_backups": status["total_backups"],
                    "successful_backups": status["successful_backups"],
                    "failed_backups": status["failed_backups"],
                    "total_size_mb": status["total_size_mb"],
                    "latest_backup": status.get("latest_backup", {}).get("backup_id"),
                    "retention_days": status["retention_days"],
                    "max_backups": status["max_backups"]
                }
            )
            
            return True
            
        except Exception as e:
            self.log_test_result(
                "Backup Status",
                False,
                f"Exception during backup status check: {str(e)}",
                {"exception": traceback.format_exc()}
            )
            return False
    
    async def test_scheduled_tests(self) -> bool:
        """Test scheduled backup tests."""
        self.logger.info("Testing scheduled backup tests...")
        
        try:
            # Get test schedules
            schedules = self.testing_service.get_test_schedules()
            
            if not schedules:
                self.log_test_result(
                    "Scheduled Tests",
                    False,
                    "No test schedules found"
                )
                return False
            
            # Run scheduled tests
            await self.testing_service.run_scheduled_tests()
            
            # Get test summary
            summary = self.testing_service.get_test_summary()
            
            self.log_test_result(
                "Scheduled Tests",
                True,
                "Scheduled tests completed",
                {
                    "schedule_count": len(schedules),
                    "total_tests": summary["total_tests"],
                    "success_rate": summary["success_rate"],
                    "latest_test": summary.get("latest_test")
                }
            )
            
            return True
            
        except Exception as e:
            self.log_test_result(
                "Scheduled Tests",
                False,
                f"Exception during scheduled tests: {str(e)}",
                {"exception": traceback.format_exc()}
            )
            return False
    
    async def run_comprehensive_test(self) -> Dict[str, Any]:
        """Run comprehensive backup and recovery flow test."""
        self.logger.info("Starting comprehensive backup and recovery flow test...")
        
        start_time = datetime.now()
        test_results = {}
        
        # Test 1: Backup Creation
        test_results["backup_creation"] = await self.test_backup_creation()
        
        # Get the latest backup for subsequent tests
        backups = self.backup_service.list_backups()
        latest_backup_id = backups[0].backup_id if backups else None
        
        # Test 2: Backup Listing
        test_results["backup_listing"] = await self.test_backup_listing()
        
        # Test 3: Backup Verification
        if latest_backup_id:
            test_results["backup_verification"] = await self.test_backup_verification(latest_backup_id)
        else:
            test_results["backup_verification"] = False
            self.log_test_result("Backup Verification", False, "No backup available for verification")
        
        # Test 4: Integrity Check
        test_results["integrity_check"] = await self.test_integrity_check(latest_backup_id)
        
        # Test 5: Restore Test
        test_results["restore_test"] = await self.test_restore_test(latest_backup_id)
        
        # Test 6: Recovery Plans
        test_results["recovery_plans"] = await self.test_recovery_plans()
        
        # Test 7: Backup Status
        test_results["backup_status"] = await self.test_backup_status()
        
        # Test 8: Scheduled Tests
        test_results["scheduled_tests"] = await self.test_scheduled_tests()
        
        # Test 9: Backup Cleanup
        test_results["backup_cleanup"] = await self.test_backup_cleanup()
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Calculate overall results
        total_tests = len(test_results)
        passed_tests = sum(1 for result in test_results.values() if result)
        success_rate = passed_tests / total_tests if total_tests > 0 else 0.0
        
        overall_result = {
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "duration_seconds": duration,
            "total_tests": total_tests,
            "passed_tests": passed_tests,
            "failed_tests": total_tests - passed_tests,
            "success_rate": success_rate,
            "test_results": test_results,
            "detailed_results": self.test_results
        }
        
        # Log overall results
        status = "✅ PASSED" if success_rate >= 0.8 else "❌ FAILED"
        self.logger.info(f"\n{status} - Comprehensive Test Results:")
        self.logger.info(f"  Total Tests: {total_tests}")
        self.logger.info(f"  Passed: {passed_tests}")
        self.logger.info(f"  Failed: {total_tests - passed_tests}")
        self.logger.info(f"  Success Rate: {success_rate:.2%}")
        self.logger.info(f"  Duration: {duration:.1f} seconds")
        
        # Save results to file
        results_file = Path("data/backup_tests/comprehensive_test_results.json")
        results_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(overall_result, f, ensure_ascii=False, indent=2, default=str)
        
        self.logger.info(f"Detailed results saved to: {results_file}")
        
        return overall_result
    
    async def run_quick_test(self) -> Dict[str, Any]:
        """Run quick backup and recovery test."""
        self.logger.info("Starting quick backup and recovery test...")
        
        start_time = datetime.now()
        test_results = {}
        
        # Quick tests
        test_results["backup_listing"] = await self.test_backup_listing()
        test_results["backup_status"] = await self.test_backup_status()
        
        # Get latest backup for testing
        backups = self.backup_service.list_backups()
        if backups:
            latest_backup_id = backups[0].backup_id
            test_results["backup_verification"] = await self.test_backup_verification(latest_backup_id)
            test_results["integrity_check"] = await self.test_integrity_check(latest_backup_id)
        else:
            test_results["backup_verification"] = False
            test_results["integrity_check"] = False
            self.log_test_result("Quick Test", False, "No backups available for testing")
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        
        # Calculate results
        total_tests = len(test_results)
        passed_tests = sum(1 for result in test_results.values() if result)
        success_rate = passed_tests / total_tests if total_tests > 0 else 0.0
        
        overall_result = {
            "start_time": start_time.isoformat(),
            "end_time": end_time.isoformat(),
            "duration_seconds": duration,
            "total_tests": total_tests,
            "passed_tests": passed_tests,
            "failed_tests": total_tests - passed_tests,
            "success_rate": success_rate,
            "test_results": test_results
        }
        
        status = "✅ PASSED" if success_rate >= 0.75 else "❌ FAILED"
        self.logger.info(f"\n{status} - Quick Test Results:")
        self.logger.info(f"  Success Rate: {success_rate:.2%}")
        self.logger.info(f"  Duration: {duration:.1f} seconds")
        
        return overall_result


async def main():
    """Main function."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Backup and Recovery Flow Testing")
    parser.add_argument("--mode", choices=["comprehensive", "quick"], default="comprehensive",
                       help="Test mode (default: comprehensive)")
    parser.add_argument("--output", help="Output file for results")
    
    args = parser.parse_args()
    
    # Create test directories
    Path("data/backup_tests").mkdir(parents=True, exist_ok=True)
    
    tester = BackupRecoveryFlowTester()
    
    try:
        if args.mode == "comprehensive":
            results = await tester.run_comprehensive_test()
        else:
            results = await tester.run_quick_test()
        
        # Save results if output file specified
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(results, f, ensure_ascii=False, indent=2, default=str)
            print(f"Results saved to: {args.output}")
        
        # Exit with appropriate code
        success_rate = results["success_rate"]
        exit_code = 0 if success_rate >= 0.8 else 1
        sys.exit(exit_code)
        
    except KeyboardInterrupt:
        print("\n⚠️  Test cancelled by user")
        sys.exit(130)
    except Exception as e:
        print(f"❌ Test failed with exception: {e}")
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())