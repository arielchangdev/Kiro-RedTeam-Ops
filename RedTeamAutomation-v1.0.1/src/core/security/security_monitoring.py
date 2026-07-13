"""
安全監控整合服務
整合安全日誌、審計追蹤和告警系統
"""

from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta

from src.core.security.security_logger import (
    SecurityLogger, SecurityEvent, SecurityEventType, SecurityEventSeverity, security_logger
)
from src.core.security.audit_trail import AuditTrail, AuditActionType, audit_trail
from src.core.security.security_alerting import SecurityAlertingService, security_alerting


class SecurityMonitoringService:
    """安全監控整合服務"""
    
    def __init__(self):
        self.logger = security_logger
        self.audit_trail = audit_trail
        self.alerting = security_alerting
    
    def log_and_audit_authentication(self, user_id: str, success: bool, 
                                   source_ip: str, user_agent: str,
                                   username: Optional[str] = None,
                                   session_id: Optional[str] = None,
                                   reason: Optional[str] = None) -> None:
        """記錄和審計認證事件"""
        # 記錄安全日誌
        if success:
            self.logger.log_authentication_success(
                user_id=user_id,
                session_id=session_id or "",
                source_ip=source_ip,
                user_agent=user_agent
            )
        else:
            self.logger.log_authentication_failure(
                username=username or user_id,
                source_ip=source_ip,
                user_agent=user_agent,
                reason=reason or "Invalid credentials"
            )
        
        # 記錄審計追蹤
        self.audit_trail.audit_login(
            user_id=user_id,
            success=success,
            source_ip=source_ip,
            user_agent=user_agent,
            error_message=reason if not success else None
        )
    
    def log_and_audit_authorization_denied(self, user_id: str, resource: str,
                                         action: str, reason: str) -> None:
        """記錄和審計授權拒絕事件"""
        # 記錄安全日誌
        self.logger.log_authorization_denied(
            user_id=user_id,
            resource=resource,
            action=action,
            reason=reason
        )
        
        # 建立安全事件用於告警
        event = SecurityEvent(
            event_id=f"auth_denied_{user_id}_{datetime.utcnow().timestamp()}",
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
        
        # 處理告警
        self.alerting.process_security_event(event)
    
    def log_and_audit_exercise_operation(self, user_id: str, exercise_id: str,
                                       operation: str, success: bool,
                                       details: Dict[str, Any],
                                       old_values: Optional[Dict[str, Any]] = None,
                                       new_values: Optional[Dict[str, Any]] = None) -> None:
        """記錄和審計演練操作"""
        # 確定事件類型
        event_type_map = {
            "start": SecurityEventType.EXERCISE_STARTED,
            "complete": SecurityEventType.EXERCISE_COMPLETED,
            "fail": SecurityEventType.EXERCISE_FAILED
        }
        event_type = event_type_map.get(operation, SecurityEventType.EXERCISE_STARTED)
        
        # 記錄安全日誌
        self.logger.log_exercise_event(
            event_type=event_type,
            user_id=user_id,
            exercise_id=exercise_id,
            details=details
        )
        
        # 記錄審計追蹤
        action_type_map = {
            "start": AuditActionType.EXECUTE,
            "complete": AuditActionType.UPDATE,
            "fail": AuditActionType.UPDATE,
            "create": AuditActionType.CREATE,
            "update": AuditActionType.UPDATE,
            "delete": AuditActionType.DELETE
        }
        action_type = action_type_map.get(operation, AuditActionType.EXECUTE)
        
        if action_type == AuditActionType.CREATE:
            self.audit_trail.audit_create(
                user_id=user_id,
                resource_type="exercise",
                resource_id=exercise_id,
                resource_data=new_values or details
            )
        elif action_type == AuditActionType.UPDATE:
            self.audit_trail.audit_update(
                user_id=user_id,
                resource_type="exercise",
                resource_id=exercise_id,
                old_values=old_values or {},
                new_values=new_values or details
            )
        elif action_type == AuditActionType.DELETE:
            self.audit_trail.audit_delete(
                user_id=user_id,
                resource_type="exercise",
                resource_id=exercise_id,
                resource_data=old_values or details
            )
        else:
            self.audit_trail.audit_execute(
                user_id=user_id,
                resource_type="exercise",
                resource_id=exercise_id,
                action_description=f"Exercise {operation}",
                success=success,
                error_message=details.get("error") if not success else None
            )
    
    def log_security_violation(self, user_id: Optional[str], violation_type: str,
                             description: str, source_ip: Optional[str] = None,
                             severity: SecurityEventSeverity = SecurityEventSeverity.HIGH) -> None:
        """記錄安全違規事件"""
        # 記錄安全日誌
        self.logger.log_security_violation(
            user_id=user_id,
            violation_type=violation_type,
            description=description,
            source_ip=source_ip
        )
        
        # 建立安全事件用於告警
        event = SecurityEvent(
            event_id=f"violation_{datetime.utcnow().timestamp()}",
            event_type=SecurityEventType.SECURITY_VIOLATION,
            severity=severity,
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
        
        # 處理告警
        self.alerting.process_security_event(event)
    
    def log_data_access(self, user_id: str, resource_type: str, resource_id: str,
                       action: str, success: bool, details: Dict[str, Any]) -> None:
        """記錄資料存取事件"""
        # 記錄安全日誌
        self.logger.log_data_access(
            user_id=user_id,
            resource=f"{resource_type}/{resource_id}",
            action=action,
            result="success" if success else "failure",
            details=details
        )
        
        # 記錄審計追蹤
        self.audit_trail.audit_read(
            user_id=user_id,
            resource_type=resource_type,
            resource_id=resource_id,
            query_params=details
        )
    
    def detect_suspicious_activity(self, user_id: str, activity_type: str,
                                 details: Dict[str, Any],
                                 risk_score: float = 5.0) -> None:
        """檢測可疑活動"""
        # 建立安全事件
        event = SecurityEvent(
            event_id=f"suspicious_{user_id}_{datetime.utcnow().timestamp()}",
            event_type=SecurityEventType.SUSPICIOUS_ACTIVITY,
            severity=SecurityEventSeverity.MEDIUM if risk_score < 7.0 else SecurityEventSeverity.HIGH,
            timestamp=datetime.utcnow(),
            user_id=user_id,
            session_id=None,
            source_ip=details.get("source_ip"),
            user_agent=details.get("user_agent"),
            resource="system",
            action=activity_type,
            result="detected",
            details=details,
            risk_score=risk_score
        )
        
        # 記錄安全日誌
        self.logger.log_security_event(event)
        
        # 處理告警
        self.alerting.process_security_event(event)
    
    def get_security_dashboard_data(self, hours: int = 24) -> Dict[str, Any]:
        """取得安全儀表板資料"""
        start_time = datetime.utcnow() - timedelta(hours=hours)
        
        # 取得告警統計
        alert_stats = self.alerting.get_alert_statistics(hours)
        
        # 取得審計日誌統計
        audit_logs = self.audit_trail.get_audit_logs(
            start_date=start_time,
            limit=1000
        )
        
        # 統計審計資料
        audit_stats = {
            "total_operations": len(audit_logs),
            "failed_operations": len([log for log in audit_logs if not log.get("success", True)]),
            "by_action_type": {},
            "by_user": {},
            "by_resource_type": {}
        }
        
        for log in audit_logs:
            action_type = log.get("action_type", "unknown")
            user_id = log.get("user_id", "system")
            resource_type = log.get("resource_type", "unknown")
            
            audit_stats["by_action_type"][action_type] = audit_stats["by_action_type"].get(action_type, 0) + 1
            audit_stats["by_user"][user_id] = audit_stats["by_user"].get(user_id, 0) + 1
            audit_stats["by_resource_type"][resource_type] = audit_stats["by_resource_type"].get(resource_type, 0) + 1
        
        # 取得活躍告警
        active_alerts = self.alerting.get_active_alerts()
        
        return {
            "alert_statistics": alert_stats,
            "audit_statistics": audit_stats,
            "active_alerts": [alert.to_dict() for alert in active_alerts[-10:]],  # 最近10個
            "security_score": self._calculate_security_score(alert_stats, audit_stats),
            "recommendations": self._generate_security_recommendations(alert_stats, audit_stats)
        }
    
    def _calculate_security_score(self, alert_stats: Dict[str, Any], 
                                audit_stats: Dict[str, Any]) -> float:
        """計算安全分數 (0-100)"""
        base_score = 100.0
        
        # 根據告警數量扣分
        total_alerts = alert_stats.get("total_alerts", 0)
        critical_alerts = alert_stats.get("by_priority", {}).get("critical", 0)
        high_alerts = alert_stats.get("by_priority", {}).get("high", 0)
        
        # 嚴重告警扣分更多
        score_deduction = (critical_alerts * 10) + (high_alerts * 5) + (total_alerts * 1)
        
        # 根據失敗操作扣分
        failed_ops = audit_stats.get("failed_operations", 0)
        score_deduction += failed_ops * 2
        
        final_score = max(0, base_score - score_deduction)
        return round(final_score, 1)
    
    def _generate_security_recommendations(self, alert_stats: Dict[str, Any],
                                         audit_stats: Dict[str, Any]) -> List[str]:
        """生成安全建議"""
        recommendations = []
        
        # 基於告警的建議
        if alert_stats.get("by_priority", {}).get("critical", 0) > 0:
            recommendations.append("發現嚴重安全告警，請立即檢查並處理")
        
        auth_failures = alert_stats.get("by_rule", {}).get("auth_failure_rule", 0)
        if auth_failures > 5:
            recommendations.append("檢測到多次認證失敗，建議檢查是否有暴力破解攻擊")
        
        # 基於審計的建議
        failed_ops = audit_stats.get("failed_operations", 0)
        total_ops = audit_stats.get("total_operations", 1)
        failure_rate = (failed_ops / total_ops) * 100
        
        if failure_rate > 10:
            recommendations.append(f"操作失敗率過高 ({failure_rate:.1f}%)，建議檢查系統穩定性")
        
        # 通用建議
        if not recommendations:
            recommendations.append("系統安全狀況良好，建議持續監控")
        
        return recommendations
    
    def cleanup_old_data(self, days: int = 90) -> Dict[str, int]:
        """清理舊資料"""
        audit_cleaned = self.audit_trail.cleanup_old_logs(days)
        
        return {
            "audit_logs_cleaned": audit_cleaned,
            "cleanup_date": datetime.utcnow().isoformat()
        }


# 全域安全監控服務實例
security_monitoring = SecurityMonitoringService()