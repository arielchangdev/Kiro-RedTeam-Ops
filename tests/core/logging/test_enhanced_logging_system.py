"""
增強日誌系統測試
測試統一日誌格式、輪轉機制、關鍵事件標記和查詢功能
"""

import pytest
import os
import tempfile
import shutil
import json
import time
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock

from src.core.logging.unified_logger import UnifiedLogger, CriticalEventFilter, DockerLabelFilter
from src.core.logging.log_config import LogConfig, LogLevel, LogCategory
from src.core.logging.log_aggregator import LogAggregator, LogQuery
from src.core.logging.log_rotation import LogRotationManager
from src.core.logging.docker_log_integration import DockerLogIntegration, LogHealthChecker


class TestEnhancedLoggingSystem:
    """增強日誌系統測試"""
    
    def setup_method(self):
        """測試設置"""
        self.temp_dir = tempfile.mkdtemp()
        self.config = LogConfig(
            log_dir=self.temp_dir,
            log_level=LogLevel.DEBUG,
            enable_file_logging=True,
            enable_console_logging=False,
            enable_structured_logging=True,
            async_logging=False
        )
        self.logger = UnifiedLogger(self.config)
        self.aggregator = LogAggregator(self.config)
    
    def teardown_method(self):
        """測試清理"""
        self.logger.shutdown()
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_unified_log_format_standardization(self):
        """測試統一日誌格式標準化"""
        # 測試不同分類的日誌記錄
        api_logger = self.logger.get_api_logger('test_api')
        security_logger = self.logger.get_security_logger('test_security')
        db_logger = self.logger.get_database_logger('test_db')
        
        # 記錄不同類型的日誌
        api_logger.info("API請求處理", request_id="req_123", user_id="user_456")
        security_logger.warning("安全警告", extra_data={"ip": "192.168.1.100"})
        db_logger.error("資料庫連接失敗", extra_data={"error_code": "DB001"})
        
        self.logger.flush_all()
        
        # 檢查日誌檔案格式
        for category in [LogCategory.API, LogCategory.SECURITY, LogCategory.DATABASE]:
            log_file = self.config.get_log_file_path(category)
            assert os.path.exists(log_file)
            
            with open(log_file, 'r', encoding='utf-8') as f:
                content = f.read()
                # 檢查JSON格式
                lines = [line.strip() for line in content.split('\n') if line.strip()]
                for line in lines:
                    try:
                        log_data = json.loads(line)
                        # 檢查必要欄位
                        assert '@timestamp' in log_data
                        assert 'level' in log_data
                        assert 'logger' in log_data
                        assert 'message' in log_data
                        assert 'category' in log_data
                    except json.JSONDecodeError:
                        pytest.fail(f"日誌格式不是有效的JSON: {line}")
    
    def test_critical_event_marking(self):
        """測試關鍵事件特殊標記"""
        # 記錄關鍵事件
        self.logger.log_critical_event(
            event_type="system_failure",
            message="系統發生嚴重故障",
            details={"component": "database", "error_code": "SYS001"}
        )
        
        self.logger.log_security_alert(
            alert_type="unauthorized_access",
            severity="high",
            message="檢測到未授權存取",
            details={"ip": "192.168.1.100", "attempts": 5}
        )
        
        self.logger.log_system_error(
            error_type="database_failure",
            message="資料庫連接失敗",
            exception=Exception("Connection timeout")
        )
        
        self.logger.flush_all()
        
        # 檢查關鍵事件標記
        system_log = self.config.get_log_file_path(LogCategory.SYSTEM)
        security_log = self.config.get_log_file_path(LogCategory.SECURITY)
        error_log = self.config.get_log_file_path(LogCategory.ERROR)
        
        # 檢查系統日誌中的關鍵事件標記
        with open(system_log, 'r', encoding='utf-8') as f:
            content = f.read()
            assert "CRITICAL EVENT" in content
            assert "system_failure" in content
        
        # 檢查安全日誌中的安全警報標記
        with open(security_log, 'r', encoding='utf-8') as f:
            content = f.read()
            assert "SECURITY ALERT" in content
            assert "unauthorized_access" in content
        
        # 檢查錯誤日誌中的系統錯誤標記
        with open(error_log, 'r', encoding='utf-8') as f:
            content = f.read()
            assert "SYSTEM ERROR" in content
            assert "database_failure" in content
    
    def test_log_rotation_mechanism(self):
        """測試日誌輪轉機制"""
        # 設定小的檔案大小限制進行測試
        self.config.rotation_config.max_bytes = 1024  # 1KB
        
        rotation_manager = LogRotationManager(self.config)
        
        # 生成大量日誌觸發輪轉
        logger = self.logger.get_logger('rotation_test')
        for i in range(100):
            logger.info(f"測試日誌輪轉 - 訊息 {i} - " + "x" * 50)
        
        self.logger.flush_all()
        
        # 檢查是否需要輪轉
        log_file = self.config.get_log_file_path(LogCategory.SYSTEM)
        if os.path.exists(log_file):
            file_size = os.path.getsize(log_file)
            if file_size >= self.config.rotation_config.max_bytes:
                # 執行輪轉
                rotation_manager._rotate_file(log_file, LogCategory.SYSTEM)
                
                # 檢查是否產生輪轉檔案
                import glob
                pattern = f"{log_file}.*"
                rotated_files = glob.glob(pattern)
                assert len(rotated_files) > 0, "應該產生輪轉檔案"
    
    def test_log_aggregation_and_query(self):
        """測試日誌聚合和查詢功能"""
        # 記錄測試日誌
        api_logger = self.logger.get_api_logger('query_test')
        security_logger = self.logger.get_security_logger('query_test')
        
        # 記錄不同時間的日誌
        base_time = datetime.now()
        
        api_logger.info("API請求1", request_id="req_001")
        security_logger.warning("安全警告1", extra_data={"severity": "medium"})
        api_logger.error("API錯誤1", extra_data={"error_code": "API001"})
        
        self.logger.flush_all()
        
        # 測試基本查詢
        query = LogQuery(
            levels=[LogLevel.INFO, LogLevel.WARNING, LogLevel.ERROR],
            limit=10
        )
        
        entries = self.aggregator.query_logs(query)
        assert len(entries) >= 3, "應該找到至少3條日誌"
        
        # 測試分類過濾
        api_query = LogQuery(
            categories=[LogCategory.API],
            limit=10
        )
        
        api_entries = self.aggregator.query_logs(api_query)
        for entry in api_entries:
            assert entry.category == LogCategory.API
        
        # 測試關鍵字搜尋
        search_results = self.aggregator.search_logs("API請求", limit=10)
        assert len(search_results) >= 1, "應該找到包含'API請求'的日誌"
        
        # 測試錯誤日誌查詢
        error_entries = self.aggregator.get_recent_errors(hours=1, limit=10)
        error_count = len([e for e in error_entries if e.level == LogLevel.ERROR])
        assert error_count >= 1, "應該找到至少1條錯誤日誌"
    
    def test_log_statistics_generation(self):
        """測試日誌統計資訊生成"""
        # 記錄各種類型的日誌
        logger = self.logger.get_logger('stats_test')
        
        logger.info("資訊日誌1")
        logger.info("資訊日誌2")
        logger.warning("警告日誌1")
        logger.error("錯誤日誌1")
        
        self.logger.flush_all()
        
        # 生成統計資訊
        stats = self.aggregator.get_log_statistics()
        
        # 檢查統計資訊結構
        assert 'total_entries' in stats
        assert 'by_level' in stats
        assert 'by_category' in stats
        assert 'by_hour' in stats
        assert 'top_loggers' in stats
        assert 'error_summary' in stats
        
        # 檢查級別統計
        assert stats['by_level']['INFO'] >= 2
        assert stats['by_level']['WARNING'] >= 1
        assert stats['by_level']['ERROR'] >= 1
    
    def test_critical_event_filter(self):
        """測試關鍵事件過濾器"""
        filter_obj = CriticalEventFilter()
        
        # 測試關鍵事件檢測
        critical_record = MagicMock()
        critical_record.msg = "CRITICAL EVENT: System failure detected"
        critical_record.getMessage.return_value = "CRITICAL EVENT: System failure detected"
        
        result = filter_obj.filter(critical_record)
        assert result == True
        assert critical_record.is_critical_event == True
        assert critical_record.alert_priority == 'HIGH'
        
        # 測試普通事件
        normal_record = MagicMock()
        normal_record.msg = "Normal log message"
        normal_record.getMessage.return_value = "Normal log message"
        
        result = filter_obj.filter(normal_record)
        assert result == True
        assert normal_record.is_critical_event == False
        assert normal_record.alert_priority == 'NORMAL'
    
    @patch.dict(os.environ, {'SERVICE_NAME': 'test-service', 'HOSTNAME': 'test-container'})
    def test_docker_label_filter(self):
        """測試Docker標籤過濾器"""
        filter_obj = DockerLabelFilter()
        
        record = MagicMock()
        result = filter_obj.filter(record)
        
        assert result == True
        assert record.service_name == 'test-service'
        assert record.container_id == 'test-container'
        assert 'service' in record.docker_labels
        assert 'container' in record.docker_labels
    
    @patch.dict(os.environ, {'DOCKER_CONTAINER': 'true'})
    def test_docker_log_integration(self):
        """測試Docker日誌整合"""
        docker_integration = DockerLogIntegration(self.config)
        
        # 檢查Docker環境檢測
        assert docker_integration.is_docker_env == True
        
        # 測試Docker元數據
        metadata = docker_integration.get_docker_metadata()
        assert metadata['is_docker'] == True
        assert 'service_name' in metadata
        assert 'container_id' in metadata
    
    def test_log_health_checker(self):
        """測試日誌健康檢查器"""
        health_checker = LogHealthChecker(self.config)
        
        # 執行健康檢查
        health_status = health_checker.check_log_system_health()
        
        # 檢查健康檢查結果結構
        assert 'timestamp' in health_status
        assert 'overall_status' in health_status
        assert 'checks' in health_status
        
        # 檢查各項檢查
        checks = health_status['checks']
        assert 'log_directory' in checks
        assert 'log_files' in checks
        assert 'disk_space' in checks
        assert 'log_rotation' in checks
        
        # 日誌目錄應該是健康的（我們在setup中建立了）
        assert checks['log_directory']['status'] == True
    
    def test_performance_logging(self):
        """測試效能日誌記錄"""
        # 記錄效能指標
        self.logger.log_performance_metric(
            operation="database_query",
            duration_ms=150.5,
            memory_usage_mb=25.3,
            details={"query": "SELECT * FROM users", "rows": 100}
        )
        
        self.logger.flush_all()
        
        # 檢查效能日誌
        perf_log = self.config.get_log_file_path(LogCategory.PERFORMANCE)
        assert os.path.exists(perf_log)
        
        with open(perf_log, 'r', encoding='utf-8') as f:
            content = f.read()
            assert "database_query" in content
            assert "150.5" in content
    
    def test_service_health_summary(self):
        """測試服務健康狀況摘要"""
        # 記錄不同服務的日誌
        api_logger = self.logger.get_api_logger('api_service')
        db_logger = self.logger.get_database_logger('db_service')
        
        api_logger.info("API服務正常運行")
        api_logger.warning("API回應時間較慢")
        db_logger.error("資料庫連接失敗")
        
        self.logger.flush_all()
        
        # 生成服務健康摘要
        summary = self.aggregator.get_service_health_summary()
        
        # 檢查摘要結構
        assert 'timestamp' in summary
        assert 'services' in summary
        assert 'overall_health' in summary
        assert 'alerts' in summary
        
        # 應該檢測到不健康的服務（由於有錯誤日誌）
        assert summary['overall_health'] in ['warning', 'unhealthy']
    
    def test_critical_events_aggregation(self):
        """測試關鍵事件聚合"""
        # 記錄關鍵事件
        self.logger.log_critical_event("system_failure", "系統故障")
        self.logger.log_security_alert("breach_attempt", "high", "安全漏洞嘗試")
        
        self.logger.flush_all()
        
        # 取得關鍵事件
        critical_events = self.aggregator.get_critical_events(hours=1)
        
        # 應該找到關鍵事件
        assert len(critical_events) >= 2
        
        # 檢查事件內容
        event_messages = [event.message for event in critical_events]
        assert any("CRITICAL EVENT" in msg for msg in event_messages)
        assert any("SECURITY ALERT" in msg for msg in event_messages)


