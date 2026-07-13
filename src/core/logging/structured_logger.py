"""
結構化日誌記錄器
提供結構化的日誌記錄功能
"""

import json
import logging
import uuid
from datetime import datetime
from dataclasses import dataclass, asdict, field
from typing import Dict, Any, Optional, List, Union
from enum import Enum
import threading
import queue
import time
import asyncio
from concurrent.futures import ThreadPoolExecutor

from .log_config import LogLevel, LogCategory


@dataclass
class LogEvent:
    """日誌事件資料結構"""
    
    # 基本資訊
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    level: LogLevel = LogLevel.INFO
    category: LogCategory = LogCategory.SYSTEM
    
    # 訊息資訊
    message: str = ""
    logger_name: str = ""
    
    # 位置資訊
    module: str = ""
    function: str = ""
    line_number: int = 0
    
    # 執行環境
    thread_id: int = field(default_factory=threading.get_ident)
    process_id: int = field(default_factory=lambda: __import__('os').getpid())
    
    # 請求追蹤
    request_id: Optional[str] = None
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    exercise_id: Optional[str] = None
    
    # 額外資料
    extra_data: Dict[str, Any] = field(default_factory=dict)
    tags: List[str] = field(default_factory=list)
    
    # 效能資訊
    duration_ms: Optional[float] = None
    memory_usage_mb: Optional[float] = None
    
    # 錯誤資訊
    exception_type: Optional[str] = None
    exception_message: Optional[str] = None
    stack_trace: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """轉換為字典"""
        data = asdict(self)
        data['timestamp'] = self.timestamp.isoformat()
        data['level'] = self.level.value
        data['category'] = self.category.value
        return data
    
    def to_json(self) -> str:
        """轉換為JSON字串"""
        return json.dumps(self.to_dict(), ensure_ascii=False, separators=(',', ':'))
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LogEvent':
        """從字典建立事件"""
        if 'timestamp' in data and isinstance(data['timestamp'], str):
            data['timestamp'] = datetime.fromisoformat(data['timestamp'])
        if 'level' in data:
            data['level'] = LogLevel(data['level'])
        if 'category' in data:
            data['category'] = LogCategory(data['category'])
        return cls(**data)


class AsyncLogHandler:
    """非同步日誌處理器"""
    
    def __init__(self, buffer_size: int = 1000, flush_interval: float = 1.0):
        self.buffer_size = buffer_size
        self.flush_interval = flush_interval
        self.log_queue = queue.Queue(maxsize=buffer_size)
        self.handlers: List[logging.Handler] = []
        self.running = False
        self.worker_thread: Optional[threading.Thread] = None
        self.executor = ThreadPoolExecutor(max_workers=2)
    
    def add_handler(self, handler: logging.Handler) -> None:
        """添加處理器"""
        self.handlers.append(handler)
    
    def start(self) -> None:
        """啟動非同步處理"""
        if not self.running:
            self.running = True
            self.worker_thread = threading.Thread(target=self._worker_loop, daemon=True)
            self.worker_thread.start()
    
    def stop(self) -> None:
        """停止非同步處理"""
        self.running = False
        if self.worker_thread:
            self.worker_thread.join(timeout=5.0)
        self.executor.shutdown(wait=True)
    
    def emit(self, event: LogEvent) -> None:
        """發送日誌事件"""
        try:
            self.log_queue.put_nowait(event)
        except queue.Full:
            # 如果佇列滿了，直接處理（阻塞模式）
            self._process_event(event)
    
    def _worker_loop(self) -> None:
        """工作執行緒迴圈"""
        events_buffer = []
        last_flush = time.time()
        
        while self.running:
            try:
                # 嘗試取得事件
                try:
                    event = self.log_queue.get(timeout=0.1)
                    events_buffer.append(event)
                except queue.Empty:
                    pass
                
                # 檢查是否需要刷新
                current_time = time.time()
                should_flush = (
                    len(events_buffer) >= self.buffer_size or
                    (events_buffer and current_time - last_flush >= self.flush_interval)
                )
                
                if should_flush:
                    self._flush_events(events_buffer)
                    events_buffer.clear()
                    last_flush = current_time
                    
            except Exception as e:
                print(f"日誌處理錯誤: {e}")
        
        # 處理剩餘事件
        if events_buffer:
            self._flush_events(events_buffer)
    
    def _flush_events(self, events: List[LogEvent]) -> None:
        """刷新事件到處理器"""
        for event in events:
            self.executor.submit(self._process_event, event)
    
    def _process_event(self, event: LogEvent) -> None:
        """處理單個事件"""
        # 轉換為LogRecord
        record = self._event_to_record(event)
        
        # 發送到所有處理器
        for handler in self.handlers:
            try:
                handler.emit(record)
            except Exception as e:
                print(f"處理器錯誤: {e}")
    
    def _event_to_record(self, event: LogEvent) -> logging.LogRecord:
        """轉換事件為LogRecord"""
        record = logging.LogRecord(
            name=event.logger_name,
            level=getattr(logging, event.level.value),
            pathname="",
            lineno=event.line_number,
            msg=event.message,
            args=(),
            exc_info=None
        )
        
        # 添加額外屬性
        record.category = event.category.value
        record.event_id = event.event_id
        record.request_id = event.request_id
        record.user_id = event.user_id
        record.session_id = event.session_id
        record.exercise_id = event.exercise_id
        record.extra_data = event.extra_data
        record.tags = event.tags
        record.duration_ms = event.duration_ms
        record.memory_usage_mb = event.memory_usage_mb
        
        return record


