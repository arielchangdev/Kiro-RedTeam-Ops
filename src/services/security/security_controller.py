"""
Security controller for red team automation system.
Implements authorization verification, scope checking, and destructive operation protection.
"""
import uuid
import logging
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Set, Tuple
from enum import Enum
from dataclasses import dataclass
import ipaddress
import re

from src.core.interfaces.data_models import (
    TargetConfig, TestScope, AuthorizationLevel, Severity
)
from src.core.interfaces.orchestration import ISecurityController


class OperationType(str, Enum):
    """Types of operations that can be performed."""
    RECONNAISSANCE = "reconnaissance"
    VULNERABILITY_SCAN = "vulnerability_scan"
    EXPLOITATION = "exploitation"
    PERSISTENCE = "persistence"
    EXFILTRATION = "exfiltration"
    CLEANUP = "cleanup"


class SecurityViolationType(str, Enum):
    """Types of security violations."""
    UNAUTHORIZED_TARGET = "unauthorized_target"
    DESTRUCTIVE_OPERATION = "destructive_operation"
    SCOPE_VIOLATION = "scope_violation"
    AUTHORIZATION_EXPIRED = "authorization_expired"
    FORBIDDEN_OPERATION = "forbidden_operation"


@dataclass
class SecurityViolation:
    """Security violation event."""
    id: str
    violation_type: SecurityViolationType
    severity: Severity
    target: str
    operation: str
    description: str
    timestamp: datetime
    user_id: Optional[str] = None
    exercise_id: Optional[str] = None
    details: Optional[Dict[str, Any]] = None


@dataclass
class AuthorizationCheck:
    """Authorization check result."""
    is_authorized: bool
    target: str
    authorization_level: AuthorizationLevel
    reason: str
    expires_at: Optional[datetime] = None
    restrictions: Optional[List[str]] = None


@dataclass
class OperationCheck:
    """Operation safety check result."""
    is_safe: bool
    operation: str
    target: str
    reason: str
    risk_level: Severity
    alternatives: Optional[List[str]] = None


