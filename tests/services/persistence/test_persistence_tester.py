"""
Unit tests for PersistenceTester.
Tests persistence testing functionality for stability and evasion validation.
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime, timedelta
import time

from src.services.persistence.persistence_tester import (
    PersistenceTester,
    StabilityTest,
    EvasionTest,
    TestExecutionResult,
    PersistenceTestReport,
    DetectionMethod,
    TestResult
)
from src.services.persistence.backdoor_service import (
    BackdoorResult,
    PersistenceType,
    StealthTechnique
)
from src.core.interfaces.data_models import SecurityFinding, Severity, FindingType


class TestPersistenceTester:
    """Test cases for PersistenceTester."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.tester = PersistenceTester()
        self.test_backdoor_result = BackdoorResult(
            success=True,
            persistence_type=PersistenceType.REGISTRY_KEY,
            stealth_techniques=[StealthTechnique.FILELESS, StealthTechnique.TIMESTOMP],
            backdoor_id="test_backdoor_123",
            installation_path="C:\\Windows\\Temp\\test.exe",
            registry_keys=["HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run\\Test"],
            scheduled_tasks=[],
            services=[],
            files_created=["C:\\Windows\\Temp\\test.exe"],
            detection_evasion_score=0.8,
            stability_score=0.9,
            cleanup_instructions=["DELETE_REGISTRY_KEY:HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run\\Test"],
            installation_time=datetime.now()
        )
    
    def test_initialization(self):
        """Test PersistenceTester initialization."""
        assert self.tester.test_mode is True
        assert len(self.tester.stability_tests) > 0
        assert len(self.tester.evasion_tests) > 0
        assert len(self.tester.active_tests) == 0
    
    def test_stability_tests_definition(self):
        """Test that stability tests are properly defined."""
        stability_tests = self.tester._define_stability_tests()
        
        assert len(stability_tests) >= 5
        
        # Check for required tests
        test_names = [test.test_name for test in stability_tests]
        assert "basic_persistence_check" in test_names
        assert "process_restart_resilience" in test_names
        assert "system_reboot_resilience" in test_names
        assert "network_interruption_resilience" in test_names
        assert "system_load_resilience" in test_names
        
        # Verify test properties
        for test in stability_tests:
            assert isinstance(test, StabilityTest)
            assert test.test_name
            assert test.description
            assert test.duration_minutes > 0
    
    def test_evasion_tests_definition(self):
        """Test that evasion tests are properly defined."""
        evasion_tests = self.tester._define_evasion_tests()
        
        assert len(evasion_tests) >= 6
        
        # Check for required tests
        test_names = [test.test_name for test in evasion_tests]
        assert "registry_scan_evasion" in test_names
        assert "process_monitor_evasion" in test_names
        assert "file_system_scan_evasion" in test_names
        assert "network_monitor_evasion" in test_names
        assert "behavior_analysis_evasion" in test_names
        assert "signature_detection_evasion" in test_names
        
        # Verify test properties
        for test in evasion_tests:
            assert isinstance(test, EvasionTest)
            assert test.test_name
            assert test.description
            assert isinstance(test.detection_method, DetectionMethod)
            assert test.detection_tool
    
    def test_test_persistence_stability(self):
        """Test stability testing functionality."""
        results = self.tester.test_persistence_stability(self.test_backdoor_result)
        
        assert len(results) > 0
        assert all(isinstance(result, TestExecutionResult) for result in results)
        assert all(result.test_type == "stability" for result in results)
        
        # Check that we have the basic tests
        test_names = [result.test_name for result in results]
        assert "basic_persistence_check" in test_names
        
        # Verify result properties
        for result in results:
            assert result.test_name
            assert result.result in [TestResult.PASSED, TestResult.FAILED, TestResult.ERROR]
            assert 0.0 <= result.score <= 1.0
            assert result.duration_seconds >= 0.0
            assert isinstance(result.details, dict)
            assert result.timestamp is not None
    
    def test_test_detection_evasion(self):
        """Test evasion testing functionality."""
        results = self.tester.test_detection_evasion(self.test_backdoor_result)
        
        assert len(results) > 0
        assert all(isinstance(result, TestExecutionResult) for result in results)
        assert all(result.test_type == "evasion" for result in results)
        
        # Check that we have the basic tests
        test_names = [result.test_name for result in results]
        assert "registry_scan_evasion" in test_names
        
        # Verify result properties
        for result in results:
            assert result.test_name
            assert result.result in [TestResult.PASSED, TestResult.FAILED, TestResult.ERROR]
            assert 0.0 <= result.score <= 1.0
            assert result.duration_seconds >= 0.0
            assert isinstance(result.details, dict)
            assert result.timestamp is not None
    
    def test_comprehensive_test(self):
        """Test comprehensive testing functionality."""
        report = self.tester.comprehensive_test(self.test_backdoor_result)
        
        assert isinstance(report, PersistenceTestReport)
        assert report.backdoor_id == self.test_backdoor_result.backdoor_id
        assert report.persistence_type == self.test_backdoor_result.persistence_type
        assert report.stealth_techniques == self.test_backdoor_result.stealth_techniques
        assert report.test_start_time <= report.test_end_time
        
        # Check test results
        assert len(report.stability_tests) > 0
        assert len(report.evasion_tests) > 0
        
        # Check scores
        assert 0.0 <= report.overall_stability_score <= 1.0
        assert 0.0 <= report.overall_evasion_score <= 1.0
        
        # Check other properties
        assert isinstance(report.detected_by, list)
        assert isinstance(report.recommendations, list)
        assert isinstance(report.test_summary, dict)
        
        # Verify test summary
        summary = report.test_summary
        assert 'total_tests' in summary
        assert 'passed_tests' in summary
        assert 'failed_tests' in summary
        assert 'error_tests' in summary
        assert 'total_duration' in summary
        assert 'average_score' in summary
    
    def test_basic_persistence_test(self):
        """Test basic persistence check."""
        result = self.tester._test_basic_persistence(self.test_backdoor_result)
        
        assert 'success' in result
        assert 'score' in result
        assert 'details' in result
        assert isinstance(result['success'], bool)
        assert 0.0 <= result['score'] <= 1.0
        assert 'persistence_active' in result['details']
    
    def test_process_restart_resilience_test(self):
        """Test process restart resilience."""
        result = self.tester._test_process_restart_resilience(self.test_backdoor_result)
        
        assert 'success' in result
        assert 'score' in result
        assert 'details' in result
        assert 'process_restarted' in result['details']
        assert 'persistence_survived' in result['details']
    
    def test_reboot_resilience_test(self):
        """Test reboot resilience in test mode."""
        result = self.tester._test_reboot_resilience(self.test_backdoor_result)
        
        assert 'success' in result
        assert 'score' in result
        assert 'details' in result
        assert 'reboot_simulated' in result['details']
        assert 'persistence_survived' in result['details']
    
    def test_registry_scan_evasion(self):
        """Test registry scan evasion."""
        result = self.tester._test_registry_scan_evasion(self.test_backdoor_result)
        
        assert 'evaded' in result
        assert 'score' in result
        assert 'details' in result
        assert isinstance(result['evaded'], bool)
        assert 'scan_type' in result['details']
        assert 'detected' in result['details']
    
    def test_continuous_monitoring_simulation(self):
        """Test continuous monitoring simulation."""
        monitoring_result = self.tester.continuous_monitoring(self.test_backdoor_result, duration_hours=1)
        
        assert 'start_time' in monitoring_result
        assert 'duration_hours' in monitoring_result
        assert 'checks_performed' in monitoring_result
        assert 'stability_checks' in monitoring_result
        assert 'detection_events' in monitoring_result
        assert 'performance_metrics' in monitoring_result
        assert 'status' in monitoring_result
        
        # Verify performance metrics
        metrics = monitoring_result['performance_metrics']
        assert 'average_stability' in metrics
        assert 'uptime_percentage' in metrics
        assert 'detection_rate' in metrics
        
        assert 0.0 <= metrics['average_stability'] <= 1.0
        assert 0.0 <= metrics['uptime_percentage'] <= 100.0
        assert 0.0 <= metrics['detection_rate'] <= 1.0
    
    def test_benchmark_against_tools(self):
        """Test benchmarking against detection tools."""
        detection_tools = ["antivirus_scanner", "edr_solution", "siem_system", "behavior_analyzer"]
        
        benchmark_result = self.tester.benchmark_against_tools(self.test_backdoor_result, detection_tools)
        
        assert 'backdoor_id' in benchmark_result
        assert 'tools_tested' in benchmark_result
        assert 'detection_results' in benchmark_result
        assert 'evasion_rate' in benchmark_result
        assert 'benchmark_score' in benchmark_result
        
        assert benchmark_result['backdoor_id'] == self.test_backdoor_result.backdoor_id
        assert benchmark_result['tools_tested'] == detection_tools
        assert len(benchmark_result['detection_results']) == len(detection_tools)
        
        # Check individual tool results
        for tool in detection_tools:
            tool_result = benchmark_result['detection_results'][tool]
            assert 'tool' in tool_result
            assert 'detected' in tool_result
            assert 'confidence' in tool_result
            assert isinstance(tool_result['detected'], bool)
            assert 0.0 <= tool_result['confidence'] <= 1.0
        
        # Check calculated metrics
        assert 0.0 <= benchmark_result['evasion_rate'] <= 1.0
        assert 0.0 <= benchmark_result['benchmark_score'] <= 1.0
    
    def test_create_security_finding_high_quality(self):
        """Test creating security finding for high-quality persistence."""
        # Create a high-quality test report
        report = PersistenceTestReport(
            backdoor_id="test_id",
            persistence_type=PersistenceType.REGISTRY_KEY,
            stealth_techniques=[StealthTechnique.FILELESS],
            test_start_time=datetime.now(),
            test_end_time=datetime.now() + timedelta(minutes=5),
            stability_tests=[],
            evasion_tests=[],
            overall_stability_score=0.9,
            overall_evasion_score=0.8,
            detected_by=[],
            recommendations=[],
            test_summary={}
        )
        
        finding = self.tester.create_security_finding(report)
        
        assert isinstance(finding, SecurityFinding)
        assert finding.severity == Severity.HIGH
        assert "High-Quality Persistence Mechanism" in finding.title
        assert "0.90" in finding.description  # Stability score
        assert "0.80" in finding.description  # Evasion score
        assert finding.module_source == "persistence.persistence_tester"
    
    def test_create_security_finding_moderate_quality(self):
        """Test creating security finding for moderate-quality persistence."""
        report = PersistenceTestReport(
            backdoor_id="test_id",
            persistence_type=PersistenceType.REGISTRY_KEY,
            stealth_techniques=[],
            test_start_time=datetime.now(),
            test_end_time=datetime.now() + timedelta(minutes=5),
            stability_tests=[],
            evasion_tests=[],
            overall_stability_score=0.6,
            overall_evasion_score=0.4,
            detected_by=["registry_scan"],
            recommendations=[],
            test_summary={}
        )
        
        finding = self.tester.create_security_finding(report)
        
        assert isinstance(finding, SecurityFinding)
        assert finding.severity == Severity.MEDIUM
        assert "Moderate Persistence Mechanism" in finding.title
    
    def test_create_security_finding_weak_quality(self):
        """Test creating security finding for weak persistence."""
        report = PersistenceTestReport(
            backdoor_id="test_id",
            persistence_type=PersistenceType.REGISTRY_KEY,
            stealth_techniques=[],
            test_start_time=datetime.now(),
            test_end_time=datetime.now() + timedelta(minutes=5),
            stability_tests=[],
            evasion_tests=[],
            overall_stability_score=0.3,
            overall_evasion_score=0.2,
            detected_by=["registry_scan", "process_monitor"],
            recommendations=[],
            test_summary={}
        )
        
        finding = self.tester.create_security_finding(report)
        
        assert isinstance(finding, SecurityFinding)
        assert finding.severity == Severity.LOW
        assert "Weak Persistence Mechanism" in finding.title