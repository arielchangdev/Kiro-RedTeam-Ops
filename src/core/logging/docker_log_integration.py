"""
Docker日誌整合模組
處理Docker環境下的日誌收集和轉發
"""

import os
import json
import logging
from typing import Dict, Any, Optional
from datetime import datetime

from .log_config import LogConfig, LogLevel, LogCategory
from .unified_logger import UnifiedLogger


class DockerLogIntegration:
    """Docker日誌整合器"""
    
    def __init__(self, config: LogConfig):
        self.config = config
        self.is_docker_env = self._detect_docker_environment()
        self.service_name = os.environ.get('SERVICE_NAME', 'redteam-api')
        self.container_id = os.environ.get('HOSTNAME', 'unknown')
        
    def _detect_docker_environment(self) -> bool:
        """檢測是否在Docker環境中運行"""
        return (
            os.path.exists('/.dockerenv') or
            os.environ.get('DOCKER_CONTAINER') == 'true' or
            os.environ.get('KUBERNETES_SERVICE_HOST') is not None
        )
    
    def setup_docker_logging(self, logger: UnifiedLogger) -> None:
        """設定Docker日誌記錄"""
        if not self.is_docker_env:
            return
        
        # 設定Fluentd轉發器
        self._setup_fluentd_handler(logger)
        
        # 設定標準輸出JSON格式
        self._setup_stdout_json_handler(logger)
        
        # 設定健康檢查日誌
        self._setup_health_check_logging(logger)
    
    def _setup_fluentd_handler(self, logger: UnifiedLogger) -> None:
        """設定Fluentd處理器"""
        try:
            from fluent import handler as fluentd_handler
            
            # Fluentd配置
            fluentd_config = {
                'host': os.environ.get('FLUENTD_HOST', 'fluentd'),
                'port': int(os.environ.get('FLUENTD_PORT', '24224')),
                'tag': f'redteam.{self.service_name}',
                'timeout': 3.0,
                'verbose': False
            }
            
            # 建立Fluentd處理器
            handler = fluentd_handler.FluentHandler(
                fluentd_config['tag'],
                host=fluentd_config['host'],
                port=fluentd_config['port'],
                timeout=fluentd_config['timeout']
            )
            
            # 設定格式化器
            formatter = FluentdFormatter(self.service_name, self.container_id)
            handler.setFormatter(formatter)
            
            # 添加到根記錄器
            logging.getLogger().addHandler(handler)
            logger.handlers['fluentd'] = handler
            
        except ImportError:
            # Fluentd不可用時的回退處理
            pass
    
    def _setup_stdout_json_handler(self, logger: UnifiedLogger) -> None:
        """設定標準輸出JSON處理器"""
        # 為Docker環境設定JSON格式的標準輸出
        stdout_handler = logging.StreamHandler()
        
        # 使用Docker優化的JSON格式化器
        formatter = DockerJSONFormatter(
            service_name=self.service_name,
            container_id=self.container_id,
            environment=os.environ.get('ENVIRONMENT', 'development')
        )
        
        stdout_handler.setFormatter(formatter)
        stdout_handler.setLevel(getattr(logging, self.config.log_level.value))
        
        # 只在Docker環境中添加
        if self.is_docker_env:
            logging.getLogger().addHandler(stdout_handler)
            logger.handlers['docker_stdout'] = stdout_handler
    
    def _setup_health_check_logging(self, logger: UnifiedLogger) -> None:
        """設定健康檢查日誌"""
        # 建立健康檢查記錄器
        health_logger = logger.get_logger('health_check', LogCategory.MONITORING)
        
        # 定期記錄健康狀態
        def log_health_status():
            health_logger.info(
                "容器健康檢查",
                extra_data={
                    'service': self.service_name,
                    'container_id': self.container_id,
                    'status': 'healthy',
                    'timestamp': datetime.now().isoformat()
                },
                tags=['health', 'docker']
            )
        
        # 註冊健康檢查函數（可以被定時任務調用）
        self.health_check_logger = log_health_status
    
    def get_docker_metadata(self) -> Dict[str, Any]:
        """取得Docker元數據"""
        return {
            'is_docker': self.is_docker_env,
            'service_name': self.service_name,
            'container_id': self.container_id,
            'environment': os.environ.get('ENVIRONMENT', 'development'),
            'image': os.environ.get('IMAGE_NAME', 'unknown'),
            'version': os.environ.get('IMAGE_VERSION', 'unknown'),
            'kubernetes': {
                'namespace': os.environ.get('KUBERNETES_NAMESPACE'),
                'pod_name': os.environ.get('KUBERNETES_POD_NAME'),
                'node_name': os.environ.get('KUBERNETES_NODE_NAME')
            } if os.environ.get('KUBERNETES_SERVICE_HOST') else None
        }


