"""
日誌格式化器
提供統一的日誌格式化功能
"""

import json
import logging
import traceback
from datetime import datetime
from typing import Dict, Any, Optional, List
import re


class RedTeamLogFormatter(logging.Formatter):
    """Red Team 專用日誌格式化器"""
    
    def __init__(self, 
                 fmt: Optional[str] = None,
                 datefmt: Optional[str] = None,
                 style: str = '%',
                 validate: bool = True,
                 enable_colors: bool = True,
                 enable_structured: bool = False,
                 sensitive_fields: Optional[List[str]] = None):
        
        super().__init__(fmt, datefmt, style, validate)
        
        self.enable_colors = enable_colors
        self.enable_structured = enable_structured
        self.sensitive_fields = sensitive_fields or [
            'password', 'api_key', 'token', 'secret', 'private_key',
            'session_id', 'credit_card', 'ssn', 'id_number'
        ]
        
        # 顏色配置
        self.colors = {
            'DEBUG': '\033[36m',      # 青色
            'INFO': '\033[32m',       # 綠色
            'WARNING': '\033[33m',    # 黃色
            'ERROR': '\033[31m',      # 紅色
            'CRITICAL': '\033[35m',   # 紫色
            'RESET': '\033[0m'        # 重置
        }
        
        # 特殊標記
        self.markers = {
            'SECURITY': '🔒',
            'ERROR': '❌',
            'WARNING': '⚠️',
            'SUCCESS': '✅',
            'INFO': 'ℹ️',
            'DEBUG': '🔍',
            'CRITICAL': '🚨',
            'PERFORMANCE': '⚡',
            'AUDIT': '📋',
            'DATABASE': '🗄️',
            'API': '🌐',
            'EXERCISE': '🎯'
        }
        
        # 關鍵事件標記
        self.critical_markers = {
            'CRITICAL EVENT': '🚨🚨🚨',
            'SECURITY ALERT': '🔒🚨',
            'SYSTEM ERROR': '❌🔥',
            'DATABASE FAILURE': '🗄️💥',
            'AUTHENTICATION FAILURE': '🔐❌',
            'UNAUTHORIZED ACCESS': '🚫👤'
        }
    
    def format(self, record: logging.LogRecord) -> str:
        """格式化日誌記錄"""
        # 添加額外屬性
        self._add_extra_attributes(record)
        
        # 遮罩敏感資料
        self._mask_sensitive_data(record)
        
        if self.enable_structured:
            return self._format_structured(record)
        else:
            return self._format_standard(record)
    
    def _add_extra_attributes(self, record: logging.LogRecord) -> None:
        """添加額外屬性"""
        # 添加時間戳
        if not hasattr(record, 'timestamp'):
            record.timestamp = datetime.utcnow().isoformat()
        
        # 添加分類
        if not hasattr(record, 'category'):
            record.category = getattr(record, 'category', 'system')
        
        # 添加請求ID（如果存在）
        if not hasattr(record, 'request_id'):
            record.request_id = getattr(record, 'request_id', None)
        
        # 添加使用者ID（如果存在）
        if not hasattr(record, 'user_id'):
            record.user_id = getattr(record, 'user_id', None)
        
        # 添加會話ID（如果存在）
        if not hasattr(record, 'session_id'):
            record.session_id = getattr(record, 'session_id', None)
        
        # 添加標記
        if not hasattr(record, 'marker'):
            record.marker = self._get_marker(record)
    
    def _get_marker(self, record: logging.LogRecord) -> str:
        """取得日誌標記"""
        message = getattr(record, 'msg', str(record.getMessage()))
        category = getattr(record, 'category', 'system')
        level = record.levelname
        
        # 檢查關鍵事件標記
        for critical_event, marker in self.critical_markers.items():
            if critical_event in message.upper():
                return marker
        
        # 檢查是否為關鍵事件（由過濾器設定）
        if getattr(record, 'is_critical_event', False):
            return '🚨'
        
        # 根據分類選擇標記
        category_markers = {
            'security': 'SECURITY',
            'api': 'API',
            'database': 'DATABASE',
            'performance': 'PERFORMANCE',
            'audit': 'AUDIT',
            'exercise': 'EXERCISE'
        }
        
        if category in category_markers:
            return self.markers.get(category_markers[category], '')
        
        # 根據級別選擇標記
        level_markers = {
            'CRITICAL': 'CRITICAL',
            'ERROR': 'ERROR',
            'WARNING': 'WARNING',
            'INFO': 'INFO',
            'DEBUG': 'DEBUG'
        }
        
        return self.markers.get(level_markers.get(level, ''), '')
    
    def _mask_sensitive_data(self, record: logging.LogRecord) -> None:
        """遮罩敏感資料"""
        # 遮罩訊息中的敏感資料
        if hasattr(record, 'msg') and isinstance(record.msg, str):
            record.msg = self._mask_string(record.msg)
        
        # 遮罩參數中的敏感資料
        if hasattr(record, 'args') and record.args:
            masked_args = []
            for arg in record.args:
                if isinstance(arg, str):
                    masked_args.append(self._mask_string(arg))
                elif isinstance(arg, dict):
                    masked_args.append(self._mask_dict(arg))
                else:
                    masked_args.append(arg)
            record.args = tuple(masked_args)
    
    def _mask_string(self, text: str) -> str:
        """遮罩字串中的敏感資料"""
        # 遮罩密碼
        text = re.sub(r'password["\']?\s*[:=]\s*["\']?[^"\'\s,}]+', 
                     'password: [MASKED]', text, flags=re.IGNORECASE)
        
        # 遮罩API金鑰
        text = re.sub(r'api[_-]?key["\']?\s*[:=]\s*["\']?[^"\'\s,}]+', 
                     'api_key: [MASKED]', text, flags=re.IGNORECASE)
        
        # 遮罩Token
        text = re.sub(r'token["\']?\s*[:=]\s*["\']?[^"\'\s,}]+', 
                     'token: [MASKED]', text, flags=re.IGNORECASE)
        
        # 遮罩電子郵件
        text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', 
                     '[EMAIL_MASKED]', text)
        
        # 遮罩IP地址（部分）
        text = re.sub(r'\b(\d{1,3}\.\d{1,3}\.\d{1,3}\.)\d{1,3}\b', 
                     r'\1***', text)
        
        return text
    
    def _mask_dict(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """遮罩字典中的敏感資料"""
        masked = {}
        for key, value in data.items():
            if key.lower() in self.sensitive_fields:
                masked[key] = '[MASKED]'
            elif isinstance(value, dict):
                masked[key] = self._mask_dict(value)
            elif isinstance(value, str):
                masked[key] = self._mask_string(value)
            else:
                masked[key] = value
        return masked
    
    def _format_standard(self, record: logging.LogRecord) -> str:
        """標準格式化"""
        # 使用父類格式化
        formatted = super().format(record)
        
        # 添加顏色（如果啟用）
        if self.enable_colors:
            color = self.colors.get(record.levelname, '')
            reset = self.colors.get('RESET', '')
            formatted = f"{color}{formatted}{reset}"
        
        # 添加標記
        marker = getattr(record, 'marker', '')
        if marker:
            formatted = f"{marker} {formatted}"
        
        return formatted
    
    def _format_structured(self, record: logging.LogRecord) -> str:
        """結構化格式化（JSON）"""
        log_data = {
            'timestamp': getattr(record, 'timestamp', datetime.utcnow().isoformat()),
            'level': record.levelname,
            'logger': record.name,
            'category': getattr(record, 'category', 'system'),
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
            'thread': record.thread,
            'process': record.process
        }
        
        # 添加可選欄位
        optional_fields = ['request_id', 'user_id', 'session_id', 'exercise_id']
        for field in optional_fields:
            value = getattr(record, field, None)
            if value:
                log_data[field] = value
        
        # 添加異常資訊
        if record.exc_info:
            log_data['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': traceback.format_exception(*record.exc_info)
            }
        
        # 添加額外資料
        if hasattr(record, 'extra_data'):
            log_data['extra'] = self._mask_dict(record.extra_data)
        
        return json.dumps(log_data, ensure_ascii=False, separators=(',', ':'))
    
    def formatException(self, ei) -> str:
        """格式化異常"""
        return super().formatException(ei)


class JSONFormatter(logging.Formatter):
    """JSON 格式化器"""
    
    def __init__(self, sensitive_fields: Optional[List[str]] = None):
        super().__init__()
        self.sensitive_fields = sensitive_fields or [
            'password', 'api_key', 'token', 'secret'
        ]
    
    def format(self, record: logging.LogRecord) -> str:
        """格式化為JSON"""
        log_data = {
            '@timestamp': datetime.utcfromtimestamp(record.created).isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno,
            'thread': record.thread,
            'process': record.process
        }
        
        # 添加分類資訊
        if hasattr(record, 'category'):
            log_data['category'] = record.category
        
        # 添加請求追蹤資訊
        for field in ['request_id', 'user_id', 'session_id', 'exercise_id']:
            if hasattr(record, field) and getattr(record, field):
                log_data[field] = getattr(record, field)
        
        # 添加Docker標籤
        if hasattr(record, 'docker_labels'):
            log_data['docker'] = record.docker_labels
        
        # 添加關鍵事件標記
        if hasattr(record, 'is_critical_event') and record.is_critical_event:
            log_data['alert'] = {
                'is_critical': True,
                'priority': getattr(record, 'alert_priority', 'HIGH'),
                'timestamp': getattr(record, 'alert_timestamp', '')
            }
        
        # 添加效能資訊
        if hasattr(record, 'duration_ms'):
            log_data['performance'] = {
                'duration_ms': record.duration_ms
            }
            if hasattr(record, 'memory_usage_mb'):
                log_data['performance']['memory_usage_mb'] = record.memory_usage_mb
        
        # 添加標籤
        if hasattr(record, 'tags') and record.tags:
            log_data['tags'] = record.tags
        
        # 添加額外資料
        if hasattr(record, 'extra_data') and record.extra_data:
            log_data['extra'] = self._mask_sensitive_data(record.extra_data)
        
        # 添加異常資訊
        if record.exc_info:
            log_data['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': self.formatException(record.exc_info)
            }
        
        # 遮罩敏感資料
        log_data = self._mask_sensitive_data(log_data)
        
        return json.dumps(log_data, ensure_ascii=False, separators=(',', ':'))
    
    def _mask_sensitive_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """遮罩敏感資料"""
        if isinstance(data, dict):
            return {
                key: '[MASKED]' if key.lower() in self.sensitive_fields 
                else self._mask_sensitive_data(value)
                for key, value in data.items()
            }
        elif isinstance(data, list):
            return [self._mask_sensitive_data(item) for item in data]
        else:
            return data


class CompactFormatter(logging.Formatter):
    """緊湊格式化器"""
    
    def __init__(self):
        super().__init__(
            fmt='%(asctime)s [%(levelname)s] %(name)s: %(message)s',
            datefmt='%H:%M:%S'
        )
    
    def format(self, record: logging.LogRecord) -> str:
        """緊湊格式化"""
        # 縮短日誌名稱
        if len(record.name) > 20:
            record.name = '...' + record.name[-17:]
        
        return super().format(record)