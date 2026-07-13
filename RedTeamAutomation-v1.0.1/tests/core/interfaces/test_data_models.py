"""
Unit tests for data models and validation.
"""
import pytest
from datetime import datetime
from pydantic import ValidationError

from src.core.interfaces.data_models import (
    SecurityFinding,
    AttackPath,
    Recommendation,
    AssetInfo,
    ExecutionStep,
    TestScope,
    TargetConfig,
    ExerciseResult,
    Severity,
    FindingType,
    AuthorizationLevel,
    ExerciseStatus,
    NetworkValidator,
    SecurityValidator,
)


class TestNetworkValidator:
    """Test network validation functionality."""
    
    def setup_method(self):
        self.validator = NetworkValidator()
    
    def test_validate_ip_address_valid(self):
        """Test valid IP address validation."""
        assert self.validator.validate_ip_address("192.168.1.1")
        assert self.validator.validate_ip_address("10.0.0.1")
        assert self.validator.validate_ip_address("2001:db8::1")
    
    def test_validate_ip_address_invalid(self):
        """Test invalid IP address validation."""
        assert not self.validator.validate_ip_address("256.256.256.256")
        assert not self.validator.validate_ip_address("invalid")
        assert not self.validator.validate_ip_address("")
    
    def test_validate_ip_range_valid(self):
        """Test valid IP range validation."""
        assert self.validator.validate_ip_range("192.168.1.0/24")
        assert self.validator.validate_ip_range("10.0.0.0/8")
        assert self.validator.validate_ip_range("2001:db8::/32")
    
    def test_validate_ip_range_invalid(self):
        """Test invalid IP range validation."""
        assert not self.validator.validate_ip_range("192.168.1.0/33")
        assert not self.validator.validate_ip_range("invalid/24")
        assert not self.validator.validate_ip_range("")
    
    def test_validate_domain_valid(self):
        """Test valid domain validation."""
        assert self.validator.validate_domain("example.com")
        assert self.validator.validate_domain("sub.example.com")
        assert self.validator.validate_domain("test-domain.org")
    
    def test_validate_domain_invalid(self):
        """Test invalid domain validation."""
        assert not self.validator.validate_domain("invalid..domain")
        assert not self.validator.validate_domain("-invalid.com")
        assert not self.validator.validate_domain("")


class TestSecurityValidator:
    """Test security validation functionality."""
    
    def setup_method(self):
        self.validator = SecurityValidator()
    
    def test_validate_cvss_score_valid(self):
        """Test valid CVSS score validation."""
        assert self.validator.validate_cvss_score(0.0)
        assert self.validator.validate_cvss_score(5.5)
        assert self.validator.validate_cvss_score(10.0)
    
    def test_validate_cvss_score_invalid(self):
        """Test invalid CVSS score validation."""
        assert not self.validator.validate_cvss_score(-1.0)
        assert not self.validator.validate_cvss_score(10.1)
        assert not self.validator.validate_cvss_score(100.0)
    
    def test_validate_severity_valid(self):
        """Test valid severity validation."""
        assert self.validator.validate_severity("critical")
        assert self.validator.validate_severity("high")
        assert self.validator.validate_severity("medium")
        assert self.validator.validate_severity("low")
        assert self.validator.validate_severity("info")
    
    def test_validate_severity_invalid(self):
        """Test invalid severity validation."""
        assert not self.validator.validate_severity("invalid")
        assert not self.validator.validate_severity("")
        assert not self.validator.validate_severity("CRITICAL")


class TestSecurityFinding:
    """Test SecurityFinding model."""
    
    def test_create_valid_finding(self):
        """Test creating a valid security finding."""
        finding = SecurityFinding(
            id="finding-001",
            title="SQL Injection Vulnerability",
            description="SQL injection found in login form",
            severity=Severity.HIGH,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=8.5,
            affected_assets=["192.168.1.100"],
            remediation="Use parameterized queries",
            references=["https://owasp.org/www-community/attacks/SQL_Injection"],
            module_source="vulnerability_scanner"
        )
        
        assert finding.id == "finding-001"
        assert finding.severity == Severity.HIGH
        assert finding.cvss_score == 8.5
        assert len(finding.affected_assets) == 1
    
    def test_invalid_cvss_score(self):
        """Test invalid CVSS score raises validation error."""
        with pytest.raises(ValidationError):
            SecurityFinding(
                id="finding-001",
                title="Test Finding",
                description="Test description",
                severity=Severity.HIGH,
                finding_type=FindingType.VULNERABILITY,
                cvss_score=15.0,  # Invalid score
                affected_assets=["192.168.1.100"],
                remediation="Test remediation",
                module_source="test_module"
            )
    
    def test_empty_affected_assets(self):
        """Test empty affected assets raises validation error."""
        with pytest.raises(ValidationError):
            SecurityFinding(
                id="finding-001",
                title="Test Finding",
                description="Test description",
                severity=Severity.HIGH,
                finding_type=FindingType.VULNERABILITY,
                affected_assets=[],  # Empty list
                remediation="Test remediation",
                module_source="test_module"
            )


