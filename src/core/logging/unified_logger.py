"""
統一日誌記錄器 - 簡化版本
整合所有日誌功能的主要介面
"""

import os
import sys
import logging
import logging.handlers
from typing import Dict, Optional, Any, List
from datetime import datetime

from .log_config import LogConfig, LogLevel, LogCategory, log_config_manager
from .log_formatter import RedTeamLogFormatter, JSONFormatter, CompactFormatter
from .structured_logger import StructuredLogger, AsyncLogHandler, LoggerFactory


class UnifiedLogger:
    """統一日誌記錄器 - 整合所有日誌功能的主要介面"""
    
    def __init__(self, config: Optional[LogConfig] = None):
        self.config = config or log_config_manager.get_config()
        self.handlers: Dict[str, logging.Handler] = {}
        self.loggers: Dict[str, logging.Logger] = {}
        self.async_handler: Optional[AsyncLogHandler] = None
        self.logger_factory: Optional[LoggerFactory] = None
        
        # 初始化日誌系統
        self._setup_logging()
    
    def _setup_logging(self) -> None:
        """設定日誌系統"""
        # 建立日誌目錄
        os.makedirs(self.config.log_dir, exist_ok=True)
        
        # 設定根日誌記錄器
        root_logger = logging.getLogger()
        root_logger.setLevel(getattr(logging, self.config.log_level.value))
        
        # 清除現有處理器
        root_logger.handlers.clear()
        
        # 設定非同步處理器（如果啟用）
        if self.config.async_logging:
            self.async_handler = AsyncLogHandler(
                buffer_size=self.config.buffer_size,
                flush_interval=self.config.flush_interval
            )
            self.logger_factory = LoggerFactory(self.async_handler)
        else:
            self.logger_factory = LoggerFactory()
        
        # 設定控制台處理器
        if self.config.enable_console_logging:
            self._setup_console_handler()
        
        # 設定檔案處理器
        if self.config.enable_file_logging:
            self._setup_file_handlers()
        
        # 啟動非同步處理器
        if self.async_handler:
            self.async_handler.start()
    
    def _setup_console_handler(self) -> None:
        """設定控制台處理器"""
        console_handler = logging.StreamHandler(sys.stdout)
        
        # 使用緊湊格式化器
        formatter = CompactFormatter()
        console_handler.setFormatter(formatter)
        
        # 設定級別
        console_handler.setLevel(getattr(logging, self.config.log_level.value))
        
        # 添加到根記錄器
        logging.getLogger().addHandler(console_handler)
        
        # 添加到非同步處理器
        if self.async_handler:
            self.async_handler.add_handler(console_handler)
        
        self.handlers['console'] = console_handler
    
    def _setup_file_handlers(self) -> None:
        """設定檔案處理器"""
        for category, config in self.config.category_configs.items():
            self._setup_category_handler(category, config)
    
    def _setup_category_handler(self, category: LogCategory, config: Dict[str, Any]) -> None:
        """設定分類處理器"""
        log_file = self.config.get_log_file_path(category)
        
        # 建立目錄
        os.makedirs(os.path.dirname(log_file), exist_ok=True)
        
        # 選擇處理器類型
        if self.config.is_rotation_enabled(category):
            handler = logging.handlers.RotatingFileHandler(
                filename=log_file,
                maxBytes=self.config.rotation_config.max_bytes,
                backupCount=self.config.rotation_config.backup_count,
                encoding=self.config.rotation_config.encoding
            )
        else:
            handler = logging.FileHandler(
                filename=log_file,
                encoding=self.config.rotation_config.encoding
            )
        
        # 設定格式化器
        if self.config.enable_structured_logging:
            formatter = JSONFormatter(sensitive_fields=self.config.sensitive_fields)
        else:
            formatter = RedTeamLogFormatter(
                fmt=self.config.log_format,
                datefmt=self.config.date_format,
                enable_colors=False,
                enable_structured=False,
                sensitive_fields=self.config.sensitive_fields
            )
        
        handler.setFormatter(formatter)
        
        # 設定級別
        level = self.config.get_category_level(category)
        handler.setLevel(getattr(logging, level.value))
        
        # 添加過濾器（只記錄特定分類）
        handler.addFilter(CategoryFilter(category))
        
        # 添加到根記錄器
        logging.getLogger().addHandler(handler)
        
        # 添加到非同步處理器
        if self.async_handler:
            self.async_handler.add_handler(handler)
        
        self.handlers[f'file_{category.value}'] = handler
    
    def get_logger(self, name: str, category: LogCategory = LogCategory.SYSTEM) -> StructuredLogger:
        """取得結構化日誌記錄器"""
        if self.logger_factory:
            return self.logger_factory.get_logger(name, category)
        else:
            return StructuredLogger(name, category)
    
    def get_api_logger(self, name: str) -> StructuredLogger:
        """取得API日誌記錄器"""
        return self.get_logger(name, LogCategory.API)
    
    def get_security_logger(self, name: str) -> StructuredLogger:
        """取得安全日誌記錄器"""
        return self.get_logger(name, LogCategory.SECURITY)
    
    def get_database_logger(self, name: str) -> StructuredLogger:
        """取得資料庫日誌記錄器"""
        return self.get_logger(name, LogCategory.DATABASE)
    
    def log_critical_event(self, 
                          event_type: str,
                          message: str,
                          details: Optional[Dict[str, Any]] = None,
                          **kwargs) -> None:
        """記錄關鍵事件（帶特殊標記）"""
        logger = self.get_logger('critical_events', LogCategory.SYSTEM)
        
        # 添加特殊標記
        marked_message = f"🚨 CRITICAL EVENT: {event_type} - {message}"
        
        logger.critical(
            marked_message,
            extra_data=details or {},
            tags=['critical', 'alert', event_type],
            **kwargs
        )
    
    def log_security_alert(self,
                          alert_type: str,
                          severity: str,
                          message: str,
                          details: Optional[Dict[str, Any]] = None,
                          **kwargs) -> None:
        """記錄安全警報（帶特殊標記）"""
        logger = self.get_security_logger('security_alerts')
        
        # 添加特殊標記
        marked_message = f"🔒 SECURITY ALERT [{severity.upper()}]: {alert_type} - {message}"
        
        # 根據嚴重程度選擇日誌級別
        level_map = {
            'low': 'info',
            'medium': 'warning', 
            'high': 'error',
            'critical': 'critical'
        }
        
        log_method = getattr(logger, level_map.get(severity.lower(), 'warning'))
        log_method(
            marked_message,
            extra_data=details or {},
            tags=['security', 'alert', alert_type],
            **kwargs
        )
    
    def log_system_error(self,
                        error_type: str,
                        message: str,
                        exception: Optional[Exception] = None,
                        details: Optional[Dict[str, Any]] = None,
                        **kwargs) -> None:
        """記錄系統錯誤（帶特殊標記）"""
        logger = self.get_logger('system_errors', LogCategory.ERROR)
        
        # 添加特殊標記
        marked_message = f"❌ SYSTEM ERROR: {error_type} - {message}"
        
        if exception:
            logger.exception(
                marked_message,
                exc_info=(type(exception), exception, exception.__traceback__),
                extra_data=details or {},
                tags=['error', 'system', error_type],
                **kwargs
            )
        else:
            logger.error(
                marked_message,
                extra_data=details or {},
                tags=['error', 'system', error_type],
                **kwargs
            )
    
    def log_performance_metric(self,
                              operation: str,
                              duration_ms: float,
                              memory_usage_mb: Optional[float] = None,
                              details: Optional[Dict[str, Any]] = None,
                              **kwargs) -> None:
        """記錄效能指標（帶特殊標記）"""
        logger = self.get_logger('performance_metrics', LogCategory.PERFORMANCE)
        
        logger.log_performance(
            operation=operation,
            duration_ms=duration_ms,
            memory_usage_mb=memory_usage_mb,
            extra_data=details or {},
            **kwargs
        )
    
    def flush_all(self) -> None:
        """刷新所有處理器"""
        for handler in self.handlers.values():
            if hasattr(handler, 'flush'):
                handler.flush()
        
        if self.async_handler:
            import time
            time.sleep(self.config.flush_interval + 0.1)
    
    def shutdown(self) -> None:
        """關閉日誌系統"""
        self.flush_all()
        
        if self.async_handler:
            self.async_handler.stop()
        
        for handler in self.handlers.values():
            handler.close()
        
        self.handlers.clear()
    
    def get_log_stats(self) -> Dict[str, Any]:
        """取得日誌統計資訊"""
        stats = {
            'config': self.config.to_dict(),
            'handlers': list(self.handlers.keys()),
            'log_files': {}
        }
        
        for category in LogCategory:
            log_file = self.config.get_log_file_path(category)
            if os.path.exists(log_file):
                stat = os.stat(log_file)
                stats['log_files'][category.value] = {
                    'path': log_file,
                    'size_bytes': stat.st_size,
                    'modified': datetime.fromtimestamp(stat.st_mtime).isoformat()
                }
        
        return stats


