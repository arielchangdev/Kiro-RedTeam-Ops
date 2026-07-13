"""
Unit tests for the report engine core functionality.
Tests template system, dynamic content generation, and report generation.
"""
import pytest
import tempfile
import json
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock

from src.services.reporting.report_engine import (
    ReportEngine, ReportTemplate, ReportSection,
    ExecutiveSummarySection, FindingsSection, AttackPathsSection,
    RecommendationsSection, TechnicalDetailsSection
)
from src.core.interfaces.data_models import (
    ExerciseResult, SecurityFinding, AttackPath, Recommendation,
    TargetConfig, ExecutionStep, Severity, TestScope
)


class TestReportTemplate:
    """Test ReportTemplate dataclass."""
    
    def test_report_template_creation(self):
        """Test creating a report template."""
        template = ReportTemplate(
            name="test_template",
            template_path="test.html",
            output_format="html",
            description="Test template",
            variables={"key": "value"},
            sections=["section1", "section2"],
            localization="zh_TW"
        )
        
        assert template.name == "test_template"
        assert template.template_path == "test.html"
        assert template.output_format == "html"
        assert template.description == "Test template"
        assert template.variables == {"key": "value"}
        assert template.sections == ["section1", "section2"]
        assert template.localization == "zh_TW"
    
    def test_report_template_default_localization(self):
        """Test default localization setting."""
        template = ReportTemplate(
            name="test",
            template_path="test.html",
            output_format="html",
            description="Test",
            variables={},
            sections=[]
        )
        
        assert template.localization == "zh_TW"