class TestAttackPath:
    """Test AttackPath model."""
    
    def test_create_valid_attack_path(self):
        """Test creating a valid attack path."""
        steps = [
            {"action": "reconnaissance", "target": "192.168.1.0/24"},
            {"action": "exploit", "target": "192.168.1.100"}
        ]
        
        path = AttackPath(
            id="path-001",
            name="Web Application Attack",
            description="Attack path through web application",
            steps=steps,
            success_probability=0.8,
            impact_level=Severity.HIGH,
            required_privileges="user",
            detection_difficulty="medium"
        )
        
        assert path.id == "path-001"
        assert path.success_probability == 0.8
        assert len(path.steps) == 2
    
    def test_invalid_success_probability(self):
        """Test invalid success probability raises validation error."""
        with pytest.raises(ValidationError):
            AttackPath(
                id="path-001",
                name="Test Path",
                description="Test description",
                steps=[{"action": "test"}],
                success_probability=1.5,  # Invalid probability
                impact_level=Severity.HIGH,
                required_privileges="user",
                detection_difficulty="medium"
            )
    
    def test_empty_steps(self):
        """Test empty steps raises validation error."""
        with pytest.raises(ValidationError):
            AttackPath(
                id="path-001",
                name="Test Path",
                description="Test description",
                steps=[],  # Empty steps
                success_probability=0.8,
                impact_level=Severity.HIGH,
                required_privileges="user",
                detection_difficulty="medium"
            )


class TestAssetInfo:
    """Test AssetInfo model."""
    
    def test_create_valid_asset(self):
        """Test creating a valid asset info."""
        asset = AssetInfo(
            ip_address="192.168.1.100",
            hostname="web-server",
            operating_system="Ubuntu 20.04",
            open_ports=[22, 80, 443],
            services=[{"port": 80, "service": "http"}],
            vulnerabilities=["CVE-2021-1234"],
            discovery_method="nmap_scan"
        )
        
        assert asset.ip_address == "192.168.1.100"
        assert asset.hostname == "web-server"
        assert 80 in asset.open_ports
    
    def test_invalid_ip_address(self):
        """Test invalid IP address raises validation error."""
        with pytest.raises(ValidationError):
            AssetInfo(
                ip_address="invalid_ip",
                discovery_method="test"
            )
    
    def test_invalid_port_number(self):
        """Test invalid port number raises validation error."""
        with pytest.raises(ValidationError):
            AssetInfo(
                ip_address="192.168.1.100",
                open_ports=[70000],  # Invalid port
                discovery_method="test"
            )


class TestTestScope:
    """Test TestScope model."""
    
    def test_create_valid_scope(self):
        """Test creating a valid test scope."""
        scope = TestScope(
            included_networks=["192.168.1.0/24"],
            excluded_networks=["192.168.1.1/32"],
            included_domains=["example.com"],
            excluded_domains=["admin.example.com"],
            allowed_ports=[80, 443],
            forbidden_operations=["destructive_test"]
        )
        
        assert "192.168.1.0/24" in scope.included_networks
        assert "example.com" in scope.included_domains
        assert 80 in scope.allowed_ports
    
    def test_invalid_network_range(self):
        """Test invalid network range raises validation error."""
        with pytest.raises(ValidationError):
            TestScope(
                included_networks=["invalid_network"]
            )
    
    def test_invalid_domain(self):
        """Test invalid domain raises validation error."""
        with pytest.raises(ValidationError):
            TestScope(
                included_domains=["invalid..domain"]
            )
    
    def test_is_target_in_scope_ip(self):
        """Test IP address scope checking."""
        scope = TestScope(
            included_networks=["192.168.1.0/24"],
            excluded_networks=["192.168.1.1/32"]
        )
        
        assert scope.is_target_in_scope("192.168.1.100")
        assert not scope.is_target_in_scope("192.168.1.1")  # Excluded
        assert not scope.is_target_in_scope("10.0.0.1")  # Not included
    
    def test_is_target_in_scope_domain(self):
        """Test domain scope checking."""
        scope = TestScope(
            included_domains=["example.com"],
            excluded_domains=["admin.example.com"]
        )
        
        assert scope.is_target_in_scope("test.example.com")
        assert not scope.is_target_in_scope("admin.example.com")  # Excluded
        assert not scope.is_target_in_scope("other.com")  # Not included
    
    def test_is_operation_allowed(self):
        """Test operation permission checking."""
        scope = TestScope(
            forbidden_operations=["destructive_test", "data_deletion"]
        )
        
        assert scope.is_operation_allowed("port_scan")
        assert not scope.is_operation_allowed("destructive_test")
        assert not scope.is_operation_allowed("data_deletion")