class FluentdFormatter(logging.Formatter):
    """Fluentd專用格式化器"""
    
    def __init__(self, service_name: str, container_id: str):
        super().__init__()
        self.service_name = service_name
        self.container_id = container_id
    
    def format(self, record: logging.LogRecord) -> str:
        """格式化為Fluentd格式"""
        log_data = {
            'timestamp': datetime.utcfromtimestamp(record.created).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'service': self.service_name,
            'container_id': self.container_id,
            'category': getattr(record, 'category', 'system'),
            'module': record.module,
            'function': record.funcName,
            'line': record.lineno
        }
        
        # 添加請求追蹤資訊
        for field in ['request_id', 'user_id', 'session_id', 'exercise_id']:
            if hasattr(record, field) and getattr(record, field):
                log_data[field] = getattr(record, field)
        
        # 添加額外資料
        if hasattr(record, 'extra_data') and record.extra_data:
            log_data['extra'] = record.extra_data
        
        return json.dumps(log_data, ensure_ascii=False)


class DockerJSONFormatter(logging.Formatter):
    """Docker JSON格式化器"""
    
    def __init__(self, service_name: str, container_id: str, environment: str):
        super().__init__()
        self.service_name = service_name
        self.container_id = container_id
        self.environment = environment
    
    def format(self, record: logging.LogRecord) -> str:
        """格式化為Docker JSON格式"""
        log_data = {
            '@timestamp': datetime.utcfromtimestamp(record.created).isoformat() + 'Z',
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
            'docker': {
                'service': self.service_name,
                'container_id': self.container_id,
                'environment': self.environment
            },
            'source': {
                'module': record.module,
                'function': record.funcName,
                'line': record.lineno
            },
            'process': {
                'pid': record.process,
                'thread': record.thread
            }
        }
        
        # 添加分類
        if hasattr(record, 'category'):
            log_data['category'] = record.category
        
        # 添加關鍵事件標記
        if hasattr(record, 'is_critical_event') and record.is_critical_event:
            log_data['alert'] = {
                'is_critical': True,
                'priority': getattr(record, 'alert_priority', 'HIGH')
            }
        
        # 添加請求追蹤
        trace_fields = ['request_id', 'user_id', 'session_id', 'exercise_id']
        trace_data = {}
        for field in trace_fields:
            if hasattr(record, field) and getattr(record, field):
                trace_data[field] = getattr(record, field)
        
        if trace_data:
            log_data['trace'] = trace_data
        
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
            log_data['extra'] = record.extra_data
        
        # 添加異常資訊
        if record.exc_info:
            log_data['exception'] = {
                'type': record.exc_info[0].__name__,
                'message': str(record.exc_info[1]),
                'traceback': self.formatException(record.exc_info)
            }
        
        return json.dumps(log_data, ensure_ascii=False, separators=(',', ':'))


