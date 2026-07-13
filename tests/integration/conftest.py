"""
Integration test configuration and fixtures
整合測試配置和固定裝置
"""
import pytest
import asyncio
import tempfile
import json
from datetime import datetime
from typing import Dict, Any, List
from unittest.mock import MagicMock, AsyncMock

from src.core.interfaces.data_models import TargetConfig, ExerciseResult, SecurityFinding, TestScope, TestScopeType, Severity


@pytest.fixture
def integration_test_config():
    """整合測試配置"""
    return {
        'test_timeout': 300,  # 5 minutes
        'max_concurrent_operations': 10,
        'performance_thresholds': {
            'max_response_time': 5.0,
            'max_memory_usage_mb': 1024,
            'max_cpu_usage_percent': 80
        }
    }


@pytest.fixture
def test_data_manager():
    """測試資料管理器"""
    class TestDataManager:
        def __init__(self):
            self.temp_files = []
            self.test_configs = []
        
        def create_test_target_config(self, config_id: str, test_scope_type: TestScopeType = TestScopeType.RECONNAISSANCE_ONLY) -> TargetConfig:
            """創建測試目標配置"""
            config = TargetConfig(
                id=config_id,
                name=f"Test Target {config_id}",
                domain=f"{config_id}.test.local",
                ip_ranges=[f"192.168.{len(self.test_configs)}.0/24"],
                excluded_ips=[],
                authorized_by="integration-test",
                authorization_document="integration-test-doc",
                test_scope=TestScope(
                    reconnaissance=True,
                    vulnerability_scan=test_scope_type in [TestScopeType.VULNERABILITY_ASSESSMENT, TestScopeType.FULL_PENETRATION_TEST],
                    exploitation=test_scope_type == TestScopeType.FULL_PENETRATION_TEST,
                    post_exploitation=test_scope_type == TestScopeType.FULL_PENETRATION_TEST
                )
            )
            self.test_configs.append(config)
            return config
        
        def create_test_security_finding(self, title: str, severity: Severity) -> SecurityFinding:
            """創建測試安全發現"""
            return SecurityFinding(
                id=f"finding-{len(self.test_configs)}",
                title=title,
                description=f"Test finding: {title}",
                severity=severity,
                cvss_score=7.5 if severity == Severity.HIGH else 5.0,
                affected_assets=["192.168.1.100"],
                exploit_proof="Test exploit proof",
                remediation="Test remediation steps",
                references=["https://test.example.com"]
            )
        
        def create_test_exercise_result(self, target_config: TargetConfig) -> ExerciseResult:
            """創建測試演練結果"""
            return ExerciseResult(
                exercise_id=f"test-{target_config.id}",
                target_config=target_config,
                execution_timeline=[],
                findings=[],
                attack_paths=[],
                recommendations=[],
                risk_score=5.0,
                status="completed"
            )
        
        def create_temp_file(self, content: str, suffix: str = ".tmp") -> str:
            """創建臨時檔案"""
            temp_file = tempfile.NamedTemporaryFile(mode='w', suffix=suffix, delete=False)
            temp_file.write(content)
            temp_file.close()
            self.temp_files.append(temp_file.name)
            return temp_file.name
        
        def cleanup(self):
            """清理測試資料"""
            import os
            for temp_file in self.temp_files:
                try:
                    os.unlink(temp_file)
                except:
                    pass
            self.temp_files.clear()
            self.test_configs.clear()
    
    manager = TestDataManager()
    yield manager
    manager.cleanup()


@pytest.fixture
def mock_orchestration_engine():
    """Mock 編排引擎"""
    mock_engine = MagicMock()
    
    async def mock_execute_exercise(target_config):
        return ExerciseResult(
            exercise_id=f"mock-{target_config.id}",
            target_config=target_config,
            execution_timeline=[],
            findings=[],
            attack_paths=[],
            recommendations=[],
            risk_score=5.0,
            status="completed"
        )
    
    mock_engine.execute_red_team_exercise = AsyncMock(side_effect=mock_execute_exercise)
    mock_engine.get_exercise_status = AsyncMock(return_value="completed")
    mock_engine.cleanup_exercise = AsyncMock(return_value=True)
    
    return mock_engine