class StructuredLogger:
    """結構化日誌記錄器"""
    
    def __init__(self, 
                 name: str,
                 category: LogCategory = LogCategory.SYSTEM,
                 async_handler: Optional[AsyncLogHandler] = None):
        
        self.name = name
        self.category = category
        self.async_handler = async_handler
        self.context: Dict[str, Any] = {}
        
        # 建立標準logger
        self.logger = logging.getLogger(name)
    
    def set_context(self, **kwargs) -> None:
        """設定上下文資訊"""
        self.context.update(kwargs)
    
    def clear_context(self) -> None:
        """清除上下文資訊"""
        self.context.clear()
    
    def with_context(self, **kwargs) -> 'StructuredLogger':
        """建立帶有上下文的新logger"""
        new_logger = StructuredLogger(self.name, self.category, self.async_handler)
        new_logger.context = {**self.context, **kwargs}
        return new_logger
    
    def _create_event(self, 
                     level: LogLevel,
                     message: str,
                     **kwargs) -> LogEvent:
        """建立日誌事件"""
        
        # 取得呼叫者資訊
        import inspect
        frame = inspect.currentframe()
        try:
            # 向上找到呼叫者
            caller_frame = frame.f_back.f_back
            module = caller_frame.f_globals.get('__name__', '')
            function = caller_frame.f_code.co_name
            line_number = caller_frame.f_lineno
        finally:
            del frame
        
        # 合併上下文和額外資料
        extra_data = {**self.context, **kwargs.get('extra_data', {})}
        
        return LogEvent(
            level=level,
            category=self.category,
            message=message,
            logger_name=self.name,
            module=module,
            function=function,
            line_number=line_number,
            request_id=kwargs.get('request_id') or self.context.get('request_id'),
            user_id=kwargs.get('user_id') or self.context.get('user_id'),
            session_id=kwargs.get('session_id') or self.context.get('session_id'),
            exercise_id=kwargs.get('exercise_id') or self.context.get('exercise_id'),
            extra_data=extra_data,
            tags=kwargs.get('tags', []),
            duration_ms=kwargs.get('duration_ms'),
            memory_usage_mb=kwargs.get('memory_usage_mb'),
            exception_type=kwargs.get('exception_type'),
            exception_message=kwargs.get('exception_message'),
            stack_trace=kwargs.get('stack_trace')
        )
    
    def _emit_event(self, event: LogEvent) -> None:
        """發送事件"""
        if self.async_handler:
            self.async_handler.emit(event)
        else:
            # 同步處理
            record = self._event_to_record(event)
            self.logger.handle(record)
    
    def _event_to_record(self, event: LogEvent) -> logging.LogRecord:
        """轉換事件為LogRecord"""
        record = logging.LogRecord(
            name=event.logger_name,
            level=getattr(logging, event.level.value),
            pathname="",
            lineno=event.line_number,
            msg=event.message,
            args=(),
            exc_info=None
        )
        
        # 添加額外屬性
        for attr, value in event.to_dict().items():
            setattr(record, attr, value)
        
        return record
    
    def debug(self, message: str, **kwargs) -> None:
        """記錄DEBUG級別日誌"""
        event = self._create_event(LogLevel.DEBUG, message, **kwargs)
        self._emit_event(event)
    
    def info(self, message: str, **kwargs) -> None:
        """記錄INFO級別日誌"""
        event = self._create_event(LogLevel.INFO, message, **kwargs)
        self._emit_event(event)
    
    def warning(self, message: str, **kwargs) -> None:
        """記錄WARNING級別日誌"""
        event = self._create_event(LogLevel.WARNING, message, **kwargs)
        self._emit_event(event)
    
    def error(self, message: str, **kwargs) -> None:
        """記錄ERROR級別日誌"""
        event = self._create_event(LogLevel.ERROR, message, **kwargs)
        self._emit_event(event)
    
    def critical(self, message: str, **kwargs) -> None:
        """記錄CRITICAL級別日誌"""
        event = self._create_event(LogLevel.CRITICAL, message, **kwargs)
        self._emit_event(event)
    
    def exception(self, message: str, exc_info=None, **kwargs) -> None:
        """記錄異常日誌"""
        import traceback
        
        if exc_info is None:
            exc_info = __import__('sys').exc_info()
        
        if exc_info[0] is not None:
            kwargs['exception_type'] = exc_info[0].__name__
            kwargs['exception_message'] = str(exc_info[1])
            kwargs['stack_trace'] = ''.join(traceback.format_exception(*exc_info))
        
        event = self._create_event(LogLevel.ERROR, message, **kwargs)
        self._emit_event(event)
    
    def log_performance(self, 
                       operation: str,
                       duration_ms: float,
                       memory_usage_mb: Optional[float] = None,
                       **kwargs) -> None:
        """記錄效能日誌"""
        message = f"效能指標: {operation} 耗時 {duration_ms:.2f}ms"
        if memory_usage_mb:
            message += f", 記憶體使用 {memory_usage_mb:.2f}MB"
        
        kwargs['duration_ms'] = duration_ms
        kwargs['memory_usage_mb'] = memory_usage_mb
        kwargs['tags'] = kwargs.get('tags', []) + ['performance']
        
        event = self._create_event(LogLevel.INFO, message, **kwargs)
        event.category = LogCategory.PERFORMANCE
        self._emit_event(event)
    
    def log_security_event(self, 
                          event_type: str,
                          severity: str,
                          details: Dict[str, Any],
                          **kwargs) -> None:
        """記錄安全事件"""
        message = f"安全事件: {event_type} (嚴重程度: {severity})"
        
        kwargs['extra_data'] = {**kwargs.get('extra_data', {}), **details}
        kwargs['tags'] = kwargs.get('tags', []) + ['security', event_type]
        
        # 根據嚴重程度選擇日誌級別
        level_map = {
            'low': LogLevel.INFO,
            'medium': LogLevel.WARNING,
            'high': LogLevel.ERROR,
            'critical': LogLevel.CRITICAL
        }
        level = level_map.get(severity.lower(), LogLevel.WARNING)
        
        event = self._create_event(level, message, **kwargs)
        event.category = LogCategory.SECURITY
        self._emit_event(event)


