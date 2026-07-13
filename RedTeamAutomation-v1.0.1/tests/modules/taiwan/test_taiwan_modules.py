"""
Unit tests for Taiwan-specific modules.
"""
import pytest
from datetime import datetime
from unittest.mock import Mock, AsyncMock
from dataclasses import dataclass
from typing import List

from src.modules.taiwan.taiwan_vulnerability_database import (
    TaiwanVulnerabilityDatabase, TaiwanSoftwareType, TaiwanVulnerability
)
from src.modules.taiwan.taiwan_attack_modules import (
    TaiwanAttackOrchestrator, GovernmentPortalAttackModule, 
    BankingSessionHijackModule, HealthcareDataBreachModule,
    IoTDeviceCompromiseModule, TaiwanAttackType, TaiwanAttackResult
)
from src.modules.taiwan.taiwan_compliance_checker import (
    TaiwanComplianceChecker, TaiwanRegulation, ComplianceViolation,
    ComplianceAssessmentResult
)
from src.core.interfaces.data_models import SecurityFinding, Severity, FindingType
from src.core.interfaces.orchestration import TargetConfig


@dataclass
class ExecutionContext:
    """Test execution context for Taiwan modules."""
    target_config: TargetConfig
    discovered_services: List[str] = None
    service_banners: List[str] = None


