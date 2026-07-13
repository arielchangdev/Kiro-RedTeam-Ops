#!/usr/bin/env python3
"""
Backup and Disaster Recovery Management Script
Provides command-line interface for backup and recovery operations.
"""

import asyncio
import argparse
import sys
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.services.backup.backup_service import BackupService, BackupConfig
from src.services.backup.disaster_recovery import DisasterRecoveryService
from src.services.backup.backup_testing import BackupTestingService, TestType
from src.core.config.settings import get_settings


class BackupManager:
    """Command-line backup and disaster recovery manager."""
    
    def __init__(self):
        self.settings = get_settings()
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
    
    async def create_backup(self, backup_type: str = "full") -> None:
        """Create a new backup."""
        print(f"Creating {backup_type} backup...")
        
        try:
            if backup_type == "full":
                result = await self.backup_service.create_full_backup()
            elif backup_type == "database":
                result = await self.backup_service.create_database_backup()
            elif backup_type == "config":
                result = await self.backup_service.create_config_backup()
            else:
                print(f"Unknown backup type: {backup_type}")
                return
            
            if result.status == "success":
                print(f"✅ Backup created successfully!")
                print(f"   Backup ID: {result.backup_id}")
                print(f"   Size: {result.size_bytes / 1024 / 1024:.2f} MB")
                print(f"   Duration: {result.duration_seconds:.1f} seconds")
                print(f"   Files: {', '.join(result.files)}")
            else:
                print(f"❌ Backup failed: {result.error_message}")
                
        except Exception as e:
            print(f"❌ Backup creation failed: {e}")
    
    async def list_backups(self, limit: Optional[int] = None) -> None:
        """List available backups."""
        print("Available backups:")
        print("=" * 80)
        
        backups = self.backup_service.list_backups()
        
        if not backups:
            print("No backups found.")
            return
        
        if limit:
            backups = backups[:limit]
        
        print(f"{'Backup ID':<25} {'Type':<10} {'Status':<10} {'Size (MB)':<12} {'Created':<20}")
        print("-" * 80)
        
        for backup in backups:
            size_mb = backup.size_bytes / 1024 / 1024 if backup.size_bytes else 0
            created = backup.timestamp.strftime("%Y-%m-%d %H:%M:%S")
            
            status_icon = "✅" if backup.status == "success" else "❌"
            print(f"{backup.backup_id:<25} {backup.backup_type:<10} {status_icon} {backup.status:<8} {size_mb:<12.2f} {created}")
    
    async def verify_backup(self, backup_id: str) -> None:
        """Verify a backup."""
        print(f"Verifying backup: {backup_id}")
        
        try:
            result = await self.backup_service.verify_backup(backup_id)
            
            if result:
                print("✅ Backup verification successful")
            else:
                print("❌ Backup verification failed")
                
        except Exception as e:
            print(f"❌ Backup verification error: {e}")
    
    async def restore_backup(self, backup_id: str, dry_run: bool = False) -> None:
        """Restore from backup."""
        if dry_run:
            print(f"DRY RUN: Would restore from backup: {backup_id}")
        else:
            print(f"Restoring from backup: {backup_id}")
            print("⚠️  WARNING: This will overwrite current data!")
            
            confirm = input("Are you sure you want to continue? (yes/no): ")
            if confirm.lower() != "yes":
                print("Restore cancelled.")
                return
        
        try:
            result = await self.backup_service.restore_backup(backup_id, dry_run=dry_run)
            
            if result:
                if dry_run:
                    print("✅ Dry run completed successfully")
                else:
                    print("✅ Restore completed successfully")
            else:
                print("❌ Restore failed")
                
        except Exception as e:
            print(f"❌ Restore error: {e}")
    
    async def cleanup_backups(self) -> None:
        """Clean up old backups."""
        print("Cleaning up old backups...")
        
        try:
            deleted_count = await self.backup_service.cleanup_old_backups()
            print(f"✅ Cleaned up {deleted_count} old backups")
            
        except Exception as e:
            print(f"❌ Cleanup error: {e}")
    
    async def backup_status(self) -> None:
        """Show backup system status."""
        print("Backup System Status")
        print("=" * 50)
        
        try:
            status = await self.backup_service.get_backup_status()
            
            print(f"Total backups: {status['total_backups']}")
            print(f"Successful backups: {status['successful_backups']}")
            print(f"Failed backups: {status['failed_backups']}")
            print(f"Total size: {status['total_size_mb']:.2f} MB")
            print(f"Retention policy: {status['retention_days']} days")
            print(f"Max backups: {status['max_backups']}")
            
            if status['latest_backup']:
                latest = status['latest_backup']
                print(f"\nLatest backup:")
                print(f"  ID: {latest['backup_id']}")
                print(f"  Status: {latest['status']}")
                print(f"  Created: {latest['timestamp']}")
                print(f"  Size: {latest['size_bytes'] / 1024 / 1024:.2f} MB")
            
        except Exception as e:
            print(f"❌ Status error: {e}")
    
    async def list_recovery_plans(self) -> None:
        """List available recovery plans."""
        print("Available Recovery Plans")
        print("=" * 60)
        
        plans = self.recovery_service.list_recovery_plans()
        
        for plan in plans:
            print(f"\nPlan ID: {plan.plan_id}")
            print(f"Name: {plan.name}")
            print(f"Type: {plan.recovery_type.value}")
            print(f"Estimated duration: {plan.estimated_duration_minutes} minutes")
            print(f"Steps: {len(plan.steps)}")
            print(f"Prerequisites: {len(plan.prerequisites)}")
    
    async def test_recovery_plan(self, plan_id: str) -> None:
        """Test a recovery plan."""
        print(f"Testing recovery plan: {plan_id}")
        
        try:
            result = await self.recovery_service.test_recovery_plan(plan_id)
            
            print(f"\nTest Results:")
            print(f"Status: {result['status']}")
            print(f"Plan: {result['plan_name']}")
            print(f"Estimated duration: {result['estimated_duration']} minutes")
            
            print(f"\nPrerequisites Check:")
            for prereq in result['prerequisites_check']:
                status_icon = "✅" if prereq['status'] == 'pass' else "❌"
                print(f"  {status_icon} {prereq['prerequisite']}")
            
            print(f"\nSteps Validation:")
            for step in result['steps_validation']:
                status_icon = "✅" if step['status'] == 'valid' else "❌"
                print(f"  {status_icon} Step {step['step']}: {step['name']}")
            
            if result.get('warnings'):
                print(f"\nWarnings:")
                for warning in result['warnings']:
                    print(f"  ⚠️  {warning}")
            
            if result.get('errors'):
                print(f"\nErrors:")
                for error in result['errors']:
                    print(f"  ❌ {error}")
                    
        except Exception as e:
            print(f"❌ Recovery plan test error: {e}")
    
    async def execute_recovery(self, plan_id: str, backup_id: Optional[str] = None, dry_run: bool = False) -> None:
        """Execute a recovery plan."""
        if dry_run:
            print(f"DRY RUN: Would execute recovery plan: {plan_id}")
            if backup_id:
                print(f"Using backup: {backup_id}")
        else:
            print(f"Executing recovery plan: {plan_id}")
            if backup_id:
                print(f"Using backup: {backup_id}")
            
            print("⚠️  WARNING: This will perform system recovery operations!")
            confirm = input("Are you sure you want to continue? (yes/no): ")
            if confirm.lower() != "yes":
                print("Recovery cancelled.")
                return
        
        try:
            execution = await self.recovery_service.execute_recovery(plan_id, backup_id, dry_run=dry_run)
            
            print(f"\nRecovery Execution:")
            print(f"Execution ID: {execution.execution_id}")
            print(f"Status: {execution.status.value}")
            print(f"Progress: {execution.current_step}/{execution.total_steps}")
            
            if execution.error_message:
                print(f"Error: {execution.error_message}")
            
            print(f"\nLogs:")
            for log in execution.logs[-10:]:  # Show last 10 logs
                print(f"  {log}")
                
        except Exception as e:
            print(f"❌ Recovery execution error: {e}")
    
    async def run_backup_test(self, test_type: str, backup_id: Optional[str] = None) -> None:
        """Run backup tests."""
        print(f"Running {test_type} test...")
        
        try:
            if test_type == "integrity":
                result = await self.testing_service.run_integrity_check(backup_id)
            elif test_type == "restore":
                result = await self.testing_service.run_restore_test(backup_id)
            elif test_type == "recovery":
                result = await self.testing_service.run_recovery_plan_test()
            elif test_type == "full":
                result = await self.testing_service.run_full_system_test()
            else:
                print(f"Unknown test type: {test_type}")
                return
            
            print(f"\nTest Results:")
            print(f"Test ID: {result.test_id}")
            print(f"Status: {result.status.value}")
            print(f"Success Rate: {result.success_rate:.2%}")
            print(f"Duration: {result.duration_seconds:.1f} seconds")
            
            if result.errors:
                print(f"\nErrors:")
                for error in result.errors:
                    print(f"  ❌ {error}")
            
            if result.warnings:
                print(f"\nWarnings:")
                for warning in result.warnings:
                    print(f"  ⚠️  {warning}")
            
            if result.recommendations:
                print(f"\nRecommendations:")
                for rec in result.recommendations:
                    print(f"  💡 {rec}")
                    
        except Exception as e:
            print(f"❌ Test error: {e}")
    
    async def test_summary(self) -> None:
        """Show test summary."""
        print("Backup Test Summary")
        print("=" * 50)
        
        try:
            summary = self.testing_service.get_test_summary()
            
            print(f"Total tests: {summary['total_tests']}")
            print(f"Success rate: {summary['success_rate']:.2%}")
            
            if summary['latest_test']:
                print(f"Latest test: {summary['latest_test']}")
            
            print(f"\nTest Types:")
            for test_type, stats in summary['test_types'].items():
                print(f"  {test_type}: {stats['passed']}/{stats['total']} ({stats['success_rate']:.2%})")
            
            if summary['recent_failures']:
                print(f"\nRecent Failures:")
                for failure in summary['recent_failures'][:5]:
                    print(f"  {failure['test_id']} ({failure['test_type']}) - {failure['start_time']}")
                    for error in failure['errors'][:2]:
                        print(f"    ❌ {error}")
                        
        except Exception as e:
            print(f"❌ Test summary error: {e}")