class TestLogRotationIntegration:
    """日誌輪轉整合測試"""
    
    def setup_method(self):
        """測試設置"""
        self.temp_dir = tempfile.mkdtemp()
        self.config = LogConfig(
            log_dir=self.temp_dir,
            enable_file_logging=True,
            enable_console_logging=False
        )
        # 設定小的檔案大小以便測試
        self.config.rotation_config.max_bytes = 2048  # 2KB
        self.config.rotation_config.backup_count = 3
        
        self.rotation_manager = LogRotationManager(self.config)
    
    def teardown_method(self):
        """測試清理"""
        self.rotation_manager.stop()
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_automatic_rotation_trigger(self):
        """測試自動輪轉觸發"""
        # 建立大日誌檔案
        log_file = self.config.get_log_file_path(LogCategory.SYSTEM)
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        
        # 寫入超過限制的內容
        with open(log_file, 'w', encoding='utf-8') as f:
            for i in range(100):
                f.write(f"測試日誌行 {i} - " + "x" * 50 + "\n")
        
        # 檢查檔案大小
        file_size = os.path.getsize(log_file)
        assert file_size > self.config.rotation_config.max_bytes
        
        # 執行輪轉檢查
        self.rotation_manager._check_and_rotate_category(LogCategory.SYSTEM)
        
        # 檢查是否產生輪轉檔案
        import glob
        pattern = f"{log_file}.*"
        rotated_files = glob.glob(pattern)
        
        # 應該有輪轉檔案產生
        assert len(rotated_files) > 0
    
    def test_rotation_statistics(self):
        """測試輪轉統計資訊"""
        # 建立一些日誌檔案
        for category in [LogCategory.SYSTEM, LogCategory.API]:
            log_file = self.config.get_log_file_path(category)
            os.makedirs(os.path.dirname(log_file), exist_ok=True)
            
            with open(log_file, 'w', encoding='utf-8') as f:
                f.write("測試日誌內容\n" * 10)
        
        # 取得輪轉統計
        stats = self.rotation_manager.get_rotation_stats()
        
        # 檢查統計結構
        assert 'running' in stats
        assert 'categories' in stats
        
        # 檢查分類統計
        for category in LogCategory:
            assert category.value in stats['categories']
            cat_stats = stats['categories'][category.value]
            assert 'rotation_enabled' in cat_stats
            assert 'current_file_size' in cat_stats


