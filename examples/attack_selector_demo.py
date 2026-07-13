#!/usr/bin/env python3
"""
Demo script for the Attack Module Selector.
Shows how to use the attack selector to match vulnerabilities to appropriate attack modules.
"""
import sys
import os
from datetime import datetime

# Add project root to path for imports
project_root = os.path.join(os.path.dirname(__file__), '..')
sys.path.insert(0, project_root)

from src.services.exploitation.attack_selector import AttackModuleSelector, AttackType, ExploitComplexity
from src.services.exploitation.metasploit_interface import MetasploitInterface
from src.core.interfaces.data_models import SecurityFinding, Severity, FindingType


def create_sample_vulnerabilities():
    """Create sample vulnerabilities for demonstration."""
    vulnerabilities = [
        SecurityFinding(
            id="vuln-001",
            title="SQL Injection in Login Form",
            description="The login form is vulnerable to SQL injection attacks allowing database access",
            severity=Severity.HIGH,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=8.5,
            affected_assets=["web-server-01"],
            remediation="Use parameterized queries and input validation",
            module_source="WebScannerModule"
        ),
        SecurityFinding(
            id="vuln-002",
            title="SMB Vulnerability (MS17-010)",
            description="System vulnerable to EternalBlue SMB exploit allowing remote code execution",
            severity=Severity.CRITICAL,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=9.3,
            affected_assets=["server-01"],
            remediation="Apply Microsoft security patch MS17-010",
            module_source="NetworkScannerModule"
        ),
        SecurityFinding(
            id="vuln-003",
            title="Reflected XSS in Search Function",
            description="Cross-site scripting vulnerability in search functionality",
            severity=Severity.MEDIUM,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=6.1,
            affected_assets=["web-server-01"],
            remediation="Implement proper input validation and output encoding",
            module_source="WebScannerModule"
        )
    ]
    return vulnerabilities


def create_sample_target_info():
    """Create sample target information."""
    return {
        'has_web_services': True,
        'operating_system': 'Windows Server 2012 R2',
        'has_database': True,
        'open_ports': [22, 80, 443, 445, 3389],
        'has_shell_access': False,
        'network_accessible': True,
        'authorized': True,
        'has_ids': False,
        'has_waf': False,
        'security_monitoring': True,
        'business_critical': True,
        'accepts_user_input': True,
        'file_system_access': True,
        'weak_credentials_detected': False,
        'has_injectable_params': True,
        'user_interaction_possible': True
    }


def demonstrate_basic_attack_selection():
    """Demonstrate basic attack module selection."""
    print("=== Basic Attack Module Selection ===")
    
    # Initialize the attack selector
    selector = AttackModuleSelector()
    
    # Create sample data
    vulnerabilities = create_sample_vulnerabilities()
    target_info = create_sample_target_info()
    
    # Select attack modules
    recommendations = selector.select_attack_modules(vulnerabilities, target_info)
    
    print(f"Found {len(recommendations)} attack recommendations:")
    print()
    
    for i, rec in enumerate(recommendations[:5], 1):  # Show top 5
        print(f"{i}. Attack Module: {rec.attack_module.name}")
        print(f"   Target Vulnerability: {rec.vulnerability_id}")
        print(f"   Attack Type: {rec.attack_module.attack_type}")
        print(f"   Confidence Score: {rec.confidence_score:.2f}")
        print(f"   Execution Order: {rec.execution_order}")
        print(f"   Complexity: {rec.attack_module.complexity}")
        print(f"   Impact Level: {rec.attack_module.impact_level}")
        print(f"   Success Probability: {rec.attack_module.success_probability:.2f}")
        print(f"   Expected Outcome: {rec.expected_outcome}")
        
        if rec.attack_module.metasploit_module:
            print(f"   Metasploit Module: {rec.attack_module.metasploit_module}")
        
        if rec.required_prerequisites:
            print(f"   Prerequisites: {', '.join(rec.required_prerequisites)}")
        
        print()


def demonstrate_metasploit_integration():
    """Demonstrate Metasploit framework integration."""
    print("=== Metasploit Framework Integration ===")
    
    selector = AttackModuleSelector()
    
    # Get Metasploit modules for different vulnerability types
    vuln_types = ["sql_injection", "smb_vulnerability", "xss"]
    
    for vuln_type in vuln_types:
        modules = selector.get_metasploit_modules(vuln_type)
        print(f"Metasploit modules for {vuln_type}:")
        for module in modules[:3]:  # Show first 3
            print(f"  - {module}")
        print()


def main():
    """Main demonstration function."""
    print("Attack Module Selector Demonstration", flush=True)
    print("=" * 50, flush=True)
    print(flush=True)
    
    try:
        # Run demonstrations
        demonstrate_basic_attack_selection()
        print("\n" + "=" * 50 + "\n", flush=True)
        
        demonstrate_metasploit_integration()
        
        print("\nDemo completed successfully!", flush=True)
        
    except Exception as e:
        print(f"Demo failed with error: {e}", flush=True)
        import traceback
        traceback.print_exc()
        return 1
    
    return 0


if __name__ == "__main__":
    sys.exit(main())