class TestExecutionStep:
    """Test ExecutionStep model."""
    
    def test_create_valid_execution_step(self):
        """Test creating a valid execution step."""
        step = ExecutionStep(
            step_id="step-001",
            module_name="reconnaissance",
            action="port_scan",
            target="192.168.1.100",
            duration=30.5,
            status="success",
            result_summary="Found 3 open ports",
            details={"ports": [22, 80, 443]}
        )
        
        assert step.step_id == "step-001"
        assert step.duration == 30.5
        assert step.status == "success"
    
    def test_invalid_status(self):
        """Test invalid status raises validation error."""
        with pytest.raises(ValidationError):
            ExecutionStep(
                step_id="step-001",
                module_name="test",
                action="test",
                target="test",
                duration=1.0,
                status="invalid_status",  # Invalid status
                result_summary="test"
            )
    
    def test_negative_duration(self):
        """Test negative duration raises validation error."""
        with pytest.raises(ValidationError):
            ExecutionStep(
                step_id="step-001",
                module_name="test",
                action="test",
                target="test",
                duration=-1.0,  # Negative duration
                status="success",
                result_summary="test"
            )


class TestRecommendation:
    """Test Recommendation model."""
    
    def test_create_valid_recommendation(self):
        """Test creating a valid recommendation."""
        rec = Recommendation(
            id="rec-001",
            title="Update Software",
            description="Update all software to latest versions",
            priority=Severity.HIGH,
            effort_level="medium",
            cost_estimate="low",
            implementation_steps=["Identify outdated software", "Plan update schedule"],
            related_findings=["finding-001"],
            compliance_frameworks=["ISO27001"]
        )
        
        assert rec.id == "rec-001"
        assert rec.priority == Severity.HIGH
        assert len(rec.implementation_steps) == 2
    
    def test_invalid_effort_level(self):
        """Test invalid effort level raises validation error."""
        with pytest.raises(ValidationError):
            Recommendation(
                id="rec-001",
                title="Test",
                description="Test",
                priority=Severity.HIGH,
                effort_level="invalid",  # Invalid effort level
                cost_estimate="low",
                implementation_steps=["step1"]
            )
    
    def test_empty_implementation_steps(self):
        """Test empty implementation steps raises validation error."""
        with pytest.raises(ValidationError):
            Recommendation(
                id="rec-001",
                title="Test",
                description="Test",
                priority=Severity.HIGH,
                effort_level="low",
                cost_estimate="low",
                implementation_steps=[]  # Empty steps
            )


