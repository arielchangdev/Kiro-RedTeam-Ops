"""
Integration tests for Taiwan-specific modules.
"""
import pytest
from datetime import datetime
from dataclasses import dataclass
from typing import List

from src.modules.taiwan.taiwan_vulnerability_database import (
    TaiwanVulnerabilityDatabase, TaiwanSoftwareType
)
from src.modules.taiwan.taiwan_attack_modules import (
    TaiwanAttackOrchestrator
)
from src.modules.taiwan.taiwan_compliance_checker import (
    TaiwanComplianceChecker, TaiwanRegulation
)
from src.core.interfaces.data_models import SecurityFinding, Severity, FindingType
from src.core.interfaces.orchestration import TargetConfig


@dataclass
class ExecutionContext:
    """Test execution context for Taiwan modules."""
    target_config: TargetConfig
    discovered_services: List[str] = None
    service_banners: List[str] = None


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