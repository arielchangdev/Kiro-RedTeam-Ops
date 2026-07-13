"""
日誌配置管理
統一管理所有服務的日誌配置
"""

import os
import json
from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional, List
from enum import Enum


class LogLevel(Enum):
    """日誌級別"""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogCategory(Enum):
    """日誌分類"""
    SYSTEM = "system"
    SECURITY = "security"
    API = "api"
    DATABASE = "database"
    MONITORING = "monitoring"
    EXERCISE = "exercise"
    AUDIT = "audit"
    PERFORMANCE = "performance"
    ERROR = "error"


@dataclass
class LogRotationConfig:
    """日誌輪轉配置"""
    max_bytes: int = 10 * 1024 * 1024  # 10MB
    backup_count: int = 5
    when: str = "midnight"  # 輪轉時間: midnight, H, D, W0-W6
    interval: int = 1
    encoding: str = "utf-8"
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class LogConfig:
    """統一日誌配置"""
    
    # 基本配置
    log_level: LogLevel = LogLevel.INFO
    log_format: str = "%(asctime)s - %(name)s - %(levelname)s - [%(category)s] - %(message)s"
    date_format: str = "%Y-%m-%d %H:%M:%S"
    
    # 檔案配置
    log_dir: str = "logs"
    enable_file_logging: bool = True
    enable_console_logging: bool = True
    
    # 結構化日誌
    enable_structured_logging: bool = True
    structured_format: str = "json"  # json, logfmt
    
    # 輪轉配置
    rotation_config: LogRotationConfig = None
    
    # 分類配置
    category_configs: Dict[LogCategory, Dict[str, Any]] = None
    
    # 敏感資料遮罩
    enable_data_masking: bool = True
    sensitive_fields: List[str] = None
    
    # 效能配置
    async_logging: bool = True
    buffer_size: int = 1000
    flush_interval: float = 1.0
    
    def __post_init__(self):
        if self.rotation_config is None:
            self.rotation_config = LogRotationConfig()
            
        if self.category_configs is None:
            self.category_configs = self._get_default_category_configs()
            
        if self.sensitive_fields is None:
            self.sensitive_fields = [
                'password', 'api_key', 'token', 'secret', 'private_key',
                'session_id', 'credit_card', 'ssn', 'id_number'
            ]
    
    def _get_default_category_configs(self) -> Dict[LogCategory, Dict[str, Any]]:
        """取得預設分類配置"""
        return {
            LogCategory.SYSTEM: {
                "level": LogLevel.INFO,
                "file": "system.log",
                "enable_rotation": True
            },
            LogCategory.SECURITY: {
                "level": LogLevel.WARNING,
                "file": "security.log",
                "enable_rotation": True,
                "enable_alerting": True
            },
            LogCategory.API: {
                "level": LogLevel.INFO,
                "file": "api.log",
                "enable_rotation": True,
                "include_request_id": True
            },
            LogCategory.DATABASE: {
                "level": LogLevel.WARNING,
                "file": "database.log",
                "enable_rotation": True,
                "mask_queries": True
            },
            LogCategory.MONITORING: {
                "level": LogLevel.INFO,
                "file": "monitoring.log",
                "enable_rotation": True
            },
            LogCategory.EXERCISE: {
                "level": LogLevel.INFO,
                "file": "exercise.log",
                "enable_rotation": True,
                "include_exercise_id": True
            },
            LogCategory.AUDIT: {
                "level": LogLevel.INFO,
                "file": "audit.log",
                "enable_rotation": True,
                "retention_days": 365
            },
            LogCategory.PERFORMANCE: {
                "level": LogLevel.INFO,
                "file": "performance.log",
                "enable_rotation": True,
                "include_metrics": True
            },
            LogCategory.ERROR: {
                "level": LogLevel.ERROR,
                "file": "error.log",
                "enable_rotation": True,
                "include_stack_trace": True
            }
        }
    
    def get_log_file_path(self, category: LogCategory) -> str:
        """取得日誌檔案路徑"""
        config = self.category_configs.get(category, {})
        filename = config.get("file", f"{category.value}.log")
        return os.path.join(self.log_dir, filename)
    
    def get_category_level(self, category: LogCategory) -> LogLevel:
        """取得分類日誌級別"""
        config = self.category_configs.get(category, {})
        return config.get("level", self.log_level)
    
    def is_rotation_enabled(self, category: LogCategory) -> bool:
        """檢查是否啟用日誌輪轉"""
        config = self.category_configs.get(category, {})
        return config.get("enable_rotation", True)
    
    def to_dict(self) -> Dict[str, Any]:
        """轉換為字典"""
        data = asdict(self)
        # 轉換枚舉值
        data['log_level'] = self.log_level.value
        data['category_configs'] = {
            cat.value: {
                **config,
                'level': config.get('level', self.log_level).value if hasattr(config.get('level'), 'value') else config.get('level')
            }
            for cat, config in self.category_configs.items()
        }
        return data
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'LogConfig':
        """從字典建立配置"""
        # 轉換日誌級別
        if 'log_level' in data:
            data['log_level'] = LogLevel(data['log_level'])
        
        # 轉換分類配置
        if 'category_configs' in data:
            category_configs = {}
            for cat_name, config in data['category_configs'].items():
                category = LogCategory(cat_name)
                if 'level' in config:
                    config['level'] = LogLevel(config['level'])
                category_configs[category] = config
            data['category_configs'] = category_configs
        
        # 轉換輪轉配置
        if 'rotation_config' in data and isinstance(data['rotation_config'], dict):
            data['rotation_config'] = LogRotationConfig(**data['rotation_config'])
        
        return cls(**data)
    
    def save_to_file(self, filepath: str) -> None:
        """儲存配置到檔案"""
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(self.to_dict(), f, indent=2, ensure_ascii=False)
    
    @classmethod
    def load_from_file(cls, filepath: str) -> 'LogConfig':
        """從檔案載入配置"""
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return cls.from_dict(data)
    
    def validate(self) -> List[str]:
        """驗證配置"""
        errors = []
        
        # 檢查日誌目錄
        if not os.path.exists(self.log_dir):
            try:
                os.makedirs(self.log_dir, exist_ok=True)
            except Exception as e:
                errors.append(f"無法建立日誌目錄 {self.log_dir}: {e}")
        
        # 檢查輪轉配置
        if self.rotation_config.max_bytes <= 0:
            errors.append("日誌檔案大小限制必須大於0")
        
        if self.rotation_config.backup_count < 0:
            errors.append("備份檔案數量不能為負數")
        
        # 檢查緩衝區配置
        if self.buffer_size <= 0:
            errors.append("緩衝區大小必須大於0")
        
        if self.flush_interval <= 0:
            errors.append("刷新間隔必須大於0")
        
        return errors


class LogConfigManager:
    """日誌配置管理器"""
    
    def __init__(self, config_file: str = "config/logging.json"):
        self.config_file = config_file
        self._config: Optional[LogConfig] = None
    
    def load_config(self) -> LogConfig:
        """載入配置"""
        if os.path.exists(self.config_file):
            try:
                self._config = LogConfig.load_from_file(self.config_file)
            except Exception as e:
                print(f"載入日誌配置失敗，使用預設配置: {e}")
                self._config = LogConfig()
        else:
            self._config = LogConfig()
            self.save_config()
        
        return self._config
    
    def save_config(self) -> None:
        """儲存配置"""
        if self._config:
            self._config.save_to_file(self.config_file)
    
    def get_config(self) -> LogConfig:
        """取得配置"""
        if self._config is None:
            return self.load_config()
        return self._config
    
    def update_config(self, **kwargs) -> None:
        """更新配置"""
        if self._config is None:
            self.load_config()
        
        for key, value in kwargs.items():
            if hasattr(self._config, key):
                setattr(self._config, key, value)
        
        self.save_config()
    
    def validate_config(self) -> List[str]:
        """驗證配置"""
        config = self.get_config()
        return config.validate()


# 全域配置管理器
log_config_manager = LogConfigManager()