#!/usr/bin/env python3
"""
Backup and Disaster Recovery Monitoring Script
Provides comprehensive monitoring and alerting for backup and recovery operations.
"""

import asyncio
import argparse
import sys
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import requests

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from src.services.backup.backup_service import BackupService, BackupConfig
from src.services.backup.disaster_recovery import DisasterRecoveryService
from src.services.backup.backup_testing import BackupTestingService, TestStatus
from src.core.config.settings import get_settings


class BackupMonitor:
    """Backup and disaster recovery monitoring service."""
    
    def __init__(self, config_file: Optional[str] = None):
        self.settings = get_settings()
        self.config = self._load_config(config_file)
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
        
        # Monitoring state
        self.last_check_time = datetime.now()
        self.alert_history = []
        self.metrics_history = []
        self.testing_service = BackupTestingService(self.backup_service, self.recovery_service)
        
        self.logger = logging.getLogger(__name__)
        self.alerts = []
    
    def _load_config(self, config_file: Optional[str]) -> Dict[str, Any]:
        """Load monitoring configuration."""
        default_config_file = "data/backup_tests/test_config.json"
        config_path = Path(config_file or default_config_file)
        
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            # Return default configuration
            return {
                "test_thresholds": {
                    "integrity_check": {"min_success_rate": 0.95},
                    "restore_test": {"min_success_rate": 0.85},
                    "recovery_plan_test": {"min_success_rate": 0.90}
                },
                "notification_settings": {
                    "email_alerts": {"enabled": False},
                    "webhook_alerts": {"enabled": False},
                    "log_alerts": {"enabled": True}
                }
            }
    
    def setup_logging(self):
        """Setup logging configuration."""
        log_level = logging.INFO
        if self.config.get("debug", False):
            log_level = logging.DEBUG
        
        logging.basicConfig(
            level=log_level,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler('data/backup_tests/monitoring.log')
            ]
        )
    
    def add_alert(self, level: str, message: str, details: Dict[str, Any] = None):
        """Add alert to the alerts list."""
        alert = {
            "timestamp": datetime.now().isoformat(),
            "level": level,
            "message": message,
            "details": details or {}
        }
        
        self.alerts.append(alert)
        
        # Log the alert
        log_method = getattr(self.logger, level.lower(), self.logger.info)
        log_method(f"ALERT: {message}")
        
        if details:
            for key, value in details.items():
                log_method(f"  {key}: {value}")
    
    async def check_backup_health(self) -> Dict[str, Any]:
        """Check backup system health."""
        self.logger.info("Checking backup system health...")
        
        health_status = {
            "overall_status": "healthy",
            "checks": {},
            "alerts": []
        }
        
        try:
            # Get backup status
            backup_status = await self.backup_service.get_backup_status()
            
            # Check 1: Recent backup availability
            if backup_status["total_backups"] == 0:
                health_status["overall_status"] = "critical"
                health_status["checks"]["recent_backup"] = "failed"
                self.add_alert("critical", "No backups available", {
                    "total_backups": backup_status["total_backups"]
                })
            elif backup_status.get("latest_backup"):
                latest_backup = backup_status["latest_backup"]
                backup_age = datetime.now() - datetime.fromisoformat(latest_backup["timestamp"])
                
                if backup_age.days > 2:
                    health_status["overall_status"] = "warning"
                    health_status["checks"]["recent_backup"] = "warning"
                    self.add_alert("warning", f"Latest backup is {backup_age.days} days old", {
                        "backup_id": latest_backup["backup_id"],
                        "backup_age_days": backup_age.days
                    })
                else:
                    health_status["checks"]["recent_backup"] = "passed"
            
            # Check 2: Backup success rate
            if backup_status["total_backups"] > 0:
                success_rate = backup_status["successful_backups"] / backup_status["total_backups"]
                
                if success_rate < 0.8:
                    health_status["overall_status"] = "critical"
                    health_status["checks"]["success_rate"] = "failed"
                    self.add_alert("critical", f"Backup success rate too low: {success_rate:.2%}", {
                        "success_rate": success_rate,
                        "successful_backups": backup_status["successful_backups"],
                        "total_backups": backup_status["total_backups"]
                    })
                elif success_rate < 0.95:
                    if health_status["overall_status"] == "healthy":
                        health_status["overall_status"] = "warning"
                    health_status["checks"]["success_rate"] = "warning"
                    self.add_alert("warning", f"Backup success rate below optimal: {success_rate:.2%}", {
                        "success_rate": success_rate
                    })
                else:
                    health_status["checks"]["success_rate"] = "passed"
            
            # Check 3: Storage space
            backup_dir = Path(self.backup_config.backup_dir)
            if backup_dir.exists():
                import shutil
                total, used, free = shutil.disk_usage(backup_dir)
                free_percent = free / total * 100
                
                if free_percent < 10:
                    health_status["overall_status"] = "critical"
                    health_status["checks"]["storage_space"] = "failed"
                    self.add_alert("critical", f"Low disk space: {free_percent:.1f}% free", {
                        "free_percent": free_percent,
                        "free_gb": free / (1024**3),
                        "total_gb": total / (1024**3)
                    })
                elif free_percent < 20:
                    if health_status["overall_status"] == "healthy":
                        health_status["overall_status"] = "warning"
                    health_status["checks"]["storage_space"] = "warning"
                    self.add_alert("warning", f"Disk space getting low: {free_percent:.1f}% free", {
                        "free_percent": free_percent
                    })
                else:
                    health_status["checks"]["storage_space"] = "passed"
            
            # Check 4: Test results
            test_summary = self.testing_service.get_test_summary()
            
            if test_summary["total_tests"] > 0:
                if test_summary["success_rate"] < 0.8:
                    health_status["overall_status"] = "critical"
                    health_status["checks"]["test_results"] = "failed"
                    self.add_alert("critical", f"Test success rate too low: {test_summary['success_rate']:.2%}", {
                        "test_success_rate": test_summary["success_rate"],
                        "total_tests": test_summary["total_tests"]
                    })
                elif test_summary["success_rate"] < 0.95:
                    if health_status["overall_status"] == "healthy":
                        health_status["overall_status"] = "warning"
                    health_status["checks"]["test_results"] = "warning"
                    self.add_alert("warning", f"Test success rate below optimal: {test_summary['success_rate']:.2%}")
                else:
                    health_status["checks"]["test_results"] = "passed"
            else:
                health_status["checks"]["test_results"] = "no_data"
                self.add_alert("info", "No test results available")
            
        except Exception as e:
            health_status["overall_status"] = "error"
            health_status["error"] = str(e)
            self.add_alert("error", f"Health check failed: {str(e)}")
        
        return health_status
    
    async def check_recovery_readiness(self) -> Dict[str, Any]:
        """Check disaster recovery readiness."""
        self.logger.info("Checking disaster recovery readiness...")
        
        readiness_status = {
            "overall_status": "ready",
            "checks": {},
            "alerts": []
        }
        
        try:
            # Check 1: Recovery plans availability
            plans = self.recovery_service.list_recovery_plans()
            
            if not plans:
                readiness_status["overall_status"] = "not_ready"
                readiness_status["checks"]["recovery_plans"] = "failed"
                self.add_alert("critical", "No recovery plans available")
            else:
                readiness_status["checks"]["recovery_plans"] = "passed"
                readiness_status["checks"]["plan_count"] = len(plans)
            
            # Check 2: Test recent recovery plan tests
            test_results = self.testing_service.get_test_results(limit=10)
            recovery_tests = [r for r in test_results if "recovery" in r.test_type.value]
            
            if recovery_tests:
                latest_recovery_test = recovery_tests[0]
                test_age = datetime.now() - latest_recovery_test.start_time
                
                if test_age.days > 30:
                    readiness_status["overall_status"] = "warning"
                    readiness_status["checks"]["recent_recovery_test"] = "warning"
                    self.add_alert("warning", f"Latest recovery test is {test_age.days} days old")
                else:
                    readiness_status["checks"]["recent_recovery_test"] = "passed"
                
                if latest_recovery_test.status != TestStatus.PASSED:
                    readiness_status["overall_status"] = "not_ready"
                    readiness_status["checks"]["recovery_test_status"] = "failed"
                    self.add_alert("critical", f"Latest recovery test failed: {latest_recovery_test.status.value}")
                else:
                    readiness_status["checks"]["recovery_test_status"] = "passed"
            else:
                readiness_status["overall_status"] = "warning"
                readiness_status["checks"]["recent_recovery_test"] = "no_data"
                self.add_alert("warning", "No recent recovery tests found")
            
            # Check 3: Backup availability for recovery
            backups = self.backup_service.list_backups()
            successful_backups = [b for b in backups if b.status == "success"]
            
            if not successful_backups:
                readiness_status["overall_status"] = "not_ready"
                readiness_status["checks"]["backup_availability"] = "failed"
                self.add_alert("critical", "No successful backups available for recovery")
            else:
                latest_backup = successful_backups[0]
                backup_age = datetime.now() - latest_backup.timestamp
                
                if backup_age.days > 1:
                    readiness_status["overall_status"] = "warning"
                    readiness_status["checks"]["backup_availability"] = "warning"
                    self.add_alert("warning", f"Latest successful backup is {backup_age.days} days old")
                else:
                    readiness_status["checks"]["backup_availability"] = "passed"
            
        except Exception as e:
            readiness_status["overall_status"] = "error"
            readiness_status["error"] = str(e)
            self.add_alert("error", f"Recovery readiness check failed: {str(e)}")
        
        return readiness_status
    
    async def send_email_alert(self, subject: str, body: str, recipients: List[str]):
        """Send email alert."""
        try:
            email_config = self.config.get("notification_settings", {}).get("email_alerts", {})
            
            if not email_config.get("enabled", False):
                return
            
            smtp_server = email_config.get("smtp_server")
            smtp_port = email_config.get("smtp_port", 587)
            username = email_config.get("username")
            password = email_config.get("password")
            
            if not all([smtp_server, username, password]):
                self.logger.warning("Email configuration incomplete, skipping email alert")
                return
            
            msg = MIMEMultipart()
            msg['From'] = username
            msg['To'] = ', '.join(recipients)
            msg['Subject'] = subject
            
            msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            server = smtplib.SMTP(smtp_server, smtp_port)
            server.starttls()
            server.login(username, password)
            server.send_message(msg)
            server.quit()
            
            self.logger.info(f"Email alert sent to {len(recipients)} recipients")
            
        except Exception as e:
            self.logger.error(f"Failed to send email alert: {e}")
    
    async def send_webhook_alert(self, payload: Dict[str, Any]):
        """Send webhook alert."""
        try:
            webhook_config = self.config.get("notification_settings", {}).get("webhook_alerts", {})
            
            if not webhook_config.get("enabled", False):
                return
            
            webhook_url = webhook_config.get("url")
            timeout = webhook_config.get("timeout_seconds", 30)
            
            if not webhook_url:
                self.logger.warning("Webhook URL not configured, skipping webhook alert")
                return
            
            response = requests.post(
                webhook_url,
                json=payload,
                timeout=timeout,
                headers={'Content-Type': 'application/json'}
            )
            
            response.raise_for_status()
            self.logger.info("Webhook alert sent successfully")
            
        except Exception as e:
            self.logger.error(f"Failed to send webhook alert: {e}")
    
    async def send_alerts(self):
        """Send alerts based on configuration."""
        if not self.alerts:
            return
        
        # Group alerts by level
        critical_alerts = [a for a in self.alerts if a["level"] == "critical"]
        warning_alerts = [a for a in self.alerts if a["level"] == "warning"]
        
        if critical_alerts or warning_alerts:
            # Prepare email content
            subject = f"Backup System Alert - {len(critical_alerts)} Critical, {len(warning_alerts)} Warnings"
            
            body_lines = [
                "Backup and Disaster Recovery System Alert",
                "=" * 50,
                f"Timestamp: {datetime.now().isoformat()}",
                f"Critical Alerts: {len(critical_alerts)}",
                f"Warning Alerts: {len(warning_alerts)}",
                ""
            ]
            
            if critical_alerts:
                body_lines.extend([
                    "CRITICAL ALERTS:",
                    "-" * 20
                ])
                for alert in critical_alerts:
                    body_lines.append(f"• {alert['message']}")
                    if alert.get("details"):
                        for key, value in alert["details"].items():
                            body_lines.append(f"  {key}: {value}")
                body_lines.append("")
            
            if warning_alerts:
                body_lines.extend([
                    "WARNING ALERTS:",
                    "-" * 20
                ])
                for alert in warning_alerts:
                    body_lines.append(f"• {alert['message']}")
                    if alert.get("details"):
                        for key, value in alert["details"].items():
                            body_lines.append(f"  {key}: {value}")
                body_lines.append("")
            
            body = "\n".join(body_lines)
            
            # Send email alerts
            email_config = self.config.get("notification_settings", {}).get("email_alerts", {})
            if email_config.get("enabled", False):
                recipients = email_config.get("recipients", [])
                if recipients:
                    await self.send_email_alert(subject, body, recipients)
            
            # Send webhook alerts
            webhook_payload = {
                "timestamp": datetime.now().isoformat(),
                "subject": subject,
                "critical_count": len(critical_alerts),
                "warning_count": len(warning_alerts),
                "alerts": self.alerts
            }
            await self.send_webhook_alert(webhook_payload)
    
    async def generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive monitoring report."""
        self.logger.info("Generating monitoring report...")
        
        report = {
            "timestamp": datetime.now().isoformat(),
            "backup_health": await self.check_backup_health(),
            "recovery_readiness": await self.check_recovery_readiness(),
            "alerts": self.alerts
        }
        
        # Add system statistics
        try:
            backup_status = await self.backup_service.get_backup_status()
            test_summary = self.testing_service.get_test_summary()
            
            report["statistics"] = {
                "backup_stats": backup_status,
                "test_stats": test_summary,
                "recovery_plans": len(self.recovery_service.list_recovery_plans())
            }
        except Exception as e:
            report["statistics_error"] = str(e)
        
        return report
    
    async def run_monitoring_check(self) -> Dict[str, Any]:
        """Run complete monitoring check."""
        self.logger.info("Starting backup and recovery monitoring check...")
        
        # Clear previous alerts
        self.alerts = []
        
        # Generate report
        report = await self.generate_report()
        
        # Send alerts if any
        await self.send_alerts()
        
        # Save report
        report_file = Path("data/backup_tests/monitoring_report.json")
        report_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, ensure_ascii=False, indent=2, default=str)
        
        self.logger.info(f"Monitoring report saved to: {report_file}")
        
        return report


async def main():
    """Main function."""
    parser = argparse.ArgumentParser(description="Backup and Recovery Monitoring")
    parser.add_argument("--config", help="Configuration file path")
    parser.add_argument("--output", help="Output file for report")
    parser.add_argument("--quiet", action="store_true", help="Suppress output")
    
    args = parser.parse_args()
    
    # Create monitoring directories
    Path("data/backup_tests").mkdir(parents=True, exist_ok=True)
    
    monitor = BackupMonitor(args.config)
    
    try:
        report = await monitor.run_monitoring_check()
        
        # Save report if output file specified
        if args.output:
            with open(args.output, 'w', encoding='utf-8') as f:
                json.dump(report, f, ensure_ascii=False, indent=2, default=str)
            if not args.quiet:
                print(f"Report saved to: {args.output}")
        
        # Print summary if not quiet
        if not args.quiet:
            backup_health = report["backup_health"]["overall_status"]
            recovery_readiness = report["recovery_readiness"]["overall_status"]
            alert_count = len(report["alerts"])
            
            print(f"\nMonitoring Summary:")
            print(f"  Backup Health: {backup_health}")
            print(f"  Recovery Readiness: {recovery_readiness}")
            print(f"  Alerts Generated: {alert_count}")
            
            if alert_count > 0:
                critical_alerts = len([a for a in report["alerts"] if a["level"] == "critical"])
                warning_alerts = len([a for a in report["alerts"] if a["level"] == "warning"])
                print(f"    Critical: {critical_alerts}")
                print(f"    Warnings: {warning_alerts}")
        
        # Exit with appropriate code
        overall_status = "healthy"
        if report["backup_health"]["overall_status"] == "critical" or report["recovery_readiness"]["overall_status"] == "not_ready":
            overall_status = "critical"
        elif report["backup_health"]["overall_status"] == "warning" or report["recovery_readiness"]["overall_status"] == "warning":
            overall_status = "warning"
        
        exit_code = 0 if overall_status == "healthy" else 1 if overall_status == "warning" else 2
        sys.exit(exit_code)
        
    except KeyboardInterrupt:
        print("\n⚠️  Monitoring cancelled by user")
        sys.exit(130)
    except Exception as e:
        print(f"❌ Monitoring failed with exception: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())