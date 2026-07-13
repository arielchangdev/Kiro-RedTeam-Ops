"""
安全日誌記錄系統
提供統一的安全事件日誌記錄功能
"""

import json
import logging
from datetime import datetime
from enum import Enum
from typing import Dict, Any, Optional, List
from dataclasses import dataclass, asdict
import uuid

# from src.core.interfaces.data_models import User  # Not needed for security testing


class SecurityEventType(Enum):
    """安全事件類型"""
    AUTHENTICATION_SUCCESS = "auth_success"
    AUTHENTICATION_FAILURE = "auth_failure"
    AUTHORIZATION_DENIED = "auth_denied"
    EXERCISE_STARTED = "exercise_started"
    EXERCISE_COMPLETED = "exercise_completed"
    EXERCISE_FAILED = "exercise_failed"
    UNAUTHORIZED_ACCESS_ATTEMPT = "unauthorized_access"
    SECURITY_VIOLATION = "security_violation"
    DATA_ACCESS = "data_access"
    CONFIGURATION_CHANGE = "config_change"
    SYSTEM_ERROR = "system_error"
    SUSPICIOUS_ACTIVITY = "suspicious_activity"


class SecurityEventSeverity(Enum):
    """安全事件嚴重程度"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class SecurityEvent:
    """安全事件資料結構"""
    event_id: str
    event_type: SecurityEventType
    severity: SecurityEventSeverity
    timestamp: datetime
    user_id: Optional[str]
    session_id: Optional[str]
    source_ip: Optional[str]
    user_agent: Optional[str]
    resource: Optional[str]
    action: str
    result: str
    details: Dict[str, Any]
    risk_score: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """轉換為字典格式"""
        data = asdict(self)
        data['event_type'] = self.event_type.value
        data['severity'] = self.severity.value
        data['timestamp'] = self.timestamp.isoformat()
        return data


class SecurityLogger:
    """安全日誌記錄器"""
    
    def __init__(self):
        self.logger = logging.getLogger('security')
        self.logger.setLevel(logging.INFO)
        
        # 設定日誌格式
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        
        # 檔案處理器 (只在非測試環境中使用)
        try:
            import os
            os.makedirs('logs', exist_ok=True)
            file_handler = logging.FileHandler('logs/security.log')
            file_handler.setFormatter(formatter)
            self.logger.addHandler(file_handler)
        except Exception:
            # 在測試環境中忽略檔案處理器錯誤
            pass
        
        # 控制台處理器
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)
        self.logger.addHandler(console_handler)
    
    def log_security_event(self, event: SecurityEvent) -> None:
        """記錄安全事件"""
        try:
            event_data = event.to_dict()
            log_message = json.dumps(event_data, ensure_ascii=False, indent=2)
            
            # 根據嚴重程度選擇日誌級別
            if event.severity == SecurityEventSeverity.CRITICAL:
                self.logger.critical(f"SECURITY_EVENT: {log_message}")
            elif event.severity == SecurityEventSeverity.HIGH:
                self.logger.error(f"SECURITY_EVENT: {log_message}")
            elif event.severity == SecurityEventSeverity.MEDIUM:
                self.logger.warning(f"SECURITY_EVENT: {log_message}")
            else:
                self.logger.info(f"SECURITY_EVENT: {log_message}")
                
        except Exception as e:
            self.logger.error(f"Failed to log security event: {str(e)}")
    
    def log_authentication_success(self, user_id: str, session_id: str, 
                                 source_ip: str, user_agent: str) -> None:
        """記錄認證成功事件"""
        event = SecurityEvent(
            event_id=str(uuid.uuid4()),
            event_type=SecurityEventType.AUTHENTICATION_SUCCESS,
            severity=SecurityEventSeverity.LOW,
            timestamp=datetime.utcnow(),
            user_id=user_id,
            session_id=session_id,
            source_ip=source_ip,
            user_agent=user_agent,
            resource="authentication",
            action="login",
            result="success",
            details={"method": "password"}
        )
        self.log_security_event(event)
    
    def log_authentication_failure(self, username: str, source_ip: str, 
                                 user_agent: str, reason: str) -> None:
        """記錄認證失敗事件"""
        event = SecurityEvent(
            event_id=str(uuid.uuid4()),
            event_type=SecurityEventType.AUTHENTICATION_FAILURE,
            severity=SecurityEventSeverity.MEDIUM,
            timestamp=datetime.utcnow(),
            user_id=None,
            session_id=None,
            source_ip=source_ip,
            user_agent=user_agent,
            resource="authentication",
            action="login",
            result="failure",
            details={"username": username, "reason": reason},
            risk_score=3.0
        )
        self.log_security_event(event)
    
    def log_authorization_denied(self, user_id: str, resource: str, 
                               action: str, reason: str) -> None:
        """記錄授權拒絕事件"""
        event = SecurityEvent(
            event_id=str(uuid.uuid4()),
            event_type=SecurityEventType.AUTHORIZATION_DENIED,
            severity=SecurityEventSeverity.MEDIUM,
            timestamp=datetime.utcnow(),
            user_id=user_id,
            session_id=None,
            source_ip=None,
            user_agent=None,
            resource=resource,
            action=action,
            result="denied",
            details={"reason": reason},
            risk_score=2.0
        )
        self.log_security_event(event)
    
    def log_exercise_event(self, event_type: SecurityEventType, user_id: str,
                          exercise_id: str, details: Dict[str, Any]) -> None:
        """記錄演練相關事件"""
        severity = SecurityEventSeverity.LOW
        if event_type == SecurityEventType.EXERCISE_FAILED:
            severity = SecurityEventSeverity.MEDIUM
            
        event = SecurityEvent(
            event_id=str(uuid.uuid4()),
            event_type=event_type,
            severity=severity,
            timestamp=datetime.utcnow(),
            user_id=user_id,
            session_id=None,
            source_ip=None,
            user_agent=None,
            resource=f"exercise/{exercise_id}",
            action=event_type.value,
            result="success" if event_type != SecurityEventType.EXERCISE_FAILED else "failure",
            details=details
        )
        self.log_security_event(event)
    
    def log_security_violation(self, user_id: Optional[str], violation_type: str,
                             description: str, source_ip: Optional[str] = None) -> None:
        """記錄安全違規事件"""
        event = SecurityEvent(
            event_id=str(uuid.uuid4()),
            event_type=SecurityEventType.SECURITY_VIOLATION,
            severity=SecurityEventSeverity.HIGH,
            timestamp=datetime.utcnow(),
            user_id=user_id,
            session_id=None,
            source_ip=source_ip,
            user_agent=None,
            resource="system",
            action="security_violation",
            result="detected",
            details={
                "violation_type": violation_type,
                "description": description
            },
            risk_score=7.0
        )
        self.log_security_event(event)
    
    def log_data_access(self, user_id: str, resource: str, action: str,
                       result: str, details: Dict[str, Any]) -> None:
        """記錄資料存取事件"""
        event = SecurityEvent(
            event_id=str(uuid.uuid4()),
            event_type=SecurityEventType.DATA_ACCESS,
            severity=SecurityEventSeverity.LOW,
            timestamp=datetime.utcnow(),
            user_id=user_id,
            session_id=None,
            source_ip=None,
            user_agent=None,
            resource=resource,
            action=action,
            result=result,
            details=details
        )
        self.log_security_event(event)


    def mask_personal_data(self, personal_data: Dict[str, Any]) -> Dict[str, Any]:
        """遮罩個人資料"""
        masked_data = {}
        
        for key, value in personal_data.items():
            if key == 'name' and isinstance(value, str):
                # 只顯示第一個字符
                masked_data[key] = value[0] + '*' if len(value) > 0 else '*'
            elif key == 'email' and isinstance(value, str):
                # 遮罩電子郵件的使用者名稱部分
                if '@' in value:
                    username, domain = value.split('@', 1)
                    masked_username = username[0] + '*' * (len(username) - 1) if len(username) > 1 else '*'
                    masked_data[key] = f"{masked_username}@{domain}"
                else:
                    masked_data[key] = '[REDACTED]'
            elif key == 'phone' and isinstance(value, str):
                # 只顯示最後三位數字
                if len(value) >= 3:
                    masked_data[key] = '*' * (len(value) - 3) + value[-3:]
                else:
                    masked_data[key] = '*' * len(value)
            elif key in ['id_number', 'credit_card'] and isinstance(value, str):
                # 只顯示最後三位
                if len(value) >= 3:
                    masked_data[key] = '*' * (len(value) - 3) + value[-3:]
                else:
                    masked_data[key] = '*' * len(value)
            else:
                masked_data[key] = value
        
        return masked_data
    
    def sanitize_log_data(self, log_data: Dict[str, Any]) -> Dict[str, Any]:
        """清理日誌資料中的敏感資訊"""
        sanitized = {}
        
        for key, value in log_data.items():
            if key.lower() in ['password', 'api_key', 'session_token', 'secret']:
                sanitized[key] = '[REDACTED]'
            elif isinstance(value, dict):
                sanitized[key] = self.sanitize_log_data(value)
            elif isinstance(value, list):
                sanitized[key] = [
                    self.sanitize_log_data(item) if isinstance(item, dict) else item
                    for item in value
                ]
            else:
                sanitized[key] = value
        
        return sanitized
    
    def mask_sql_query(self, query: str) -> str:
        """遮罩SQL查詢中的敏感資料"""
        import re
        
        # 遮罩密碼
        query = re.sub(r"password\s*=\s*'[^']*'", "password = '[MASKED]'", query, flags=re.IGNORECASE)
        query = re.sub(r'password\s*=\s*"[^"]*"', 'password = "[MASKED]"', query, flags=re.IGNORECASE)
        
        # 遮罩API金鑰
        query = re.sub(r"'sk-[^']*'", "'[MASKED]'", query)
        query = re.sub(r'"sk-[^"]*"', '"[MASKED]"', query)
        
        # 遮罩電子郵件
        query = re.sub(r"'[^']*@[^']*'", "'[MASKED]'", query)
        query = re.sub(r'"[^"]*@[^"]*"', '"[MASKED]"', query)
        
        return query


# 全域安全日誌記錄器實例
security_logger = SecurityLogger()