class TestExecutiveSummarySection:
    """Test ExecutiveSummarySection functionality."""
    
    @pytest.fixture
    def sample_exercise_result(self):
        """Create sample exercise result for testing."""
        target_config = TargetConfig(
            id="test-target",
            name="Test Organization",
            domain="test.com",
            ip_ranges=["192.168.1.0/24"],
            excluded_ips=["192.168.1.1"],
            authorized_by="Test User",
            authorization_document="auth.pdf",
            test_scope=TestScope(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        findings = [
            SecurityFinding(
                id="finding-1",
                title="Critical SQL Injection",
                description="SQL injection vulnerability",
                severity=Severity.CRITICAL,
                finding_type="vulnerability",
                cvss_score=9.8,
                affected_assets=["web-server-1"],
                exploit_proof="' OR 1=1--",
                remediation="Use parameterized queries",
                references=["https://owasp.org/sql-injection"],
                module_source="web_scanner"
            ),
            SecurityFinding(
                id="finding-2",
                title="High XSS Vulnerability",
                description="Cross-site scripting vulnerability",
                severity=Severity.HIGH,
                finding_type="vulnerability",
                cvss_score=7.5,
                affected_assets=["web-server-1"],
                exploit_proof="<script>alert('xss')</script>",
                remediation="Implement input validation",
                references=["https://owasp.org/xss"],
                module_source="web_scanner"
            )
        ]
        
        return ExerciseResult(
            exercise_id="test-exercise",
            target_config=target_config,
            execution_timeline=[],
            findings=findings,
            attack_paths=[],
            recommendations=[],
            risk_score=8.5,
            status="completed",
            success_rate=0.75,
            coverage_percentage=85.0,
            modules_executed=["reconnaissance", "vulnerability_scan"]
        )
    
    def test_generate_content(self, sample_exercise_result):
        """Test executive summary content generation."""
        section = ExecutiveSummarySection()
        context = {}
        
        content = section.generate_content(sample_exercise_result, context)
        
        assert "summary" in content
        assert "risk_level" in content
        assert "key_metrics" in content
        assert content["key_metrics"]["total_findings"] == 2
        assert content["key_metrics"]["critical_high_findings"] == 2
        assert content["key_metrics"]["risk_score"] == 8.5
        assert content["key_metrics"]["success_rate_percentage"] == 75.0
        assert content["key_metrics"]["coverage_percentage"] == 85.0
    
    def test_get_section_name(self):
        """Test section name retrieval."""
        section = ExecutiveSummarySection()
        assert section.get_section_name() == "executive_summary"
    
    def test_risk_level_calculation(self, sample_exercise_result):
        """Test risk level calculation based on risk score."""
        section = ExecutiveSummarySection()
        
        # Test different risk scores
        test_cases = [
            (9.0, "極高風險"),
            (7.0, "高風險"),
            (5.0, "中等風險"),
            (3.0, "低風險"),
            (1.0, "極低風險")
        ]
        
        for risk_score, expected_level in test_cases:
            result = section._get_risk_level(risk_score)
            assert result == expected_level


class TestFindingsSection:
    """Test FindingsSection functionality."""
    
    @pytest.fixture
    def sample_exercise_result(self):
        """Create sample exercise result with various findings."""
        target_config = TargetConfig(
            id="test-target",
            name="Test Organization",
            domain="test.com",
            ip_ranges=["192.168.1.0/24"],
            excluded_ips=[],
            authorized_by="Test User",
            authorization_document="auth.pdf",
            test_scope=TestScope(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        findings = [
            SecurityFinding(
                id="finding-1",
                title="Critical Finding",
                description="Critical vulnerability",
                severity=Severity.CRITICAL,
                finding_type="vulnerability",
                cvss_score=9.5,
                affected_assets=["server-1"],
                exploit_proof="exploit code",
                remediation="Fix immediately",
                references=["ref1"],
                module_source="scanner"
            ),
            SecurityFinding(
                id="finding-2",
                title="High Finding",
                description="High vulnerability",
                severity=Severity.HIGH,
                finding_type="vulnerability",
                cvss_score=8.0,
                affected_assets=["server-2"],
                exploit_proof=None,
                remediation="Fix soon",
                references=[],
                module_source="scanner"
            ),
            SecurityFinding(
                id="finding-3",
                title="Medium Finding",
                description="Medium vulnerability",
                severity=Severity.MEDIUM,
                finding_type="vulnerability",
                cvss_score=5.5,
                affected_assets=["server-3"],
                exploit_proof=None,
                remediation="Fix when possible",
                references=[],
                module_source="scanner"
            )
        ]
        
        return ExerciseResult(
            exercise_id="test-exercise",
            target_config=target_config,
            execution_timeline=[],
            findings=findings,
            attack_paths=[],
            recommendations=[],
            risk_score=7.5,
            status="completed",
            success_rate=0.8,
            coverage_percentage=90.0,
            modules_executed=["scanner"]
        )
    
    def test_generate_content(self, sample_exercise_result):
        """Test findings section content generation."""
        section = FindingsSection()
        context = {}
        
        content = section.generate_content(sample_exercise_result, context)
        
        assert "findings_by_severity" in content
        assert "finding_summaries" in content
        assert "total_findings" in content
        assert "severity_distribution" in content
        
        assert content["total_findings"] == 3
        assert len(content["finding_summaries"]) == 3
        
        # Check severity distribution
        severity_dist = content["severity_distribution"]
        assert severity_dist["critical"] == 1
        assert severity_dist["high"] == 1
        assert severity_dist["medium"] == 1
    
    def test_findings_sorting_by_cvss(self, sample_exercise_result):
        """Test that findings are sorted by CVSS score within severity."""
        section = FindingsSection()
        context = {}
        
        content = section.generate_content(sample_exercise_result, context)
        
        # Check that findings are sorted by CVSS score (highest first)
        summaries = content["finding_summaries"]
        critical_findings = [f for f in summaries if f["severity"] == Severity.CRITICAL]
        
        if len(critical_findings) > 1:
            for i in range(len(critical_findings) - 1):
                assert critical_findings[i]["cvss_score"] >= critical_findings[i + 1]["cvss_score"]
    
    def test_get_section_name(self):
        """Test section name retrieval."""
        section = FindingsSection()
        assert section.get_section_name() == "findings"


class TestAttackPathsSection:
    """Test AttackPathsSection functionality."""
    
    @pytest.fixture
    def sample_exercise_result(self):
        """Create sample exercise result with attack paths."""
        target_config = TargetConfig(
            id="test-target",
            name="Test Organization",
            domain="test.com",
            ip_ranges=["192.168.1.0/24"],
            excluded_ips=[],
            authorized_by="Test User",
            authorization_document="auth.pdf",
            test_scope=TestScope(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        attack_steps = [
            {
                "step_number": 1,
                "action": "Initial reconnaissance",
                "tool_used": "nmap",
                "command": "nmap -sS target",
                "expected_outcome": "Open ports discovered",
                "actual_outcome": "Ports 80, 443 open",
                "success": True,
                "timestamp": datetime.now().isoformat(),
                "duration": 30.5,
                "output": "80/tcp open http\n443/tcp open https"
            }
        ]
        
        attack_paths = [
            AttackPath(
                id="path-1",
                name="Web Application Attack",
                description="Attack through web application",
                steps=attack_steps,
                success_probability=0.8,
                impact_level=Severity.HIGH,
                required_privileges="none",
                detection_difficulty="medium",
                mitre_tactics=["T1190"],
                estimated_duration=120
            ),
            AttackPath(
                id="path-2",
                name="Network Attack",
                description="Attack through network services",
                steps=attack_steps,
                success_probability=0.6,
                impact_level=Severity.CRITICAL,
                required_privileges="user",
                detection_difficulty="low",
                mitre_tactics=["T1021"],
                estimated_duration=180
            )
        ]
        
        return ExerciseResult(
            exercise_id="test-exercise",
            target_config=target_config,
            execution_timeline=[],
            findings=[],
            attack_paths=attack_paths,
            recommendations=[],
            risk_score=7.0,
            status="completed",
            success_rate=0.7,
            coverage_percentage=80.0,
            modules_executed=["exploitation"]
        )
    
    def test_generate_content(self, sample_exercise_result):
        """Test attack paths section content generation."""
        section = AttackPathsSection()
        context = {}
        
        content = section.generate_content(sample_exercise_result, context)
        
        assert "attack_paths" in content
        assert "path_summaries" in content
        assert "total_paths" in content
        assert "high_probability_paths" in content
        
        assert content["total_paths"] == 2
        assert content["high_probability_paths"] == 1  # Only one path with ≥0.7 probability
        assert len(content["path_summaries"]) == 2
    
    def test_attack_paths_sorting(self, sample_exercise_result):
        """Test that attack paths are sorted by success probability and impact."""
        section = AttackPathsSection()
        context = {}
        
        content = section.generate_content(sample_exercise_result, context)
        
        # Paths should be sorted by success probability (highest first)
        summaries = content["path_summaries"]
        assert summaries[0]["success_probability_percentage"] >= summaries[1]["success_probability_percentage"]
    
    def test_get_section_name(self):
        """Test section name retrieval."""
        section = AttackPathsSection()
        assert section.get_section_name() == "attack_paths"


class TestRecommendationsSection:
    """Test RecommendationsSection functionality."""
    
    @pytest.fixture
    def sample_exercise_result(self):
        """Create sample exercise result with recommendations."""
        target_config = TargetConfig(
            id="test-target",
            name="Test Organization",
            domain="test.com",
            ip_ranges=["192.168.1.0/24"],
            excluded_ips=[],
            authorized_by="Test User",
            authorization_document="auth.pdf",
            test_scope=TestScope(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        recommendations = [
            Recommendation(
                id="rec-1",
                title="Fix SQL Injection",
                description="Implement parameterized queries",
                priority=Severity.CRITICAL,
                effort_level="medium",
                cost_estimate="medium",
                implementation_steps=["Review code", "Implement fixes", "Test"],
                related_findings=["finding-1"]
            ),
            Recommendation(
                id="rec-2",
                title="Update Software",
                description="Update all software to latest versions",
                priority=Severity.HIGH,
                effort_level="low",
                cost_estimate="low",
                implementation_steps=["Check versions", "Update software"],
                related_findings=["finding-2"]
            ),
            Recommendation(
                id="rec-3",
                title="Implement Monitoring",
                description="Set up security monitoring",
                priority=Severity.MEDIUM,
                effort_level="high",
                cost_estimate="high",
                implementation_steps=["Select tools", "Deploy", "Configure"],
                related_findings=["finding-3"]
            )
        ]
        
        return ExerciseResult(
            exercise_id="test-exercise",
            target_config=target_config,
            execution_timeline=[],
            findings=[],
            attack_paths=[],
            recommendations=recommendations,
            risk_score=6.5,
            status="completed",
            success_rate=0.75,
            coverage_percentage=85.0,
            modules_executed=["analysis"]
        )
    
    def test_generate_content(self, sample_exercise_result):
        """Test recommendations section content generation."""
        section = RecommendationsSection()
        context = {}
        
        content = section.generate_content(sample_exercise_result, context)
        
        assert "recommendations" in content
        assert "recommendations_by_priority" in content
        assert "total_recommendations" in content
        assert "implementation_timeline" in content
        assert "effort_distribution" in content
        
        assert content["total_recommendations"] == 3
        assert len(content["recommendations"]) == 3
    
    def test_recommendations_sorting_by_priority(self, sample_exercise_result):
        """Test that recommendations are sorted by priority."""
        section = RecommendationsSection()
        context = {}
        
        content = section.generate_content(sample_exercise_result, context)
        
        # Check that recommendations are sorted by priority (critical first)
        recommendations = content["recommendations"]
        priorities = [rec["priority"] for rec in recommendations]
        
        # Should be in order: CRITICAL, HIGH, MEDIUM, LOW, INFO
        priority_order = [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW, Severity.INFO]
        current_priority_index = 0
        
        for priority in priorities:
            while current_priority_index < len(priority_order) and priority_order[current_priority_index] != priority:
                current_priority_index += 1
            assert current_priority_index < len(priority_order)
    
    def test_implementation_timeline_generation(self, sample_exercise_result):
        """Test implementation timeline generation."""
        section = RecommendationsSection()
        context = {}
        
        content = section.generate_content(sample_exercise_result, context)
        
        timeline = content["implementation_timeline"]
        assert "immediate" in timeline
        assert "short_term" in timeline
        assert "medium_term" in timeline
        assert "long_term" in timeline
        
        # Critical + low effort should be immediate
        # High priority or medium effort should be short_term
        # Medium priority should be medium_term
        # Low priority or high effort should be long_term
    
    def test_effort_distribution_calculation(self, sample_exercise_result):
        """Test effort distribution calculation."""
        section = RecommendationsSection()
        context = {}
        
        content = section.generate_content(sample_exercise_result, context)
        
        effort_dist = content["effort_distribution"]
        assert "low" in effort_dist
        assert "medium" in effort_dist
        assert "high" in effort_dist
        
        # Should match the sample data
        assert effort_dist["low"] == 1
        assert effort_dist["medium"] == 1
        assert effort_dist["high"] == 1
    
    def test_get_section_name(self):
        """Test section name retrieval."""
        section = RecommendationsSection()
        assert section.get_section_name() == "recommendations"


class TestTechnicalDetailsSection:
    """Test TechnicalDetailsSection functionality."""
    
    @pytest.fixture
    def sample_exercise_result(self):
        """Create sample exercise result with execution timeline."""
        target_config = TargetConfig(
            id="test-target",
            name="Test Organization",
            domain="test.com",
            ip_ranges=["192.168.1.0/24", "10.0.0.0/16"],
            excluded_ips=["192.168.1.1"],
            authorized_by="Test User",
            authorization_document="auth.pdf",
            test_scope=TestScope(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        timeline = [
            ExecutionStep(
                step_id="step-1",
                module_name="reconnaissance",
                action="port_scan",
                target="192.168.1.0/24",
                status="success",
                timestamp=datetime.now(),
                duration=45.5,
                result_summary="Scanned 1000 ports",
                details={"ports_found": 3, "output": "Found 3 open ports"}
            ),
            ExecutionStep(
                step_id="step-2",
                module_name="reconnaissance",
                action="service_detection",
                target="192.168.1.10",
                status="success",
                timestamp=datetime.now(),
                duration=30.2,
                result_summary="Detected services on open ports",
                details={"services": ["HTTP", "HTTPS", "SSH"]}
            ),
            ExecutionStep(
                step_id="step-3",
                module_name="vulnerability_scan",
                action="web_scan",
                target="192.168.1.10:80",
                status="failure",
                timestamp=datetime.now(),
                duration=15.0,
                result_summary="Web vulnerability scan failed",
                details={"error": "Connection timeout"}
            )
        ]
        
        findings = [
            SecurityFinding(
                id="finding-1",
                title="Test Finding",
                description="Test vulnerability",
                severity=Severity.HIGH,
                finding_type="vulnerability",
                cvss_score=7.5,
                affected_assets=["192.168.1.10", "192.168.1.20"],
                exploit_proof=None,
                remediation="Fix it",
                references=[],
                module_source="scanner"
            )
        ]
        
        return ExerciseResult(
            exercise_id="test-exercise",
            target_config=target_config,
            execution_timeline=timeline,
            findings=findings,
            attack_paths=[],
            recommendations=[],
            risk_score=6.0,
            status="completed",
            success_rate=0.67,  # 2 success, 1 failure
            coverage_percentage=75.0,
            modules_executed=["reconnaissance", "vulnerability_scan"]
        )
    
    def test_generate_content(self, sample_exercise_result):
        """Test technical details section content generation."""
        section = TechnicalDetailsSection()
        context = {}
        
        content = section.generate_content(sample_exercise_result, context)
        
        assert "execution_timeline" in content
        assert "timeline_analysis" in content
        assert "module_performance" in content
        assert "target_analysis" in content
        assert "modules_executed" in content
        assert "total_execution_steps" in content
        
        assert content["total_execution_steps"] == 3
        assert len(content["execution_timeline"]) == 3
    
    def test_timeline_analysis(self, sample_exercise_result):
        """Test timeline analysis functionality."""
        section = TechnicalDetailsSection()
        
        analysis = section._analyze_timeline(sample_exercise_result.execution_timeline)
        
        assert analysis["total_steps"] == 3
        assert analysis["successful_steps"] == 2
        assert analysis["failed_steps"] == 1
        assert analysis["success_rate"] == 2/3
        assert analysis["total_duration_seconds"] == 45.5 + 30.2 + 15.0
        assert analysis["average_step_duration"] == (45.5 + 30.2 + 15.0) / 3
    
    def test_module_performance_analysis(self, sample_exercise_result):
        """Test module performance analysis."""
        section = TechnicalDetailsSection()
        
        performance = section._analyze_module_performance(sample_exercise_result.execution_timeline)
        
        assert "reconnaissance" in performance
        assert "vulnerability_scan" in performance
        
        recon_stats = performance["reconnaissance"]
        assert recon_stats["total_steps"] == 2
        assert recon_stats["successful_steps"] == 2
        assert recon_stats["success_rate"] == 1.0
        assert recon_stats["total_duration"] == 45.5 + 30.2
        
        vuln_stats = performance["vulnerability_scan"]
        assert vuln_stats["total_steps"] == 1
        assert vuln_stats["successful_steps"] == 0
        assert vuln_stats["success_rate"] == 0.0
    
    def test_target_coverage_analysis(self, sample_exercise_result):
        """Test target coverage analysis."""
        section = TechnicalDetailsSection()
        
        analysis = section._analyze_target_coverage(sample_exercise_result)
        
        assert analysis["target_domain"] == "test.com"
        assert analysis["ip_ranges_count"] == 2
        assert analysis["excluded_ips_count"] == 1
        assert analysis["discovered_assets_count"] == 2  # From findings
        assert "192.168.1.10" in analysis["discovered_assets"]
        assert "192.168.1.20" in analysis["discovered_assets"]
    
    def test_get_section_name(self):
        """Test section name retrieval."""
        section = TechnicalDetailsSection()
        assert section.get_section_name() == "technical_details"


class TestReportEngine:
    """Test ReportEngine core functionality."""
    
    @pytest.fixture
    def temp_templates_dir(self):
        """Create temporary templates directory."""
        with tempfile.TemporaryDirectory() as temp_dir:
            yield temp_dir
    
    @pytest.fixture
    def sample_exercise_result(self):
        """Create comprehensive sample exercise result."""
        target_config = TargetConfig(
            id="test-target",
            name="Test Organization",
            domain="test.com",
            ip_ranges=["192.168.1.0/24"],
            excluded_ips=[],
            authorized_by="Test User",
            authorization_document="auth.pdf",
            test_scope=TestScope(),
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        findings = [
            SecurityFinding(
                id="finding-1",
                title="Critical Vulnerability",
                description="Critical security issue",
                severity=Severity.CRITICAL,
                finding_type="vulnerability",
                cvss_score=9.0,
                affected_assets=["server-1"],
                exploit_proof="exploit",
                remediation="Fix immediately",
                references=["ref1"],
                module_source="scanner"
            )
        ]
        
        recommendations = [
            Recommendation(
                id="rec-1",
                title="Fix Critical Issue",
                description="Fix the critical vulnerability",
                priority=Severity.CRITICAL,
                effort_level="high",
                cost_estimate="high",
                implementation_steps=["Step 1", "Step 2"],
                related_findings=["finding-1"]
            )
        ]
        
        timeline = [
            ExecutionStep(
                step_id="step-1",
                module_name="test_module",
                action="test_action",
                target="test.com",
                status="success",
                timestamp=datetime.now(),
                duration=30.0,
                result_summary="Test step completed",
                details={"output": "Test output"}
            )
        ]
        
        return ExerciseResult(
            exercise_id="test-exercise",
            target_config=target_config,
            execution_timeline=timeline,
            findings=findings,
            attack_paths=[],
            recommendations=recommendations,
            risk_score=8.0,
            status="completed",
            success_rate=1.0,
            coverage_percentage=90.0,
            modules_executed=["test_module"]
        )
    
    def test_report_engine_initialization(self, temp_templates_dir):
        """Test report engine initialization."""
        engine = ReportEngine(templates_dir=temp_templates_dir)
        
        assert engine.templates_dir == Path(temp_templates_dir)
        assert engine.jinja_env is not None
        assert len(engine.section_generators) == 5
        assert len(engine.default_templates) == 3
        
        # Check default section generators
        assert "executive_summary" in engine.section_generators
        assert "findings" in engine.section_generators
        assert "attack_paths" in engine.section_generators
        assert "recommendations" in engine.section_generators
        assert "technical_details" in engine.section_generators
        
        # Check default templates
        assert "comprehensive" in engine.default_templates
        assert "executive" in engine.default_templates
        assert "technical" in engine.default_templates
    
    def test_get_template_config(self, temp_templates_dir):
        """Test getting template configuration."""
        engine = ReportEngine(templates_dir=temp_templates_dir)
        
        # Test getting existing template
        config = engine.get_template_config("comprehensive")
        assert config.name == "comprehensive"
        assert config.output_format == "html"
        assert config.localization == "zh_TW"
        
        # Test getting non-existent template
        with pytest.raises(ValueError, match="Unknown template"):
            engine.get_template_config("non_existent")
    
    def test_register_section_generator(self, temp_templates_dir):
        """Test registering custom section generator."""
        engine = ReportEngine(templates_dir=temp_templates_dir)
        
        # Create mock section generator
        mock_generator = Mock(spec=ReportSection)
        mock_generator.get_section_name.return_value = "custom_section"
        
        engine.register_section_generator("custom_section", mock_generator)
        
        assert "custom_section" in engine.section_generators
        assert engine.section_generators["custom_section"] == mock_generator
    
    def test_register_template(self, temp_templates_dir):
        """Test registering custom template."""
        engine = ReportEngine(templates_dir=temp_templates_dir)
        
        custom_template = ReportTemplate(
            name="custom",
            template_path="custom.html",
            output_format="html",
            description="Custom template",
            variables={},
            sections=["executive_summary"]
        )
        
        engine.register_template(custom_template)
        
        assert "custom" in engine.default_templates
        assert engine.default_templates["custom"] == custom_template
    
    def test_list_available_templates(self, temp_templates_dir):
        """Test listing available templates."""
        engine = ReportEngine(templates_dir=temp_templates_dir)
        
        templates = engine.list_available_templates()
        
        assert "comprehensive" in templates
        assert "executive" in templates
        assert "technical" in templates
        assert len(templates) == 3
    
    def test_list_available_sections(self, temp_templates_dir):
        """Test listing available sections."""
        engine = ReportEngine(templates_dir=temp_templates_dir)
        
        sections = engine.list_available_sections()
        
        assert "executive_summary" in sections
        assert "findings" in sections
        assert "attack_paths" in sections
        assert "recommendations" in sections
        assert "technical_details" in sections
        assert len(sections) == 5
    
    def test_build_report_context(self, temp_templates_dir, sample_exercise_result):
        """Test building report context."""
        engine = ReportEngine(templates_dir=temp_templates_dir)
        template_config = engine.get_template_config("comprehensive")
        custom_variables = {"custom_key": "custom_value"}
        
        context = engine._build_report_context(
            sample_exercise_result, 
            template_config, 
            custom_variables
        )
        
        assert "exercise_result" in context
        assert "template_config" in context
        assert "generation_time" in context
        assert "localization" in context
        assert "strings" in context
        assert "custom_key" in context
        
        assert context["exercise_result"] == sample_exercise_result
        assert context["template_config"] == template_config
        assert context["localization"] == "zh_TW"
        assert context["custom_key"] == "custom_value"
    
    def test_get_chinese_strings(self, temp_templates_dir):
        """Test Chinese localization strings."""
        engine = ReportEngine(templates_dir=temp_templates_dir)
        
        strings = engine._get_chinese_strings()
        
        assert "report_title" in strings
        assert "executive_summary" in strings
        assert "security_findings" in strings
        assert "attack_paths" in strings
        assert "recommendations" in strings
        assert "technical_details" in strings
        
        # Check some specific translations
        assert strings["report_title"] == "紅隊演練安全評估報告"
        assert strings["executive_summary"] == "執行摘要"
        assert strings["critical"] == "極高"
    
    @patch('src.services.reporting.report_engine.ReportEngine._render_html_template')
    @patch('src.services.reporting.report_engine.ReportEngine._save_report')
    def test_generate_report_success(self, mock_save, mock_render, temp_templates_dir, sample_exercise_result):
        """Test successful report generation."""
        engine = ReportEngine(templates_dir=temp_templates_dir)
        
        mock_render.return_value = "<html>Test Report</html>"
        
        result = engine.generate_report(
            sample_exercise_result,
            template_name="comprehensive",
            custom_variables={"test": "value"},
            output_path="test_report.html"
        )
        
        assert "metadata" in result
        assert "context" in result
        assert "sections" in result
        assert "rendered_content" in result
        
        # Check metadata
        metadata = result["metadata"]
        assert metadata["template_name"] == "comprehensive"
        assert metadata["exercise_id"] == "test-exercise"
        assert metadata["target_name"] == "Test Organization"
        assert metadata["report_version"] == "1.0"
        
        # Check sections were generated
        sections = result["sections"]
        assert "executive_summary" in sections
        assert "findings" in sections
        assert "recommendations" in sections
        
        # Verify mocks were called
        mock_render.assert_called_once()
        mock_save.assert_called_once_with("<html>Test Report</html>", "test_report.html")
    
    def test_generate_report_without_output_path(self, temp_templates_dir, sample_exercise_result):
        """Test report generation without output path (no HTML rendering)."""
        engine = ReportEngine(templates_dir=temp_templates_dir)
        
        result = engine.generate_report(
            sample_exercise_result,
            template_name="executive"
        )
        
        assert "metadata" in result
        assert "context" in result
        assert "sections" in result
        assert "rendered_content" not in result
        
        # Should only have sections specified in executive template
        sections = result["sections"]
        assert "executive_summary" in sections
        assert "recommendations" in sections
        assert "findings" not in sections  # Not in executive template
    
    def test_generate_report_with_unknown_section(self, temp_templates_dir, sample_exercise_result):
        """Test report generation with unknown section in template."""
        engine = ReportEngine(templates_dir=temp_templates_dir)
        
        # Create template with unknown section
        custom_template = ReportTemplate(
            name="test_template",
            template_path="test.html",
            output_format="html",
            description="Test template",
            variables={},
            sections=["executive_summary", "unknown_section"]
        )
        engine.register_template(custom_template)
        
        with patch('src.services.reporting.report_engine.logger') as mock_logger:
            result = engine.generate_report(
                sample_exercise_result,
                template_name="test_template"
            )
            
            # Should log warning about unknown section
            mock_logger.warning.assert_called_with("Unknown section: unknown_section")
            
            # Should still generate report with known sections
            assert "sections" in result
            assert "executive_summary" in result["sections"]
            assert "unknown_section" not in result["sections"]
    
    def test_generate_fallback_html(self, temp_templates_dir, sample_exercise_result):
        """Test fallback HTML generation when template rendering fails."""
        engine = ReportEngine(templates_dir=temp_templates_dir)
        
        report_data = {
            "metadata": {
                "generated_at": "2024-01-01T00:00:00",
                "exercise_id": "test-exercise",
                "target_name": "Test Organization"
            }
        }
        
        html = engine._generate_fallback_html(report_data)
        
        assert "<!DOCTYPE html>" in html
        assert "安全評估報告" in html
        assert "test-exercise" in html
        assert "Test Organization" in html
        assert "2024-01-01T00:00:00" in html
    
    def test_save_report(self, temp_templates_dir):
        """Test saving report to file."""
        engine = ReportEngine(templates_dir=temp_templates_dir)
        
        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = Path(temp_dir) / "test_report.html"
            content = "<html><body>Test Report</body></html>"
            
            engine._save_report(content, str(output_path))
            
            assert output_path.exists()
            assert output_path.read_text(encoding='utf-8') == content
    
    def test_generate_report_error_handling(self, temp_templates_dir):
        """Test error handling in report generation."""
        engine = ReportEngine(templates_dir=temp_templates_dir)
        
        # Create invalid exercise result (missing required fields)
        invalid_result = Mock()
        invalid_result.exercise_id = None  # This should cause an error
        
        with pytest.raises(Exception):
            engine.generate_report(invalid_result)


class TestReportEngineIntegration:
    """Integration tests for the complete report engine."""
    
    @pytest.fixture
    def comprehensive_exercise_result(self):
        """Create comprehensive exercise result for integration testing."""
        target_config = TargetConfig(
            id="integration-target",
            name="Integration Test Organization",
            domain="integration-test.com",
            ip_ranges=["192.168.1.0/24", "10.0.0.0/16"],
            excluded_ips=["192.168.1.1", "10.0.0.1"],
            authorized_by="Integration Test User",
            authorization_document="integration_auth.pdf",
            test_scope=TestScope(),
            created_at=datetime.now() - timedelta(hours=2),
            updated_at=datetime.now()
        )
        
        # Create multiple findings of different severities
        findings = []
        severities = [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW, Severity.INFO]
        for i, severity in enumerate(severities):
            finding = SecurityFinding(
                id=f"finding-{i+1}",
                title=f"{severity.value.title()} Finding {i+1}",
                description=f"Description for {severity.value} finding",
                severity=severity,
                finding_type="vulnerability",
                cvss_score=9.0 - (i * 2),
                affected_assets=[f"server-{i+1}", f"workstation-{i+1}"],
                exploit_proof=f"exploit-{i+1}" if i < 3 else None,
                remediation=f"Remediation for finding {i+1}",
                references=[f"https://ref{i+1}.com"],
                module_source=f"module_{i+1}"
            )
            findings.append(finding)
        
        # Create attack paths
        attack_steps = [
            {
                "step_number": 1,
                "action": "Initial access via web application",
                "tool_used": "custom_exploit",
                "command": "exploit.py --target web-app",
                "expected_outcome": "Shell access",
                "actual_outcome": "Reverse shell obtained",
                "success": True,
                "timestamp": (datetime.now() - timedelta(minutes=20)).isoformat(),
                "duration": 45.0,
                "output": "Shell spawned successfully"
            },
            {
                "step_number": 2,
                "action": "Privilege escalation",
                "tool_used": "linpeas",
                "command": "./linpeas.sh",
                "expected_outcome": "Root access",
                "actual_outcome": "Root privileges obtained",
                "success": True,
                "timestamp": (datetime.now() - timedelta(minutes=15)).isoformat(),
                "duration": 120.0,
                "output": "Root shell acquired"
            }
        ]
        
        attack_paths = [
            AttackPath(
                id="path-1",
                name="Web Application to Root",
                description="Complete compromise via web application vulnerability",
                steps=attack_steps,
                success_probability=0.85,
                impact_level=Severity.CRITICAL,
                required_privileges="none",
                detection_difficulty="medium",
                mitre_tactics=["T1190", "T1068"],
                estimated_duration=300
            )
        ]
        
        # Create recommendations
        recommendations = []
        priorities = [Severity.CRITICAL, Severity.HIGH, Severity.MEDIUM, Severity.LOW]
        efforts = ["low", "medium", "high", "medium"]
        costs = ["low", "medium", "high", "medium"]
        
        for i, (priority, effort, cost) in enumerate(zip(priorities, efforts, costs)):
            rec = Recommendation(
                id=f"rec-{i+1}",
                title=f"Recommendation {i+1}",
                description=f"Description for recommendation {i+1}",
                priority=priority,
                effort_level=effort,
                cost_estimate=cost,
                implementation_steps=[f"Step {j+1}" for j in range(3)],
                related_findings=[f"finding-{i+1}"]
            )
            recommendations.append(rec)
        
        # Create execution timeline
        timeline = []
        modules = ["reconnaissance", "vulnerability_scan", "exploitation", "post_exploitation"]
        for i, module in enumerate(modules):
            for j in range(2):  # 2 steps per module
                step = ExecutionStep(
                    step_id=f"step-{i*2+j+1}",
                    module_name=module,
                    action=f"action_{j+1}",
                    target="integration-test.com",
                    status="success" if (i*2+j) % 3 != 2 else "failure",
                    timestamp=datetime.now() - timedelta(minutes=60-i*10-j*5),
                    duration=30.0 + (i*5) + (j*2),
                    result_summary=f"Details for {module} action {j+1}",
                    details={
                        "error": "Connection timeout" if (i*2+j) % 3 == 2 else None,
                        "output": f"Output from {module} action {j+1}" if (i*2+j) % 3 != 2 else None
                    }
                )
                timeline.append(step)
        
        return ExerciseResult(
            exercise_id="integration-exercise-001",
            target_config=target_config,
            execution_timeline=timeline,
            findings=findings,
            attack_paths=attack_paths,
            recommendations=recommendations,
            risk_score=7.8,
            status="completed",
            success_rate=0.75,  # 6 success, 2 failure out of 8 steps
            coverage_percentage=88.5,
            modules_executed=modules
        )
    
    def test_comprehensive_report_generation(self, comprehensive_exercise_result):
        """Test generating a comprehensive report with all sections."""
        with tempfile.TemporaryDirectory() as temp_dir:
            engine = ReportEngine(templates_dir=temp_dir)
            
            result = engine.generate_report(
                comprehensive_exercise_result,
                template_name="comprehensive",
                custom_variables={"organization": "Test Corp"}
            )
            
            # Verify all sections are present
            sections = result["sections"]
            assert "executive_summary" in sections
            assert "findings" in sections
            assert "attack_paths" in sections
            assert "recommendations" in sections
            assert "technical_details" in sections
            
            # Verify executive summary content
            exec_summary = sections["executive_summary"]
            assert exec_summary["key_metrics"]["total_findings"] == 5
            assert exec_summary["key_metrics"]["critical_high_findings"] == 2
            assert exec_summary["risk_level"] == "高風險"  # Risk score 7.8
            
            # Verify findings content
            findings_section = sections["findings"]
            assert findings_section["total_findings"] == 5
            assert len(findings_section["severity_distribution"]) == 5
            
            # Verify attack paths content
            paths_section = sections["attack_paths"]
            assert paths_section["total_paths"] == 1
            assert paths_section["high_probability_paths"] == 1
            
            # Verify recommendations content
            recs_section = sections["recommendations"]
            assert recs_section["total_recommendations"] == 4
            assert "implementation_timeline" in recs_section
            
            # Verify technical details content
            tech_section = sections["technical_details"]
            assert tech_section["total_execution_steps"] == 8
            assert tech_section["timeline_analysis"]["success_rate"] == 0.75
    
    def test_executive_report_generation(self, comprehensive_exercise_result):
        """Test generating an executive report with limited sections."""
        with tempfile.TemporaryDirectory() as temp_dir:
            engine = ReportEngine(templates_dir=temp_dir)
            
            result = engine.generate_report(
                comprehensive_exercise_result,
                template_name="executive"
            )
            
            # Verify only executive sections are present
            sections = result["sections"]
            assert "executive_summary" in sections
            assert "recommendations" in sections
            assert "findings" not in sections
            assert "attack_paths" not in sections
            assert "technical_details" not in sections
    
    def test_technical_report_generation(self, comprehensive_exercise_result):
        """Test generating a technical report with technical sections."""
        with tempfile.TemporaryDirectory() as temp_dir:
            engine = ReportEngine(templates_dir=temp_dir)
            
            result = engine.generate_report(
                comprehensive_exercise_result,
                template_name="technical"
            )
            
            # Verify only technical sections are present
            sections = result["sections"]
            assert "findings" in sections
            assert "attack_paths" in sections
            assert "technical_details" in sections
            assert "executive_summary" not in sections
            assert "recommendations" not in sections
    
    def test_report_data_consistency(self, comprehensive_exercise_result):
        """Test that report data is consistent across different templates."""
        with tempfile.TemporaryDirectory() as temp_dir:
            engine = ReportEngine(templates_dir=temp_dir)
            
            # Generate comprehensive report
            comp_result = engine.generate_report(
                comprehensive_exercise_result,
                template_name="comprehensive"
            )
            
            # Generate technical report
            tech_result = engine.generate_report(
                comprehensive_exercise_result,
                template_name="technical"
            )
            
            # Verify findings data is consistent
            comp_findings = comp_result["sections"]["findings"]
            tech_findings = tech_result["sections"]["findings"]
            
            assert comp_findings["total_findings"] == tech_findings["total_findings"]
            assert comp_findings["severity_distribution"] == tech_findings["severity_distribution"]
            
            # Verify technical details are consistent
            comp_tech = comp_result["sections"]["technical_details"]
            tech_tech = tech_result["sections"]["technical_details"]
            
            assert comp_tech["total_execution_steps"] == tech_tech["total_execution_steps"]
            assert comp_tech["timeline_analysis"] == tech_tech["timeline_analysis"]


if __name__ == "__main__":
    pytest.main([__file__])