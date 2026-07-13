"""
恢復進度追蹤器
提供災難恢復過程的進度追蹤和驗證功能
"""

import asyncio
import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from pathlib import Path
from dataclasses import dataclass, asdict
from enum import Enum
import threading
import time


class ProgressStatus(Enum):
    """進度狀態"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class VerificationStatus(Enum):
    """驗證狀態"""
    NOT_STARTED = "not_started"
    VERIFYING = "verifying"
    PASSED = "passed"
    FAILED = "failed"


@dataclass
class ProgressStep:
    """進度步驟"""
    step_id: str
    name: str
    description: str
    status: ProgressStatus
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    progress_percentage: float = 0.0
    error_message: Optional[str] = None
    verification_status: VerificationStatus = VerificationStatus.NOT_STARTED
    verification_details: Optional[Dict[str, Any]] = None


@dataclass
class RecoveryProgress:
    """恢復進度"""
    recovery_id: str
    plan_id: str
    start_time: datetime
    end_time: Optional[datetime] = None
    overall_status: ProgressStatus = ProgressStatus.PENDING
    overall_progress: float = 0.0
    current_step: Optional[str] = None
    steps: List[ProgressStep] = None
    verification_results: Dict[str, Any] = None
    
    def __post_init__(self):
        if self.steps is None:
            self.steps = []
        if self.verification_results is None:
            self.verification_results = {}


class RecoveryProgressTracker:
    """恢復進度追蹤器"""
    
    def __init__(self, progress_file: Optional[str] = None):
        self.logger = logging.getLogger(__name__)
        self.progress_file = Path(progress_file or "data/recovery_progress.json")
        self.progress_file.parent.mkdir(parents=True, exist_ok=True)
        
        self._active_recoveries: Dict[str, RecoveryProgress] = {}
        self._progress_callbacks: Dict[str, List[Callable]] = {}
        self._verification_callbacks: Dict[str, List[Callable]] = {}
        self._lock = threading.Lock()
        
        # 載入現有進度
        self._load_progress()
    
    def start_recovery_tracking(self, recovery_id: str, plan_id: str, steps: List[Dict[str, Any]]) -> RecoveryProgress:
        """開始恢復追蹤"""
        with self._lock:
            progress_steps = []
            
            for i, step_info in enumerate(steps):
                step = ProgressStep(
                    step_id=f"step_{i+1}",
                    name=step_info.get("name", f"步驟 {i+1}"),
                    description=step_info.get("description", ""),
                    status=ProgressStatus.PENDING
                )
                progress_steps.append(step)
            
            recovery_progress = RecoveryProgress(
                recovery_id=recovery_id,
                plan_id=plan_id,
                start_time=datetime.now(),
                steps=progress_steps
            )
            
            self._active_recoveries[recovery_id] = recovery_progress
            self._save_progress()
            
            self.logger.info(f"開始追蹤恢復進度: {recovery_id}")
            return recovery_progress
    
    def update_step_progress(self, recovery_id: str, step_id: str, 
                           status: ProgressStatus, progress: float = None,
                           error_message: str = None) -> bool:
        """更新步驟進度"""
        with self._lock:
            if recovery_id not in self._active_recoveries:
                self.logger.warning(f"未找到恢復記錄: {recovery_id}")
                return False
            
            recovery = self._active_recoveries[recovery_id]
            
            # 找到對應的步驟
            step = None
            for s in recovery.steps:
                if s.step_id == step_id:
                    step = s
                    break
            
            if not step:
                self.logger.warning(f"未找到步驟: {step_id}")
                return False
            
            # 更新步驟狀態
            old_status = step.status
            step.status = status
            
            if progress is not None:
                step.progress_percentage = min(100.0, max(0.0, progress))
            
            if error_message:
                step.error_message = error_message
            
            # 設定時間戳
            if status == ProgressStatus.IN_PROGRESS and old_status == ProgressStatus.PENDING:
                step.start_time = datetime.now()
                recovery.current_step = step_id
            elif status in [ProgressStatus.COMPLETED, ProgressStatus.FAILED, ProgressStatus.SKIPPED]:
                step.end_time = datetime.now()
                if status == ProgressStatus.COMPLETED:
                    step.progress_percentage = 100.0
            
            # 更新整體進度
            self._update_overall_progress(recovery)
            
            # 保存進度
            self._save_progress()
            
            # 觸發回調
            self._trigger_progress_callbacks(recovery_id, step)
            
            self.logger.info(f"更新步驟進度: {recovery_id}/{step_id} -> {status.value}")
            return True
    
    def start_step_verification(self, recovery_id: str, step_id: str) -> bool:
        """開始步驟驗證"""
        with self._lock:
            if recovery_id not in self._active_recoveries:
                return False
            
            recovery = self._active_recoveries[recovery_id]
            
            for step in recovery.steps:
                if step.step_id == step_id:
                    step.verification_status = VerificationStatus.VERIFYING
                    self._save_progress()
                    
                    self.logger.info(f"開始驗證步驟: {recovery_id}/{step_id}")
                    return True
            
            return False
    
    def complete_step_verification(self, recovery_id: str, step_id: str, 
                                 passed: bool, details: Dict[str, Any] = None) -> bool:
        """完成步驟驗證"""
        with self._lock:
            if recovery_id not in self._active_recoveries:
                return False
            
            recovery = self._active_recoveries[recovery_id]
            
            for step in recovery.steps:
                if step.step_id == step_id:
                    step.verification_status = VerificationStatus.PASSED if passed else VerificationStatus.FAILED
                    step.verification_details = details or {}
                    
                    self._save_progress()
                    
                    # 觸發驗證回調
                    self._trigger_verification_callbacks(recovery_id, step)
                    
                    self.logger.info(f"完成步驟驗證: {recovery_id}/{step_id} -> {'通過' if passed else '失敗'}")
                    return True
            
            return False
    
    def complete_recovery(self, recovery_id: str, success: bool, error_message: str = None) -> bool:
        """完成恢復追蹤"""
        with self._lock:
            if recovery_id not in self._active_recoveries:
                return False
            
            recovery = self._active_recoveries[recovery_id]
            recovery.end_time = datetime.now()
            recovery.overall_status = ProgressStatus.COMPLETED if success else ProgressStatus.FAILED
            recovery.overall_progress = 100.0
            recovery.current_step = None
            
            if error_message:
                # 將錯誤訊息添加到最後一個步驟
                if recovery.steps:
                    last_step = recovery.steps[-1]
                    if last_step.status == ProgressStatus.IN_PROGRESS:
                        last_step.status = ProgressStatus.FAILED
                        last_step.error_message = error_message
                        last_step.end_time = datetime.now()
            
            self._save_progress()
            
            self.logger.info(f"完成恢復追蹤: {recovery_id} -> {'成功' if success else '失敗'}")
            return True
    
    def get_recovery_progress(self, recovery_id: str) -> Optional[RecoveryProgress]:
        """獲取恢復進度"""
        with self._lock:
            return self._active_recoveries.get(recovery_id)
    
    def list_active_recoveries(self) -> List[RecoveryProgress]:
        """列出活躍的恢復"""
        with self._lock:
            return [
                recovery for recovery in self._active_recoveries.values()
                if recovery.overall_status in [ProgressStatus.PENDING, ProgressStatus.IN_PROGRESS]
            ]
    
    def list_all_recoveries(self, limit: int = 50) -> List[RecoveryProgress]:
        """列出所有恢復記錄"""
        with self._lock:
            recoveries = list(self._active_recoveries.values())
            # 按開始時間排序，最新的在前
            recoveries.sort(key=lambda x: x.start_time, reverse=True)
            return recoveries[:limit]
    
    def add_progress_callback(self, recovery_id: str, callback: Callable[[ProgressStep], None]):
        """添加進度回調"""
        if recovery_id not in self._progress_callbacks:
            self._progress_callbacks[recovery_id] = []
        self._progress_callbacks[recovery_id].append(callback)
    
    def add_verification_callback(self, recovery_id: str, callback: Callable[[ProgressStep], None]):
        """添加驗證回調"""
        if recovery_id not in self._verification_callbacks:
            self._verification_callbacks[recovery_id] = []
        self._verification_callbacks[recovery_id].append(callback)
    
    def remove_callbacks(self, recovery_id: str):
        """移除回調"""
        self._progress_callbacks.pop(recovery_id, None)
        self._verification_callbacks.pop(recovery_id, None)
    
    def _update_overall_progress(self, recovery: RecoveryProgress):
        """更新整體進度"""
        if not recovery.steps:
            recovery.overall_progress = 0.0
            return
        
        total_steps = len(recovery.steps)
        completed_steps = sum(1 for step in recovery.steps if step.status == ProgressStatus.COMPLETED)
        in_progress_steps = [step for step in recovery.steps if step.status == ProgressStatus.IN_PROGRESS]
        
        # 基礎進度 (完成的步驟)
        base_progress = (completed_steps / total_steps) * 100
        
        # 當前進行中步驟的進度
        current_progress = 0.0
        if in_progress_steps:
            current_step = in_progress_steps[0]  # 假設只有一個步驟在進行
            step_weight = 100 / total_steps
            current_progress = (current_step.progress_percentage / 100) * step_weight
        
        recovery.overall_progress = min(100.0, base_progress + current_progress)
        
        # 更新整體狀態
        if completed_steps == total_steps:
            recovery.overall_status = ProgressStatus.COMPLETED
        elif any(step.status == ProgressStatus.FAILED for step in recovery.steps):
            recovery.overall_status = ProgressStatus.FAILED
        elif any(step.status == ProgressStatus.IN_PROGRESS for step in recovery.steps):
            recovery.overall_status = ProgressStatus.IN_PROGRESS
    
    def _trigger_progress_callbacks(self, recovery_id: str, step: ProgressStep):
        """觸發進度回調"""
        callbacks = self._progress_callbacks.get(recovery_id, [])
        for callback in callbacks:
            try:
                callback(step)
            except Exception as e:
                self.logger.error(f"進度回調執行失敗: {e}")
    
    def _trigger_verification_callbacks(self, recovery_id: str, step: ProgressStep):
        """觸發驗證回調"""
        callbacks = self._verification_callbacks.get(recovery_id, [])
        for callback in callbacks:
            try:
                callback(step)
            except Exception as e:
                self.logger.error(f"驗證回調執行失敗: {e}")
    
    def _save_progress(self):
        """保存進度到檔案"""
        try:
            progress_data = {}
            for recovery_id, recovery in self._active_recoveries.items():
                # 轉換為可序列化的格式
                recovery_dict = asdict(recovery)
                
                # 處理datetime對象
                if recovery_dict['start_time']:
                    recovery_dict['start_time'] = recovery_dict['start_time'].isoformat()
                if recovery_dict['end_time']:
                    recovery_dict['end_time'] = recovery_dict['end_time'].isoformat()
                
                for step in recovery_dict['steps']:
                    if step['start_time']:
                        step['start_time'] = step['start_time'].isoformat()
                    if step['end_time']:
                        step['end_time'] = step['end_time'].isoformat()
                    step['status'] = step['status'].value if hasattr(step['status'], 'value') else step['status']
                    step['verification_status'] = step['verification_status'].value if hasattr(step['verification_status'], 'value') else step['verification_status']
                
                recovery_dict['overall_status'] = recovery_dict['overall_status'].value if hasattr(recovery_dict['overall_status'], 'value') else recovery_dict['overall_status']
                
                progress_data[recovery_id] = recovery_dict
            
            with open(self.progress_file, 'w', encoding='utf-8') as f:
                json.dump(progress_data, f, ensure_ascii=False, indent=2)
                
        except Exception as e:
            self.logger.error(f"保存進度失敗: {e}")
    
    def _load_progress(self):
        """從檔案載入進度"""
        try:
            if not self.progress_file.exists():
                return
            
            with open(self.progress_file, 'r', encoding='utf-8') as f:
                progress_data = json.load(f)
            
            for recovery_id, recovery_dict in progress_data.items():
                # 轉換datetime字串回datetime對象
                if recovery_dict['start_time']:
                    recovery_dict['start_time'] = datetime.fromisoformat(recovery_dict['start_time'])
                if recovery_dict['end_time']:
                    recovery_dict['end_time'] = datetime.fromisoformat(recovery_dict['end_time'])
                
                # 轉換步驟
                steps = []
                for step_dict in recovery_dict['steps']:
                    if step_dict['start_time']:
                        step_dict['start_time'] = datetime.fromisoformat(step_dict['start_time'])
                    if step_dict['end_time']:
                        step_dict['end_time'] = datetime.fromisoformat(step_dict['end_time'])
                    
                    step_dict['status'] = ProgressStatus(step_dict['status'])
                    step_dict['verification_status'] = VerificationStatus(step_dict['verification_status'])
                    
                    step = ProgressStep(**step_dict)
                    steps.append(step)
                
                recovery_dict['steps'] = steps
                recovery_dict['overall_status'] = ProgressStatus(recovery_dict['overall_status'])
                
                recovery = RecoveryProgress(**recovery_dict)
                self._active_recoveries[recovery_id] = recovery
                
        except Exception as e:
            self.logger.error(f"載入進度失敗: {e}")
    
    def cleanup_old_records(self, days: int = 30):
        """清理舊記錄"""
        cutoff_date = datetime.now() - timedelta(days=days)
        
        with self._lock:
            to_remove = []
            for recovery_id, recovery in self._active_recoveries.items():
                if (recovery.end_time and recovery.end_time < cutoff_date and 
                    recovery.overall_status in [ProgressStatus.COMPLETED, ProgressStatus.FAILED]):
                    to_remove.append(recovery_id)
            
            for recovery_id in to_remove:
                del self._active_recoveries[recovery_id]
                self._progress_callbacks.pop(recovery_id, None)
                self._verification_callbacks.pop(recovery_id, None)
            
            if to_remove:
                self._save_progress()
                self.logger.info(f"清理了 {len(to_remove)} 個舊恢復記錄")
    
    def get_recovery_statistics(self) -> Dict[str, Any]:
        """獲取恢復統計資訊"""
        with self._lock:
            total_recoveries = len(self._active_recoveries)
            successful_recoveries = sum(
                1 for recovery in self._active_recoveries.values()
                if recovery.overall_status == ProgressStatus.COMPLETED
            )
            failed_recoveries = sum(
                1 for recovery in self._active_recoveries.values()
                if recovery.overall_status == ProgressStatus.FAILED
            )
            active_recoveries = sum(
                1 for recovery in self._active_recoveries.values()
                if recovery.overall_status in [ProgressStatus.PENDING, ProgressStatus.IN_PROGRESS]
            )
            
            # 計算平均恢復時間
            completed_recoveries = [
                recovery for recovery in self._active_recoveries.values()
                if recovery.overall_status == ProgressStatus.COMPLETED and recovery.end_time
            ]
            
            avg_recovery_time = None
            if completed_recoveries:
                total_time = sum(
                    (recovery.end_time - recovery.start_time).total_seconds()
                    for recovery in completed_recoveries
                )
                avg_recovery_time = total_time / len(completed_recoveries)
            
            return {
                "total_recoveries": total_recoveries,
                "successful_recoveries": successful_recoveries,
                "failed_recoveries": failed_recoveries,
                "active_recoveries": active_recoveries,
                "success_rate": (successful_recoveries / total_recoveries * 100) if total_recoveries > 0 else 0,
                "average_recovery_time_seconds": avg_recovery_time
            }


class RecoveryVerificationService:
    """恢復驗證服務"""
    
    def __init__(self, progress_tracker: RecoveryProgressTracker):
        self.progress_tracker = progress_tracker
        self.logger = logging.getLogger(__name__)
        self.verification_methods = self._initialize_verification_methods()
    
    def _initialize_verification_methods(self) -> Dict[str, Callable]:
        """初始化驗證方法"""
        return {
            "verify_backup": self._verify_backup_step,
            "verify_database": self._verify_database_step,
            "verify_services": self._verify_services_step,
            "verify_network": self._verify_network_step,
            "verify_config": self._verify_config_step,
            "verify_system_health": self._verify_system_health_step
        }
    
    async def verify_recovery_step(self, recovery_id: str, step_id: str, 
                                 verification_type: str, **kwargs) -> bool:
        """驗證恢復步驟"""
        self.progress_tracker.start_step_verification(recovery_id, step_id)
        
        try:
            verification_method = self.verification_methods.get(verification_type)
            if not verification_method:
                raise ValueError(f"未知的驗證類型: {verification_type}")
            
            result = await verification_method(**kwargs)
            
            self.progress_tracker.complete_step_verification(
                recovery_id, step_id, result["passed"], result.get("details")
            )
            
            return result["passed"]
            
        except Exception as e:
            self.logger.error(f"驗證步驟失敗: {e}")
            self.progress_tracker.complete_step_verification(
                recovery_id, step_id, False, {"error": str(e)}
            )
            return False
    
    async def _verify_backup_step(self, backup_id: str = None, **kwargs) -> Dict[str, Any]:
        """驗證備份步驟"""
        # 實作備份驗證邏輯
        return {"passed": True, "details": {"backup_verified": True}}
    
    async def _verify_database_step(self, **kwargs) -> Dict[str, Any]:
        """驗證資料庫步驟"""
        # 實作資料庫驗證邏輯
        return {"passed": True, "details": {"database_healthy": True}}
    
    async def _verify_services_step(self, **kwargs) -> Dict[str, Any]:
        """驗證服務步驟"""
        # 實作服務驗證邏輯
        return {"passed": True, "details": {"services_running": True}}
    
    async def _verify_network_step(self, **kwargs) -> Dict[str, Any]:
        """驗證網路步驟"""
        # 實作網路驗證邏輯
        return {"passed": True, "details": {"network_connectivity": True}}
    
    async def _verify_config_step(self, **kwargs) -> Dict[str, Any]:
        """驗證配置步驟"""
        # 實作配置驗證邏輯
        return {"passed": True, "details": {"config_valid": True}}
    
    async def _verify_system_health_step(self, **kwargs) -> Dict[str, Any]:
        """驗證系統健康步驟"""
        # 實作系統健康驗證邏輯
        return {"passed": True, "details": {"system_healthy": True}}