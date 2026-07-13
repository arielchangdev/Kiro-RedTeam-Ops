"""
Unit tests for auto-repair system
自動修復系統的單元測試
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from datetime import datetime, timedelta

from src.core.monitoring.auto_repair_system import (
    AutoRepairSystem, RepairExecutor, SafetyChecker,
    ContainerRestartStrategy, ServiceRestartStrategy, ConfigReloadStrategy,
    ResourceCleanupStrategy, NetworkResetStrategy, DatabaseRecoveryStrategy,
    PrometheusRecoveryStrategy, APIServiceRecoveryStrategy,
    RepairActionType, RepairStatus, RepairAction, RepairResult, RepairPlan
)
from src.core.monitoring.runtime_error_monitor import (
    ServiceAnomalyDetection, ErrorClassification, ErrorSeverityLevel,
    ContainerStatus, ServiceHealthStatus
)
from src.core.error_handling.error_types import ErrorCategory


@pytest.fixture
def mock_docker_client():
    """Mock Docker client"""
    mock_client = Mock()
    mock_container = Mock()
    mock_container.status = "running"
    mock_container.restart = Mock()
    mock_container.reload = Mock()
    mock_container.id = "test_container_id"
    mock_container.image.tags = ["test:latest"]
    mock_container.attrs = {
        'State': {
            'Health': {'Status': 'healthy'}
        }
    }
    
    mock_client.containers.get.return_value = mock_container
    return mock_client


@pytest.fixture
def sample_anomaly():
    """Sample service anomaly for testing"""
    return ServiceAnomalyDetection(
        service_name="redteam-api",
        anomaly_type="service_unreachable",
        severity=ErrorSeverityLevel.HIGH,
        description="API service is not responding",
        detected_at=datetime.now(),
        metrics={"response_time": 5000, "error_rate": 0.8},
        threshold_exceeded={"response_time": 1000},
        recommendations=["Restart service", "Check logs"]
    )


@pytest.fixture
def sample_classification():
    """Sample error classification for testing"""
    return ErrorClassification(
        error_id="test_error_001",
        category=ErrorCategory.SYSTEM,
        severity=ErrorSeverityLevel.HIGH,
        error_type="api_error",
        description="API service failure",
        affected_services=["redteam-api"],
        root_cause="High memory usage",
        impact_assessment="Service unavailable",
        recovery_suggestions=["Restart service", "Clear cache"]
    )


class TestRepairStrategies:
    """測試修復策略"""
    
    def test_container_restart_strategy_can_handle(self):
        """測試容器?��?策略?�斷?�輯"""
        strategy = ContainerRestartStrategy()
        
        anomaly = ServiceAnomalyDetection(
            service_name="test-service",
            anomaly_type="container_not_running",
            severity=ErrorSeverityLevel.HIGH,
            description="Container is not running",
            detected_at=datetime.now()
        )
        
        classification = ErrorClassification(
            error_id="test_001",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverityLevel.HIGH,
            error_type="container_error",
            description="Container failure"
        )
        
        assert strategy.can_handle(anomaly, classification)
    
    @pytest.mark.asyncio
    async def test_container_restart_strategy_create_plan(self):
        """測試容器?��?策略?�建修復計�?"""
        strategy = ContainerRestartStrategy()
        
        anomaly = ServiceAnomalyDetection(
            service_name="test-service",
            anomaly_type="container_not_running",
            severity=ErrorSeverityLevel.HIGH,
            description="Container is not running",
            detected_at=datetime.now()
        )
        
        classification = ErrorClassification(
            error_id="test_001",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverityLevel.HIGH,
            error_type="container_error",
            description="Container failure"
        )
        
        plan = await strategy.create_repair_plan(anomaly, classification)
        
        assert plan is not None
        assert len(plan.actions) == 1
        assert plan.actions[0].action_type == RepairActionType.RESTART_CONTAINER
        assert plan.actions[0].target_service == "test-service"
    
    def test_database_recovery_strategy_can_handle(self):
        """測試資�?庫恢復�??�判?��?�?""
        strategy = DatabaseRecoveryStrategy()
        
        # 測試 MongoDB ?�常
        mongodb_anomaly = ServiceAnomalyDetection(
            service_name="mongodb",
            anomaly_type="connection_failed",
            severity=ErrorSeverityLevel.CRITICAL,
            description="MongoDB connection failed",
            detected_at=datetime.now()
        )
        
        classification = ErrorClassification(
            error_id="test_002",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverityLevel.CRITICAL,
            error_type="database_error",
            description="Database connection failure"
        )
        
        assert strategy.can_handle(mongodb_anomaly, classification)
        
        # 測試 Redis ?�常
        redis_anomaly = ServiceAnomalyDetection(
            service_name="redis",
            anomaly_type="timeout",
            severity=ErrorSeverityLevel.HIGH,
            description="Redis timeout",
            detected_at=datetime.now()
        )
        
        assert strategy.can_handle(redis_anomaly, classification)
    
    @pytest.mark.asyncio
    async def test_database_recovery_strategy_mongodb_plan(self):
        """測試 MongoDB ?�復計�?"""
        strategy = DatabaseRecoveryStrategy()
        
        anomaly = ServiceAnomalyDetection(
            service_name="mongodb",
            anomaly_type="connection_failed",
            severity=ErrorSeverityLevel.CRITICAL,
            description="MongoDB connection failed",
            detected_at=datetime.now()
        )
        
        classification = ErrorClassification(
            error_id="test_002",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverityLevel.CRITICAL,
            error_type="database_error",
            description="Database connection failure"
        )
        
        plan = await strategy.create_repair_plan(anomaly, classification)
        
        assert plan is not None
        assert len(plan.actions) == 2
        assert any(action.description == "Check MongoDB logs for errors" for action in plan.actions)
        assert any(action.action_type == RepairActionType.RESTART_SERVICE for action in plan.actions)
    
    def test_api_service_recovery_strategy_can_handle(self):
        """測試 API ?��??�復策略?�斷?�輯"""
        strategy = APIServiceRecoveryStrategy()
        
        anomaly = ServiceAnomalyDetection(
            service_name="redteam-api",
            anomaly_type="high_error_rate",
            severity=ErrorSeverityLevel.HIGH,
            description="High error rate detected",
            detected_at=datetime.now()
        )
        
        classification = ErrorClassification(
            error_id="test_003",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverityLevel.HIGH,
            error_type="api_error",
            description="API service errors"
        )
        
        assert strategy.can_handle(anomaly, classification)
    
    @pytest.mark.asyncio
    async def test_api_service_recovery_strategy_plan(self):
        """測試 API ?��??�復計�?"""
        strategy = APIServiceRecoveryStrategy()
        
        anomaly = ServiceAnomalyDetection(
            service_name="redteam-api",
            anomaly_type="high_error_rate",
            severity=ErrorSeverityLevel.HIGH,
            description="High error rate detected",
            detected_at=datetime.now()
        )
        
        classification = ErrorClassification(
            error_id="test_003",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverityLevel.HIGH,
            error_type="api_error",
            description="API service errors"
        )
        
        plan = await strategy.create_repair_plan(anomaly, classification)
        
        assert plan is not None
        assert len(plan.actions) >= 3  # health check, clear cache, restart
        assert any("health" in action.description.lower() for action in plan.actions)
        assert any(action.action_type == RepairActionType.CLEAR_CACHE for action in plan.actions)
        assert any(action.action_type == RepairActionType.RESTART_SERVICE for action in plan.actions)


