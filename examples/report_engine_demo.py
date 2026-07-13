#!/usr/bin/env python3
"""
Demo script for the report engine core functionality.
Shows how to generate different types of reports from exercise results.
"""
import sys
import os
from datetime import datetime, timedelta
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from src.services.reporting.report_engine import ReportEngine
from src.core.interfaces.data_models import (
    ExerciseResult, SecurityFinding, AttackPath, Recommendation,
    TargetConfig, ExecutionStep, Severity, TestScope, FindingType
)


def create_sample_exercise_result():
    """Create a comprehensive sample exercise result for demonstration."""
    
    # Target configuration
    target_config = TargetConfig(
        id="demo-target-001",
        name="Demo Corporation",
        domain="demo.corp.com",
        ip_ranges=["192.168.1.0/24", "10.0.0.0/16"],
        excluded_ips=["192.168.1.1", "192.168.1.254"],
        authorized_by="Security Team Lead",
        authorization_document="pentest_authorization_2024.pdf",
        test_scope=TestScope(),
        created_at=datetime.now() - timedelta(days=1),
        updated_at=datetime.now()
    )
    
    # Security findings
    findings = [
        SecurityFinding(
            id="finding-001",
            title="Critical SQL Injection in Login Form",
            description="The login form is vulnerable to SQL injection attacks, allowing attackers to bypass authentication and access sensitive data.",
            severity=Severity.CRITICAL,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=9.8,
            affected_assets=["web-server-01.demo.corp.com", "database-01.demo.corp.com"],
            exploit_proof="' OR '1'='1' -- ",
            remediation="Implement parameterized queries and input validation",
            references=["https://owasp.org/www-community/attacks/SQL_Injection"],
            module_source="web_vulnerability_scanner",
            technical_details="POST /login HTTP/1.1\nusername=' OR '1'='1' --&password=anything"
        ),
        SecurityFinding(
            id="finding-002", 
            title="Outdated Apache Server with Known Vulnerabilities",
            description="The web server is running an outdated version of Apache with multiple known security vulnerabilities.",
            severity=Severity.HIGH,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=7.5,
            affected_assets=["web-server-01.demo.corp.com"],
            exploit_proof=None,
            remediation="Update Apache to the latest stable version",
            references=["https://httpd.apache.org/security/vulnerabilities_24.html"],
            module_source="version_scanner"
        ),
        SecurityFinding(
            id="finding-003",
            title="Weak Password Policy",
            description="The system allows weak passwords that can be easily cracked through brute force attacks.",
            severity=Severity.MEDIUM,
            finding_type=FindingType.MISCONFIGURATION,
            cvss_score=5.3,
            affected_assets=["domain-controller-01.demo.corp.com"],
            exploit_proof=None,
            remediation="Implement strong password policy with minimum complexity requirements",
            references=["https://www.nist.gov/publications/digital-identity-guidelines"],
            module_source="password_policy_scanner"
        )
    ]
    
    # Attack paths
    attack_steps = [
        {
            "step_number": 1,
            "action": "Initial reconnaissance",
            "tool_used": "nmap",
            "command": "nmap -sS -sV demo.corp.com",
            "expected_outcome": "Discover open ports and services",
            "actual_outcome": "Found ports 80, 443, 22 open",
            "success": True,
            "timestamp": datetime.now().isoformat(),
            "duration": 45.2,
            "output": "80/tcp open http Apache/2.4.29\n443/tcp open https Apache/2.4.29\n22/tcp open ssh OpenSSH 7.4"
        },
        {
            "step_number": 2,
            "action": "Web application vulnerability scan",
            "tool_used": "sqlmap",
            "command": "sqlmap -u http://demo.corp.com/login --forms --batch",
            "expected_outcome": "Identify SQL injection vulnerabilities",
            "actual_outcome": "SQL injection found in login form",
            "success": True,
            "timestamp": datetime.now().isoformat(),
            "duration": 120.5,
            "output": "Parameter: username (POST)\nType: boolean-based blind\nPayload: username=' OR 1=1--"
        }
    ]
    
    attack_paths = [
        AttackPath(
            id="path-001",
            name="Web Application Compromise",
            description="Attack path through web application vulnerabilities leading to database access",
            steps=attack_steps,
            success_probability=0.85,
            impact_level=Severity.CRITICAL,
            required_privileges="none",
            detection_difficulty="medium",
            mitre_tactics=["T1190", "T1078"],
            estimated_duration=180
        )
    ]
    
    # Recommendations
    recommendations = [
        Recommendation(
            id="rec-001",
            title="Fix SQL Injection Vulnerability",
            description="Immediately patch the SQL injection vulnerability in the login system",
            priority=Severity.CRITICAL,
            effort_level="medium",
            cost_estimate="low",
            implementation_steps=[
                "Review all database queries in the login module",
                "Replace concatenated queries with parameterized statements",
                "Implement input validation and sanitization",
                "Conduct security testing to verify fixes"
            ],
            related_findings=["finding-001"]
        ),
        Recommendation(
            id="rec-002",
            title="Update Web Server Software",
            description="Update Apache web server to the latest stable version",
            priority=Severity.HIGH,
            effort_level="low",
            cost_estimate="low",
            implementation_steps=[
                "Schedule maintenance window",
                "Backup current configuration",
                "Update Apache to latest version",
                "Test functionality after update"
            ],
            related_findings=["finding-002"]
        ),
        Recommendation(
            id="rec-003",
            title="Implement Strong Password Policy",
            description="Establish and enforce a comprehensive password policy",
            priority=Severity.MEDIUM,
            effort_level="medium",
            cost_estimate="medium",
            implementation_steps=[
                "Define password complexity requirements",
                "Configure Active Directory password policy",
                "Implement password history and expiration",
                "Train users on new password requirements"
            ],
            related_findings=["finding-003"]
        )
    ]
    
    # Execution timeline
    timeline = [
        ExecutionStep(
            step_id="step-001",
            module_name="reconnaissance",
            action="port_scan",
            target="demo.corp.com",
            status="success",
            timestamp=datetime.now() - timedelta(minutes=120),
            duration=45.2,
            result_summary="Discovered 3 open ports",
            details={"ports_found": [80, 443, 22], "services_identified": 3}
        ),
        ExecutionStep(
            step_id="step-002",
            module_name="vulnerability_scan",
            action="web_scan",
            target="http://demo.corp.com",
            status="success",
            timestamp=datetime.now() - timedelta(minutes=75),
            duration=120.5,
            result_summary="Found SQL injection vulnerability",
            details={"vulnerabilities_found": 1, "severity": "critical"}
        ),
        ExecutionStep(
            step_id="step-003",
            module_name="exploitation",
            action="sql_injection_exploit",
            target="http://demo.corp.com/login",
            status="success",
            timestamp=datetime.now() - timedelta(minutes=30),
            duration=35.8,
            result_summary="Successfully exploited SQL injection",
            details={"data_accessed": True, "admin_access": True}
        )
    ]
    
    # Create exercise result
    exercise_result = ExerciseResult(
        exercise_id="demo-exercise-001",
        target_config=target_config,
        execution_timeline=timeline,
        findings=findings,
        attack_paths=attack_paths,
        recommendations=recommendations,
        risk_score=8.2,
        status="completed",
        success_rate=0.85,
        coverage_percentage=92.5,
        modules_executed=["reconnaissance", "vulnerability_scan", "exploitation"]
    )
    
    return exercise_result


