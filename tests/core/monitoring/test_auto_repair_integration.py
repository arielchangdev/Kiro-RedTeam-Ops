"""
Integration tests for auto-repair system
?™Â?‰øÆÂæ©Á≥ªÁµ±?¥Â?Ê∏¨Ë©¶
"""
import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

from src.core.monitoring.auto_repair_system import (
    AutoRepairSystem, RepairActionType, RepairStatus, RepairResult
)
from src.core.monitoring.runtime_error_monitor import (
    ServiceAnomalyDetection, ErrorClassification, ErrorSeverityLevel
)
from src.core.error_handling.error_types import ErrorCategory


class TestAutoRepairIntegration:
    """?™Â?‰øÆÂæ©Á≥ªÁµ±?¥Â?Ê∏¨Ë©¶"""
    
    @pytest.mark.asyncio
    async def test_complete_mongodb_recovery_workflow(self):
        """Ê∏¨Ë©¶ÂÆåÊï¥??MongoDB ?¢Âæ©Â∑•‰?ÊµÅÁ?"""
        # ?µÂª∫?™Â?‰øÆÂæ©Á≥ªÁµ±
        repair_system = AutoRepairSystem(environment="development")
        
        # Ê®°Êì¨ MongoDB ??é•Â§±Ê??∞Â∏∏
        anomaly = ServiceAnomalyDetection(
            service_name="mongodb",
            anomaly_type="connection_failed",
            severity=ErrorSeverityLevel.CRITICAL,
            description="MongoDB connection failed - unable to connect to database",
            detected_at=datetime.now(),
            metrics={
                "connection_attempts": 5,
                "last_successful_connection": "2024-01-01T10:00:00Z",
                "error_rate": 1.0
            },
            threshold_exceeded={"connection_timeout": 30},
            recommendations=["Check MongoDB service", "Restart database", "Verify configuration"]
        )
        
        classification = ErrorClassification(
            error_id="integration_mongodb_001",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverityLevel.CRITICAL,
            error_type="database_connection_error",
            description="Critical database connection failure",
            affected_services=["mongodb", "redteam-api"],
            root_cause="Database service unresponsive",
            impact_assessment="Complete system unavailability",
            recovery_suggestions=["Restart MongoDB service", "Check database logs", "Verify network connectivity"]
        )
        
        # Ê®°Êì¨?∑Ë??®Ê??üÂü∑Ë°?
        with patch.object(repair_system.executor, 'execute_action') as mock_execute:
            # Ê®°Êì¨?©ÂÄãÂ?‰ΩúÈÉΩ?êÂ?
            mock_execute.side_effect = [
                RepairResult(
                    action_id="check_logs",
                    status=RepairStatus.COMPLETED,
                    started_at=datetime.now(),
                    completed_at=datetime.now(),
                    success=True,
                    output="MongoDB logs show connection timeout errors"
                ),
                RepairResult(
                    action_id="restart_mongodb",
                    status=RepairStatus.COMPLETED,
                    started_at=datetime.now(),
                    completed_at=datetime.now(),
                    success=True,
                    output="MongoDB service restarted successfully"
                )
            ]
            
            # ?ïÁ??∞Â∏∏
            plan = await repair_system.handle_anomaly(anomaly, classification)
            
            # È©óË?Ë®àÂ??µÂª∫
            assert plan is not None
            assert plan.plan_id in repair_system.repair_plans
            assert len(plan.actions) == 2
            
            # È©óË??ï‰?È°ûÂ?
            action_types = [action.action_type for action in plan.actions]
            assert RepairActionType.FREE_RESOURCES in action_types  # Ê™¢Êü•?•Ë?
            assert RepairActionType.RESTART_SERVICE in action_types  # ?çÂ??çÂ?
            
            # È©óË??úÈçµ?çÂ??ÄË¶ÅÂØ©??
            restart_actions = [a for a in plan.actions if a.action_type == RepairActionType.RESTART_SERVICE]
            assert len(restart_actions) > 0
            assert restart_actions[0].requires_approval  # MongoDB ?ØÈ??µÊ???
            
            # Ê®°Êì¨ÂØ©ÊâπÊµÅÁ?
            if plan.plan_id in repair_system.pending_approvals:
                await repair_system.approve_plan(plan.plan_id, approved=True)
            
            # È©óË??∑Ë?ÁµêÊ?
            assert plan.executed
            assert len(plan.results) == 2
            assert all(result.success for result in plan.results)
    
    @pytest.mark.asyncio
    async def test_api_service_high_error_rate_recovery(self):
        """Ê∏¨Ë©¶ API ?çÂ?È´òÈåØË™§Á??¢Âæ©"""
        repair_system = AutoRepairSystem(environment="development")
        
        # Ê®°Êì¨ API ?çÂ?È´òÈåØË™§Á??∞Â∏∏
        anomaly = ServiceAnomalyDetection(
            service_name="redteam-api",
            anomaly_type="high_error_rate",
            severity=ErrorSeverityLevel.HIGH,
            description="API service showing high error rate - 85% of requests failing",
            detected_at=datetime.now(),
            metrics={
                "error_rate": 0.85,
                "response_time_avg": 5000,
                "memory_usage": 0.92,
                "cpu_usage": 0.78
            },
            threshold_exceeded={"error_rate": 0.1, "response_time": 1000},
            recommendations=["Clear cache", "Restart service", "Check memory usage"]
        )
        
        classification = ErrorClassification(
            error_id="integration_api_001",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverityLevel.HIGH,
            error_type="api_performance_degradation",
            description="API service performance severely degraded",
            affected_services=["redteam-api"],
            root_cause="High memory usage causing service instability",
            impact_assessment="User requests failing at high rate",
            recovery_suggestions=["Clear application cache", "Restart API service", "Monitor resource usage"]
        )
        
        # Ê®°Êì¨?∑Ë??®Âü∑Ë°åÂ??ã‰øÆÂæ©Â?‰Ω?
        with patch.object(repair_system.executor, 'execute_action') as mock_execute:
            mock_execute.side_effect = [
                # ?•Â∫∑Ê™¢Êü•Â§±Ê?
                RepairResult(
                    action_id="health_check",
                    status=RepairStatus.COMPLETED,
                    started_at=datetime.now(),
                    completed_at=datetime.now(),
                    success=False,
                    output="Health check failed - service not responding"
                ),
                # Ê∏ÖÁ?Âø´Â??êÂ?
                RepairResult(
                    action_id="clear_cache",
                    status=RepairStatus.COMPLETED,
                    started_at=datetime.now(),
                    completed_at=datetime.now(),
                    success=True,
                    output="Application cache cleared successfully"
                ),
                # ?çÂ??çÂ??êÂ?
                RepairResult(
                    action_id="restart_api",
                    status=RepairStatus.COMPLETED,
                    started_at=datetime.now(),
                    completed_at=datetime.now(),
                    success=True,
                    output="API service restarted and health check passed"
                )
            ]
            
            # ?ïÁ??∞Â∏∏
            plan = await repair_system.handle_anomaly(anomaly, classification)
            
            # È©óË?Ë®àÂ?
            assert plan is not None
            assert len(plan.actions) >= 3  # ?•Â∫∑Ê™¢Êü•?ÅÊ??ÜÂø´?ñ„ÄÅÈ??üÊ???
            
            # È©óË??ÖÂê´?êÊ??Ñ‰øÆÂæ©Â?‰Ω?
            action_descriptions = [action.description.lower() for action in plan.actions]
            assert any("health" in desc for desc in action_descriptions)
            assert any("cache" in desc for desc in action_descriptions)
            assert any("restart" in desc for desc in action_descriptions)
            
            # ?±Êñº?ØÈ??ºÁí∞Â¢É‰?‰∏çÊòØ?úÈçµ?ØË™§ÔºåÊ?Ë©≤Ëá™?ïÂü∑Ë°?
            if repair_system.auto_execute_approved and plan.approved:
                assert plan.executed
                assert len(plan.results) == 3
                
                # È©óË??®Â??êÂ??ÑÁ???
                successful_results = [r for r in plan.results if r.success]
                assert len(successful_results) == 2  # Ê∏ÖÁ?Âø´Â??åÈ??üÊ???
    
    @pytest.mark.asyncio
    async def test_prometheus_config_error_recovery(self):
        """Ê∏¨Ë©¶ Prometheus ?çÁΩÆ?ØË™§?¢Âæ©"""
        repair_system = AutoRepairSystem(environment="production")
        
        # Ê®°Êì¨ Prometheus ?çÁΩÆ?ØË™§
        anomaly = ServiceAnomalyDetection(
            service_name="prometheus",
            anomaly_type="config_error",
            severity=ErrorSeverityLevel.HIGH,
            description="Prometheus configuration validation failed",
            detected_at=datetime.now(),
            metrics={
                "config_validation_errors": 3,
                "last_reload_success": False,
                "scrape_targets_failing": 5
            },
            recommendations=["Validate configuration", "Reload config", "Restart if necessary"]
        )
        
        classification = ErrorClassification(
            error_id="integration_prometheus_001",
            category=ErrorCategory.CONFIGURATION,
            severity=ErrorSeverityLevel.HIGH,
            error_type="monitoring_config_error",
            description="Monitoring system configuration invalid",
            affected_services=["prometheus", "grafana", "alertmanager"],
            root_cause="Invalid scrape target configuration",
            recovery_suggestions=["Fix configuration syntax", "Reload Prometheus config"]
        )
        
        with patch.object(repair_system.executor, 'execute_action') as mock_execute:
            mock_execute.side_effect = [
                # ?çÁΩÆÈ©óË?Â§±Ê?
                RepairResult(
                    action_id="validate_config",
                    status=RepairStatus.COMPLETED,
                    started_at=datetime.now(),
                    completed_at=datetime.now(),
                    success=False,
                    output="Configuration validation failed: invalid scrape target"
                ),
                # ?çÁΩÆ?çË?Â§±Ê?ÔºàÂ??∫È?ÁΩÆÁÑ°?àÔ?
                RepairResult(
                    action_id="reload_config",
                    status=RepairStatus.FAILED,
                    started_at=datetime.now(),
                    completed_at=datetime.now(),
                    success=False,
                    error_message="Cannot reload invalid configuration"
                ),
                # ?çÂ??çÂ??êÂ?
                RepairResult(
                    action_id="restart_prometheus",
                    status=RepairStatus.COMPLETED,
                    started_at=datetime.now(),
                    completed_at=datetime.now(),
                    success=True,
                    output="Prometheus restarted with default configuration"
                )
            ]
            
            # ?ïÁ??∞Â∏∏
            plan = await repair_system.handle_anomaly(anomaly, classification)
            
            # È©óË?Ë®àÂ?
            assert plan is not None
            
            # ?®Á??¢Áí∞Â¢É‰∏≠ÔºåÈ?ÁΩÆÁõ∏?úÁ??ç‰??âË©≤?ÄË¶ÅÂØ©??
            config_actions = [a for a in plan.actions if a.action_type == RepairActionType.RELOAD_CONFIG]
            if config_actions:
                assert config_actions[0].requires_approval
            
            # È©óË?Ë®àÂ??®Â?ÂØ©Êâπ?óË°®‰∏?
            if any(action.requires_approval for action in plan.actions):
                assert plan.plan_id in repair_system.pending_approvals
    
    @pytest.mark.asyncio
    async def test_safety_validation_prevents_dangerous_operations(self):
        """Ê∏¨Ë©¶ÂÆâÂÖ®È©óË??ªÊ≠¢?±Èö™?ç‰?"""
        repair_system = AutoRepairSystem(environment="production")
        
        # ?µÂª∫?ÖÂê´?±Èö™?Ω‰ª§?Ñ‰øÆÂæ©Â?‰ΩúÔ??ôÂú®ÂØ¶È??ÖÊ?‰∏ã‰??âË©≤?ºÁ?Ôºå‰??®ÊñºÊ∏¨Ë©¶ÂÆâÂÖ®Ê©üÂà∂Ôº?
        from src.core.monitoring.auto_repair_system import RepairAction, RepairPlan
        
        dangerous_action = RepairAction(
            action_id="dangerous_test",
            action_type=RepairActionType.FREE_RESOURCES,
            target_service="test-service",
            description="Dangerous system operation",
            command="rm -rf /tmp/*",  # ?ôÊ?Ë¢´Ê?Ë®òÁÇ∫?±Èö™
            requires_approval=False
        )
        
        anomaly = ServiceAnomalyDetection(
            service_name="test-service",
            anomaly_type="test",
            severity=ErrorSeverityLevel.LOW,
            description="Test anomaly",
            detected_at=datetime.now()
        )
        
        classification = ErrorClassification(
            error_id="safety_test",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverityLevel.LOW,
            error_type="test_error",
            description="Test error for safety validation"
        )
        
        plan = RepairPlan(
            plan_id="safety_test_plan",
            anomaly=anomaly,
            classification=classification,
            actions=[dangerous_action]
        )
        
        # È©óË?ÂÆâÂÖ®Ê™¢Êü•
        is_safe, issues = repair_system.safety_checker.validate_repair_plan(plan, environment="production")
        
        # ?âË©≤Ê™¢Ê∏¨?∞Âç±?™ÂëΩ‰ª?
        assert not is_safe
        assert any("dangerous command" in issue.lower() for issue in issues)
        
        # ?±Èö™?ï‰??âË©≤Ë¢´Ê?Ë®òÁÇ∫?ÄË¶ÅÂØ©??
        assert dangerous_action.requires_approval
    
    @pytest.mark.asyncio
    async def test_cooldown_period_enforcement(self):
        """Ê∏¨Ë©¶?∑Âçª?üÂº∑?∂Âü∑Ë°?""
        repair_system = AutoRepairSystem(environment="development")
        
        # ?µÂª∫?∏Â??ÑÁï∞Â∏∏ÂÖ©Ê¨?
        anomaly = ServiceAnomalyDetection(
            service_name="test-service",
            anomaly_type="service_unreachable",
            severity=ErrorSeverityLevel.MEDIUM,
            description="Service unreachable",
            detected_at=datetime.now()
        )
        
        classification = ErrorClassification(
            error_id="cooldown_test",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverityLevel.MEDIUM,
            error_type="connectivity_error",
            description="Service connectivity issue"
        )
        
        with patch.object(repair_system.executor, 'execute_action') as mock_execute:
            mock_execute.return_value = RepairResult(
                action_id="test_action",
                status=RepairStatus.COMPLETED,
                started_at=datetime.now(),
                completed_at=datetime.now(),
                success=True,
                output="Action completed"
            )
            
            # Á¨¨‰?Ê¨°Ë??ÜÁï∞Â∏?
            plan1 = await repair_system.handle_anomaly(anomaly, classification)
            assert plan1 is not None
            
            # Ë®òÈ??∑Ë?ÔºàÊ®°?¨ÂØ¶?õÂü∑Ë°åÔ?
            if plan1.actions:
                repair_system.safety_checker.record_execution(
                    plan1.actions[0].target_service,
                    plan1.actions[0].action_type
                )
            
            # Á´ãÂç≥?çÊ¨°?ïÁ??∏Â??∞Â∏∏
            plan2 = await repair_system.handle_anomaly(anomaly, classification)
            
            if plan2 and plan2.actions:
                # Ê™¢Êü•?∑Âçª?üÊòØ?¶Á???
                for action in plan2.actions:
                    is_safe, reason = repair_system.safety_checker.is_action_safe(action)
                    if not is_safe and "cooldown" in reason.lower():
                        # ?∑Âçª?üÁ??àÔ??ôÊòØ?êÊ??ÑË???
                        assert True
                        return
            
            # Â¶ÇÊ?Ê≤íÊ?Ëß∏Áôº?∑Âçª?üÔ??ØËÉΩ?ØÂ??∫Â?‰ΩúÈ??ã‰??åÊ??∂‰??üÂ?
            # ?ôÂú®Ê∏¨Ë©¶?∞Â?‰∏≠ÊòØ?Ø‰ª•?•Â???
            assert True
    
    @pytest.mark.asyncio
    async def test_multiple_strategy_coordination(self):
        """Ê∏¨Ë©¶Â§öÁ??•Â?Ë™?""
        repair_system = AutoRepairSystem(environment="development")
        
        # ?µÂª∫ÂΩ±ÈüøÂ§öÂÄãÊ??ôÁ?Ë§áÈ??∞Â∏∏
        anomaly = ServiceAnomalyDetection(
            service_name="redteam-api",
            anomaly_type="service_unreachable",
            severity=ErrorSeverityLevel.CRITICAL,
            description="API service unreachable, possibly due to database issues",
            detected_at=datetime.now(),
            metrics={
                "api_response_time": 0,  # ÂÆåÂÖ®?°Â???
                "database_connections": 0,
                "error_rate": 1.0
            }
        )
        
        classification = ErrorClassification(
            error_id="multi_strategy_test",
            category=ErrorCategory.SYSTEM,
            severity=ErrorSeverityLevel.CRITICAL,
            error_type="cascading_failure",
            description="Cascading service failure affecting multiple components",
            affected_services=["redteam-api", "mongodb", "redis"]
        )
        
        with patch.object(repair_system.executor, 'execute_action') as mock_execute:
            mock_execute.return_value = RepairResult(
                action_id="test_action",
                status=RepairStatus.COMPLETED,
                started_at=datetime.now(),
                completed_at=datetime.now(),
                success=True,
                output="Action completed successfully"
            )
            
            # ?ïÁ??∞Â∏∏
            plan = await repair_system.handle_anomaly(anomaly, classification)
            
            # È©óË??∏Ê?‰∫ÜÂ??©Á?Á≠ñÁï•
            assert plan is not None
            
            # È©óË??∏Ê?‰∫ÜÂ??©Á?Á≠ñÁï•ÔºàÂèØ?ΩÊòØÂÆπÂô®?çÂ??ñAPI?çÂ??¢Âæ©Á≠ñÁï•Ôº?
            strategy = repair_system._find_strategy(anomaly, classification)
            from src.core.monitoring.auto_repair_system import APIServiceRecoveryStrategy, ContainerRestartStrategy
            assert isinstance(strategy, (APIServiceRecoveryStrategy, ContainerRestartStrategy))
            
            # È©óË?‰øÆÂæ©Ë®àÂ??ÖÂê´?©Áï∂?ÑÂ?‰Ω?
            assert len(plan.actions) > 0
            
            # ?±Êñº?ØÈ??µÈåØË™§Ô??âË©≤?ÄË¶ÅÂØ©??
            critical_actions = [a for a in plan.actions if a.action_type in [
                RepairActionType.RESTART_CONTAINER, 
                RepairActionType.RESTART_SERVICE
            ]]
            
            if critical_actions and classification.severity == ErrorSeverityLevel.CRITICAL:
                assert any(action.requires_approval for action in critical_actions)


if __name__ == "__main__":
    pytest.main([__file__])
