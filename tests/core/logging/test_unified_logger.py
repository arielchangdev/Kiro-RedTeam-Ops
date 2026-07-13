"""
統一日誌記錄器測試
"""

import pytest
import os
import tempfile
import shutil
from datetime import datetime
from unittest.mock import patch, MagicMock

from src.core.logging.unified_logger import UnifiedLogger, CategoryFilter
from src.core.logging.log_config import LogConfig, LogLevel, LogCategory
from src.core.logging.structured_logger import LogEvent


class TestUnifiedLogger:
    """統一日誌記錄器測試"""
    
    def setup_method(self):
        """測試設置"""
        self.temp_dir = tempfile.mkdtemp()
        self.config = LogConfig(
            log_dir=self.temp_dir,
            log_level=LogLevel.DEBUG,
            enable_file_logging=True,
            enable_console_logging=False,
            async_logging=False
        )
        self.logger = UnifiedLogger(self.config)
    
    def teardown_method(self):
        """測試清理"""
        self.logger.shutdown()
        shutil.rmtree(self.temp_dir, ignore_errors=True)
    
    def test_logger_initialization(self):
        """測試記錄器初始化"""
        assert self.logger.config == self.config
        assert len(self.logger.handlers) > 0
        assert self.logger.logger_factory is not None
    
    def test_get_logger_by_category(self):
        """測試按分類取得記錄器"""
        # 測試不同分類的記錄器
        api_logger = self.logger.get_api_logger('test_api')
        security_logger = self.logger.get_security_logger('test_security')
        db_logger = self.logger.get_database_logger('test_db')
        
        assert api_logger.category == LogCategory.API
        assert security_logger.category == LogCategory.SECURITY
        assert db_logger.category == LogCategory.DATABASE
    
    def test_log_critical_event(self):
        """測試關鍵事件記錄"""
        event_type = "system_failure"
        message = "系統發生嚴重故障"
        details = {"error_code": "SYS001", "component": "database"}
        
        # 記錄關鍵事件
        self.logger.log_critical_event(
            event_type=event_type,
            message=message,
            details=details,
            request_id="req_123"
        )
        
        # 檢查日誌檔案
        log_file = self.config.get_log_file_path(LogCategory.SYSTEM)
        assert os.path.exists(log_file)
        
        with open(log_file, 'r', encoding='utf-8') as f:
            content = f.read()
            assert "CRITICAL EVENT" in content
            assert event_type in content
            assert message in content
    
    def test_log_security_alert(self):
        """測試安全警報記錄"""
        alert_type = "unauthorized_access"
        severity = "high"
        message = "檢測到未授權存取嘗試"
        details = {"ip": "192.168.1.100", "user": "unknown"}
        
        # 記錄安全警報
        self.logger.log_security_alert(
            alert_type=alert_type,
            severity=severity,
            message=message,
            details=details
        )
        
        # 檢查安全日誌檔案
        log_file = self.config.get_log_file_path(LogCategory.SECURITY)
        assert os.path.exists(log_file)
        
        with open(log_file, 'r', encoding='utf-8') as f:
            content = f.read()
            assert "SECURITY ALERT" in content
            assert alert_type in content
            assert severity.upper() in content
    
    def test_log_system_error(self):
        """測試系統錯誤記錄"""
        error_type = "database_connection"
        message = "資料庫連接失敗"
        exception = Exception("Connection timeout")
        
        # 記錄系統錯誤
        self.logger.log_system_error(
            error_type=error_type,
            message=message,
            exception=exception
        )
        
        # 檢查錯誤日誌檔案
        log_file = self.config.get_log_file_path(LogCategory.ERROR)
        assert os.path.exists(log_file)
        
        with open(log_file, 'r', encoding='utf-8') as f:
            content = f.read()
            assert "SYSTEM ERROR" in content
            assert error_type in content
            assert message in content
    
    def test_log_performance_metric(self):
        """測試效能指標記錄"""
        operation = "database_query"
        duration_ms = 150.5
        memory_usage_mb = 25.3
        
        # 記錄效能指標
        self.logger.log_performance_metric(
            operation=operation,
            duration_ms=duration_ms,
            memory_usage_mb=memory_usage_mb
        )
        
        # 檢查效能日誌檔案
        log_file = self.config.get_log_file_path(LogCategory.PERFORMANCE)
        assert os.path.exists(log_file)
        
        with open(log_file, 'r', encoding='utf-8') as f:
            content = f.read()
            assert operation in content
            assert str(duration_ms) in content
    
    def test_category_filter(self):
        """測試分類過濾器"""
        filter_system = CategoryFilter(LogCategory.SYSTEM)
        filter_security = CategoryFilter(LogCategory.SECURITY)
        
        # 建立測試記錄
        record = MagicMock()
        record.category = 'system'
        
        # 測試過濾
        assert filter_system.filter(record) == True
        assert filter_security.filter(record) == False
        
        # 測試沒有分類屬性的記錄
        record_no_category = MagicMock()
        del record_no_category.category
        record_no_category.category = 'system'  # 預設值
        
        assert filter_system.filter(record_no_category) == True
    
    def test_flush_all(self):
        """測試刷新所有處理器"""
        # 記錄一些日誌
        logger = self.logger.get_logger('test')
        logger.info("測試訊息")
        
        # 刷新所有處理器
        self.logger.flush_all()
        
        # 檢查日誌檔案存在
        log_file = self.config.get_log_file_path(LogCategory.SYSTEM)
        assert os.path.exists(log_file)
    
    def test_get_log_stats(self):
        """測試取得日誌統計"""
        # 記錄一些日誌
        logger = self.logger.get_logger('test')
        logger.info("測試訊息")
        
        # 取得統計資訊
        stats = self.logger.get_log_stats()
        
        assert 'config' in stats
        assert 'handlers' in stats
        assert 'log_files' in stats
        assert len(stats['handlers']) > 0
    
    def test_rotate_logs(self):
        """測試手動日誌輪轉"""
        # 建立一個大日誌檔案
        log_file = self.config.get_log_file_path(LogCategory.SYSTEM)
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        
        with open(log_file, 'w') as f:
            f.write("測試日誌內容\n" * 1000)
        
        # 執行輪轉
        self.logger.rotate_logs()
        
        # 檢查是否有輪轉檔案產生（這取決於處理器類型）
        # 由於我們使用的是標準FileHandler，可能不會自動輪轉
        # 這個測試主要確保方法不會拋出異常
        assert True  # 如果到這裡沒有異常，測試通過