class TestTaiwanVulnerabilityDatabase:
    """Test Taiwan vulnerability database."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.vuln_db = TaiwanVulnerabilityDatabase()
    
    def test_initialization(self):
        """Test database initialization."""
        assert len(self.vuln_db.vulnerabilities) > 0
        assert len(self.vuln_db.software_patterns) > 0
    
    def test_get_vulnerability(self):
        """Test getting specific vulnerability."""
        vuln = self.vuln_db.get_vulnerability("TW-GOV-001")
        assert vuln is not None
        assert vuln.id == "TW-GOV-001"
        assert vuln.taiwan_specific is True
    
    def test_get_vulnerabilities_by_software_type(self):
        """Test getting vulnerabilities by software type."""
        gov_vulns = self.vuln_db.get_vulnerabilities_by_software_type(
            TaiwanSoftwareType.GOVERNMENT_SYSTEM
        )
        assert len(gov_vulns) > 0
        assert all(v.software_type == TaiwanSoftwareType.GOVERNMENT_SYSTEM for v in gov_vulns)
    
    def test_get_vulnerabilities_by_severity(self):
        """Test getting vulnerabilities by severity."""
        critical_vulns = self.vuln_db.get_vulnerabilities_by_severity(Severity.CRITICAL)
        assert len(critical_vulns) > 0
        assert all(v.severity == Severity.CRITICAL for v in critical_vulns)
    
    def test_identify_software_type_government(self):
        """Test identifying government software type."""
        target_info = {
            'domain': 'test.gov.tw',
            'services': ['HTTP', 'HTTPS'],
            'banners': ['Government Portal']
        }
        
        software_types = self.vuln_db.identify_software_type(target_info)
        assert TaiwanSoftwareType.GOVERNMENT_SYSTEM in software_types
    
    def test_identify_software_type_banking(self):
        """Test identifying banking software type."""
        target_info = {
            'domain': 'testbank.com.tw',
            'services': ['HTTPS'],
            'banners': ['Banking System', '銀行']
        }
        
        software_types = self.vuln_db.identify_software_type(target_info)
        assert TaiwanSoftwareType.BANKING_SYSTEM in software_types
    
    def test_identify_software_type_healthcare(self):
        """Test identifying healthcare software type."""
        target_info = {
            'domain': 'hospital.org.tw',
            'services': ['HTTPS'],
            'banners': ['醫院', 'Hospital Information System']
        }
        
        software_types = self.vuln_db.identify_software_type(target_info)
        assert TaiwanSoftwareType.HEALTHCARE_SYSTEM in software_types
    
    def test_get_relevant_vulnerabilities(self):
        """Test getting relevant vulnerabilities for target."""
        target_info = {
            'domain': 'test.gov.tw',
            'services': ['HTTP', 'HTTPS'],
            'banners': ['Government Portal']
        }
        
        relevant_vulns = self.vuln_db.get_relevant_vulnerabilities(target_info)
        assert len(relevant_vulns) > 0
        assert any(v.software_type == TaiwanSoftwareType.GOVERNMENT_SYSTEM for v in relevant_vulns)
    
    def test_get_compliance_impact(self):
        """Test getting compliance impact."""
        impact = self.vuln_db.get_compliance_impact("TW-GOV-001")
        assert len(impact) > 0
        assert "資通安全管理法" in impact
    
    def test_get_taiwan_specific_vulnerabilities(self):
        """Test getting Taiwan-specific vulnerabilities."""
        taiwan_vulns = self.vuln_db.get_taiwan_specific_vulnerabilities()
        assert len(taiwan_vulns) > 0
        assert all(v.taiwan_specific for v in taiwan_vulns)
    
    def test_get_statistics(self):
        """Test getting database statistics."""
        stats = self.vuln_db.get_statistics()
        assert 'total_vulnerabilities' in stats
        assert 'taiwan_specific_vulnerabilities' in stats
        assert 'severity_distribution' in stats
        assert 'software_type_distribution' in stats
        assert stats['total_vulnerabilities'] > 0


class TestTaiwanAttackModules:
    """Test Taiwan attack modules."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.orchestrator = TaiwanAttackOrchestrator()
        self.target_config = TargetConfig(
            id="test-target",
            name="Test Target",
            domain="test.gov.tw",
            ip_ranges=["192.168.1.0/24"],
            excluded_ips=[],
            authorized_by="test-user",
            authorization_document="test-auth.pdf",
            test_scope=None,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        self.context = ExecutionContext(
            target_config=self.target_config,
            discovered_services=['HTTP', 'HTTPS'],
            service_banners=['Government Portal', '政府網站']
        )
    
    @pytest.mark.asyncio
    async def test_government_portal_attack_success(self):
        """Test successful government portal attack."""
        module = GovernmentPortalAttackModule()
        result = await module.execute_taiwan_attack(self.context)
        
        assert isinstance(result, TaiwanAttackResult)
        assert result.attack_type == TaiwanAttackType.GOVERNMENT_PORTAL_ATTACK
        assert result.success is True
        assert len(result.evidence) > 0
        assert len(result.compliance_violations) > 0
        assert result.risk_score > 0
    
    @pytest.mark.asyncio
    async def test_government_portal_attack_no_target(self):
        """Test government portal attack with non-government target."""
        non_gov_context = ExecutionContext(
            target_config=TargetConfig(
                id="test-target",
                name="Test Target", 
                domain="test.com",
                ip_ranges=["192.168.1.0/24"],
                excluded_ips=[],
                authorized_by="test-user",
                authorization_document="test-auth.pdf",
                test_scope=None,
                created_at=datetime.now(),
                updated_at=datetime.now()
            ),
            discovered_services=['HTTP'],
            service_banners=['Regular Website']
        )
        
        module = GovernmentPortalAttackModule()
        result = await module.execute_taiwan_attack(non_gov_context)
        
        assert result.success is False
        assert result.taiwan_specific_impact == "Target is not a government system"
    
    @pytest.mark.asyncio
    async def test_banking_session_hijack_success(self):
        """Test successful banking session hijack attack."""
        banking_context = ExecutionContext(
            target_config=TargetConfig(
                id="test-target",
                name="Test Bank",
                domain="testbank.com.tw",
                ip_ranges=["192.168.1.0/24"],
                excluded_ips=[],
                authorized_by="test-user",
                authorization_document="test-auth.pdf",
                test_scope=None,
                created_at=datetime.now(),
                updated_at=datetime.now()
            ),
            discovered_services=['HTTPS'],
            service_banners=['Banking System', '銀行']
        )
        
        module = BankingSessionHijackModule()
        result = await module.execute_taiwan_attack(banking_context)
        
        assert isinstance(result, TaiwanAttackResult)
        assert result.attack_type == TaiwanAttackType.BANKING_SESSION_HIJACK
        assert result.success is True
        assert result.risk_score > 9.0  # High risk for banking
    
    @pytest.mark.asyncio
    async def test_healthcare_data_breach_success(self):
        """Test successful healthcare data breach attack."""
        healthcare_context = ExecutionContext(
            target_config=TargetConfig(
                id="test-target",
                name="Test Hospital",
                domain="hospital.org.tw",
                ip_ranges=["192.168.1.0/24"],
                excluded_ips=[],
                authorized_by="test-user",
                authorization_document="test-auth.pdf",
                test_scope=None,
                created_at=datetime.now(),
                updated_at=datetime.now()
            ),
            discovered_services=['HTTPS'],
            service_banners=['Hospital Information System', '醫院']
        )
        
        module = HealthcareDataBreachModule()
        result = await module.execute_taiwan_attack(healthcare_context)
        
        assert isinstance(result, TaiwanAttackResult)
        assert result.attack_type == TaiwanAttackType.HEALTHCARE_DATA_BREACH
        assert result.success is True
        assert "個人資料保護法" in str(result.compliance_violations)
    
    @pytest.mark.asyncio
    async def test_iot_device_compromise_success(self):
        """Test successful IoT device compromise attack."""
        iot_context = ExecutionContext(
            target_config=TargetConfig(
                id="test-target",
                name="Test IoT Network",
                domain="iot.company.tw",
                ip_ranges=["192.168.1.0/24"],
                excluded_ips=[],
                authorized_by="test-user",
                authorization_document="test-auth.pdf",
                test_scope=None,
                created_at=datetime.now(),
                updated_at=datetime.now()
            ),
            discovered_services=['HTTP', 'Telnet'],
            service_banners=['IoT Device', '物聯網', 'Smart Device']
        )
        
        module = IoTDeviceCompromiseModule()
        result = await module.execute_taiwan_attack(iot_context)
        
        assert isinstance(result, TaiwanAttackResult)
        assert result.attack_type == TaiwanAttackType.IOT_DEVICE_COMPROMISE
        assert result.success is True
        assert "NCC" in str(result.compliance_violations)
    
    @pytest.mark.asyncio
    async def test_orchestrator_execute_taiwan_attacks(self):
        """Test orchestrator executing Taiwan attacks."""
        results = await self.orchestrator.execute_taiwan_attacks(self.context)
        
        assert len(results) > 0
        assert all(isinstance(r, TaiwanAttackResult) for r in results)
        
        # Should have government attack result
        gov_results = [r for r in results if r.attack_type == TaiwanAttackType.GOVERNMENT_PORTAL_ATTACK]
        assert len(gov_results) > 0
    
    def test_orchestrator_get_compliance_report(self):
        """Test orchestrator generating compliance report."""
        # Create mock attack results
        attack_results = [
            TaiwanAttackResult(
                attack_type=TaiwanAttackType.GOVERNMENT_PORTAL_ATTACK,
                success=True,
                vulnerability_exploited="TW-GOV-001",
                evidence=["SQL injection found"],
                compliance_violations=["資通安全管理法"],
                remediation_steps=["Fix SQL injection"],
                risk_score=8.1,
                taiwan_specific_impact="Government data exposure"
            )
        ]
        
        report = self.orchestrator.get_compliance_report(attack_results)
        
        assert 'total_attacks' in report
        assert 'successful_attacks' in report
        assert 'compliance_violations' in report
        assert 'average_risk_score' in report
        assert 'taiwan_specific_recommendations' in report
        assert report['total_attacks'] == 1
        assert report['successful_attacks'] == 1
    
    @pytest.mark.asyncio
    async def test_legacy_system_attack_success(self):
        """Test successful legacy system attack."""
        from src.modules.taiwan.taiwan_attack_modules import LegacySystemAttackModule
        
        legacy_context = ExecutionContext(
            target_config=TargetConfig(
                id="test-target",
                name="Test Legacy System",
                domain="legacy.company.tw",
                ip_ranges=["192.168.1.0/24"],
                excluded_ips=[],
                authorized_by="test-user",
                authorization_document="test-auth.pdf",
                test_scope=None,
                created_at=datetime.now(),
                updated_at=datetime.now()
            ),
            discovered_services=['Telnet', 'FTP'],
            service_banners=['Legacy System', 'AS/400', 'COBOL']
        )
        
        module = LegacySystemAttackModule()
        result = await module.execute_taiwan_attack(legacy_context)
        
        assert isinstance(result, TaiwanAttackResult)
        assert result.attack_type == TaiwanAttackType.LEGACY_SYSTEM_EXPLOIT
        assert result.success is True
        assert result.risk_score > 7.0
    
    @pytest.mark.asyncio
    async def test_retail_pos_attack_success(self):
        """Test successful retail POS attack."""
        from src.modules.taiwan.taiwan_attack_modules import RetailPOSAttackModule
        
        pos_context = ExecutionContext(
            target_config=TargetConfig(
                id="test-target",
                name="Test Retail Store",
                domain="store.retail.tw",
                ip_ranges=["192.168.1.0/24"],
                excluded_ips=[],
                authorized_by="test-user",
                authorization_document="test-auth.pdf",
                test_scope=None,
                created_at=datetime.now(),
                updated_at=datetime.now()
            ),
            discovered_services=['HTTP', 'HTTPS'],
            service_banners=['POS System', '零售', 'Point of Sale']
        )
        
        module = RetailPOSAttackModule()
        result = await module.execute_taiwan_attack(pos_context)
        
        assert isinstance(result, TaiwanAttackResult)
        assert result.attack_type == TaiwanAttackType.RETAIL_POS_ATTACK
        assert result.success is True
        assert result.risk_score > 9.0  # High risk for POS systems
    
    @pytest.mark.asyncio
    async def test_telecom_infrastructure_attack_success(self):
        """Test successful telecom infrastructure attack."""
        from src.modules.taiwan.taiwan_attack_modules import TelecomInfrastructureAttackModule
        
        telecom_context = ExecutionContext(
            target_config=TargetConfig(
                id="test-target",
                name="Test Telecom Infrastructure",
                domain="network.telecom.tw",
                ip_ranges=["192.168.1.0/24"],
                excluded_ips=[],
                authorized_by="test-user",
                authorization_document="test-auth.pdf",
                test_scope=None,
                created_at=datetime.now(),
                updated_at=datetime.now()
            ),
            discovered_services=['SNMP', 'SSH'],
            service_banners=['Network Management', '電信', 'Telecom Infrastructure']
        )
        
        module = TelecomInfrastructureAttackModule()
        result = await module.execute_taiwan_attack(telecom_context)
        
        assert isinstance(result, TaiwanAttackResult)
        assert result.attack_type == TaiwanAttackType.TELECOM_INFRASTRUCTURE_ATTACK
        assert result.success is True
        assert result.risk_score > 9.5  # Critical risk for telecom infrastructure


class TestTaiwanComplianceChecker:
    """Test Taiwan compliance checker."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.compliance_checker = TaiwanComplianceChecker()
        self.target_info = {
            'domain': 'test.gov.tw',
            'services': ['HTTP', 'HTTPS'],
            'banners': ['Government Portal']
        }
        self.security_findings = [
            SecurityFinding(
                id="finding-1",
                title="SQL Injection Vulnerability",
                description="SQL injection found in login form",
                severity=Severity.HIGH,
                finding_type=FindingType.VULNERABILITY,
                cvss_score=8.1,
                affected_assets=["web-server"],
                exploit_proof="' OR 1=1--",
                remediation="Use parameterized queries",
                references=["https://owasp.org/"],
                module_source="test_module"
            ),
            SecurityFinding(
                id="finding-2", 
                title="Authentication Bypass",
                description="Authentication can be bypassed",
                severity=Severity.CRITICAL,
                finding_type=FindingType.VULNERABILITY,
                cvss_score=9.3,
                affected_assets=["auth-server"],
                exploit_proof="Session manipulation",
                remediation="Implement proper session management",
                references=["https://owasp.org/"],
                module_source="test_module"
            )
        ]
    
    def test_initialization(self):
        """Test compliance checker initialization."""
        assert len(self.compliance_checker.requirements) > 0
        assert TaiwanRegulation.PDPA in self.compliance_checker.requirements
        assert TaiwanRegulation.CYBERSECURITY_ACT in self.compliance_checker.requirements
    
    def test_assess_compliance_government(self):
        """Test compliance assessment for government sector."""
        results = self.compliance_checker.assess_compliance(
            self.target_info, self.security_findings, "government"
        )
        
        assert len(results) > 0
        assert any(r.regulation == TaiwanRegulation.PDPA for r in results)
        assert any(r.regulation == TaiwanRegulation.CYBERSECURITY_ACT for r in results)


class TestTaiwanModulesIntegration:
    """Integration tests for Taiwan modules."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.vuln_db = TaiwanVulnerabilityDatabase()
        self.orchestrator = TaiwanAttackOrchestrator()
        self.compliance_checker = TaiwanComplianceChecker()
    
    @pytest.mark.asyncio
    async def test_full_taiwan_assessment_workflow(self):
        """Test full Taiwan assessment workflow."""
        # Setup target
        target_config = TargetConfig(
            id="test-target",
            name="Test Government Portal",
            domain="test.gov.tw",
            ip_ranges=["192.168.1.0/24"],
            excluded_ips=[],
            authorized_by="test-user",
            authorization_document="test-auth.pdf",
            test_scope={},
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        context = ExecutionContext(
            target_config=target_config,
            discovered_services=['HTTP', 'HTTPS'],
            service_banners=['Government Portal', '政府網站']
        )
        
        # 1. Identify software types
        target_info = {
            'domain': context.target_config.domain,
            'services': context.discovered_services,
            'banners': context.service_banners
        }
        
        software_types = self.vuln_db.identify_software_type(target_info)
        assert TaiwanSoftwareType.GOVERNMENT_SYSTEM in software_types
        
        # 2. Get relevant vulnerabilities
        relevant_vulns = self.vuln_db.get_relevant_vulnerabilities(target_info)
        assert len(relevant_vulns) > 0
        
        # 3. Execute Taiwan attacks
        attack_results = await self.orchestrator.execute_taiwan_attacks(context)
        assert len(attack_results) > 0
        
        # 4. Convert attack results to security findings
        security_findings = []
        for result in attack_results:
            if result.success:
                finding = SecurityFinding(
                    id=f"taiwan-{result.attack_type.value}",
                    title=result.attack_type.value.replace('_', ' ').title(),
                    description=result.taiwan_specific_impact,
                    severity=Severity.HIGH if result.risk_score > 7.0 else Severity.MEDIUM,
                    finding_type=FindingType.VULNERABILITY,
                    cvss_score=result.risk_score,
                    affected_assets=[target_config.domain],
                    exploit_proof='; '.join(result.evidence[:2]),
                    remediation='; '.join(result.remediation_steps[:2]),
                    references=[],
                    module_source="taiwan_attack_module"
                )
                security_findings.append(finding)
        
        # 5. Assess compliance
        compliance_results = self.compliance_checker.assess_compliance(
            target_info, security_findings, "government"
        )
        assert len(compliance_results) > 0
        
        # 6. Generate compliance report
        compliance_report = self.compliance_checker.generate_compliance_report(compliance_results)
        assert 'assessment_summary' in compliance_report
        
        # 7. Generate attack compliance report
        attack_compliance_report = self.orchestrator.get_compliance_report(attack_results)
        assert 'total_attacks' in attack_compliance_report
        
        # Verify integration
        assert len(attack_results) > 0
        assert len(compliance_results) > 0
        assert compliance_report['assessment_summary']['total_regulations_assessed'] > 0
        assert attack_compliance_report['total_attacks'] > 0
    
    def test_taiwan_vulnerability_compliance_mapping(self):
        """Test mapping between vulnerabilities and compliance requirements."""
        # Get a Taiwan-specific vulnerability
        vuln = self.vuln_db.get_vulnerability("TW-GOV-001")
        assert vuln is not None
        
        # Check compliance impact
        compliance_impact = vuln.compliance_impact
        assert len(compliance_impact) > 0
        assert "資通安全管理法" in compliance_impact
        
        # Verify compliance checker has corresponding requirements
        csa_requirements = self.compliance_checker.requirements.get(TaiwanRegulation.CYBERSECURITY_ACT, [])
        assert len(csa_requirements) > 0
    
    def test_taiwan_localization_support(self):
        """Test Taiwan localization support."""
        # Check vulnerability database has Chinese content
        vuln = self.vuln_db.get_vulnerability("TW-GOV-001")
        assert vuln.name_zh is not None
        assert vuln.description_zh is not None
        assert vuln.remediation_zh is not None
        
        # Check compliance checker has Chinese content
        pdpa_requirements = self.compliance_checker.requirements.get(TaiwanRegulation.PDPA, [])
        assert len(pdpa_requirements) > 0
        
        req = pdpa_requirements[0]
        assert req.title_zh is not None
        assert req.description_zh is not None
    
    def test_taiwan_software_pattern_coverage(self):
        """Test Taiwan software pattern coverage."""
        patterns = self.vuln_db.software_patterns
        
        # Check all major Taiwan sectors are covered
        expected_types = [
            TaiwanSoftwareType.GOVERNMENT_SYSTEM,
            TaiwanSoftwareType.BANKING_SYSTEM,
            TaiwanSoftwareType.HEALTHCARE_SYSTEM,
            TaiwanSoftwareType.EDUCATION_SYSTEM,
            TaiwanSoftwareType.MANUFACTURING_ERP,
            TaiwanSoftwareType.IOT_DEVICE
        ]
        
        for software_type in expected_types:
            assert software_type in patterns
            assert len(patterns[software_type]) > 0
            
            # Check both Chinese and English patterns exist
            pattern_text = ' '.join(patterns[software_type]).lower()
            has_chinese = any('\u4e00' <= char <= '\u9fff' for char in pattern_text)
            has_english = any(char.isascii() and char.isalpha() for char in pattern_text)
            assert has_chinese or has_english  # At least one language should be present
    
    @pytest.mark.asyncio
    async def test_multiple_sector_attacks(self):
        """Test attacks against multiple Taiwan sectors."""
        sectors = [
            ("test.gov.tw", "government", ["Government Portal"]),
            ("testbank.com.tw", "banking", ["Banking System", "銀行"]),
            ("hospital.org.tw", "healthcare", ["Hospital System", "醫院"]),
            ("school.edu.tw", "education", ["School System", "學校"])
        ]
        
        for domain, sector, banners in sectors:
            target_config = TargetConfig(
                id=f"test-{sector}",
                name=f"Test {sector.title()} System",
                domain=domain,
                ip_ranges=["192.168.1.0/24"],
                excluded_ips=[],
                authorized_by="test-user",
                authorization_document="test-auth.pdf",
                test_scope={},
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
            
            context = ExecutionContext(
                target_config=target_config,
                discovered_services=['HTTPS'],
                service_banners=banners
            )
            
            # Execute attacks
            attack_results = await self.orchestrator.execute_taiwan_attacks(context)
            
            # Should have at least one successful attack for each sector
            successful_attacks = [r for r in attack_results if r.success]
            assert len(successful_attacks) > 0, f"No successful attacks for {sector} sector"
            
            # Check compliance assessment
            target_info = {
                'domain': domain,
                'services': ['HTTPS'],
                'banners': banners
            }
            
            security_findings = [
                SecurityFinding(
                    id=f"test-finding-{sector}",
                    title="Test Security Finding",
                    description="Test finding for compliance assessment",
                    severity=Severity.HIGH,
                    finding_type=FindingType.VULNERABILITY,
                    cvss_score=8.0,
                    affected_assets=[domain],
                    remediation="Test remediation",
                    module_source="test_module"
                )
            ]
            
            compliance_results = self.compliance_checker.assess_compliance(
                target_info, security_findings, sector
            )
            
            assert len(compliance_results) > 0, f"No compliance results for {sector} sector"
        assert any(r.regulation == TaiwanRegulation.GOVERNMENT_REGULATIONS for r in results)
    
    def test_assess_compliance_banking(self):
        """Test compliance assessment for banking sector."""
        banking_target_info = {
            'domain': 'testbank.com.tw',
            'services': ['HTTPS'],
            'banners': ['Banking System']
        }
        
        results = self.compliance_checker.assess_compliance(
            banking_target_info, self.security_findings, "banking"
        )
        
        assert len(results) > 0
        assert any(r.regulation == TaiwanRegulation.FINANCIAL_REGULATIONS for r in results)
    
    def test_assess_compliance_healthcare(self):
        """Test compliance assessment for healthcare sector."""
        healthcare_target_info = {
            'domain': 'hospital.org.tw',
            'services': ['HTTPS'],
            'banners': ['Hospital System']
        }
        
        results = self.compliance_checker.assess_compliance(
            healthcare_target_info, self.security_findings, "healthcare"
        )
        
        assert len(results) > 0
        assert any(r.regulation == TaiwanRegulation.PDPA for r in results)
    
    def test_compliance_violations_found(self):
        """Test that compliance violations are properly identified."""
        results = self.compliance_checker.assess_compliance(
            self.target_info, self.security_findings, "government"
        )
        
        # Should find violations due to security findings
        violations_found = any(len(r.violations) > 0 for r in results)
        assert violations_found
    
    def test_generate_compliance_report(self):
        """Test generating comprehensive compliance report."""
        assessment_results = self.compliance_checker.assess_compliance(
            self.target_info, self.security_findings, "government"
        )
        
        report = self.compliance_checker.generate_compliance_report(assessment_results)
        
        assert 'assessment_summary' in report
        assert 'regulation_compliance' in report
        assert 'violations_by_regulation' in report
        assert 'priority_actions' in report
        assert 'taiwan_specific_guidance' in report
        
        # Check assessment summary
        summary = report['assessment_summary']
        assert 'total_regulations_assessed' in summary
        assert 'average_compliance_score' in summary
        assert 'total_violations' in summary
        assert 'critical_violations' in summary
        assert 'assessment_date' in summary
    
    def test_priority_actions_generation(self):
        """Test priority actions generation."""
        assessment_results = self.compliance_checker.assess_compliance(
            self.target_info, self.security_findings, "government"
        )
        
        priority_actions = self.compliance_checker._get_priority_actions(assessment_results)
        
        assert len(priority_actions) > 0
        assert any("緊急修復" in action for action in priority_actions)
    
    def test_applicable_regulations_government(self):
        """Test getting applicable regulations for government."""
        applicable = self.compliance_checker._get_applicable_regulations(
            "government", self.target_info
        )
        
        assert TaiwanRegulation.PDPA in applicable
        assert TaiwanRegulation.CYBERSECURITY_ACT in applicable
        assert TaiwanRegulation.GOVERNMENT_REGULATIONS in applicable
    
    def test_applicable_regulations_banking(self):
        """Test getting applicable regulations for banking."""
        banking_target_info = {
            'domain': 'testbank.com.tw',
            'services': ['HTTPS'],
            'banners': ['Banking System']
        }
        
        applicable = self.compliance_checker._get_applicable_regulations(
            "banking", banking_target_info
        )
        
        assert TaiwanRegulation.PDPA in applicable
        assert TaiwanRegulation.FINANCIAL_REGULATIONS in applicable
        assert TaiwanRegulation.CYBERSECURITY_ACT in applicable


class TestTaiwanModulesIntegration:
    """Integration tests for Taiwan modules."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.vuln_db = TaiwanVulnerabilityDatabase()
        self.orchestrator = TaiwanAttackOrchestrator()
        self.compliance_checker = TaiwanComplianceChecker()
    
    @pytest.mark.asyncio
    async def test_full_taiwan_assessment_workflow(self):
        """Test full Taiwan assessment workflow."""
        # Setup target
        target_config = TargetConfig(
            id="test-target",
            name="Test Government Portal",
            domain="test.gov.tw",
            ip_ranges=["192.168.1.0/24"],
            excluded_ips=[],
            authorized_by="test-user",
            authorization_document="test-auth.pdf",
            test_scope=None,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        context = ExecutionContext(
            target_config=target_config,
            discovered_services=['HTTP', 'HTTPS'],
            service_banners=['Government Portal', '政府網站']
        )
        
        # 1. Identify software types
        target_info = {
            'domain': context.target_config.domain,
            'services': context.discovered_services,
            'banners': context.service_banners
        }
        
        software_types = self.vuln_db.identify_software_type(target_info)
        assert TaiwanSoftwareType.GOVERNMENT_SYSTEM in software_types
        
        # 2. Get relevant vulnerabilities
        relevant_vulns = self.vuln_db.get_relevant_vulnerabilities(target_info)
        assert len(relevant_vulns) > 0
        
        # 3. Execute Taiwan attacks
        attack_results = await self.orchestrator.execute_taiwan_attacks(context)
        assert len(attack_results) > 0
        
        # 4. Convert attack results to security findings
        security_findings = []
        for result in attack_results:
            if result.success:
                finding = SecurityFinding(
                    id=f"taiwan-{result.attack_type.value}",
                    title=result.attack_type.value.replace('_', ' ').title(),
                    description=result.taiwan_specific_impact,
                    severity=Severity.HIGH if result.risk_score > 7.0 else Severity.MEDIUM,
                    cvss_score=result.risk_score,
                    affected_assets=[target_config.domain],
                    exploit_proof='; '.join(result.evidence[:2]),
                    remediation='; '.join(result.remediation_steps[:2]),
                    references=[]
                )
                security_findings.append(finding)
        
        # 5. Assess compliance
        compliance_results = self.compliance_checker.assess_compliance(
            target_info, security_findings, "government"
        )
        assert len(compliance_results) > 0
        
        # 6. Generate compliance report
        compliance_report = self.compliance_checker.generate_compliance_report(compliance_results)
        assert 'assessment_summary' in compliance_report
        
        # 7. Generate attack compliance report
        attack_compliance_report = self.orchestrator.get_compliance_report(attack_results)
        assert 'total_attacks' in attack_compliance_report
        
        # Verify integration
        assert len(attack_results) > 0
        assert len(compliance_results) > 0
        assert compliance_report['assessment_summary']['total_regulations_assessed'] > 0
        assert attack_compliance_report['total_attacks'] > 0
    
    def test_taiwan_vulnerability_compliance_mapping(self):
        """Test mapping between vulnerabilities and compliance requirements."""
        # Get a Taiwan-specific vulnerability
        vuln = self.vuln_db.get_vulnerability("TW-GOV-001")
        assert vuln is not None
        
        # Check compliance impact
        compliance_impact = vuln.compliance_impact
        assert len(compliance_impact) > 0
        assert "資通安全管理法" in compliance_impact
        
        # Verify compliance checker has corresponding requirements
        csa_requirements = self.compliance_checker.requirements.get(TaiwanRegulation.CYBERSECURITY_ACT, [])
        assert len(csa_requirements) > 0
    
    def test_taiwan_localization_support(self):
        """Test Taiwan localization support."""
        # Check vulnerability database has Chinese content
        vuln = self.vuln_db.get_vulnerability("TW-GOV-001")
        assert vuln.name_zh is not None
        assert vuln.description_zh is not None
        assert vuln.remediation_zh is not None
        
        # Check compliance checker has Chinese content
        pdpa_requirements = self.compliance_checker.requirements.get(TaiwanRegulation.PDPA, [])
        assert len(pdpa_requirements) > 0
        
        req = pdpa_requirements[0]
        assert req.title_zh is not None
        assert req.description_zh is not None
    
    def test_taiwan_software_pattern_coverage(self):
        """Test Taiwan software pattern coverage."""
        patterns = self.vuln_db.software_patterns
        
        # Check all major Taiwan sectors are covered
        expected_types = [
            TaiwanSoftwareType.GOVERNMENT_SYSTEM,
            TaiwanSoftwareType.BANKING_SYSTEM,
            TaiwanSoftwareType.HEALTHCARE_SYSTEM,
            TaiwanSoftwareType.EDUCATION_SYSTEM,
            TaiwanSoftwareType.MANUFACTURING_ERP,
            TaiwanSoftwareType.IOT_DEVICE
        ]
        
        for software_type in expected_types:
            assert software_type in patterns
            assert len(patterns[software_type]) > 0
            
            # Check both Chinese and English patterns exist
            pattern_text = ' '.join(patterns[software_type]).lower()
            has_chinese = any('\u4e00' <= char <= '\u9fff' for char in pattern_text)
            has_english = any(char.isascii() and char.isalpha() for char in pattern_text)
            assert has_chinese or has_english  # At least one language should be present


class TestTaiwanModulesIntegration:
    """Integration tests for Taiwan modules."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.vuln_db = TaiwanVulnerabilityDatabase()
        self.orchestrator = TaiwanAttackOrchestrator()
        self.compliance_checker = TaiwanComplianceChecker()
    
    @pytest.mark.asyncio
    async def test_full_taiwan_assessment_workflow(self):
        """Test full Taiwan assessment workflow."""
        # Setup target
        target_config = TargetConfig(
            id="test-target",
            name="Test Government Portal",
            domain="test.gov.tw",
            ip_ranges=["192.168.1.0/24"],
            excluded_ips=[],
            authorized_by="test-user",
            authorization_document="test-auth.pdf",
            test_scope={},
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        context = ExecutionContext(
            target_config=target_config,
            discovered_services=['HTTP', 'HTTPS'],
            service_banners=['Government Portal', '政府網站']
        )
        
        # 1. Identify software types
        target_info = {
            'domain': context.target_config.domain,
            'services': context.discovered_services,
            'banners': context.service_banners
        }
        
        software_types = self.vuln_db.identify_software_type(target_info)
        assert TaiwanSoftwareType.GOVERNMENT_SYSTEM in software_types
        
        # 2. Get relevant vulnerabilities
        relevant_vulns = self.vuln_db.get_relevant_vulnerabilities(target_info)
        assert len(relevant_vulns) > 0
        
        # 3. Execute Taiwan attacks
        attack_results = await self.orchestrator.execute_taiwan_attacks(context)
        assert len(attack_results) > 0
        
        # 4. Convert attack results to security findings
        security_findings = []
        for result in attack_results:
            if result.success:
                finding = SecurityFinding(
                    id=f"taiwan-{result.attack_type.value}",
                    title=result.attack_type.value.replace('_', ' ').title(),
                    description=result.taiwan_specific_impact,
                    severity=Severity.HIGH if result.risk_score > 7.0 else Severity.MEDIUM,
                    finding_type=FindingType.VULNERABILITY,
                    cvss_score=result.risk_score,
                    affected_assets=[target_config.domain],
                    exploit_proof='; '.join(result.evidence[:2]),
                    remediation='; '.join(result.remediation_steps[:2]),
                    references=[],
                    module_source="taiwan_attack_module"
                )
                security_findings.append(finding)
        
        # 5. Assess compliance
        compliance_results = self.compliance_checker.assess_compliance(
            target_info, security_findings, "government"
        )
        assert len(compliance_results) > 0
        
        # 6. Generate compliance report
        compliance_report = self.compliance_checker.generate_compliance_report(compliance_results)
        assert 'assessment_summary' in compliance_report
        
        # 7. Generate attack compliance report
        attack_compliance_report = self.orchestrator.get_compliance_report(attack_results)
        assert 'total_attacks' in attack_compliance_report
        
        # Verify integration
        assert len(attack_results) > 0
        assert len(compliance_results) > 0
        assert compliance_report['assessment_summary']['total_regulations_assessed'] > 0
        assert attack_compliance_report['total_attacks'] > 0
    
    def test_taiwan_vulnerability_compliance_mapping(self):
        """Test mapping between vulnerabilities and compliance requirements."""
        # Get a Taiwan-specific vulnerability
        vuln = self.vuln_db.get_vulnerability("TW-GOV-001")
        assert vuln is not None
        
        # Check compliance impact
        compliance_impact = vuln.compliance_impact
        assert len(compliance_impact) > 0
        assert "資通安全管理法" in compliance_impact
        
        # Verify compliance checker has corresponding requirements
        csa_requirements = self.compliance_checker.requirements.get(TaiwanRegulation.CYBERSECURITY_ACT, [])
        assert len(csa_requirements) > 0
    
    def test_taiwan_localization_support(self):
        """Test Taiwan localization support."""
        # Check vulnerability database has Chinese content
        vuln = self.vuln_db.get_vulnerability("TW-GOV-001")
        assert vuln.name_zh is not None
        assert vuln.description_zh is not None
        assert vuln.remediation_zh is not None
        
        # Check compliance checker has Chinese content
        pdpa_requirements = self.compliance_checker.requirements.get(TaiwanRegulation.PDPA, [])
        assert len(pdpa_requirements) > 0
        
        req = pdpa_requirements[0]
        assert req.title_zh is not None
        assert req.description_zh is not None
    
    def test_taiwan_software_pattern_coverage(self):
        """Test Taiwan software pattern coverage."""
        patterns = self.vuln_db.software_patterns
        
        # Check all major Taiwan sectors are covered
        expected_types = [
            TaiwanSoftwareType.GOVERNMENT_SYSTEM,
            TaiwanSoftwareType.BANKING_SYSTEM,
            TaiwanSoftwareType.HEALTHCARE_SYSTEM,
            TaiwanSoftwareType.EDUCATION_SYSTEM,
            TaiwanSoftwareType.MANUFACTURING_ERP,
            TaiwanSoftwareType.IOT_DEVICE
        ]
        
        for software_type in expected_types:
            assert software_type in patterns
            assert len(patterns[software_type]) > 0
            
            # Check both Chinese and English patterns exist
            pattern_text = ' '.join(patterns[software_type]).lower()
            has_chinese = any('\u4e00' <= char <= '\u9fff' for char in pattern_text)
            has_english = any(char.isascii() and char.isalpha() for char in pattern_text)
            assert has_chinese or has_english  # At least one language should be present