class TestSafetyChecker:
    """測試安全檢查??""
    
    def test_safety_checker_initialization(self):
        """測試安全檢查?��?始�?"""
        checker = SafetyChecker()
        
        assert 'production_restricted_actions' in checker.safety_rules
        assert 'critical_services' in checker.safety_rules
        assert 'max_retries' in checker.safety_rules
        assert 'cooldown_period' in checker.safety_rules
    
    def test_dangerous_command_detection(self):
        """測試?�險?�令檢測"""
        checker = SafetyChecker()
        
        # 測試?�險?�令
        dangerous_commands = [
            "rm -rf /",
            "dd if=/dev/zero of=/dev/sda",
            "shutdown -h now",
            "chmod 777 /etc/passwd"
        ]
        
        for cmd in dangerous_commands:
            assert checker._is_dangerous_command(cmd), f"Should detect {cmd} as dangerous"
        
        # 測試安全?�令
        safe_commands = [
            "docker restart container",
            "curl -f http://localhost:8000/health",
            "docker logs container --tail 100"
        ]
        
        for cmd in safe_commands:
            assert not checker._is_dangerous_command(cmd), f"Should not detect {cmd} as dangerous"
    
    def test_validate_repair_plan_production_restrictions(self):
        """測試?�產?��??�制驗�?"""
        checker = SafetyChecker()
        
        # ?�建?�含?��??��??�修復�???
        action = RepairAction(
            action_id="test_action",
            action_type=RepairActionType.BACKUP_AND_RESTORE,
            target_service="test-service",
            description="Test backup action"
        )
        
        anomaly = ServiceAnomalyDetection(
            service_name="test-service",
            anomaly_type="test",
            severity=ErrorSeverityLevel.HIGH,
            description="Test anomaly",
            detected_at=datetime.now()
        )
        
        classification = ErrorClassification(
            error_id="test_001",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverityLevel.HIGH,
            error_type="test_error",
            description="Test error"
        )
        
        plan = RepairPlan(
            plan_id="test_plan",
            anomaly=anomaly,
            classification=classification,
            actions=[action]
        )
        
        is_safe, issues = checker.validate_repair_plan(plan, environment="production")
        
        assert not is_safe
        assert any("restricted in production" in issue for issue in issues)
    
    def test_cooldown_period_check(self):
        """測試?�卻?�檢??""
        checker = SafetyChecker()
        
        # 記�??��?
        checker.record_execution("test-service", RepairActionType.RESTART_CONTAINER)
        
        # 立即檢查?�該失�?（在?�卻?�內�?
        assert not checker._check_cooldown("test-service", RepairActionType.RESTART_CONTAINER)
        
        # 模擬?��??�去（修?�執行歷?��?
        key = f"test-service_{RepairActionType.RESTART_CONTAINER.value}"
        old_time = datetime.now() - timedelta(seconds=400)  # 超�??�卻??
        checker.execution_history[key] = [old_time]
        
        # ?�在?�該?��??�卻?�檢??
        assert checker._check_cooldown("test-service", RepairActionType.RESTART_CONTAINER)