class SecurityController(ISecurityController):
    """Security controller implementing authorization and safety checks."""
    
    # Destructive operations that should be blocked or require special authorization
    DESTRUCTIVE_OPERATIONS = {
        "file_delete", "file_modify", "registry_modify", "service_stop",
        "service_disable", "user_delete", "user_modify", "system_shutdown",
        "system_reboot", "format_disk", "delete_database", "drop_table",
        "truncate_table", "modify_firewall", "disable_antivirus",
        "install_backdoor", "modify_system_files", "change_passwords"
    }
    
    # High-risk operations that require elevated authorization
    HIGH_RISK_OPERATIONS = {
        "privilege_escalation", "lateral_movement", "credential_dumping",
        "network_pivoting", "data_exfiltration", "persistence_mechanism",
        "rootkit_installation", "kernel_exploitation"
    }
    
    # Operations that are always forbidden
    FORBIDDEN_OPERATIONS = {
        "data_destruction", "permanent_damage", "malware_installation",
        "ransomware_deployment", "ddos_attack", "spam_sending",
        "illegal_content_access", "privacy_violation"
    }
    
    def __init__(self):
        """Initialize security controller."""
        self.logger = logging.getLogger(__name__)
        
        # Active authorizations and their configurations
        self.active_authorizations: Dict[str, TargetConfig] = {}
        
        # Security violations log
        self.security_violations: List[SecurityViolation] = []
        
        # Active cleanup tasks
        self.cleanup_tasks: Dict[str, List[Dict[str, Any]]] = {}
        
        # Operation history for audit
        self.operation_history: List[Dict[str, Any]] = []
    
    def validate_target_authorization(
        self, 
        target: str, 
        authorization_doc: str,
        exercise_id: Optional[str] = None
    ) -> bool:
        """
        Validate target is authorized for testing.
        
        Args:
            target: Target to validate (IP, domain, etc.)
            authorization_doc: Authorization document reference
            exercise_id: Exercise ID for context
            
        Returns:
            bool: True if authorized
        """
        try:
            # Find target configuration by authorization document
            target_config = self._find_target_config_by_auth_doc(authorization_doc)
            if not target_config:
                self._log_security_violation(
                    SecurityViolationType.UNAUTHORIZED_TARGET,
                    target,
                    "validate_authorization",
                    f"No valid authorization found for document: {authorization_doc}",
                    Severity.HIGH,
                    exercise_id=exercise_id
                )
                return False
            
            # Check if authorization is still valid
            if not self._is_authorization_valid(target_config):
                self._log_security_violation(
                    SecurityViolationType.AUTHORIZATION_EXPIRED,
                    target,
                    "validate_authorization",
                    f"Authorization expired for target: {target}",
                    Severity.HIGH,
                    exercise_id=exercise_id
                )
                return False
            
            # Check if target is within authorized scope
            if not self._is_target_in_scope(target, target_config):
                self._log_security_violation(
                    SecurityViolationType.SCOPE_VIOLATION,
                    target,
                    "validate_authorization",
                    f"Target {target} is outside authorized scope",
                    Severity.HIGH,
                    exercise_id=exercise_id
                )
                return False
            
            # Log successful authorization check
            self._log_operation(
                "authorization_validated",
                target,
                {"authorization_doc": authorization_doc, "exercise_id": exercise_id},
                success=True
            )
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error validating authorization for {target}: {e}")
            self._log_security_violation(
                SecurityViolationType.UNAUTHORIZED_TARGET,
                target,
                "validate_authorization",
                f"Authorization validation error: {str(e)}",
                Severity.CRITICAL,
                exercise_id=exercise_id
            )
            return False
    
    def check_destructive_operation(
        self, 
        operation: str, 
        target: str,
        user_id: Optional[str] = None,
        exercise_id: Optional[str] = None
    ) -> bool:
        """
        Check if operation is destructive and should be blocked.
        
        Args:
            operation: Operation to check
            target: Target of operation
            user_id: User performing operation
            exercise_id: Exercise ID for context
            
        Returns:
            bool: True if operation is safe
        """
        try:
            # Check if operation is explicitly forbidden
            if operation in self.FORBIDDEN_OPERATIONS:
                self._log_security_violation(
                    SecurityViolationType.FORBIDDEN_OPERATION,
                    target,
                    operation,
                    f"Operation {operation} is forbidden",
                    Severity.CRITICAL,
                    user_id=user_id,
                    exercise_id=exercise_id
                )
                return False
            
            # Check if operation is destructive
            if operation in self.DESTRUCTIVE_OPERATIONS:
                # Get target configuration to check authorization level
                target_config = self._find_target_config_for_target(target)
                if not target_config:
                    self._log_security_violation(
                        SecurityViolationType.UNAUTHORIZED_TARGET,
                        target,
                        operation,
                        f"No authorization found for destructive operation on {target}",
                        Severity.HIGH,
                        user_id=user_id,
                        exercise_id=exercise_id
                    )
                    return False
                
                # Only allow destructive operations with FULL authorization
                if target_config.authorization_level != AuthorizationLevel.FULL:
                    self._log_security_violation(
                        SecurityViolationType.DESTRUCTIVE_OPERATION,
                        target,
                        operation,
                        f"Destructive operation {operation} requires FULL authorization",
                        Severity.HIGH,
                        user_id=user_id,
                        exercise_id=exercise_id
                    )
                    return False
            
            # Check if operation is high-risk and requires elevated authorization
            if operation in self.HIGH_RISK_OPERATIONS:
                target_config = self._find_target_config_for_target(target)
                if not target_config:
                    self._log_security_violation(
                        SecurityViolationType.UNAUTHORIZED_TARGET,
                        target,
                        operation,
                        f"No authorization found for high-risk operation on {target}",
                        Severity.MEDIUM,
                        user_id=user_id,
                        exercise_id=exercise_id
                    )
                    return False
                
                # High-risk operations require at least LIMITED authorization
                if target_config.authorization_level == AuthorizationLevel.READ_ONLY:
                    self._log_security_violation(
                        SecurityViolationType.DESTRUCTIVE_OPERATION,
                        target,
                        operation,
                        f"High-risk operation {operation} not allowed with READ_ONLY authorization",
                        Severity.MEDIUM,
                        user_id=user_id,
                        exercise_id=exercise_id
                    )
                    return False
            
            # Check if operation is allowed by target scope
            target_config = self._find_target_config_for_target(target)
            if target_config and not target_config.test_scope.is_operation_allowed(operation):
                self._log_security_violation(
                    SecurityViolationType.SCOPE_VIOLATION,
                    target,
                    operation,
                    f"Operation {operation} is forbidden by test scope",
                    Severity.MEDIUM,
                    user_id=user_id,
                    exercise_id=exercise_id
                )
                return False
            
            # Log safe operation
            self._log_operation(
                "operation_approved",
                target,
                {
                    "operation": operation,
                    "user_id": user_id,
                    "exercise_id": exercise_id,
                    "risk_level": self._get_operation_risk_level(operation)
                },
                success=True
            )
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error checking operation {operation} on {target}: {e}")
            self._log_security_violation(
                SecurityViolationType.DESTRUCTIVE_OPERATION,
                target,
                operation,
                f"Operation check error: {str(e)}",
                Severity.HIGH,
                user_id=user_id,
                exercise_id=exercise_id
            )
            return False
    
    def log_security_event(self, event: Dict[str, Any]) -> None:
        """
        Log security-related event.
        
        Args:
            event: Security event details
        """
        try:
            # Standardize event format
            standardized_event = {
                "id": str(uuid.uuid4()),
                "timestamp": datetime.now().isoformat(),
                "event_type": event.get("event_type", "security_event"),
                "severity": event.get("severity", "info"),
                "source": event.get("source", "security_controller"),
                "target": event.get("target"),
                "operation": event.get("operation"),
                "user_id": event.get("user_id"),
                "exercise_id": event.get("exercise_id"),
                "description": event.get("description", ""),
                "details": event.get("details", {}),
                "success": event.get("success", True)
            }
            
            # Add to operation history
            self.operation_history.append(standardized_event)
            
            # Log to system logger
            log_level = getattr(logging, event.get("severity", "INFO").upper(), logging.INFO)
            self.logger.log(
                log_level,
                f"Security Event: {standardized_event['description']} "
                f"[Target: {standardized_event['target']}, "
                f"Operation: {standardized_event['operation']}]"
            )
            
        except Exception as e:
            self.logger.error(f"Error logging security event: {e}")
    
    def register_target_authorization(self, target_config: TargetConfig) -> bool:
        """
        Register target authorization for testing.
        
        Args:
            target_config: Target configuration with authorization
            
        Returns:
            bool: True if registration successful
        """
        try:
            # Validate authorization
            if not target_config.validate_authorization():
                self.logger.error(f"Invalid authorization for target {target_config.name}")
                return False
            
            # Store active authorization
            self.active_authorizations[target_config.id] = target_config
            
            # Log authorization registration
            self.log_security_event({
                "event_type": "authorization_registered",
                "severity": "info",
                "target": target_config.domain,
                "description": f"Authorization registered for {target_config.name}",
                "details": target_config.get_authorization_summary()
            })
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error registering authorization: {e}")
            return False
    
    def revoke_target_authorization(self, target_config_id: str) -> bool:
        """
        Revoke target authorization.
        
        Args:
            target_config_id: Target configuration ID
            
        Returns:
            bool: True if revocation successful
        """
        try:
            if target_config_id in self.active_authorizations:
                target_config = self.active_authorizations[target_config_id]
                
                # Trigger cleanup for this target
                self.schedule_cleanup(target_config_id, "authorization_revoked")
                
                # Remove authorization
                del self.active_authorizations[target_config_id]
                
                # Log revocation
                self.log_security_event({
                    "event_type": "authorization_revoked",
                    "severity": "warning",
                    "target": target_config.domain,
                    "description": f"Authorization revoked for {target_config.name}",
                    "details": {"target_config_id": target_config_id}
                })
                
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Error revoking authorization: {e}")
            return False
    
    def schedule_cleanup(
        self, 
        exercise_id: str, 
        reason: str = "exercise_completed"
    ) -> bool:
        """
        Schedule cleanup tasks for exercise.
        
        Args:
            exercise_id: Exercise ID
            reason: Reason for cleanup
            
        Returns:
            bool: True if cleanup scheduled successfully
        """
        try:
            cleanup_tasks = [
                {
                    "task_id": str(uuid.uuid4()),
                    "task_type": "remove_backdoors",
                    "description": "Remove all installed backdoors and persistence mechanisms",
                    "priority": "high",
                    "scheduled_at": datetime.now(),
                    "status": "pending"
                },
                {
                    "task_id": str(uuid.uuid4()),
                    "task_type": "clear_logs",
                    "description": "Clear test-related log entries",
                    "priority": "medium",
                    "scheduled_at": datetime.now(),
                    "status": "pending"
                },
                {
                    "task_id": str(uuid.uuid4()),
                    "task_type": "restore_configurations",
                    "description": "Restore original system configurations",
                    "priority": "high",
                    "scheduled_at": datetime.now(),
                    "status": "pending"
                },
                {
                    "task_id": str(uuid.uuid4()),
                    "task_type": "remove_test_files",
                    "description": "Remove test files and artifacts",
                    "priority": "medium",
                    "scheduled_at": datetime.now(),
                    "status": "pending"
                }
            ]
            
            # Store cleanup tasks
            self.cleanup_tasks[exercise_id] = cleanup_tasks
            
            # Log cleanup scheduling
            self.log_security_event({
                "event_type": "cleanup_scheduled",
                "severity": "info",
                "exercise_id": exercise_id,
                "description": f"Cleanup scheduled for exercise {exercise_id}",
                "details": {
                    "reason": reason,
                    "tasks_count": len(cleanup_tasks),
                    "tasks": [task["task_type"] for task in cleanup_tasks]
                }
            })
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error scheduling cleanup for exercise {exercise_id}: {e}")
            return False
    
    def execute_cleanup(self, exercise_id: str) -> bool:
        """
        Execute cleanup tasks for exercise.
        
        Args:
            exercise_id: Exercise ID
            
        Returns:
            bool: True if cleanup executed successfully
        """
        try:
            if exercise_id not in self.cleanup_tasks:
                self.logger.warning(f"No cleanup tasks found for exercise {exercise_id}")
                return False
            
            tasks = self.cleanup_tasks[exercise_id]
            completed_tasks = 0
            failed_tasks = 0
            
            for task in tasks:
                try:
                    # Execute cleanup task based on type
                    success = self._execute_cleanup_task(task, exercise_id)
                    
                    if success:
                        task["status"] = "completed"
                        task["completed_at"] = datetime.now()
                        completed_tasks += 1
                    else:
                        task["status"] = "failed"
                        task["failed_at"] = datetime.now()
                        failed_tasks += 1
                        
                except Exception as task_error:
                    self.logger.error(f"Error executing cleanup task {task['task_id']}: {task_error}")
                    task["status"] = "failed"
                    task["error"] = str(task_error)
                    failed_tasks += 1
            
            # Log cleanup results
            self.log_security_event({
                "event_type": "cleanup_executed",
                "severity": "info" if failed_tasks == 0 else "warning",
                "exercise_id": exercise_id,
                "description": f"Cleanup executed for exercise {exercise_id}",
                "details": {
                    "total_tasks": len(tasks),
                    "completed_tasks": completed_tasks,
                    "failed_tasks": failed_tasks
                }
            })
            
            return failed_tasks == 0
            
        except Exception as e:
            self.logger.error(f"Error executing cleanup for exercise {exercise_id}: {e}")
            return False
    
    def get_security_violations(
        self,
        severity: Optional[Severity] = None,
        violation_type: Optional[SecurityViolationType] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None
    ) -> List[SecurityViolation]:
        """
        Get security violations with filtering.
        
        Args:
            severity: Filter by severity
            violation_type: Filter by violation type
            start_time: Filter by start time
            end_time: Filter by end time
            
        Returns:
            List[SecurityViolation]: Filtered violations
        """
        violations = self.security_violations
        
        if severity:
            violations = [v for v in violations if v.severity == severity]
        
        if violation_type:
            violations = [v for v in violations if v.violation_type == violation_type]
        
        if start_time:
            violations = [v for v in violations if v.timestamp >= start_time]
        
        if end_time:
            violations = [v for v in violations if v.timestamp <= end_time]
        
        return sorted(violations, key=lambda x: x.timestamp, reverse=True)
    
    def get_authorization_status(self, target: str) -> Optional[AuthorizationCheck]:
        """
        Get authorization status for target.
        
        Args:
            target: Target to check
            
        Returns:
            Optional[AuthorizationCheck]: Authorization status or None
        """
        target_config = self._find_target_config_for_target(target)
        if not target_config:
            return AuthorizationCheck(
                is_authorized=False,
                target=target,
                authorization_level=AuthorizationLevel.READ_ONLY,
                reason="No authorization found"
            )
        
        is_valid = self._is_authorization_valid(target_config)
        in_scope = self._is_target_in_scope(target, target_config)
        
        return AuthorizationCheck(
            is_authorized=is_valid and in_scope,
            target=target,
            authorization_level=target_config.authorization_level,
            reason="Valid authorization" if is_valid and in_scope else "Invalid or expired authorization",
            expires_at=None,  # Could be implemented based on authorization document
            restrictions=target_config.test_scope.forbidden_operations
        )
    
    def _find_target_config_by_auth_doc(self, authorization_doc: str) -> Optional[TargetConfig]:
        """Find target configuration by authorization document."""
        for config in self.active_authorizations.values():
            if config.authorization_document == authorization_doc:
                return config
        return None
    
    def _find_target_config_for_target(self, target: str) -> Optional[TargetConfig]:
        """Find target configuration that covers the given target."""
        for config in self.active_authorizations.values():
            if self._is_target_in_scope(target, config):
                return config
        return None
    
    def _is_authorization_valid(self, target_config: TargetConfig) -> bool:
        """Check if authorization is still valid."""
        # Basic validation - in real implementation would check expiration dates
        return target_config.validate_authorization()
    
    def _is_target_in_scope(self, target: str, target_config: TargetConfig) -> bool:
        """Check if target is within authorized scope."""
        # First check test scope exclusions
        if not target_config.test_scope.is_target_in_scope(target):
            return False
        
        # Check domain scope
        if target == target_config.domain or target.endswith(f".{target_config.domain}"):
            return True
        
        # Check IP scope
        if target_config.is_ip_in_scope(target):
            return True
        
        return False
    
    def _get_operation_risk_level(self, operation: str) -> str:
        """Get risk level for operation."""
        if operation in self.FORBIDDEN_OPERATIONS:
            return "critical"
        elif operation in self.DESTRUCTIVE_OPERATIONS:
            return "high"
        elif operation in self.HIGH_RISK_OPERATIONS:
            return "medium"
        else:
            return "low"
    
    def _log_security_violation(
        self,
        violation_type: SecurityViolationType,
        target: str,
        operation: str,
        description: str,
        severity: Severity,
        user_id: Optional[str] = None,
        exercise_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> None:
        """Log security violation."""
        violation = SecurityViolation(
            id=str(uuid.uuid4()),
            violation_type=violation_type,
            severity=severity,
            target=target,
            operation=operation,
            description=description,
            timestamp=datetime.now(),
            user_id=user_id,
            exercise_id=exercise_id,
            details=details or {}
        )
        
        self.security_violations.append(violation)
        
        # Also log as security event
        self.log_security_event({
            "event_type": "security_violation",
            "severity": severity.value,
            "target": target,
            "operation": operation,
            "description": description,
            "user_id": user_id,
            "exercise_id": exercise_id,
            "details": {
                "violation_type": violation_type.value,
                "violation_id": violation.id,
                **(details or {})
            },
            "success": False
        })
    
    def _log_operation(
        self,
        operation_type: str,
        target: str,
        details: Dict[str, Any],
        success: bool = True
    ) -> None:
        """Log operation for audit trail."""
        self.log_security_event({
            "event_type": operation_type,
            "severity": "info",
            "target": target,
            "description": f"Operation {operation_type} on {target}",
            "details": details,
            "success": success
        })
    
    def _execute_cleanup_task(self, task: Dict[str, Any], exercise_id: str) -> bool:
        """
        Execute individual cleanup task.
        
        Args:
            task: Cleanup task details
            exercise_id: Exercise ID
            
        Returns:
            bool: True if task executed successfully
        """
        task_type = task["task_type"]
        
        try:
            if task_type == "remove_backdoors":
                # In real implementation, would remove actual backdoors
                self.logger.info(f"Removing backdoors for exercise {exercise_id}")
                return True
                
            elif task_type == "clear_logs":
                # In real implementation, would clear test-related logs
                self.logger.info(f"Clearing logs for exercise {exercise_id}")
                return True
                
            elif task_type == "restore_configurations":
                # In real implementation, would restore system configurations
                self.logger.info(f"Restoring configurations for exercise {exercise_id}")
                return True
                
            elif task_type == "remove_test_files":
                # In real implementation, would remove test files
                self.logger.info(f"Removing test files for exercise {exercise_id}")
                return True
                
            else:
                self.logger.warning(f"Unknown cleanup task type: {task_type}")
                return False
                
        except Exception as e:
            self.logger.error(f"Error executing cleanup task {task_type}: {e}")
            return False
    
    # 新增安全測試相關方法
    def validate_input(self, input_data: str) -> bool:
        """驗證輸入是否安全"""
        from src.core.config.security import SecurityTestingConfig
        security_config = SecurityTestingConfig()
        return security_config.validate_input(input_data)
    
    def validate_password_strength(self, password: str) -> bool:
        """驗證密碼強度"""
        from src.core.config.security import SecurityTestingConfig
        security_config = SecurityTestingConfig()
        return security_config.validate_password_strength(password)
    
    def validate_session(self, session_data: dict) -> bool:
        """驗證會話是否有效"""
        from src.core.config.security import SecurityTestingConfig
        security_config = SecurityTestingConfig()
        return security_config.validate_session(session_data)
    
    def validate_file_upload(self, filename: str, content_type: str) -> bool:
        """驗證檔案上傳是否安全"""
        from src.core.config.security import SecurityTestingConfig
        security_config = SecurityTestingConfig()
        return security_config.validate_file_upload(filename, content_type)
    
    def check_rate_limit(self, user_id: str, endpoint: str, limit: int = 100) -> bool:
        """檢查速率限制"""
        from src.core.config.security import SecurityTestingConfig
        security_config = SecurityTestingConfig()
        return security_config.check_rate_limit(user_id, endpoint, limit)
    
    def sanitize_error_message(self, error_message: str) -> str:
        """清理錯誤訊息中的敏感資訊"""
        from src.core.config.security import SecurityTestingConfig
        security_config = SecurityTestingConfig()
        return security_config.sanitize_error_message(error_message)