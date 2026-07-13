#!/usr/bin/env python3
"""
Security Controller Demo
Demonstrates the security controller functionality for authorization verification,
scope checking, and destructive operation protection.
"""
import uuid
from datetime import datetime

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.services.security.security_controller import SecurityController
from src.core.interfaces.data_models import (
    TargetConfig, TestScope, AuthorizationLevel, Severity
)


def main():
    """Demonstrate security controller functionality."""
    print("=== Security Controller Demo ===\n")
    
    # Initialize security controller
    controller = SecurityController()
    
    # Create sample target configuration
    target_config = TargetConfig(
        id=str(uuid.uuid4()),
        name="Demo Target",
        domain="demo.example.com",
        ip_ranges=["192.168.100.0/24"],
        excluded_ips=["192.168.100.1"],
        authorized_by="security@example.com",
        authorization_document="AUTH-DEMO-2024",
        authorization_level=AuthorizationLevel.FULL,
        test_scope=TestScope(
            included_networks=["192.168.100.0/24"],
            excluded_networks=["192.168.100.0/28"],
            included_domains=["demo.example.com", "test.demo.example.com"],
            excluded_domains=["admin.demo.example.com"],
            forbidden_operations=["data_destruction", "system_shutdown"]
        ),
        contact_email="admin@example.com",
        emergency_contact="emergency@example.com"
    )
    
    print("1. Registering Target Authorization")
    print("-" * 40)
    success = controller.register_target_authorization(target_config)
    print(f"Registration successful: {success}")
    print(f"Active authorizations: {len(controller.active_authorizations)}")
    print()
    
    print("2. Testing Authorization Validation")
    print("-" * 40)
    
    # Test valid target
    valid_result = controller.validate_target_authorization(
        "demo.example.com",
        "AUTH-DEMO-2024"
    )
    print(f"Valid target (demo.example.com): {valid_result}")
    
    # Test invalid target
    invalid_result = controller.validate_target_authorization(
        "unauthorized.com",
        "INVALID-AUTH"
    )
    print(f"Invalid target (unauthorized.com): {invalid_result}")
    
    # Test out-of-scope target
    out_of_scope_result = controller.validate_target_authorization(
        "admin.demo.example.com",
        "AUTH-DEMO-2024"
    )
    print(f"Out-of-scope target (admin.demo.example.com): {out_of_scope_result}")
    print()
    
    print("3. Testing Operation Safety Checks")
    print("-" * 40)
    
    # Test safe operation
    safe_op = controller.check_destructive_operation(
        "port_scan",
        "demo.example.com"
    )
    print(f"Safe operation (port_scan): {safe_op}")
    
    # Test destructive operation with full authorization
    destructive_op = controller.check_destructive_operation(
        "file_delete",
        "demo.example.com"
    )
    print(f"Destructive operation with FULL auth (file_delete): {destructive_op}")
    
    # Test forbidden operation
    forbidden_op = controller.check_destructive_operation(
        "data_destruction",
        "demo.example.com"
    )
    print(f"Forbidden operation (data_destruction): {forbidden_op}")
    
    # Test high-risk operation
    high_risk_op = controller.check_destructive_operation(
        "privilege_escalation",
        "demo.example.com"
    )
    print(f"High-risk operation (privilege_escalation): {high_risk_op}")
    print()
    
    print("4. Authorization Status Check")
    print("-" * 40)
    status = controller.get_authorization_status("demo.example.com")
    if status:
        print(f"Target: {status.target}")
        print(f"Authorized: {status.is_authorized}")
        print(f"Authorization Level: {status.authorization_level}")
        print(f"Reason: {status.reason}")
    print()
    
    print("5. Security Violations")
    print("-" * 40)
    violations = controller.get_security_violations()
    print(f"Total violations: {len(violations)}")
    
    for violation in violations[:3]:  # Show first 3 violations
        print(f"- {violation.violation_type.value}: {violation.description}")
        print(f"  Severity: {violation.severity.value}, Target: {violation.target}")
    print()
    
    print("6. Cleanup Management")
    print("-" * 40)
    exercise_id = "demo-exercise-123"
    
    # Schedule cleanup
    cleanup_scheduled = controller.schedule_cleanup(exercise_id, "demo_completed")
    print(f"Cleanup scheduled: {cleanup_scheduled}")
    
    if exercise_id in controller.cleanup_tasks:
        tasks = controller.cleanup_tasks[exercise_id]
        print(f"Cleanup tasks: {len(tasks)}")
        for task in tasks:
            print(f"- {task['task_type']}: {task['description']}")
    
    # Execute cleanup
    cleanup_executed = controller.execute_cleanup(exercise_id)
    print(f"Cleanup executed: {cleanup_executed}")
    print()
    
    print("7. Security Event Log")
    print("-" * 40)
    print(f"Total events logged: {len(controller.operation_history)}")
    
    # Show recent events
    for event in controller.operation_history[-5:]:  # Show last 5 events
        print(f"- {event['event_type']}: {event['description']}")
        print(f"  Severity: {event['severity']}, Success: {event['success']}")
    print()
    
    print("8. Authorization Revocation")
    print("-" * 40)
    revoked = controller.revoke_target_authorization(target_config.id)
    print(f"Authorization revoked: {revoked}")
    print(f"Active authorizations: {len(controller.active_authorizations)}")
    print()
    
    print("=== Demo Complete ===")


if __name__ == "__main__":
    main()