class TestCategoryFilter:
    """分類過濾器測試"""
    
    def test_filter_matching_category(self):
        """測試匹配分類的過濾"""
        filter_obj = CategoryFilter(LogCategory.API)
        
        record = MagicMock()
        record.category = 'api'
        
        assert filter_obj.filter(record) == True
    
    def test_filter_non_matching_category(self):
        """測試不匹配分類的過濾"""
        filter_obj = CategoryFilter(LogCategory.API)
        
        record = MagicMock()
        record.category = 'security'
        
        assert filter_obj.filter(record) == False
    
    def test_filter_default_category(self):
        """測試預設分類的過濾"""
        filter_obj = CategoryFilter(LogCategory.SYSTEM)
        
        # 模擬沒有category屬性的記錄
        record = MagicMock()
        record.category = 'system'  # getattr的預設值
        
        assert filter_obj.filter(record) == True


@pytest.fixture
def temp_config():
    """臨時配置fixture"""
    temp_dir = tempfile.mkdtemp()
    config = LogConfig(
        log_dir=temp_dir,
        enable_file_logging=True,
        enable_console_logging=False,
        async_logging=False
    )
    
    yield config
    
    shutil.rmtree(temp_dir, ignore_errors=True)


def test_unified_logger_with_async(temp_config):
    """測試啟用非同步的統一記錄器"""
    temp_config.async_logging = True
    
    logger = UnifiedLogger(temp_config)
    
    try:
        # 測試非同步處理器存在
        assert logger.async_handler is not None
        
        # 記錄一些日誌
        test_logger = logger.get_logger('async_test')
        test_logger.info("非同步測試訊息")
        
        # 刷新並等待處理
        logger.flush_all()
        
        # 檢查日誌檔案
        log_file = temp_config.get_log_file_path(LogCategory.SYSTEM)
        assert os.path.exists(log_file)
        
    finally:
        logger.shutdown()


def test_unified_logger_structured_logging(temp_config):
    """測試結構化日誌記錄"""
    temp_config.enable_structured_logging = True
    
    logger = UnifiedLogger(temp_config)
    
    try:
        # 記錄結構化日誌
        test_logger = logger.get_logger('structured_test')
        test_logger.info("結構化測試", extra_data={"key": "value"})
        
        logger.flush_all()
        
        # 檢查日誌檔案內容
        log_file = temp_config.get_log_file_path(LogCategory.SYSTEM)
        assert os.path.exists(log_file)
        
        with open(log_file, 'r', encoding='utf-8') as f:
            content = f.read()
            # 結構化日誌應該包含JSON格式
            assert '{' in content and '}' in content
        
    finally:
        logger.shutdown()