class LoggerFactory:
    """日誌記錄器工廠"""
    
    def __init__(self, async_handler: Optional[AsyncLogHandler] = None):
        self.async_handler = async_handler
        self.loggers: Dict[str, StructuredLogger] = {}
    
    def get_logger(self, 
                   name: str,
                   category: LogCategory = LogCategory.SYSTEM) -> StructuredLogger:
        """取得日誌記錄器"""
        key = f"{name}:{category.value}"
        if key not in self.loggers:
            self.loggers[key] = StructuredLogger(name, category, self.async_handler)
        return self.loggers[key]
    
    def get_api_logger(self, name: str) -> StructuredLogger:
        """取得API日誌記錄器"""
        return self.get_logger(name, LogCategory.API)
    
    def get_security_logger(self, name: str) -> StructuredLogger:
        """取得安全日誌記錄器"""
        return self.get_logger(name, LogCategory.SECURITY)
    
    def get_database_logger(self, name: str) -> StructuredLogger:
        """取得資料庫日誌記錄器"""
        return self.get_logger(name, LogCategory.DATABASE)
    
    def get_exercise_logger(self, name: str) -> StructuredLogger:
        """取得演練日誌記錄器"""
        return self.get_logger(name, LogCategory.EXERCISE)


# 全域工廠實例
logger_factory = LoggerFactory()