class TestTargetConfig:
    """Test TargetConfig model."""
    
    def test_create_valid_target_config(self):
        """Test creating a valid target configuration."""
        config = TargetConfig(
            id="target-001",
            name="Test Company",
            domain="example.com",
            ip_ranges=["192.168.1.0/24", "10.0.0.100"],
            excluded_ips=["192.168.1.1"],
            authorized_by="John Doe",
            authorization_document="/path/to/auth.pdf",
            contact_email="admin@example.com"
        )
        
        assert config.id == "target-001"
        assert config.domain == "example.com"
        assert len(config.ip_ranges) == 2
        assert config.contact_email == "admin@example.com"
    
    def test_invalid_domain(self):
        """Test invalid domain raises validation error."""
        with pytest.raises(ValidationError):
            TargetConfig(
                id="target-001",
                name="Test",
                domain="invalid..domain",  # Invalid domain
                authorized_by="John Doe",
                authorization_document="/path/to/auth.pdf"
            )
    
    def test_invalid_ip_range(self):
        """Test invalid IP range raises validation error."""
        with pytest.raises(ValidationError):
            TargetConfig(
                id="target-001",
                name="Test",
                domain="example.com",
                ip_ranges=["invalid_ip"],  # Invalid IP
                authorized_by="John Doe",
                authorization_document="/path/to/auth.pdf"
            )
    
    def test_invalid_email(self):
        """Test invalid email raises validation error."""
        with pytest.raises(ValidationError):
            TargetConfig(
                id="target-001",
                name="Test",
                domain="example.com",
                authorized_by="John Doe",
                authorization_document="/path/to/auth.pdf",
                contact_email="invalid_email"  # Invalid email
            )
    
    def test_is_ip_in_scope(self):
        """Test IP scope checking."""
        config = TargetConfig(
            id="target-001",
            name="Test",
            domain="example.com",
            ip_ranges=["192.168.1.0/24"],
            excluded_ips=["192.168.1.1"],
            authorized_by="John Doe",
            authorization_document="/path/to/auth.pdf"
        )
        
        assert config.is_ip_in_scope("192.168.1.100")  # In range
        assert not config.is_ip_in_scope("192.168.1.1")  # Excluded
        assert not config.is_ip_in_scope("10.0.0.1")  # Not in range
    
    def test_validate_authorization_basic(self):
        """Test basic authorization validation."""
        config = TargetConfig(
            id="target-001",
            name="Test",
            domain="example.com",
            authorized_by="John Doe",
            authorization_document="/path/to/auth.pdf"
        )
        
        assert config.validate_authorization()
    
    def test_validate_authorization_full_level(self):
        """Test full authorization level validation."""
        # Without emergency contact (should fail)
        config = TargetConfig(
            id="target-001",
            name="Test",
            domain="example.com",
            authorized_by="John Doe",
            authorization_document="/path/to/auth.pdf",
            authorization_level="full"
        )
        
        assert not config.validate_authorization()
        
        # With emergency contact (should pass)
        config.emergency_contact = "Emergency Team"
        assert config.validate_authorization()
    
    def test_get_authorization_summary(self):
        """Test authorization summary generation."""
        config = TargetConfig(
            id="target-001",
            name="Test Company",
            domain="example.com",
            ip_ranges=["192.168.1.0/24"],
            excluded_ips=["192.168.1.1"],
            authorized_by="John Doe",
            authorization_document="/path/to/auth.pdf",
            contact_email="admin@example.com"
        )
        
        summary = config.get_authorization_summary()
        
        assert summary["authorized_by"] == "John Doe"
        assert summary["authorization_document"] == "/path/to/auth.pdf"
        assert summary["contact_email"] == "admin@example.com"
        assert summary["scope_summary"]["domain"] == "example.com"
        assert summary["scope_summary"]["ip_ranges_count"] == 1
        assert summary["scope_summary"]["excluded_ips_count"] == 1