def main():
    """Main demo function."""
    print("🔍 Report Engine Core Demo")
    print("=" * 50)
    
    # Create sample exercise result
    print("📊 Creating sample exercise result...")
    exercise_result = create_sample_exercise_result()
    print(f"✅ Created exercise result with {len(exercise_result.findings)} findings")
    
    # Initialize report engine
    print("\n🏗️  Initializing report engine...")
    engine = ReportEngine()
    print(f"✅ Report engine initialized with {len(engine.list_available_templates())} templates")
    
    # List available templates and sections
    print(f"\n📋 Available templates: {', '.join(engine.list_available_templates())}")
    print(f"📋 Available sections: {', '.join(engine.list_available_sections())}")
    
    # Generate comprehensive report
    print("\n📄 Generating comprehensive report...")
    try:
        comp_report = engine.generate_report(
            exercise_result,
            template_name="comprehensive",
            custom_variables={"organization": "Demo Corporation"}
        )
        print("✅ Comprehensive report generated successfully")
        print(f"   - Sections: {list(comp_report['sections'].keys())}")
        print(f"   - Executive summary risk level: {comp_report['sections']['executive_summary']['risk_level']}")
        print(f"   - Total findings: {comp_report['sections']['findings']['total_findings']}")
        print(f"   - Attack paths: {comp_report['sections']['attack_paths']['total_paths']}")
        print(f"   - Recommendations: {comp_report['sections']['recommendations']['total_recommendations']}")
    except Exception as e:
        print(f"❌ Error generating comprehensive report: {e}")
    
    # Generate executive report
    print("\n📊 Generating executive report...")
    try:
        exec_report = engine.generate_report(
            exercise_result,
            template_name="executive"
        )
        print("✅ Executive report generated successfully")
        print(f"   - Sections: {list(exec_report['sections'].keys())}")
        print(f"   - Risk score: {exec_report['sections']['executive_summary']['key_metrics']['risk_score']}")
    except Exception as e:
        print(f"❌ Error generating executive report: {e}")
    
    # Generate technical report
    print("\n🔧 Generating technical report...")
    try:
        tech_report = engine.generate_report(
            exercise_result,
            template_name="technical"
        )
        print("✅ Technical report generated successfully")
        print(f"   - Sections: {list(tech_report['sections'].keys())}")
        print(f"   - Execution steps: {tech_report['sections']['technical_details']['total_execution_steps']}")
        print(f"   - Module performance: {len(tech_report['sections']['technical_details']['module_performance'])} modules")
    except Exception as e:
        print(f"❌ Error generating technical report: {e}")
    
    # Test section generators individually
    print("\n🧪 Testing individual section generators...")
    
    # Test executive summary section
    from src.services.reporting.report_engine import ExecutiveSummarySection
    exec_section = ExecutiveSummarySection()
    exec_content = exec_section.generate_content(exercise_result, {})
    print(f"✅ Executive summary: Risk level = {exec_content['risk_level']}")
    
    # Test findings section
    from src.services.reporting.report_engine import FindingsSection
    findings_section = FindingsSection()
    findings_content = findings_section.generate_content(exercise_result, {})
    print(f"✅ Findings section: {findings_content['total_findings']} findings")
    
    # Test recommendations section
    from src.services.reporting.report_engine import RecommendationsSection
    rec_section = RecommendationsSection()
    rec_content = rec_section.generate_content(exercise_result, {})
    print(f"✅ Recommendations section: {rec_content['total_recommendations']} recommendations")
    
    print("\n🎉 Report engine demo completed successfully!")
    print("\nThe report engine core provides:")
    print("  ✓ Template-based report generation")
    print("  ✓ Dynamic content generation from exercise results")
    print("  ✓ Multiple report formats (comprehensive, executive, technical)")
    print("  ✓ Modular section generators")
    print("  ✓ Chinese localization support")
    print("  ✓ Extensible architecture for custom templates and sections")


if __name__ == "__main__":
    main()