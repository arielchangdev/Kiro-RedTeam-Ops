"""
Unit tests for Taiwan integration module.
"""
import pytest
from datetime import datetime
from dataclasses import dataclass
from typing import List

from src.modules.taiwan.taiwan_integration_module import (
    TaiwanIntegrationModule, TaiwanAssessmentResult
)
from src.modules.taiwan.taiwan_vulnerability_database import TaiwanSoftwareType
from src.modules.taiwan.taiwan_attack_modules import TaiwanAttackType, TaiwanAttackResult
from src.core.interfaces.data_models import SecurityFinding, Severity, FindingType
from src.core.interfaces.orchestration import TargetConfig
from src.core.interfaces.base_module import ModuleStatus


@dataclass
class ExecutionContext:
    """Test execution context for Taiwan integration module."""
    target_config: TargetConfig
    discovered_services: List[str] = None
    service_banners: List[str] = None


class TestTaiwanIntegrationModule:
    """Test Taiwan integration module."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.integration_module = TaiwanIntegrationModule()
        self.target_config = TargetConfig(
            id="test-target",
            name="Test Taiwan System",
            domain="test.gov.tw",
            ip_ranges=["192.168.1.0/24"],
            excluded_ips=[],
            authorized_by="test-user",
            authorization_document="test-auth.pdf",
            test_scope={},
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        self.context = ExecutionContext(
            target_config=self.target_config,
            discovered_services=['HTTP', 'HTTPS'],
            service_banners=['Government Portal', '政府網站']
        )
    
    def test_initialization(self):
        """Test integration module initialization."""
        assert self.integration_module.vuln_db is not None
        assert self.integration_module.attack_orchestrator is not None
        assert self.integration_module.compliance_checker is not None
    
    def test_validate_target_taiwan_domain(self):
        """Test target validation for Taiwan domains."""
        assert self.integration_module.validate_target("test.gov.tw") is True
        assert self.integration_module.validate_target("taiwan-bank.com.tw") is True
        assert self.integration_module.validate_target("company.tw") is True
        assert self.integration_module.validate_target("regular-site.com") is True  # Allow all for now
        assert self.integration_module.validate_target("") is False
    
    @pytest.mark.asyncio
    async def test_execute_comprehensive_assessment(self):
        """Test comprehensive Taiwan assessment execution."""
        result = await self.integration_module.execute(self.context)
        
        assert result.status == ModuleStatus.COMPLETED
        assert result.data["assessment_type"] == "taiwan_comprehensive"
        assert result.data["target_domain"] == "test.gov.tw"
        assert "identified_software_types" in result.data
        assert "overall_risk_score" in result.data
        assert "taiwan_recommendations" in result.data
        assert "assessment_summary" in result.data
        assert len(result.data["identified_software_types"]) > 0
    
    @pytest.mark.asyncio
    async def test_execute_invalid_target(self):
        """Test execution with invalid target."""
        invalid_context = ExecutionContext(
            target_config=TargetConfig(
                id="invalid-target",
                name="Invalid Target",
                domain="",  # Empty domain
                ip_ranges=[],
                excluded_ips=[],
                authorized_by="test-user",
                authorization_document="test-auth.pdf",
                test_scope={},
                created_at=datetime.now(),
                updated_at=datetime.now()
            )
        )
        
        result = await self.integration_module.execute(invalid_context)
        assert result.status == ModuleStatus.FAILED
        assert result.errors is not None
        assert any("not authorized" in error for error in result.errors)
    
    @pytest.mark.asyncio
    async def test_perform_taiwan_assessment(self):
        """Test comprehensive Taiwan assessment workflow."""
        assessment_result = await self.integration_module.perform_taiwan_assessment(self.context)
        
        assert isinstance(assessment_result, TaiwanAssessmentResult)
        assert assessment_result.target_info["domain"] == "test.gov.tw"
        assert len(assessment_result.identified_software_types) > 0
        assert len(assessment_result.attack_results) > 0
        assert len(assessment_result.compliance_results) > 0
        assert assessment_result.overall_risk_score >= 0.0
        assert assessment_result.overall_risk_score <= 10.0
        assert len(assessment_result.taiwan_specific_recommendations) > 0
        assert "assessment_date" in assessment_result.assessment_summary
    
    def test_determine_target_sector_government(self):
        """Test target sector determination for government."""
        target_info = {"domain": "test.gov.tw"}
        software_types = [TaiwanSoftwareType.GOVERNMENT_SYSTEM]
        
        sector = self.integration_module._determine_target_sector(target_info, software_types)
        assert sector == "government"
    
    def test_determine_target_sector_banking(self):
        """Test target sector determination for banking."""
        target_info = {"domain": "testbank.com.tw"}
        software_types = [TaiwanSoftwareType.BANKING_SYSTEM]
        
        sector = self.integration_module._determine_target_sector(target_info, software_types)
        assert sector == "banking"
    
    def test_determine_target_sector_healthcare(self):
        """Test target sector determination for healthcare."""
        target_info = {"domain": "hospital.org.tw"}
        software_types = [TaiwanSoftwareType.HEALTHCARE_SYSTEM]
        
        sector = self.integration_module._determine_target_sector(target_info, software_types)
        assert sector == "healthcare"
    
    def test_determine_target_sector_education(self):
        """Test target sector determination for education."""
        target_info = {"domain": "school.edu.tw"}
        software_types = [TaiwanSoftwareType.EDUCATION_SYSTEM]
        
        sector = self.integration_module._determine_target_sector(target_info, software_types)
        assert sector == "education"
    
    def test_determine_target_sector_telecom(self):
        """Test target sector determination for telecom."""
        target_info = {"domain": "telecom.com.tw"}
        software_types = [TaiwanSoftwareType.TELECOM_INFRASTRUCTURE]
        
        sector = self.integration_module._determine_target_sector(target_info, software_types)
        assert sector == "telecom"
    
    def test_determine_target_sector_manufacturing(self):
        """Test target sector determination for manufacturing."""
        target_info = {"domain": "factory.manufacturing.tw"}
        software_types = [TaiwanSoftwareType.MANUFACTURING_ERP]
        
        sector = self.integration_module._determine_target_sector(target_info, software_types)
        assert sector == "manufacturing"
    
    def test_determine_target_sector_general(self):
        """Test target sector determination for general targets."""
        target_info = {"domain": "company.com"}
        software_types = []
        
        sector = self.integration_module._determine_target_sector(target_info, software_types)
        assert sector == "general"
    
    def test_convert_attacks_to_findings(self):
        """Test converting attack results to security findings."""
        attack_results = [
            TaiwanAttackResult(
                attack_type=TaiwanAttackType.GOVERNMENT_PORTAL_ATTACK,
                success=True,
                vulnerability_exploited="TW-GOV-001",
                evidence=["SQL injection found", "Authentication bypass", "Data exposure"],
                compliance_violations=["資通安全管理法"],
                remediation_steps=["Fix SQL injection", "Implement proper authentication"],
                risk_score=8.1,
                taiwan_specific_impact="Government data exposure"
            ),
            TaiwanAttackResult(
                attack_type=TaiwanAttackType.BANKING_SESSION_HIJACK,
                success=True,
                vulnerability_exploited="TW-BANK-001",
                evidence=["Session hijacking successful"],
                compliance_violations=["金融業資安規範"],
                remediation_steps=["Implement secure session management"],
                risk_score=9.3,
                taiwan_specific_impact="Banking data compromise"
            )
        ]
        
        findings = self.integration_module._convert_attacks_to_findings(attack_results, self.target_config)
        
        assert len(findings) == 2
        assert all(isinstance(f, SecurityFinding) for f in findings)
        assert findings[0].severity == Severity.HIGH  # 8.1 score
        assert findings[1].severity == Severity.CRITICAL  # 9.3 score
        assert "taiwan_integration_module" in findings[0].module_source
    
    def test_calculate_overall_risk_score(self):
        """Test overall risk score calculation."""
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
        
        security_findings = [
            SecurityFinding(
                id="test-finding",
                title="Test Finding",
                description="Test description",
                severity=Severity.HIGH,
                finding_type=FindingType.VULNERABILITY,
                cvss_score=8.0,
                affected_assets=["test.gov.tw"],
                remediation="Test remediation",
                module_source="test_module"
            )
        ]
        
        compliance_results = []
        
        risk_score = self.integration_module._calculate_overall_risk_score(
            attack_results, security_findings, compliance_results
        )
        
        assert risk_score > 0.0
        assert risk_score <= 10.0
        assert isinstance(risk_score, float)
    
    def test_calculate_risk_score_empty_inputs(self):
        """Test risk score calculation with empty inputs."""
        risk_score = self.integration_module._calculate_overall_risk_score([], [], [])
        assert risk_score == 0.0
    
    def test_generate_taiwan_recommendations(self):
        """Test Taiwan-specific recommendations generation."""
        software_types = [TaiwanSoftwareType.GOVERNMENT_SYSTEM, TaiwanSoftwareType.BANKING_SYSTEM]
        attack_results = [
            TaiwanAttackResult(
                attack_type=TaiwanAttackType.GOVERNMENT_PORTAL_ATTACK,
                success=True,
                vulnerability_exploited="TW-GOV-001",
                evidence=["High risk attack"],
                compliance_violations=["資通安全管理法"],
                remediation_steps=["Fix vulnerability"],
                risk_score=8.5,
                taiwan_specific_impact="High impact"
            )
        ]
        compliance_results = []
        
        recommendations = self.integration_module._generate_taiwan_recommendations(
            software_types, attack_results, compliance_results
        )
        
        assert len(recommendations) > 0
        assert any("台灣" in rec for rec in recommendations)
        assert any("資通安全管理法" in rec for rec in recommendations)
        assert any("金管會" in rec for rec in recommendations)
        assert any("立即處理高風險" in rec for rec in recommendations)  # High risk attack detected
    
    def test_create_assessment_summary(self):
        """Test assessment summary creation."""
        target_info = {"domain": "test.gov.tw", "target_name": "Test Government Portal"}
        software_types = [TaiwanSoftwareType.GOVERNMENT_SYSTEM]
        attack_results = [
            TaiwanAttackResult(
                attack_type=TaiwanAttackType.GOVERNMENT_PORTAL_ATTACK,
                success=True,
                vulnerability_exploited="TW-GOV-001",
                evidence=["Attack successful"],
                compliance_violations=["資通安全管理法"],
                remediation_steps=["Fix issue"],
                risk_score=8.1,
                taiwan_specific_impact="Impact"
            )
        ]
        compliance_results = []
        overall_risk_score = 7.5
        
        summary = self.integration_module._create_assessment_summary(
            target_info, software_types, attack_results, compliance_results, overall_risk_score
        )
        
        assert summary["target_domain"] == "test.gov.tw"
        assert summary["target_name"] == "Test Government Portal"
        assert "assessment_date" in summary
        assert summary["identified_software_types"] == ["government_system"]
        assert summary["total_attacks_executed"] == 1
        assert summary["successful_attacks"] == 1
        assert summary["attack_success_rate"] == 100.0
        assert summary["overall_risk_score"] == 7.5
        assert summary["risk_level"] == "高風險 (High)"
        assert summary["taiwan_specific_assessment"] is True
        assert summary["localization_support"] == "Traditional Chinese (繁體中文)"
    
    def test_get_risk_level(self):
        """Test risk level determination."""
        assert self.integration_module._get_risk_level(9.5) == "極高風險 (Critical)"
        assert self.integration_module._get_risk_level(8.0) == "高風險 (High)"
        assert self.integration_module._get_risk_level(5.0) == "中風險 (Medium)"
        assert self.integration_module._get_risk_level(2.0) == "低風險 (Low)"
        assert self.integration_module._get_risk_level(0.5) == "極低風險 (Minimal)"
    
    def test_get_taiwan_statistics(self):
        """Test Taiwan statistics retrieval."""
        stats = self.integration_module.get_taiwan_statistics()
        
        assert "vulnerability_database" in stats
        assert "attack_modules" in stats
        assert "supported_software_types" in stats
        assert "supported_regulations" in stats
        assert "localization" in stats
        assert "last_updated" in stats
        assert stats["localization"] == "Traditional Chinese (繁體中文)"
        assert stats["attack_modules"] > 0
        assert stats["supported_software_types"] > 0
        assert stats["supported_regulations"] > 0
    
    @pytest.mark.asyncio
    async def test_cleanup(self):
        """Test cleanup functionality."""
        # This should not raise any exceptions
        await self.integration_module.cleanup(self.context)
    
    @pytest.mark.asyncio
    async def test_multiple_sector_assessment(self):
        """Test assessment across multiple Taiwan sectors."""
        sectors = [
            ("test.gov.tw", ["Government Portal", "政府"]),
            ("bank.com.tw", ["Banking System", "銀行"]),
            ("hospital.org.tw", ["Hospital System", "醫院"]),
            ("school.edu.tw", ["School System", "學校"]),
            ("telecom.tw", ["Telecom Infrastructure", "電信"]),
            ("factory.tw", ["Manufacturing ERP", "製造"])
        ]
        
        for domain, banners in sectors:
            context = ExecutionContext(
                target_config=TargetConfig(
                    id=f"test-{domain}",
                    name=f"Test {domain}",
                    domain=domain,
                    ip_ranges=["192.168.1.0/24"],
                    excluded_ips=[],
                    authorized_by="test-user",
                    authorization_document="test-auth.pdf",
                    test_scope={},
                    created_at=datetime.now(),
                    updated_at=datetime.now()
                ),
                discovered_services=['HTTPS'],
                service_banners=banners
            )
            
            result = await self.integration_module.execute(context)
            assert result.status == ModuleStatus.COMPLETED
            assert result.data["target_domain"] == domain
            assert len(result.data["identified_software_types"]) > 0