class LogHealthChecker:
    """日誌健康檢查器"""
    
    def __init__(self, config: LogConfig):
        self.config = config
    
    def check_log_system_health(self) -> Dict[str, Any]:
        """檢查日誌系統健康狀況"""
        health_status = {
            'timestamp': datetime.now().isoformat(),
            'overall_status': 'healthy',
            'checks': {}
        }
        
        # 檢查日誌目錄
        health_status['checks']['log_directory'] = self._check_log_directory()
        
        # 檢查日誌檔案
        health_status['checks']['log_files'] = self._check_log_files()
        
        # 檢查磁碟空間
        health_status['checks']['disk_space'] = self._check_disk_space()
        
        # 檢查日誌輪轉
        health_status['checks']['log_rotation'] = self._check_log_rotation()
        
        # 計算整體狀態
        failed_checks = [name for name, check in health_status['checks'].items() 
                        if not check['status']]
        
        if failed_checks:
            health_status['overall_status'] = 'unhealthy'
            health_status['failed_checks'] = failed_checks
        
        return health_status
    
    def _check_log_directory(self) -> Dict[str, Any]:
        """檢查日誌目錄"""
        try:
            log_dir = self.config.log_dir
            exists = os.path.exists(log_dir)
            writable = os.access(log_dir, os.W_OK) if exists else False
            
            return {
                'status': exists and writable,
                'path': log_dir,
                'exists': exists,
                'writable': writable,
                'message': 'OK' if exists and writable else '日誌目錄不存在或不可寫'
            }
        except Exception as e:
            return {
                'status': False,
                'error': str(e),
                'message': '檢查日誌目錄時發生錯誤'
            }
    
    def _check_log_files(self) -> Dict[str, Any]:
        """檢查日誌檔案"""
        file_status = {}
        all_ok = True
        
        for category in LogCategory:
            log_file = self.config.get_log_file_path(category)
            try:
                if os.path.exists(log_file):
                    stat = os.stat(log_file)
                    file_status[category.value] = {
                        'exists': True,
                        'size': stat.st_size,
                        'modified': datetime.fromtimestamp(stat.st_mtime).isoformat(),
                        'writable': os.access(log_file, os.W_OK)
                    }
                else:
                    file_status[category.value] = {
                        'exists': False,
                        'message': '日誌檔案不存在（正常，會在首次寫入時建立）'
                    }
            except Exception as e:
                file_status[category.value] = {
                    'exists': False,
                    'error': str(e)
                }
                all_ok = False
        
        return {
            'status': all_ok,
            'files': file_status,
            'message': 'OK' if all_ok else '部分日誌檔案檢查失敗'
        }
    
    def _check_disk_space(self) -> Dict[str, Any]:
        """檢查磁碟空間"""
        try:
            import shutil
            
            log_dir = self.config.log_dir
            total, used, free = shutil.disk_usage(log_dir)
            
            free_percent = (free / total) * 100
            warning_threshold = 10  # 10%
            critical_threshold = 5   # 5%
            
            if free_percent < critical_threshold:
                status = False
                message = f'磁碟空間嚴重不足: {free_percent:.1f}%'
            elif free_percent < warning_threshold:
                status = True
                message = f'磁碟空間不足警告: {free_percent:.1f}%'
            else:
                status = True
                message = 'OK'
            
            return {
                'status': status,
                'total_gb': total / (1024**3),
                'used_gb': used / (1024**3),
                'free_gb': free / (1024**3),
                'free_percent': free_percent,
                'message': message
            }
        except Exception as e:
            return {
                'status': False,
                'error': str(e),
                'message': '檢查磁碟空間時發生錯誤'
            }
    
    def _check_log_rotation(self) -> Dict[str, Any]:
        """檢查日誌輪轉"""
        try:
            rotation_status = {}
            all_ok = True
            
            for category in LogCategory:
                if self.config.is_rotation_enabled(category):
                    log_file = self.config.get_log_file_path(category)
                    if os.path.exists(log_file):
                        size = os.path.getsize(log_file)
                        max_size = self.config.rotation_config.max_bytes
                        
                        rotation_status[category.value] = {
                            'enabled': True,
                            'current_size': size,
                            'max_size': max_size,
                            'size_percent': (size / max_size) * 100,
                            'needs_rotation': size >= max_size
                        }
                        
                        if size >= max_size:
                            all_ok = False
                    else:
                        rotation_status[category.value] = {
                            'enabled': True,
                            'file_exists': False
                        }
                else:
                    rotation_status[category.value] = {
                        'enabled': False
                    }
            
            return {
                'status': all_ok,
                'categories': rotation_status,
                'message': 'OK' if all_ok else '部分日誌檔案需要輪轉'
            }
        except Exception as e:
            return {
                'status': False,
                'error': str(e),
                'message': '檢查日誌輪轉時發生錯誤'
            }