class TestExerciseResult:
    """Test ExerciseResult model."""
    
    def setup_method(self):
        """Set up test data."""
        self.target_config = TargetConfig(
            id="target-001",
            name="Test Company",
            domain="example.com",
            authorized_by="John Doe",
            authorization_document="/path/to/auth.pdf"
        )
        
        self.finding = SecurityFinding(
            id="finding-001",
            title="SQL Injection",
            description="SQL injection in login form",
            severity=Severity.HIGH,
            finding_type=FindingType.VULNERABILITY,
            cvss_score=8.5,
            affected_assets=["192.168.1.100"],
            remediation="Use parameterized queries",
            module_source="vulnerability_scanner"
        )
        
        self.execution_step = ExecutionStep(
            step_id="step-001",
            module_name="reconnaissance",
            action="port_scan",
            target="192.168.1.100",
            duration=30.0,
            status="success",
            result_summary="Found 3 open ports"
        )
    
    def test_create_valid_exercise_result(self):
        """Test creating a valid exercise result."""
        result = ExerciseResult(
            exercise_id="exercise-001",
            target_config=self.target_config,
            status=ExerciseStatus.COMPLETED,
            risk_score=7.5
        )
        
        assert result.exercise_id == "exercise-001"
        assert result.status == ExerciseStatus.COMPLETED
        assert result.risk_score == 7.5
    
    def test_calculate_risk_score(self):
        """Test risk score calculation."""
        result = ExerciseResult(
            exercise_id="exercise-001",
            target_config=self.target_config,
            findings=[self.finding]
        )
        
        calculated_score = result.calculate_risk_score()
        assert 0.0 <= calculated_score <= 10.0
        assert calculated_score > 0  # Should be > 0 with high severity finding
    
    def test_calculate_success_rate(self):
        """Test success rate calculation."""
        success_step = ExecutionStep(
            step_id="step-001",
            module_name="test",
            action="test",
            target="test",
            duration=1.0,
            status="success",
            result_summary="test"
        )
        
        failure_step = ExecutionStep(
            step_id="step-002",
            module_name="test",
            action="test",
            target="test",
            duration=1.0,
            status="failure",
            result_summary="test"
        )
        
        result = ExerciseResult(
            exercise_id="exercise-001",
            target_config=self.target_config,
            execution_timeline=[success_step, failure_step]
        )
        
        success_rate = result.calculate_success_rate()
        assert success_rate == 0.5  # 1 success out of 2 steps
    
    def test_get_findings_by_severity(self):
        """Test grouping findings by severity."""
        critical_finding = SecurityFinding(
            id="finding-002",
            title="Critical Issue",
            description="Critical security issue",
            severity=Severity.CRITICAL,
            finding_type=FindingType.VULNERABILITY,
            affected_assets=["192.168.1.100"],
            remediation="Fix immediately",
            module_source="test"
        )
        
        result = ExerciseResult(
            exercise_id="exercise-001",
            target_config=self.target_config,
            findings=[self.finding, critical_finding]
        )
        
        grouped = result.get_findings_by_severity()
        assert len(grouped[Severity.HIGH]) == 1
        assert len(grouped[Severity.CRITICAL]) == 1
        assert len(grouped[Severity.MEDIUM]) == 0
    
    def test_get_attack_surface_summary(self):
        """Test attack surface summary generation."""
        result = ExerciseResult(
            exercise_id="exercise-001",
            target_config=self.target_config,
            findings=[self.finding]
        )
        
        summary = result.get_attack_surface_summary()
        assert summary["total_assets"] == 1
        assert "192.168.1.100" in summary["affected_assets"]
        assert summary["total_findings"] == 1
        assert summary["high_findings"] == 1
    
    def test_generate_executive_summary(self):
        """Test executive summary generation."""
        result = ExerciseResult(
            exercise_id="exercise-001",
            target_config=self.target_config,
            findings=[self.finding],
            status=ExerciseStatus.COMPLETED,
            duration_seconds=3600.0,
            modules_executed=["reconnaissance", "vulnerability_scan"]
        )
        
        summary = result.generate_executive_summary()
        assert summary["exercise_id"] == "exercise-001"
        assert summary["target_name"] == "Test Company"
        assert summary["status"] == "completed"
        assert summary["duration_hours"] == 1.0
        assert summary["findings_summary"]["total"] == 1
        assert summary["findings_summary"]["high"] == 1
        assert len(summary["modules_executed"]) == 2
    
    def test_serialization_deserialization(self):
        """Test to_dict and from_dict methods."""
        result = ExerciseResult(
            exercise_id="exercise-001",
            target_config=self.target_config,
            findings=[self.finding],
            execution_timeline=[self.execution_step],
            status=ExerciseStatus.COMPLETED,
            start_time=datetime(2023, 1, 1, 10, 0, 0),
            end_time=datetime(2023, 1, 1, 11, 0, 0),
            duration_seconds=3600.0
        )
        
        # Test serialization
        data_dict = result.to_dict()
        assert data_dict["exercise_id"] == "exercise-001"
        assert data_dict["status"] == "completed"
        assert len(data_dict["findings"]) == 1
        
        # Test deserialization
        restored_result = ExerciseResult.from_dict(data_dict)
        assert restored_result.exercise_id == result.exercise_id
        assert restored_result.status == result.status
        assert len(restored_result.findings) == len(result.findings)
        assert restored_result.start_time == result.start_time
    
    def test_invalid_timeline_order(self):
        """Test validation of timeline chronological order."""
        step1 = ExecutionStep(
            step_id="step-001",
            module_name="test",
            action="test",
            target="test",
            timestamp=datetime(2023, 1, 1, 11, 0, 0),  # Later time
            duration=1.0,
            status="success",
            result_summary="test"
        )
        
        step2 = ExecutionStep(
            step_id="step-002",
            module_name="test",
            action="test",
            target="test",
            timestamp=datetime(2023, 1, 1, 10, 0, 0),  # Earlier time
            duration=1.0,
            status="success",
            result_summary="test"
        )
        
        with pytest.raises(ValidationError):
            ExerciseResult(
                exercise_id="exercise-001",
                target_config=self.target_config,
                execution_timeline=[step1, step2]  # Wrong order
            )
    
    def test_invalid_end_time(self):
        """Test validation of end time after start time."""
        with pytest.raises(ValidationError):
            ExerciseResult(
                exercise_id="exercise-001",
                target_config=self.target_config,
                start_time=datetime(2023, 1, 1, 11, 0, 0),
                end_time=datetime(2023, 1, 1, 10, 0, 0)  # Before start time
            )