class CategoryFilter(logging.Filter):
    """分類過濾器 - 只允許特定分類的日誌通過"""
    
    def __init__(self, category: LogCategory):
        super().__init__()
        self.category = category
    
    def filter(self, record: logging.LogRecord) -> bool:
        """過濾日誌記錄"""
        record_category = getattr(record, 'category', 'system')
        return record_category == self.category.value


class CriticalEventFilter(logging.Filter):
    """關鍵事件過濾器 - 為關鍵事件添加特殊標記"""
    
    CRITICAL_KEYWORDS = [
        'CRITICAL EVENT', 'SECURITY ALERT', 'SYSTEM ERROR',
        'DATABASE FAILURE', 'AUTHENTICATION FAILURE', 'UNAUTHORIZED ACCESS'
    ]
    
    def filter(self, record: logging.LogRecord) -> bool:
        """檢查並標記關鍵事件"""
        message = getattr(record, 'msg', str(record.getMessage()))
        
        # 檢查是否為關鍵事件
        is_critical = any(keyword in message.upper() for keyword in self.CRITICAL_KEYWORDS)
        
        if is_critical:
            record.is_critical_event = True
            record.alert_priority = 'HIGH'
            record.alert_timestamp = datetime.now().isoformat()
        else:
            record.is_critical_event = False
            record.alert_priority = 'NORMAL'
        
        return True


class DockerLabelFilter(logging.Filter):
    """Docker標籤過濾器 - 為Docker環境添加標籤"""
    
    def __init__(self):
        super().__init__()
        self.service_name = os.environ.get('SERVICE_NAME', 'redteam-api')
        self.container_id = os.environ.get('HOSTNAME', 'unknown')
        self.environment = os.environ.get('ENVIRONMENT', 'development')
    
    def filter(self, record: logging.LogRecord) -> bool:
        """添加Docker標籤到日誌記錄"""
        record.service_name = self.service_name
        record.container_id = self.container_id
        record.environment = self.environment
        record.docker_labels = {
            'service': self.service_name,
            'container': self.container_id,
            'environment': self.environment
        }
        return True


# 全域統一日誌記錄器實例
unified_logger = UnifiedLogger()