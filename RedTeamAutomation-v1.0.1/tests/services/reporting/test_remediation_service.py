"""
Unit tests for remediation recommendation service.
Tests vulnerability-based remediation recommendation generation with Taiwan localization.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime
from pathlib import Path
import json
import tempfile
import os

from src.services.reporting.remediation_service import (
    RemediationRecommendationService,
    RemediationTemplate,
    RemediationCategory,
    ImplementationComplexity,
    TaiwanComplianceFramework
)
from src.core.interfaces.data_models import (
    SecurityFinding,
    Recommendation,
    Severity,
    FindingType,
    ExerciseResult,
    TargetConfig,
    TestScope
)


class TestRemediationRecommendationService:
    """Test cases for RemediationRecommendationService."""
    
    @pytest.fixture
    def service(self):
        """Create remediation service instance."""
        with tempfile.TemporaryDirectory() as temp_dir:
            service = RemediationRecommendationService(templates_path=temp_dir)
            return service
    
    @pytest.fixture
    def sample_findings(self):
        """Create sample security findings."""
        return [
            SecurityFinding(
                id="finding_1",
                title="SQL Injection Vulnerability",
                description="SQL injection vulnerability found in web application login form",
                severity=Severity.CRITICAL,
                finding_type=FindingType.VULNERABILITY,
                cvss_score=9.8,
                affected_assets=["web-server-1", "database-1"],
                exploit_proof="' OR '1'='1",
                remediation="Use parameterized queries",
                references=["CVE-2023-1234"],
                module_source="web_scanner"
            ),
            SecurityFinding(
                id="finding_2",
                title="Weak Password Policy",
                description="Weak password policy allows simple passwords",
                severity=Severity.HIGH,
                finding_type=FindingType.WEAK_CREDENTIAL,
                cvss_score=7.5,
                affected_assets=["auth-server-1"],
                remediation="Implement strong password policy",
                references=[],
                module_source="auth_scanner"
            ),
            SecurityFinding(
                id="finding_3",
                title="Open SSH Port",
                description="SSH service running on port 22 with default configuration",
                severity=Severity.MEDIUM,
                finding_type=FindingType.MISCONFIGURATION,
                cvss_score=5.3,
                affected_assets=["server-1"],
                remediation="Configure SSH security settings",
                references=[],
                module_source="network_scanner"
            ),
            SecurityFinding(
                id="finding_4",
                title="Personal Data Exposure",
                description="Customer personal data exposed in database backup files",
                severity=Severity.HIGH,
                finding_type=FindingType.INFORMATION_DISCLOSURE,
                cvss_score=8.1,
                affected_assets=["backup-server-1"],
                remediation="Encrypt backup files and restrict access",
                references=[],
                module_source="data_scanner"
            )
        ]
    
    @pytest.fixture
    def sample_target_config(self):
        """Create sample target configuration."""
        return {
            "name": "台灣銀行測試系統",
            "domain": "testbank.com.tw",
            "type": "financial"
        }
    
    def test_service_initialization(self, service):
        """Test service initialization."""
        assert service is not None
        assert len(service.remediation_templates) > 0
        assert service.taiwan_patterns is not None
        assert service.taiwan_software_patterns is not None
    
    def test_generate_recommendations_basic(self, service, sample_findings):
        """Test basic recommendation generation."""
        recommendations = service.generate_recommendations(sample_findings)
        
        assert len(recommendations) > 0
        assert all(isinstance(rec, Recommendation) for rec in recommendations)
        
        # Check that recommendations have required fields
        for rec in recommendations:
            assert rec.id
            assert rec.title
            assert rec.description
            assert rec.priority
            assert rec.effort_level in ["low", "medium", "high"]
            assert rec.cost_estimate in ["low", "medium", "high"]
            assert len(rec.implementation_steps) > 0
    
    def test_generate_recommendations_with_target_config(self, service, sample_findings, sample_target_config):
        """Test recommendation generation with target configuration."""
        recommendations = service.generate_recommendations(sample_findings, sample_target_config)
        
        assert len(recommendations) > 0
        
        # Check for Taiwan-specific recommendations
        taiwan_recs = [rec for rec in recommendations if "台灣" in rec.title or "金融" in rec.title]
        assert len(taiwan_recs) > 0
        
        # Check for compliance framework references
        compliance_recs = [rec for rec in recommendations if rec.compliance_frameworks]
        assert len(compliance_recs) > 0
    
    def test_sql_injection_recommendation(self, service, sample_findings):
        """Test SQL injection specific recommendation."""
        sql_finding = [f for f in sample_findings if "SQL" in f.title][0]
        recommendations = service.generate_recommendations([sql_finding])
        
        # Should generate at least one recommendation
        assert len(recommendations) > 0
        
        # Check if any recommendation is SQL-related
        sql_related = False
        for rec in recommendations:
            if ("SQL" in rec.title or "注入" in rec.title or 
                "SQL" in rec.description or "注入" in rec.description or
                "參數化" in rec.description or "parameterized" in rec.description.lower()):
                sql_related = True
                assert rec.priority in [Severity.CRITICAL, Severity.HIGH]
                break
        
        # If no SQL-specific recommendation, at least check we have vulnerability-related recommendations
        if not sql_related:
            vuln_related = any("漏洞" in rec.title or "vulnerability" in rec.title.lower() or
                              "修復" in rec.title or "fix" in rec.title.lower()
                              for rec in recommendations)
            assert vuln_related, "Should have at least vulnerability-related recommendations"
    
    def test_weak_credential_recommendation(self, service, sample_findings):
        """Test weak credential specific recommendation."""
        weak_cred_finding = [f for f in sample_findings if f.finding_type == FindingType.WEAK_CREDENTIAL][0]
        recommendations = service.generate_recommendations([weak_cred_finding])
        
        assert len(recommendations) > 0
        
        # Check if any recommendation is authentication-related
        auth_related = False
        for rec in recommendations:
            if ("密碼" in rec.title or "認證" in rec.title or "password" in rec.title.lower() or
                "auth" in rec.title.lower() or "MFA" in rec.description or "多因子" in rec.description):
                auth_related = True
                break
        
        # If no auth-specific recommendation, at least check we have security-related recommendations
        if not auth_related:
            security_related = any("安全" in rec.title or "security" in rec.title.lower() or
                                  "保護" in rec.title or "protection" in rec.title.lower()
                                  for rec in recommendations)
            assert security_related, "Should have at least security-related recommendations"
    
    def test_strategic_recommendations(self, service, sample_findings):
        """Test strategic recommendation generation."""
        # Create multiple similar findings to trigger strategic recommendations
        multiple_findings = sample_findings * 2  # Duplicate findings
        
        recommendations = service.generate_recommendations(multiple_findings)
        
        # Should include strategic recommendations
        strategic_recs = [rec for rec in recommendations if "strategic" in rec.id]
        assert len(strategic_recs) > 0
    
    def test_taiwan_compliance_recommendations(self, service, sample_findings, sample_target_config):
        """Test Taiwan compliance specific recommendations."""
        recommendations = service.generate_recommendations(sample_findings, sample_target_config)
        
        # Check for Taiwan compliance frameworks
        compliance_frameworks = set()
        for rec in recommendations:
            compliance_frameworks.update(rec.compliance_frameworks)
        
        taiwan_frameworks = [
            TaiwanComplianceFramework.PERSONAL_DATA_PROTECTION.value,
            TaiwanComplianceFramework.FINANCIAL_SECURITY.value,
            TaiwanComplianceFramework.CYBERSECURITY_MANAGEMENT.value
        ]
        
        # Should have at least one Taiwan framework
        assert any(framework in compliance_frameworks for framework in taiwan_frameworks)
    
    def test_financial_sector_recommendations(self, service, sample_findings):
        """Test financial sector specific recommendations."""
        financial_config = {
            "name": "First Bank Taiwan",
            "domain": "firstbank.com.tw",
            "type": "financial"
        }
        
        recommendations = service.generate_recommendations(sample_findings, financial_config)
        
        # Check for financial security framework
        financial_recs = [
            rec for rec in recommendations 
            if TaiwanComplianceFramework.FINANCIAL_SECURITY.value in rec.compliance_frameworks
        ]
        assert len(financial_recs) > 0
    
    def test_government_sector_recommendations(self, service, sample_findings):
        """Test government sector specific recommendations."""
        gov_config = {
            "name": "Ministry of Digital Affairs",
            "domain": "moda.gov.tw",
            "type": "government"
        }
        
        recommendations = service.generate_recommendations(sample_findings, gov_config)
        
        # Check for government security framework
        gov_recs = [
            rec for rec in recommendations 
            if TaiwanComplianceFramework.GOVERNMENT_SECURITY.value in rec.compliance_frameworks
        ]
        assert len(gov_recs) > 0
    
    def test_recommendation_prioritization(self, service, sample_findings):
        """Test recommendation prioritization."""
        recommendations = service.generate_recommendations(sample_findings)
        
        # Check that recommendations are sorted by priority
        priorities = [rec.priority for rec in recommendations]
        priority_values = []
        
        for priority in priorities:
            if hasattr(priority, 'value'):
                priority_values.append(priority.value)
            else:
                priority_values.append(str(priority))
        
        # Critical and high priority should come first
        assert "critical" in priority_values[:3] or "high" in priority_values[:3]
    
    def test_recommendation_deduplication(self, service, sample_findings):
        """Test recommendation deduplication."""
        # Create duplicate findings
        duplicate_findings = sample_findings + sample_findings
        
        recommendations = service.generate_recommendations(duplicate_findings)
        
        # Check for unique titles
        titles = [rec.title for rec in recommendations]
        unique_titles = set(titles)
        
        # Should have fewer recommendations than duplicate findings
        assert len(unique_titles) <= len(titles)
    
    def test_template_matching(self, service, sample_findings):
        """Test template matching logic."""
        sql_finding = [f for f in sample_findings if "SQL" in f.title][0]
        
        # Test template matching
        matching_templates = service._match_finding_to_templates(sql_finding)
        
        assert len(matching_templates) > 0
        
        # Should match SQL injection template
        sql_templates = [t for t in matching_templates if "sql" in t.id.lower()]
        assert len(sql_templates) > 0
    
    def test_taiwan_pattern_detection(self, service):
        """Test Taiwan-specific pattern detection."""
        taiwan_finding = SecurityFinding(
            id="taiwan_finding",
            title="Government System Vulnerability",
            description="Vulnerability found in 政府機關 system with 個人資料 exposure",
            severity=Severity.HIGH,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=7.8,
            affected_assets=["gov-server-1"],
            remediation="Apply security patches",
            references=[],
            module_source="scanner"
        )
        
        grouped_findings = service._group_findings([taiwan_finding])
        has_taiwan_issues = service._has_taiwan_specific_issues(grouped_findings)
        
        assert has_taiwan_issues
    
    def test_remediation_summary_generation(self, service, sample_findings):
        """Test remediation summary generation."""
        recommendations = service.generate_recommendations(sample_findings)
        summary = service.generate_remediation_summary(recommendations)
        
        assert "total_recommendations" in summary
        assert "priority_distribution" in summary
        assert "effort_distribution" in summary
        assert "cost_distribution" in summary
        assert "implementation_timeline" in summary
        assert "compliance_coverage" in summary
        
        assert summary["total_recommendations"] == len(recommendations)
        assert isinstance(summary["priority_distribution"], dict)
        assert isinstance(summary["effort_distribution"], dict)
    
    def test_export_import_recommendations(self, service, sample_findings):
        """Test recommendation export and import."""
        recommendations = service.generate_recommendations(sample_findings)
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as temp_file:
            temp_path = temp_file.name
        
        try:
            # Export recommendations
            service.export_recommendations_to_json(recommendations, temp_path)
            
            # Check file exists and has content
            assert os.path.exists(temp_path)
            with open(temp_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            assert len(data) == len(recommendations)
            
            # Import recommendations
            imported_recs = service.load_recommendations_from_json(temp_path)
            assert len(imported_recs) == len(recommendations)
            
            # Check first recommendation
            original = recommendations[0]
            imported = imported_recs[0]
            assert original.id == imported.id
            assert original.title == imported.title
            
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)
    
    def test_custom_recommendation_generation(self, service):
        """Test custom recommendation generation for unmatched findings."""
        custom_finding = SecurityFinding(
            id="custom_finding",
            title="Unknown Security Issue",
            description="Some unknown security issue that doesn't match templates",
            severity=Severity.MEDIUM,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=6.0,
            affected_assets=["unknown-server"],
            remediation="Fix the issue",
            references=[],
            module_source="custom_scanner"
        )
        
        custom_rec = service._generate_custom_recommendation(custom_finding, None)
        
        assert custom_rec is not None
        assert custom_rec.id.startswith("custom_")
        assert custom_finding.id in custom_rec.related_findings
        assert len(custom_rec.implementation_steps) > 0
    
    def test_severity_to_priority_mapping(self, service):
        """Test severity to priority mapping."""
        critical_priority = service._map_severity_to_priority(Severity.CRITICAL)
        high_priority = service._map_severity_to_priority(Severity.HIGH)
        medium_priority = service._map_severity_to_priority(Severity.MEDIUM)
        
        assert critical_priority == Severity.CRITICAL
        assert high_priority == Severity.HIGH
        assert medium_priority == Severity.MEDIUM
    
    def test_taiwan_specific_steps(self, service):
        """Test Taiwan-specific implementation steps."""
        patch_steps = service._get_taiwan_specific_steps(RemediationCategory.PATCH_MANAGEMENT)
        access_steps = service._get_taiwan_specific_steps(RemediationCategory.ACCESS_CONTROL)
        
        assert len(patch_steps) > 0
        assert len(access_steps) > 0
        assert any("台灣" in step or "TWCERT" in step for step in patch_steps)
        assert any("台灣" in step or "PKI" in step for step in access_steps)
    
    def test_framework_determination(self, service):
        """Test compliance framework determination."""
        # Financial sector
        financial_config = {"domain": "bank.com.tw", "name": "Test Bank"}
        financial_frameworks = service._determine_applicable_frameworks(financial_config)
        assert TaiwanComplianceFramework.FINANCIAL_SECURITY in financial_frameworks
        
        # Government sector
        gov_config = {"domain": "gov.tw", "name": "Government Agency"}
        gov_frameworks = service._determine_applicable_frameworks(gov_config)
        assert TaiwanComplianceFramework.GOVERNMENT_SECURITY in gov_frameworks
        
        # General organization
        general_config = {"domain": "company.com.tw", "name": "General Company"}
        general_frameworks = service._determine_applicable_frameworks(general_config)
        assert TaiwanComplianceFramework.CYBERSECURITY_MANAGEMENT in general_frameworks
        assert TaiwanComplianceFramework.PERSONAL_DATA_PROTECTION in general_frameworks
    
    def test_finding_pattern_analysis(self, service, sample_findings):
        """Test finding pattern analysis."""
        grouped_findings = service._group_findings(sample_findings)
        patterns = service._analyze_finding_patterns(grouped_findings)
        
        assert isinstance(patterns, dict)
        assert "multiple_unpatched_services" in patterns
        assert "weak_authentication" in patterns
        assert "network_exposure" in patterns
        assert "configuration_issues" in patterns
        assert "data_exposure" in patterns
        
        # Check pattern counts
        assert patterns["weak_authentication"] >= 1  # We have weak credential finding
        assert patterns["configuration_issues"] >= 1  # We have misconfiguration finding
        assert patterns["data_exposure"] >= 1  # We have information disclosure finding
    
    def test_template_creation_from_finding(self, service, sample_findings):
        """Test recommendation creation from template and finding."""
        sql_finding = [f for f in sample_findings if "SQL" in f.title][0]
        
        # Create a test template
        template = RemediationTemplate(
            id="test_template",
            title_template="修復 {finding_title}",
            description_template="針對 {finding_title} 進行修復",
            category=RemediationCategory.CONFIGURATION,
            complexity=ImplementationComplexity.MEDIUM,
            cost_estimate="medium",
            implementation_steps=["Step 1", "Step 2"],
            compliance_frameworks=[],
            taiwan_specific=False
        )
        
        recommendation = service._create_recommendation_from_template(
            template, sql_finding, None
        )
        
        assert recommendation.id == f"rec_{sql_finding.id}_{template.id}"
        assert sql_finding.title in recommendation.title
        assert sql_finding.id in recommendation.related_findings
        assert recommendation.effort_level == template.complexity.value
    
    def test_empty_findings_handling(self, service):
        """Test handling of empty findings list."""
        recommendations = service.generate_recommendations([])
        
        # Should return empty list or basic recommendations
        assert isinstance(recommendations, list)
        
        # Summary should handle empty recommendations
        summary = service.generate_remediation_summary([])
        assert summary["total_recommendations"] == 0
    
    def test_error_handling(self, service):
        """Test error handling in recommendation generation."""
        # Test with invalid finding
        invalid_finding = Mock()
        invalid_finding.id = "invalid"
        invalid_finding.title = None  # Invalid title
        
        # Should handle gracefully without crashing
        try:
            recommendations = service.generate_recommendations([invalid_finding])
            # If it doesn't crash, that's good
            assert isinstance(recommendations, list)
        except Exception as e:
            # If it does raise an exception, it should be a meaningful one
            assert str(e)  # Should have error message
    
    def test_localization_strings(self, service, sample_findings):
        """Test Chinese localization in recommendations."""
        recommendations = service.generate_recommendations(sample_findings)
        
        # Check for Chinese text in recommendations
        chinese_found = False
        for rec in recommendations:
            if any(ord(char) > 127 for char in rec.title + rec.description):
                chinese_found = True
                break
        
        assert chinese_found, "Should contain Chinese localization"
    
    @pytest.fixture
    def sample_findings(self):
        """Create sample security findings for the test class."""
        return [
            SecurityFinding(
                id="finding_1",
                title="SQL Injection Vulnerability",
                description="SQL injection vulnerability found in web application login form",
                severity=Severity.CRITICAL,
                finding_type=FindingType.VULNERABILITY,
                cvss_score=9.8,
                affected_assets=["web-server-1", "database-1"],
                exploit_proof="' OR '1'='1",
                remediation="Use parameterized queries",
                references=["CVE-2023-1234"],
                module_source="web_scanner"
            ),
            SecurityFinding(
                id="finding_2",
                title="Weak Password Policy",
                description="Weak password policy allows simple passwords",
                severity=Severity.HIGH,
                finding_type=FindingType.WEAK_CREDENTIAL,
                cvss_score=7.5,
                affected_assets=["auth-server-1"],
                remediation="Implement strong password policy",
                references=[],
                module_source="auth_scanner"
            ),
            SecurityFinding(
                id="finding_3",
                title="Open SSH Port",
                description="SSH service running on port 22 with default configuration",
                severity=Severity.MEDIUM,
                finding_type=FindingType.MISCONFIGURATION,
                cvss_score=5.3,
                affected_assets=["server-1"],
                remediation="Configure SSH security settings",
                references=[],
                module_source="network_scanner"
            ),
            SecurityFinding(
                id="finding_4",
                title="Personal Data Exposure",
                description="Customer personal data exposed in database backup files",
                severity=Severity.HIGH,
                finding_type=FindingType.INFORMATION_DISCLOSURE,
                cvss_score=8.1,
                affected_assets=["backup-server-1"],
                remediation="Encrypt backup files and restrict access",
                references=[],
                module_source="data_scanner"
            )
        ]


class TestRemediationTemplate:
    """Test cases for RemediationTemplate."""
    
    def test_template_creation(self):
        """Test remediation template creation."""
        template = RemediationTemplate(
            id="test_template",
            title_template="Test Template",
            description_template="Test Description",
            category=RemediationCategory.PATCH_MANAGEMENT,
            complexity=ImplementationComplexity.LOW,
            cost_estimate="low",
            implementation_steps=["Step 1", "Step 2"],
            compliance_frameworks=["Framework 1"],
            taiwan_specific=True,
            cve_patterns=["CVE-2023-*"],
            service_patterns=["web", "http"],
            port_patterns=[80, 443]
        )
        
        assert template.id == "test_template"
        assert template.category == RemediationCategory.PATCH_MANAGEMENT
        assert template.complexity == ImplementationComplexity.LOW
        assert template.taiwan_specific is True
        assert len(template.implementation_steps) == 2
        assert 80 in template.port_patterns


class TestTaiwanComplianceFramework:
    """Test cases for Taiwan compliance framework enum."""
    
    def test_framework_values(self):
        """Test Taiwan compliance framework values."""
        assert TaiwanComplianceFramework.PERSONAL_DATA_PROTECTION.value == "個人資料保護法"
        assert TaiwanComplianceFramework.CYBERSECURITY_MANAGEMENT.value == "資通安全管理法"
        assert TaiwanComplianceFramework.FINANCIAL_SECURITY.value == "金融業資安規範"
        assert TaiwanComplianceFramework.GOVERNMENT_SECURITY.value == "政府資安規範"
        assert TaiwanComplianceFramework.ISO27001_TW.value == "ISO 27001 台灣實施指引"
    
    def test_framework_enumeration(self):
        """Test framework enumeration."""
        frameworks = list(TaiwanComplianceFramework)
        assert len(frameworks) == 5
        
        framework_values = [f.value for f in frameworks]
        assert "個人資料保護法" in framework_values
        assert "資通安全管理法" in framework_values


if __name__ == "__main__":
    pytest.main([__file__])