class TestRepairExecutor:
    """測試修復?��???""
    
    @pytest.fixture
    def executor(self, mock_docker_client):
        """?�建修復?��??�實�?""
        executor = RepairExecutor()
        executor.docker_client = mock_docker_client
        return executor
    
    @pytest.mark.asyncio
    async def test_restart_container_success(self, executor, mock_docker_client):
        """測試容器?��??��?"""
        action = RepairAction(
            action_id="test_restart",
            action_type=RepairActionType.RESTART_CONTAINER,
            target_service="test-container",
            description="Test container restart",
            timeout_seconds=120
        )
        
        # 模擬容器?��??��?
        mock_container = mock_docker_client.containers.get.return_value
        mock_container.status = "running"
        
        result = await executor.execute_action(action)
        
        assert result.success
        assert result.status == RepairStatus.COMPLETED
        assert "restarted successfully" in result.output
        mock_container.restart.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_restart_container_failure(self, executor, mock_docker_client):
        """測試容器?��?失�?"""
        action = RepairAction(
            action_id="test_restart_fail",
            action_type=RepairActionType.RESTART_CONTAINER,
            target_service="nonexistent-container",
            description="Test container restart failure",
            timeout_seconds=120
        )
        
        # 模擬容器不�???
        import docker.errors
        mock_docker_client.containers.get.side_effect = docker.errors.NotFound("Container not found")
        
        result = await executor.execute_action(action)
        
        assert not result.success
        assert result.status == RepairStatus.FAILED
        assert "not found" in result.output.lower()
    
    @pytest.mark.asyncio
    @patch('asyncio.create_subprocess_shell')
    async def test_restart_service_success(self, mock_subprocess, executor):
        """測試?��??��??��?"""
        # 模擬?��??��??��?
        mock_process = AsyncMock()
        mock_process.returncode = 0
        mock_process.communicate.return_value = (b"Service restarted", b"")
        mock_subprocess.return_value = mock_process
        
        # 模擬?��??�?�檢??
        executor._get_service_status = AsyncMock(return_value={'running': True, 'status': 'running'})
        
        action = RepairAction(
            action_id="test_service_restart",
            action_type=RepairActionType.RESTART_SERVICE,
            target_service="test-service",
            description="Test service restart",
            timeout_seconds=180
        )
        
        result = await executor.execute_action(action)
        
        assert result.success
        assert result.status == RepairStatus.COMPLETED
    
    @pytest.mark.asyncio
    @patch('asyncio.create_subprocess_shell')
    async def test_config_reload_with_validation(self, mock_subprocess, executor):
        """測試?�置?��??��?�?""
        # 模擬?�置驗�??��?
        executor._validate_config = AsyncMock(return_value=(True, "Config is valid"))
        executor._backup_service_state = AsyncMock(return_value={'backup': 'info'})
        executor._verify_service_health = AsyncMock(return_value=(True, "Service is healthy"))
        
        # 模擬?��??��??��?
        mock_process = AsyncMock()
        mock_process.returncode = 0
        mock_process.communicate.return_value = (b"Config reloaded", b"")
        mock_subprocess.return_value = mock_process
        
        action = RepairAction(
            action_id="test_config_reload",
            action_type=RepairActionType.RELOAD_CONFIG,
            target_service="prometheus",
            description="Test config reload",
            timeout_seconds=60
        )
        
        result = await executor.execute_action(action)
        
        assert result.success
        assert result.status == RepairStatus.COMPLETED
        assert "reloaded successfully" in result.output


class TestAutoRepairSystem:
    """測試?��?修復系統"""
    
    @pytest.fixture
    def auto_repair_system(self):
        """?�建?��?修復系統實�?"""
        return AutoRepairSystem(environment="development")
    
    @pytest.mark.asyncio
    async def test_handle_anomaly_creates_plan(self, auto_repair_system, sample_anomaly, sample_classification):
        """測試?�常?��??�建修復計�?"""
        with patch.object(auto_repair_system.executor, 'execute_action') as mock_execute:
            mock_execute.return_value = RepairResult(
                action_id="test_action",
                status=RepairStatus.COMPLETED,
                started_at=datetime.now(),
                success=True
            )
            
            plan = await auto_repair_system.handle_anomaly(sample_anomaly, sample_classification)
            
            assert plan is not None
            assert plan.plan_id in auto_repair_system.repair_plans
            assert len(plan.actions) > 0
    
    @pytest.mark.asyncio
    async def test_approve_plan(self, auto_repair_system, sample_anomaly, sample_classification):
        """測試修復計�?審批"""
        # ?�建?�要審?��?計�?
        plan = RepairPlan(
            plan_id="test_approval_plan",
            anomaly=sample_anomaly,
            classification=sample_classification,
            actions=[
                RepairAction(
                    action_id="test_action",
                    action_type=RepairActionType.RESTART_SERVICE,
                    target_service="test-service",
                    description="Test action",
                    requires_approval=True
                )
            ]
        )
        
        auto_repair_system.pending_approvals[plan.plan_id] = plan
        
        # 審批計�?
        success = await auto_repair_system.approve_plan(plan.plan_id, approved=True)
        
        assert success
        assert plan.approved
        assert plan.plan_id not in auto_repair_system.pending_approvals
    
    def test_get_repair_status(self, auto_repair_system):
        """測試?��?修復?�??""
        status = auto_repair_system.get_repair_status()
        
        assert 'total_plans' in status
        assert 'pending_approvals' in status
        assert 'executed_plans' in status
        assert 'successful_repairs' in status
        assert 'environment' in status
        assert status['environment'] == "development"
    
    def test_get_pending_approvals(self, auto_repair_system, sample_anomaly, sample_classification):
        """測試?��?待審?��???""
        # 添�?待審?��???
        plan = RepairPlan(
            plan_id="pending_plan",
            anomaly=sample_anomaly,
            classification=sample_classification,
            actions=[
                RepairAction(
                    action_id="pending_action",
                    action_type=RepairActionType.RESTART_SERVICE,
                    target_service="test-service",
                    description="Pending action",
                    requires_approval=True
                )
            ]
        )
        
        auto_repair_system.pending_approvals[plan.plan_id] = plan
        
        approvals = auto_repair_system.get_pending_approvals()
        
        assert len(approvals) == 1
        assert approvals[0]['plan_id'] == "pending_plan"
        assert approvals[0]['service'] == sample_anomaly.service_name


class TestIntegrationScenarios:
    """?��?測試?�景"""
    
    @pytest.mark.asyncio
    async def test_complete_repair_workflow(self):
        """測試完整?�修復工作�?�?""
        # ?�建?��?修復系統
        repair_system = AutoRepairSystem(environment="development")
        
        # 模擬?�常
        anomaly = ServiceAnomalyDetection(
            service_name="redteam-api",
            anomaly_type="service_unreachable",
            severity=ErrorSeverityLevel.HIGH,
            description="API service is not responding",
            detected_at=datetime.now()
        )
        
        classification = ErrorClassification(
            error_id="integration_test_001",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverityLevel.HIGH,
            error_type="api_error",
            description="API service failure"
        )
        
        # 模擬?��???
        with patch.object(repair_system.executor, 'execute_action') as mock_execute:
            mock_execute.return_value = RepairResult(
                action_id="test_action",
                status=RepairStatus.COMPLETED,
                started_at=datetime.now(),
                completed_at=datetime.now(),
                success=True,
                output="Action completed successfully"
            )
            
            # ?��??�常
            plan = await repair_system.handle_anomaly(anomaly, classification)
            
            # 驗�?計�??�建
            assert plan is not None
            assert plan.plan_id in repair_system.repair_plans
            
            # 如�??�要審?��??��?審批
            if plan.plan_id in repair_system.pending_approvals:
                await repair_system.approve_plan(plan.plan_id, approved=True)
            
            # 驗�??��?
            assert plan.executed or repair_system.auto_execute_approved
    
    @pytest.mark.asyncio
    async def test_multiple_strategy_selection(self):
        """測試多�??�選??""
        repair_system = AutoRepairSystem(environment="development")
        
        # 測試不�?類�??�異�?
        test_cases = [
            {
                'anomaly': ServiceAnomalyDetection(
                    service_name="mongodb",
                    anomaly_type="connection_failed",
                    severity=ErrorSeverityLevel.CRITICAL,
                    description="Database connection failed",
                    detected_at=datetime.now()
                ),
                'classification': ErrorClassification(
                    error_id="db_test",
                    category=ErrorCategory.SYSTEM,
                    severity=ErrorSeverityLevel.CRITICAL,
                    error_type="database_error",
                    description="Database failure"
                ),
                'expected_strategy': DatabaseRecoveryStrategy
            },
            {
                'anomaly': ServiceAnomalyDetection(
                    service_name="prometheus",
                    anomaly_type="config_error",
                    severity=ErrorSeverityLevel.HIGH,
                    description="Prometheus config error",
                    detected_at=datetime.now()
                ),
                'classification': ErrorClassification(
                    error_id="prometheus_test",
                    category=ErrorCategory.CONFIGURATION,
                    severity=ErrorSeverityLevel.HIGH,
                    error_type="config_error",
                    description="Configuration error"
                ),
                'expected_strategy': PrometheusRecoveryStrategy
            }
        ]
        
        for test_case in test_cases:
            strategy = repair_system._find_strategy(
                test_case['anomaly'], 
                test_case['classification']
            )
            
            assert strategy is not None
            assert isinstance(strategy, test_case['expected_strategy'])
    
    @pytest.mark.asyncio
    async def test_safety_validation_workflow(self):
        """測試安全驗�?工�?流�?"""
        repair_system = AutoRepairSystem(environment="production")
        
        # ?�建?�含?�險?��??�異�?
        anomaly = ServiceAnomalyDetection(
            service_name="mongodb",  # ?�鍵?��?
            anomaly_type="service_error",
            severity=ErrorSeverityLevel.CRITICAL,
            description="Critical database error",
            detected_at=datetime.now()
        )
        
        classification = ErrorClassification(
            error_id="safety_test",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverityLevel.CRITICAL,
            error_type="database_error",
            description="Critical database failure"
        )
        
        with patch.object(repair_system.executor, 'execute_action') as mock_execute:
            mock_execute.return_value = RepairResult(
                action_id="test_action",
                status=RepairStatus.COMPLETED,
                started_at=datetime.now(),
                success=True
            )
            
            plan = await repair_system.handle_anomaly(anomaly, classification)
            
            # 驗�??�鍵?��??��?作�?要審??
            assert plan is not None
            critical_actions = [
                action for action in plan.actions 
                if action.action_type in [RepairActionType.RESTART_CONTAINER, RepairActionType.RESTART_SERVICE]
            ]
            
            for action in critical_actions:
                assert action.requires_approval, f"Critical action {action.action_id} should require approval"
            
            # 驗�?計�??��?審批?�表�?
            if any(action.requires_approval for action in plan.actions):
                assert plan.plan_id in repair_system.pending_approvals


if __name__ == "__main__":
    pytest.main([__file__])