@pytest.fixture
def enhanced_logging_config():
    """增強日誌配置fixture"""
    temp_dir = tempfile.mkdtemp()
    config = LogConfig(
        log_dir=temp_dir,
        log_level=LogLevel.DEBUG,
        enable_file_logging=True,
        enable_console_logging=False,
        enable_structured_logging=True,
        async_logging=False,
        enable_data_masking=True
    )
    
    yield config
    
    shutil.rmtree(temp_dir, ignore_errors=True)


def test_end_to_end_logging_workflow(enhanced_logging_config):
    """端到端日誌工作流程測試"""
    # 建立統一記錄器
    logger = UnifiedLogger(enhanced_logging_config)
    
    try:
        # 1. 記錄各種類型的日誌
        api_logger = logger.get_api_logger('e2e_test')
        security_logger = logger.get_security_logger('e2e_test')
        
        # 記錄正常日誌
        api_logger.info("使用者登入", user_id="user123", request_id="req456")
        
        # 記錄關鍵事件
        logger.log_critical_event("data_breach", "檢測到資料洩露")
        
        # 記錄效能指標
        logger.log_performance_metric("api_response", 250.0, 15.5)
        
        # 記錄安全警報
        logger.log_security_alert("suspicious_activity", "high", "可疑活動")
        
        logger.flush_all()
        
        # 2. 驗證日誌檔案存在且格式正確
        for category in [LogCategory.API, LogCategory.SYSTEM, LogCategory.SECURITY, LogCategory.PERFORMANCE]:
            log_file = enhanced_logging_config.get_log_file_path(category)
            assert os.path.exists(log_file), f"日誌檔案不存在: {category.value}"
            
            # 檢查檔案內容
            with open(log_file, 'r', encoding='utf-8') as f:
                content = f.read()
                assert len(content) > 0, f"日誌檔案為空: {category.value}"
        
        # 3. 測試日誌查詢和聚合
        aggregator = LogAggregator(enhanced_logging_config)
        
        # 查詢所有日誌
        all_logs = aggregator.query_logs(LogQuery(limit=100))
        assert len(all_logs) >= 4, "應該有至少4條日誌記錄"
        
        # 查詢關鍵事件
        critical_events = aggregator.get_critical_events(hours=1)
        assert len(critical_events) >= 2, "應該有至少2個關鍵事件"
        
        # 生成統計報告
        stats = aggregator.get_log_statistics()
        assert stats['total_entries'] >= 4, "統計應該包含至少4條記錄"
        
        # 4. 測試健康檢查
        health_checker = LogHealthChecker(enhanced_logging_config)
        health_status = health_checker.check_log_system_health()
        assert health_status['overall_status'] in ['healthy', 'warning'], "日誌系統應該是健康的"
        
    finally:
        logger.shutdown()


def test_docker_environment_integration():
    """Docker環境整合測試"""
    with patch.dict(os.environ, {
        'DOCKER_CONTAINER': 'true',
        'SERVICE_NAME': 'redteam-api',
        'HOSTNAME': 'container123',
        'ENVIRONMENT': 'production'
    }):
        temp_dir = tempfile.mkdtemp()
        config = LogConfig(
            log_dir=temp_dir,
            enable_file_logging=True,
            enable_console_logging=True
        )
        
        try:
            logger = UnifiedLogger(config)
            
            # 檢查Docker整合是否啟用
            assert logger.docker_integration is not None
            assert logger.docker_integration.is_docker_env == True
            
            # 測試Docker標籤
            test_logger = logger.get_logger('docker_test')
            test_logger.info("Docker環境測試")
            
            logger.flush_all()
            
            # 檢查是否有Docker處理器
            docker_handlers = [name for name in logger.handlers.keys() 
                             if 'docker' in name]
            assert len(docker_handlers) > 0, "應該有Docker處理器"
            
        finally:
            logger.shutdown()
            shutil.rmtree(temp_dir, ignore_errors=True)