async def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="Backup and Disaster Recovery Management")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # Backup commands
    backup_parser = subparsers.add_parser("backup", help="Backup operations")
    backup_subparsers = backup_parser.add_subparsers(dest="backup_command")
    
    create_parser = backup_subparsers.add_parser("create", help="Create backup")
    create_parser.add_argument("--type", choices=["full", "database", "config"], default="full", help="Backup type")
    
    list_parser = backup_subparsers.add_parser("list", help="List backups")
    list_parser.add_argument("--limit", type=int, help="Limit number of results")
    
    verify_parser = backup_subparsers.add_parser("verify", help="Verify backup")
    verify_parser.add_argument("backup_id", help="Backup ID to verify")
    
    restore_parser = backup_subparsers.add_parser("restore", help="Restore backup")
    restore_parser.add_argument("backup_id", help="Backup ID to restore")
    restore_parser.add_argument("--dry-run", action="store_true", help="Dry run mode")
    
    backup_subparsers.add_parser("cleanup", help="Clean up old backups")
    backup_subparsers.add_parser("status", help="Show backup status")
    
    # Recovery commands
    recovery_parser = subparsers.add_parser("recovery", help="Disaster recovery operations")
    recovery_subparsers = recovery_parser.add_subparsers(dest="recovery_command")
    
    recovery_subparsers.add_parser("list-plans", help="List recovery plans")
    
    test_plan_parser = recovery_subparsers.add_parser("test-plan", help="Test recovery plan")
    test_plan_parser.add_argument("plan_id", help="Recovery plan ID")
    
    execute_parser = recovery_subparsers.add_parser("execute", help="Execute recovery plan")
    execute_parser.add_argument("plan_id", help="Recovery plan ID")
    execute_parser.add_argument("--backup-id", help="Backup ID to use")
    execute_parser.add_argument("--dry-run", action="store_true", help="Dry run mode")
    
    # Test commands
    test_parser = subparsers.add_parser("test", help="Backup testing operations")
    test_subparsers = test_parser.add_subparsers(dest="test_command")
    
    run_test_parser = test_subparsers.add_parser("run", help="Run backup test")
    run_test_parser.add_argument("test_type", choices=["integrity", "restore", "recovery", "full"], help="Test type")
    run_test_parser.add_argument("--backup-id", help="Backup ID to test")
    
    test_subparsers.add_parser("summary", help="Show test summary")
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    manager = BackupManager()
    
    try:
        if args.command == "backup":
            if args.backup_command == "create":
                await manager.create_backup(args.type)
            elif args.backup_command == "list":
                await manager.list_backups(args.limit)
            elif args.backup_command == "verify":
                await manager.verify_backup(args.backup_id)
            elif args.backup_command == "restore":
                await manager.restore_backup(args.backup_id, args.dry_run)
            elif args.backup_command == "cleanup":
                await manager.cleanup_backups()
            elif args.backup_command == "status":
                await manager.backup_status()
            else:
                backup_parser.print_help()
        
        elif args.command == "recovery":
            if args.recovery_command == "list-plans":
                await manager.list_recovery_plans()
            elif args.recovery_command == "test-plan":
                await manager.test_recovery_plan(args.plan_id)
            elif args.recovery_command == "execute":
                await manager.execute_recovery(args.plan_id, args.backup_id, args.dry_run)
            else:
                recovery_parser.print_help()
        
        elif args.command == "test":
            if args.test_command == "run":
                await manager.run_backup_test(args.test_type, args.backup_id)
            elif args.test_command == "summary":
                await manager.test_summary()
            else:
                test_parser.print_help()
        
        else:
            parser.print_help()
            
    except KeyboardInterrupt:
        print("\n⚠️  Operation cancelled by user")
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())