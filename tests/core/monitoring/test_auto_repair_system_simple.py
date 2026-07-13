"""
Simple unit tests for auto-repair system
自動修復系統的簡化單元測試
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

from src.core.monitoring.auto_repair_system import (
    AutoRepairSystem, RepairExecutor, SafetyChecker,
    ContainerRestartStrategy, ServiceRestartStrategy,
    RepairActionType, RepairStatus, RepairAction, RepairResult, RepairPlan
)
from src.core.monitoring.runtime_error_monitor import (
    ServiceAnomalyDetection, ErrorClassification, ErrorSeverityLevel
)
from src.core.error_handling.error_types import ErrorCategory


class TestBasicFunctionality:
    """測試基本功能"""
    
    def test_container_restart_strategy_can_handle(self):
        """測試容器重啟策略判斷邏輯"""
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
    
    def test_safety_checker_initialization(self):
        """測試安全檢查器初始化"""
        checker = SafetyChecker()
        
        assert 'production_restricted_actions' in checker.safety_rules
        assert 'critical_services' in checker.safety_rules
        assert 'max_retries' in checker.safety_rules
        assert 'cooldown_period' in checker.safety_rules
    
    def test_auto_repair_system_initialization(self):
        """測試自動修復系統初始化"""
        repair_system = AutoRepairSystem(environment="development")
        
        assert repair_system.environment == "development"
        assert len(repair_system.strategies) > 0
        assert repair_system.executor is not None
        assert repair_system.safety_checker is not None
    
    @pytest.mark.asyncio
    async def test_repair_executor_basic(self):
        """測試修復執行器基本功能"""
        executor = RepairExecutor()
        
        # 測試不支持的動作類型
        action = RepairAction(
            action_id="test_action",
            action_type=RepairActionType.MANUAL_INTERVENTION,
            target_service="test-service",
            description="Test action"
        )
        
        result = await executor.execute_action(action)
        
        assert result.action_id == "test_action"
        assert result.status == RepairStatus.FAILED
        assert not result.success


if __name__ == "__main__":
    pytest.main([__file__])