"""
安全告警系統
提供即時安全事件告警和通知功能
"""

import json
import smtplib
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Callable
from dataclasses import dataclass, asdict
from enum import Enum
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import threading
import time
from collections import defaultdict

from src.core.security.security_logger import SecurityEvent, SecurityEventType, SecurityEventSeverity
from src.core.config.settings import get_settings


class AlertChannel(Enum):
    """告警通道類型"""
    EMAIL = "email"
    WEBHOOK = "webhook"
    SMS = "sms"
    SLACK = "slack"
    TEAMS = "teams"


class AlertPriority(Enum):
    """告警優先級"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class AlertRule:
    """告警規則"""
    rule_id: str
    name: str
    description: str
    event_types: List[SecurityEventType]
    severity_threshold: SecurityEventSeverity
    conditions: Dict[str, Any]
    channels: List[AlertChannel]
    priority: AlertPriority
    enabled: bool = True
    cooldown_minutes: int = 60
    max_alerts_per_hour: int = 10


@dataclass
class SecurityAlert:
    """安全告警"""
    alert_id: str
    rule_id: str
    event: SecurityEvent
    priority: AlertPriority
    title: str
    message: str
    timestamp: datetime
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    resolved: bool = False
    resolved_by: Optional[str] = None
    resolved_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """轉換為字典格式"""
        data = asdict(self)
        data['priority'] = self.priority.value
        data['timestamp'] = self.timestamp.isoformat()
        if self.acknowledged_at:
            data['acknowledged_at'] = self.acknowledged_at.isoformat()
        if self.resolved_at:
            data['resolved_at'] = self.resolved_at.isoformat()
        return data


class SecurityAlertingService:
    """安全告警服務"""
    
    def __init__(self):
        self.settings = get_settings()
        self.alert_rules: Dict[str, AlertRule] = {}
        self.alert_history: List[SecurityAlert] = []
        self.alert_counters: Dict[str, Dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self.last_alert_time: Dict[str, datetime] = {}
        self.notification_handlers: Dict[AlertChannel, Callable] = {
            AlertChannel.EMAIL: self._send_email_alert,
            AlertChannel.WEBHOOK: self._send_webhook_alert,
        }
        
        # 載入預設告警規則
        self._load_default_rules()
        
        # 啟動背景清理任務
        self._start_cleanup_task()
    
    def _load_default_rules(self) -> None:
        """載入預設告警規則"""
        # 認證失敗告警
        auth_failure_rule = AlertRule(
            rule_id="auth_failure_rule",
            name="認證失敗告警",
            description="檢測多次認證失敗嘗試",
            event_types=[SecurityEventType.AUTHENTICATION_FAILURE],
            severity_threshold=SecurityEventSeverity.MEDIUM,
            conditions={"max_failures_per_hour": 5},
            channels=[AlertChannel.EMAIL, AlertChannel.WEBHOOK],
            priority=AlertPriority.HIGH,
            cooldown_minutes=30
        )
        
        # 安全違規告警
        security_violation_rule = AlertRule(
            rule_id="security_violation_rule",
            name="安全違規告警",
            description="檢測安全違規事件",
            event_types=[SecurityEventType.SECURITY_VIOLATION],
            severity_threshold=SecurityEventSeverity.HIGH,
            conditions={},
            channels=[AlertChannel.EMAIL, AlertChannel.WEBHOOK],
            priority=AlertPriority.CRITICAL,
            cooldown_minutes=0
        )
        
        # 未授權存取告警
        unauthorized_access_rule = AlertRule(
            rule_id="unauthorized_access_rule",
            name="未授權存取告警",
            description="檢測未授權存取嘗試",
            event_types=[SecurityEventType.UNAUTHORIZED_ACCESS_ATTEMPT],
            severity_threshold=SecurityEventSeverity.MEDIUM,
            conditions={},
            channels=[AlertChannel.EMAIL],
            priority=AlertPriority.HIGH,
            cooldown_minutes=15
        )
        
        # 可疑活動告警
        suspicious_activity_rule = AlertRule(
            rule_id="suspicious_activity_rule",
            name="可疑活動告警",
            description="檢測可疑系統活動",
            event_types=[SecurityEventType.SUSPICIOUS_ACTIVITY],
            severity_threshold=SecurityEventSeverity.MEDIUM,
            conditions={},
            channels=[AlertChannel.EMAIL],
            priority=AlertPriority.MEDIUM,
            cooldown_minutes=60
        )
        
        self.alert_rules.update({
            "auth_failure_rule": auth_failure_rule,
            "security_violation_rule": security_violation_rule,
            "unauthorized_access_rule": unauthorized_access_rule,
            "suspicious_activity_rule": suspicious_activity_rule
        })
    
    def add_alert_rule(self, rule: AlertRule) -> None:
        """新增告警規則"""
        self.alert_rules[rule.rule_id] = rule
    
    def remove_alert_rule(self, rule_id: str) -> bool:
        """移除告警規則"""
        if rule_id in self.alert_rules:
            del self.alert_rules[rule_id]
            return True
        return False
    
    def process_security_event(self, event: SecurityEvent) -> List[SecurityAlert]:
        """處理安全事件並生成告警"""
        alerts = []
        
        for rule in self.alert_rules.values():
            if not rule.enabled:
                continue
                
            if self._should_trigger_alert(event, rule):
                alert = self._create_alert(event, rule)
                if alert:
                    alerts.append(alert)
                    self._send_alert(alert)
        
        return alerts
    
    def _should_trigger_alert(self, event: SecurityEvent, rule: AlertRule) -> bool:
        """判斷是否應該觸發告警"""
        # 檢查事件類型
        if event.event_type not in rule.event_types:
            return False
        
        # 檢查嚴重程度
        severity_levels = {
            SecurityEventSeverity.LOW: 1,
            SecurityEventSeverity.MEDIUM: 2,
            SecurityEventSeverity.HIGH: 3,
            SecurityEventSeverity.CRITICAL: 4
        }
        
        if severity_levels[event.severity] < severity_levels[rule.severity_threshold]:
            return False
        
        # 檢查冷卻時間
        if self._is_in_cooldown(rule.rule_id, rule.cooldown_minutes):
            return False
        
        # 檢查頻率限制
        if self._exceeds_rate_limit(rule.rule_id, rule.max_alerts_per_hour):
            return False
        
        # 檢查特定條件
        if not self._check_rule_conditions(event, rule):
            return False
        
        return True
    
    def _is_in_cooldown(self, rule_id: str, cooldown_minutes: int) -> bool:
        """檢查是否在冷卻期內"""
        if cooldown_minutes == 0:
            return False
            
        last_time = self.last_alert_time.get(rule_id)
        if not last_time:
            return False
        
        cooldown_period = timedelta(minutes=cooldown_minutes)
        return datetime.utcnow() - last_time < cooldown_period
    
    def _exceeds_rate_limit(self, rule_id: str, max_per_hour: int) -> bool:
        """檢查是否超過頻率限制"""
        current_hour = datetime.utcnow().strftime("%Y-%m-%d-%H")
        current_count = self.alert_counters[rule_id][current_hour]
        return current_count >= max_per_hour
    
    def _check_rule_conditions(self, event: SecurityEvent, rule: AlertRule) -> bool:
        """檢查規則特定條件"""
        conditions = rule.conditions
        
        # 認證失敗頻率檢查
        if "max_failures_per_hour" in conditions:
            if event.event_type == SecurityEventType.AUTHENTICATION_FAILURE:
                current_hour = datetime.utcnow().strftime("%Y-%m-%d-%H")
                source_ip = event.source_ip or "unknown"
                key = f"auth_failures_{source_ip}"
                current_count = self.alert_counters[key][current_hour]
                
                if current_count < conditions["max_failures_per_hour"]:
                    self.alert_counters[key][current_hour] += 1
                    return False
        
        return True
    
    def _create_alert(self, event: SecurityEvent, rule: AlertRule) -> Optional[SecurityAlert]:
        """建立告警"""
        try:
            alert_id = f"alert_{event.event_id}_{rule.rule_id}"
            
            # 生成告警標題和訊息
            title = self._generate_alert_title(event, rule)
            message = self._generate_alert_message(event, rule)
            
            alert = SecurityAlert(
                alert_id=alert_id,
                rule_id=rule.rule_id,
                event=event,
                priority=rule.priority,
                title=title,
                message=message,
                timestamp=datetime.utcnow()
            )
            
            self.alert_history.append(alert)
            
            # 更新計數器和時間戳
            current_hour = datetime.utcnow().strftime("%Y-%m-%d-%H")
            self.alert_counters[rule.rule_id][current_hour] += 1
            self.last_alert_time[rule.rule_id] = datetime.utcnow()
            
            return alert
            
        except Exception as e:
            print(f"Failed to create alert: {str(e)}")
            return None
    
    def _generate_alert_title(self, event: SecurityEvent, rule: AlertRule) -> str:
        """生成告警標題"""
        titles = {
            SecurityEventType.AUTHENTICATION_FAILURE: "認證失敗告警",
            SecurityEventType.SECURITY_VIOLATION: "安全違規檢測",
            SecurityEventType.UNAUTHORIZED_ACCESS_ATTEMPT: "未授權存取嘗試",
            SecurityEventType.SUSPICIOUS_ACTIVITY: "可疑活動檢測"
        }
        
        base_title = titles.get(event.event_type, "安全事件告警")
        return f"[{event.severity.value.upper()}] {base_title}"
    
    def _generate_alert_message(self, event: SecurityEvent, rule: AlertRule) -> str:
        """生成告警訊息"""
        message_parts = [
            f"規則: {rule.name}",
            f"事件類型: {event.event_type.value}",
            f"嚴重程度: {event.severity.value}",
            f"時間: {event.timestamp.strftime('%Y-%m-%d %H:%M:%S')}",
            f"動作: {event.action}",
            f"結果: {event.result}"
        ]
        
        if event.user_id:
            message_parts.append(f"使用者: {event.user_id}")
        
        if event.source_ip:
            message_parts.append(f"來源IP: {event.source_ip}")
        
        if event.resource:
            message_parts.append(f"資源: {event.resource}")
        
        if event.details:
            message_parts.append(f"詳細資訊: {json.dumps(event.details, ensure_ascii=False)}")
        
        return "\n".join(message_parts)
    
    def _send_alert(self, alert: SecurityAlert) -> None:
        """發送告警"""
        rule = self.alert_rules.get(alert.rule_id)
        if not rule:
            return
        
        for channel in rule.channels:
            handler = self.notification_handlers.get(channel)
            if handler:
                try:
                    handler(alert)
                except Exception as e:
                    print(f"Failed to send alert via {channel.value}: {str(e)}")
    
    def _send_email_alert(self, alert: SecurityAlert) -> None:
        """發送電子郵件告警"""
        try:
            smtp_config = self.settings.smtp
            if not smtp_config or not smtp_config.get('enabled'):
                return
            
            msg = MIMEMultipart()
            msg['From'] = smtp_config['from_email']
            msg['To'] = smtp_config['alert_recipients']
            msg['Subject'] = alert.title
            
            body = f"""
