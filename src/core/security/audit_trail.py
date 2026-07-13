"""
審計追蹤機制
提供完整的系統操作審計功能
"""

import json
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import uuid

from src.repositories.mongodb_base import MongoDBBase


class AuditActionType(Enum):
    """審計動作類型"""
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    EXECUTE = "execute"
    LOGIN = "login"
    LOGOUT = "logout"
    EXPORT = "export"
    IMPORT = "import"
    CONFIGURE = "configure"


@dataclass
class AuditRecord:
    """審計記錄資料結構"""
    audit_id: str
    timestamp: datetime
    user_id: Optional[str]
    session_id: Optional[str]
    action_type: AuditActionType
    resource_type: str
    resource_id: Optional[str]
    resource_name: Optional[str]
    action_description: str
    old_values: Optional[Dict[str, Any]]
    new_values: Optional[Dict[str, Any]]
    source_ip: Optional[str]
    user_agent: Optional[str]
    success: bool
    error_message: Optional[str]
    metadata: Dict[str, Any]
    
    def to_dict(self) -> Dict[str, Any]:
        """轉換為字典格式"""
        data = asdict(self)
        data['action_type'] = self.action_type.value
        data['timestamp'] = self.timestamp.isoformat()
        return data


class AuditTrail:
    """審計追蹤管理器"""
    
    def __init__(self):
        self.db = MongoDBBase()
        self.collection_name = "audit_logs"
    
    def record_audit(self, record: AuditRecord) -> str:
        """記錄審計事件"""
        try:
            audit_data = record.to_dict()
            result = self.db.create(self.collection_name, audit_data)
            return str(result.inserted_id)
        except Exception as e:
            # 審計記錄失敗不應影響主要業務流程
            print(f"Failed to record audit: {str(e)}")
            return ""
    
    def create_audit_record(self, user_id: Optional[str], action_type: AuditActionType,
                          resource_type: str, resource_id: Optional[str],
                          action_description: str, success: bool = True,
                          old_values: Optional[Dict[str, Any]] = None,
                          new_values: Optional[Dict[str, Any]] = None,
                          source_ip: Optional[str] = None,
                          user_agent: Optional[str] = None,
                          error_message: Optional[str] = None,
                          metadata: Optional[Dict[str, Any]] = None) -> AuditRecord:
        """建立審計記錄"""
        return AuditRecord(
            audit_id=str(uuid.uuid4()),
            timestamp=datetime.utcnow(),
            user_id=user_id,
            session_id=None,  # 可以從上下文獲取
            action_type=action_type,
            resource_type=resource_type,
            resource_id=resource_id,
            resource_name=None,
            action_description=action_description,
            old_values=old_values,
            new_values=new_values,
            source_ip=source_ip,
            user_agent=user_agent,
            success=success,
            error_message=error_message,
            metadata=metadata or {}
        )
    
    def audit_create(self, user_id: str, resource_type: str, resource_id: str,
                    resource_data: Dict[str, Any], **kwargs) -> str:
        """審計建立操作"""
        record = self.create_audit_record(
            user_id=user_id,
            action_type=AuditActionType.CREATE,
            resource_type=resource_type,
            resource_id=resource_id,
            action_description=f"Created {resource_type} {resource_id}",
            new_values=resource_data,
            **kwargs
        )
        return self.record_audit(record)
    
    def audit_update(self, user_id: str, resource_type: str, resource_id: str,
                    old_values: Dict[str, Any], new_values: Dict[str, Any], **kwargs) -> str:
        """審計更新操作"""
        record = self.create_audit_record(
            user_id=user_id,
            action_type=AuditActionType.UPDATE,
            resource_type=resource_type,
            resource_id=resource_id,
            action_description=f"Updated {resource_type} {resource_id}",
            old_values=old_values,
            new_values=new_values,
            **kwargs
        )
        return self.record_audit(record)
    
    def audit_delete(self, user_id: str, resource_type: str, resource_id: str,
                    resource_data: Dict[str, Any], **kwargs) -> str:
        """審計刪除操作"""
        record = self.create_audit_record(
            user_id=user_id,
            action_type=AuditActionType.DELETE,
            resource_type=resource_type,
            resource_id=resource_id,
            action_description=f"Deleted {resource_type} {resource_id}",
            old_values=resource_data,
            **kwargs
        )
        return self.record_audit(record)
    
    def audit_read(self, user_id: str, resource_type: str, resource_id: Optional[str] = None,
                  query_params: Optional[Dict[str, Any]] = None, **kwargs) -> str:
        """審計讀取操作"""
        description = f"Read {resource_type}"
        if resource_id:
            description += f" {resource_id}"
        
        record = self.create_audit_record(
            user_id=user_id,
            action_type=AuditActionType.READ,
            resource_type=resource_type,
            resource_id=resource_id,
            action_description=description,
            metadata={"query_params": query_params} if query_params else {},
            **kwargs
        )
        return self.record_audit(record)
    
    def audit_execute(self, user_id: str, resource_type: str, resource_id: str,
                     action_description: str, success: bool = True,
                     error_message: Optional[str] = None, **kwargs) -> str:
        """審計執行操作"""
        record = self.create_audit_record(
            user_id=user_id,
            action_type=AuditActionType.EXECUTE,
            resource_type=resource_type,
            resource_id=resource_id,
            action_description=action_description,
            success=success,
            error_message=error_message,
            **kwargs
        )
        return self.record_audit(record)
    
    def audit_login(self, user_id: str, success: bool, source_ip: str,
                   user_agent: str, error_message: Optional[str] = None) -> str:
        """審計登入操作"""
        record = self.create_audit_record(
            user_id=user_id,
            action_type=AuditActionType.LOGIN,
            resource_type="authentication",
            resource_id=None,
            action_description="User login attempt",
            success=success,
            source_ip=source_ip,
            user_agent=user_agent,
            error_message=error_message
        )
        return self.record_audit(record)
    
    def audit_logout(self, user_id: str, source_ip: str, user_agent: str) -> str:
        """審計登出操作"""
        record = self.create_audit_record(
            user_id=user_id,
            action_type=AuditActionType.LOGOUT,
            resource_type="authentication",
            resource_id=None,
            action_description="User logout",
            source_ip=source_ip,
            user_agent=user_agent
        )
        return self.record_audit(record)
    
    def get_audit_logs(self, filters: Optional[Dict[str, Any]] = None,
                      start_date: Optional[datetime] = None,
                      end_date: Optional[datetime] = None,
                      limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """查詢審計日誌"""
        query = {}
        
        if filters:
            query.update(filters)
        
        if start_date or end_date:
            date_filter = {}
            if start_date:
                date_filter["$gte"] = start_date
            if end_date:
                date_filter["$lte"] = end_date
            query["timestamp"] = date_filter
        
        try:
            cursor = self.db.collection(self.collection_name).find(query)
            cursor = cursor.sort("timestamp", -1).skip(offset).limit(limit)
            return list(cursor)
        except Exception as e:
            print(f"Failed to query audit logs: {str(e)}")
            return []
    
    def get_user_activity(self, user_id: str, days: int = 30) -> List[Dict[str, Any]]:
        """取得使用者活動記錄"""
        start_date = datetime.utcnow() - timedelta(days=days)
        return self.get_audit_logs(
            filters={"user_id": user_id},
            start_date=start_date
        )
    
    def get_resource_history(self, resource_type: str, resource_id: str) -> List[Dict[str, Any]]:
        """取得資源變更歷史"""
        return self.get_audit_logs(
            filters={
                "resource_type": resource_type,
                "resource_id": resource_id
            }
        )
    
    def get_failed_operations(self, hours: int = 24) -> List[Dict[str, Any]]:
        """取得失敗操作記錄"""
        start_date = datetime.utcnow() - timedelta(hours=hours)
        return self.get_audit_logs(
            filters={"success": False},
            start_date=start_date
        )
    
    def cleanup_old_logs(self, days: int = 90) -> int:
        """清理舊的審計日誌"""
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        try:
            result = self.db.collection(self.collection_name).delete_many({
                "timestamp": {"$lt": cutoff_date}
            })
            return result.deleted_count
        except Exception as e:
            print(f"Failed to cleanup audit logs: {str(e)}")
            return 0


# 全域審計追蹤實例
audit_trail = AuditTrail()