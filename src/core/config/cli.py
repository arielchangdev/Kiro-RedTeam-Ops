"""
Command-line interface for configuration validation and repair tools.
"""
import argparse
import json
import sys
from pathlib import Path
from typing import Dict, Any
import logging

from .validator import ConfigValidator, ValidationSeverity
from .repair import ConfigRepairer

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ConfigCLI:
    """Command-line interface for configuration tools."""
    
    def __init__(self):
        self.validator = ConfigValidator()
        self.repairer = ConfigRepairer()
    
    def validate_command(self, args):
        """Handle validate command."""
        print("🔍 Starting configuration validation...")
        print()
        
        results = self.validator.validate_all()
        summary = self.validator.get_summary(results)
        
        # Print results
        self._print_validation_results(results, summary)
        
        # Save results to file if requested
        if args.output:
            self._save_results_to_file(results, args.output)
            print(f"📄 Results saved to: {args.output}")
        
        # Exit with error code if validation failed
        if not summary['overall_valid']:
            sys.exit(1)
    
    def repair_command(self, args):
        """Handle repair command."""
        print("🔧 Starting configuration repair...")
        print()
        
        # First validate to identify issues
        validation_results = self.validator.validate_all()
        validation_summary = self.validator.get_summary(validation_results)
        
        if validation_summary['overall_valid']:
            print("✅ No configuration issues found. Nothing to repair.")
            return
        
        print(f"Found {validation_summary['total_issues']} issues to repair:")
        print()
        
        # Show what will be repaired
        for component, result in validation_results.items():
            if result.issues:
                print(f"📋 {component.upper()}:")
                for issue in result.issues:
                    if issue.auto_fixable:
                        print(f"  🔧 {issue.message}")
                    else:
                        print(f"  ⚠️  {issue.message} (manual fix required)")
                print()
        
        # Ask for confirmation unless --yes flag is used
        if not args.yes:
            response = input("Proceed with repairs? (y/N): ")
            if response.lower() not in ['y', 'yes']:
                print("Repair cancelled.")
                return
        
        # Perform repairs
        repair_results = self.repairer.repair_all(validation_results)
        repair_summary = self.repairer.get_repair_summary(repair_results)
        
        # Print repair results
        self._print_repair_results(repair_results, repair_summary)
        
        # Generate suggestions for manual fixes
        suggestions = self.repairer.generate_repair_suggestions(validation_results)
        if suggestions:
            print("\n📝 Manual fixes required:")
            for suggestion in suggestions:
                print(f"  • {suggestion['component']}: {suggestion['issue']}")
                print(f"    💡 {suggestion['suggestion']}")
                if suggestion['location']:
                    print(f"    📍 Location: {suggestion['location']}")
                print()
    
    def backup_command(self, args):
        """Handle backup command."""
        print("💾 Creating configuration backups...")
        
        config_files = [
            "docker-compose.yml",
            "docker/prometheus/prometheus.yml",
            ".env"
        ]
        
        backup_manager = self.repairer.backup_manager
        backups_created = []
        
        for config_file in config_files:
            if Path(config_file).exists():
                try:
                    backup_path = backup_manager.create_backup(
                        config_file, 
                        f"Manual backup - {args.description or 'No description'}"
                    )
                    backups_created.append(backup_path)
                    print(f"✅ Backed up: {config_file} -> {backup_path}")
                except Exception as e:
                    print(f"❌ Failed to backup {config_file}: {str(e)}")
        
        print(f"\n📦 Created {len(backups_created)} backups")
    
    def restore_command(self, args):
        """Handle restore command."""
        print(f"🔄 Restoring configuration from backup: {args.backup_path}")
        
        backup_manager = self.repairer.backup_manager
        
        if backup_manager.restore_backup(args.backup_path):
            print("✅ Configuration restored successfully")
        else:
            print("❌ Failed to restore configuration")
            sys.exit(1)
    
    def list_backups_command(self, args):
        """Handle list-backups command."""
        print("📋 Available configuration backups:")
        print()
        
        backup_manager = self.repairer.backup_manager
        backups = backup_manager.list_backups()
        
        if not backups:
            print("No backups found.")
            return
        
        for backup in backups:
            print(f"📄 {Path(backup['backup_path']).name}")
            print(f"   Original: {backup['original_path']}")
            print(f"   Created: {backup['backup_time']}")
            print(f"   Size: {backup['file_size']} bytes")
            if backup['description']:
                print(f"   Description: {backup['description']}")
            print()
    
    def _print_validation_results(self, results: Dict[str, Any], summary: Dict[str, Any]):
        """Print validation results in a formatted way."""
        if summary['overall_valid']:
            print("✅ All configurations are valid!")
        else:
            print("❌ Configuration validation failed!")
        
        print()
        print(f"📊 Summary:")
        print(f"   Components validated: {summary['components_validated']}")
        print(f"   Total issues: {summary['total_issues']}")
        print(f"   Errors: {summary['total_errors']}")
        print(f"   Warnings: {summary['total_warnings']}")
        print(f"   Critical issues: {summary['critical_issues']}")
        print()
        
        # Print detailed results for each component
        for component, result in results.items():
            if result.issues:
                print(f"📋 {component.upper()} Issues:")
                
                # Group issues by severity
                critical_issues = [i for i in result.issues if i.severity == ValidationSeverity.CRITICAL]
                error_issues = [i for i in result.issues if i.severity == ValidationSeverity.ERROR]
                warning_issues = [i for i in result.issues if i.severity == ValidationSeverity.WARNING]
                info_issues = [i for i in result.issues if i.severity == ValidationSeverity.INFO]
                
                for issues, icon in [(critical_issues, "🚨"), (error_issues, "❌"), (warning_issues, "⚠️"), (info_issues, "ℹ️")]:
                    for issue in issues:
                        print(f"  {icon} {issue.message}")
                        if issue.location:
                            print(f"     📍 {issue.location}")
                        if issue.suggestion:
                            print(f"     💡 {issue.suggestion}")
                        print()
            else:
                print(f"✅ {component.upper()}: No issues found")
                print()
    
    def _print_repair_results(self, repair_results: Dict[str, Any], summary: Dict[str, Any]):
        """Print repair results in a formatted way."""
        print("🔧 Repair Results:")
        print()
        
        print(f"📊 Summary:")
        print(f"   Components processed: {summary['total_components']}")
        print(f"   Successful repairs: {summary['successful_repairs']}")
        print(f"   Failed repairs: {summary['failed_repairs']}")
        print(f"   Total actions: {summary['total_actions']}")
        print(f"   Issues fixed: {summary['total_issues_fixed']}")
        print()
        
        # Print detailed results for each component
        for component, result in repair_results.items():
            if result.actions_performed:
                print(f"🔧 {component.upper()} Repairs:")
                
                for action in result.actions_performed:
                    if action.success:
                        print(f"  ✅ {action.description}")
                    else:
                        print(f"  ❌ {action.description}")
                        if action.error_message:
                            print(f"     Error: {action.error_message}")
                
                if result.backup_location:
                    print(f"  💾 Backup created: {result.backup_location}")
                print()
            else:
                print(f"ℹ️  {component.upper()}: No repairs needed")
                print()
    
    def _save_results_to_file(self, results: Dict[str, Any], output_file: str):
        """Save validation results to a JSON file."""
        # Convert results to JSON-serializable format
        json_results = {}
        for component, result in results.items():
            json_results[component] = {
                'is_valid': result.is_valid,
                'issues': [
                    {
                        'severity': issue.severity.value,
                        'component': issue.component,
                        'message': issue.message,
                        'location': issue.location,
                        'suggestion': issue.suggestion,
                        'auto_fixable': issue.auto_fixable
                    }
                    for issue in result.issues
                ]
            }
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(json_results, f, indent=2, ensure_ascii=False)


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Red Team Automation Configuration Tools",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s validate                    # Validate all configurations
  %(prog)s validate --output report.json  # Save results to file
  %(prog)s repair                      # Repair configuration issues
  %(prog)s repair --yes                # Repair without confirmation
  %(prog)s backup --description "Before update"  # Create backup
  %(prog)s restore backup_file.backup  # Restore from backup
  %(prog)s list-backups               # List available backups
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Validate command
    validate_parser = subparsers.add_parser('validate', help='Validate configurations')
    validate_parser.add_argument(
        '--output', '-o',
        help='Save validation results to JSON file'
    )
    
    # Repair command
    repair_parser = subparsers.add_parser('repair', help='Repair configuration issues')
    repair_parser.add_argument(
        '--yes', '-y',
        action='store_true',
        help='Proceed with repairs without confirmation'
    )
    
    # Backup command
    backup_parser = subparsers.add_parser('backup', help='Create configuration backups')
    backup_parser.add_argument(
        '--description', '-d',
        help='Description for the backup'
    )
    
    # Restore command
    restore_parser = subparsers.add_parser('restore', help='Restore from backup')
    restore_parser.add_argument(
        'backup_path',
        help='Path to backup file to restore'
    )
    
    # List backups command
    subparsers.add_parser('list-backups', help='List available backups')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return
    
    cli = ConfigCLI()
    
    try:
        if args.command == 'validate':
            cli.validate_command(args)
        elif args.command == 'repair':
            cli.repair_command(args)
        elif args.command == 'backup':
            cli.backup_command(args)
        elif args.command == 'restore':
            cli.restore_command(args)
        elif args.command == 'list-backups':
            cli.list_backups_command(args)
    except KeyboardInterrupt:
        print("\n⚠️  Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {str(e)}")
        logger.exception("Unexpected error occurred")
        sys.exit(1)


if __name__ == '__main__':
    main()