安全告警通知

{alert.message}

告警ID: {alert.alert_id}
優先級: {alert.priority.value}
時間: {alert.timestamp.strftime('%Y-%m-%d %H:%M:%S')}

請立即檢查系統安全狀況。
            """
            
            msg.attach(MIMEText(body, 'plain', 'utf-8'))
            
            server = smtplib.SMTP(smtp_config['host'], smtp_config['port'])
            if smtp_config.get('use_tls'):
                server.starttls()
            if smtp_config.get('username'):
                server.login(smtp_config['username'], smtp_config['password'])
            
            server.send_message(msg)
            server.quit()
            
        except Exception as e:
            print(f"Failed to send email alert: {str(e)}")
    
    def _send_webhook_alert(self, alert: SecurityAlert) -> None:
        """發送Webhook告警"""
        try:
            import requests
            
            webhook_config = self.settings.webhook
            if not webhook_config or not webhook_config.get('enabled'):
                return
            
            payload = {
                "alert_id": alert.alert_id,
                "title": alert.title,
                "message": alert.message,
                "priority": alert.priority.value,
                "timestamp": alert.timestamp.isoformat(),
                "event": alert.event.to_dict()
            }
            
            response = requests.post(
                webhook_config['url'],
                json=payload,
                headers=webhook_config.get('headers', {}),
                timeout=30
            )
            response.raise_for_status()
            
        except Exception as e:
            print(f"Failed to send webhook alert: {str(e)}")
    
    def acknowledge_alert(self, alert_id: str, user_id: str) -> bool:
        """確認告警"""
        for alert in self.alert_history:
            if alert.alert_id == alert_id and not alert.acknowledged:
                alert.acknowledged = True
                alert.acknowledged_by = user_id
                alert.acknowledged_at = datetime.utcnow()
                return True
        return False
    
    def resolve_alert(self, alert_id: str, user_id: str) -> bool:
        """解決告警"""
        for alert in self.alert_history:
            if alert.alert_id == alert_id and not alert.resolved:
                alert.resolved = True
                alert.resolved_by = user_id
                alert.resolved_at = datetime.utcnow()
                return True
        return False
    
    def get_active_alerts(self) -> List[SecurityAlert]:
        """取得活躍告警"""
        return [alert for alert in self.alert_history 
                if not alert.resolved]
    
    def get_alert_statistics(self, hours: int = 24) -> Dict[str, Any]:
        """取得告警統計"""
        start_time = datetime.utcnow() - timedelta(hours=hours)
        recent_alerts = [alert for alert in self.alert_history 
                        if alert.timestamp >= start_time]
        
        stats = {
            "total_alerts": len(recent_alerts),
            "by_priority": defaultdict(int),
            "by_rule": defaultdict(int),
            "acknowledged": 0,
            "resolved": 0
        }
        
        for alert in recent_alerts:
            stats["by_priority"][alert.priority.value] += 1
            stats["by_rule"][alert.rule_id] += 1
            if alert.acknowledged:
                stats["acknowledged"] += 1
            if alert.resolved:
                stats["resolved"] += 1
        
        return dict(stats)
    
    def _start_cleanup_task(self) -> None:
        """啟動清理任務"""
        def cleanup_task():
            while True:
                try:
                    # 清理舊的告警記錄 (保留30天)
                    cutoff_time = datetime.utcnow() - timedelta(days=30)
                    self.alert_history = [alert for alert in self.alert_history 
                                        if alert.timestamp >= cutoff_time]
                    
                    # 清理舊的計數器
                    current_time = datetime.utcnow()
                    for rule_id in list(self.alert_counters.keys()):
                        for hour_key in list(self.alert_counters[rule_id].keys()):
                            try:
                                hour_time = datetime.strptime(hour_key, "%Y-%m-%d-%H")
                                if current_time - hour_time > timedelta(hours=24):
                                    del self.alert_counters[rule_id][hour_key]
                            except ValueError:
                                continue
                    
                    time.sleep(3600)  # 每小時執行一次
                    
                except Exception as e:
                    print(f"Cleanup task error: {str(e)}")
                    time.sleep(3600)
        
        cleanup_thread = threading.Thread(target=cleanup_task, daemon=True)
        cleanup_thread.start()


# 全域安全告警服務實例
security_alerting = SecurityAlertingService()