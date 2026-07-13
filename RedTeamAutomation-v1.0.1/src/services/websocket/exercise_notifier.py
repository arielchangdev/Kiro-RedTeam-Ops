"""
Exercise notification service for WebSocket integration.
Provides integration between exercise execution and WebSocket broadcasting.
"""
import logging
from typing import Dict, Any, Optional
from datetime import datetime

from src.services.websocket.connection_manager import get_connection_manager, WebSocketMessage, MessageType
from src.core.interfaces.data_models import ExerciseStatus, SecurityFinding


logger = logging.getLogger(__name__)


class ExerciseNotifier:
    """
    Service for sending exercise-related notifications via WebSocket.
    
    Integrates with the workflow manager and other services to provide
    real-time updates about exercise execution progress.
    """
    
    def __init__(self, connection_manager=None):
        self.connection_manager = connection_manager or get_connection_manager()
    
    async def notify_exercise_started(self, exercise_id: str, target_config: Dict[str, Any]):
        """
        Notify that an exercise has started.
        
        Args:
            exercise_id: Exercise ID
            target_config: Target configuration data
        """
        try:
            message = WebSocketMessage(
                type=MessageType.EXERCISE_STATUS,
                data={
                    "status": ExerciseStatus.RUNNING.value,
                    "message": "Exercise execution started",
                    "target_domain": target_config.get("domain"),
                    "started_at": datetime.now().isoformat()
                },
                exercise_id=exercise_id
            )
            
            await self.connection_manager.broadcast_exercise_update(exercise_id, message)
            logger.info(f"Notified exercise started: {exercise_id}")
            
        except Exception as e:
            logger.error(f"Failed to notify exercise started {exercise_id}: {str(e)}")
    
    async def notify_exercise_progress(
        self, 
        exercise_id: str, 
        current_step: str, 
        progress_percentage: float,
        step_details: Optional[Dict[str, Any]] = None
    ):
        """
        Notify about exercise progress update.
        
        Args:
            exercise_id: Exercise ID
            current_step: Current step description
            progress_percentage: Progress percentage (0-100)
            step_details: Additional step details
        """
        try:
            message = WebSocketMessage(
                type=MessageType.EXERCISE_PROGRESS,
                data={
                    "current_step": current_step,
                    "progress": progress_percentage,
                    "step_details": step_details or {},
                    "updated_at": datetime.now().isoformat()
                },
                exercise_id=exercise_id
            )
            
            await self.connection_manager.broadcast_exercise_update(exercise_id, message)
            logger.debug(f"Notified exercise progress {exercise_id}: {current_step} ({progress_percentage}%)")
            
        except Exception as e:
            logger.error(f"Failed to notify exercise progress {exercise_id}: {str(e)}")
    
    async def notify_security_finding(self, exercise_id: str, finding: SecurityFinding):
        """
        Notify about a new security finding.
        
        Args:
            exercise_id: Exercise ID
            finding: Security finding object
        """
        try:
            finding_data = {
                "id": finding.id,
                "title": finding.title,
                "description": finding.description,
                "severity": finding.severity,
                "cvss_score": finding.cvss_score,
                "affected_assets": finding.affected_assets,
                "discovered_at": datetime.now().isoformat()
            }
            
            message = WebSocketMessage(
                type=MessageType.EXERCISE_FINDING,
                data={
                    "finding": finding_data,
                    "message": f"New {finding.severity} severity finding discovered"
                },
                exercise_id=exercise_id
            )
            
            await self.connection_manager.broadcast_exercise_update(exercise_id, message)
            logger.info(f"Notified security finding {exercise_id}: {finding.title}")
            
        except Exception as e:
            logger.error(f"Failed to notify security finding {exercise_id}: {str(e)}")
    
    async def notify_exercise_completed(
        self, 
        exercise_id: str, 
        status: ExerciseStatus,
        summary: Dict[str, Any]
    ):
        """
        Notify that an exercise has completed.
        
        Args:
            exercise_id: Exercise ID
            status: Final exercise status
            summary: Exercise results summary
        """
        try:
            message = WebSocketMessage(
                type=MessageType.EXERCISE_COMPLETED,
                data={
                    "status": status.value,
                    "summary": summary,
                    "completed_at": datetime.now().isoformat(),
                    "message": f"Exercise completed with status: {status.value}"
                },
                exercise_id=exercise_id
            )
            
            await self.connection_manager.broadcast_exercise_update(exercise_id, message)
            logger.info(f"Notified exercise completed: {exercise_id} ({status.value})")
            
        except Exception as e:
            logger.error(f"Failed to notify exercise completed {exercise_id}: {str(e)}")
    
    async def notify_exercise_error(
        self, 
        exercise_id: str, 
        error_message: str,
        error_details: Optional[Dict[str, Any]] = None
    ):
        """
        Notify about an exercise error.
        
        Args:
            exercise_id: Exercise ID
            error_message: Error message
            error_details: Additional error details
        """
        try:
            message = WebSocketMessage(
                type=MessageType.EXERCISE_ERROR,
                data={
                    "error": error_message,
                    "details": error_details or {},
                    "occurred_at": datetime.now().isoformat()
                },
                exercise_id=exercise_id
            )
            
            await self.connection_manager.broadcast_exercise_update(exercise_id, message)
            logger.warning(f"Notified exercise error {exercise_id}: {error_message}")
            
        except Exception as e:
            logger.error(f"Failed to notify exercise error {exercise_id}: {str(e)}")
    
    async def notify_step_started(
        self, 
        exercise_id: str, 
        step_name: str,
        step_description: str,
        estimated_duration: Optional[int] = None
    ):
        """
        Notify that a new step has started.
        
        Args:
            exercise_id: Exercise ID
            step_name: Step name
            step_description: Step description
            estimated_duration: Estimated duration in seconds
        """
        try:
            message = WebSocketMessage(
                type=MessageType.EXERCISE_PROGRESS,
                data={
                    "event": "step_started",
                    "step_name": step_name,
                    "step_description": step_description,
                    "estimated_duration": estimated_duration,
                    "started_at": datetime.now().isoformat()
                },
                exercise_id=exercise_id
            )
            
            await self.connection_manager.broadcast_exercise_update(exercise_id, message)
            logger.debug(f"Notified step started {exercise_id}: {step_name}")
            
        except Exception as e:
            logger.error(f"Failed to notify step started {exercise_id}: {str(e)}")
    
    async def notify_step_completed(
        self, 
        exercise_id: str, 
        step_name: str,
        step_results: Dict[str, Any],
        duration: Optional[int] = None
    ):
        """
        Notify that a step has completed.
        
        Args:
            exercise_id: Exercise ID
            step_name: Step name
            step_results: Step execution results
            duration: Actual duration in seconds
        """
        try:
            message = WebSocketMessage(
                type=MessageType.EXERCISE_PROGRESS,
                data={
                    "event": "step_completed",
                    "step_name": step_name,
                    "step_results": step_results,
                    "duration": duration,
                    "completed_at": datetime.now().isoformat()
                },
                exercise_id=exercise_id
            )
            
            await self.connection_manager.broadcast_exercise_update(exercise_id, message)
            logger.debug(f"Notified step completed {exercise_id}: {step_name}")
            
        except Exception as e:
            logger.error(f"Failed to notify step completed {exercise_id}: {str(e)}")
    
    async def notify_module_status(
        self, 
        exercise_id: str, 
        module_name: str,
        status: str,
        details: Optional[Dict[str, Any]] = None
    ):
        """
        Notify about module status change.
        
        Args:
            exercise_id: Exercise ID
            module_name: Module name
            status: Module status
            details: Additional details
        """
        try:
            message = WebSocketMessage(
                type=MessageType.EXERCISE_PROGRESS,
                data={
                    "event": "module_status",
                    "module_name": module_name,
                    "status": status,
                    "details": details or {},
                    "updated_at": datetime.now().isoformat()
                },
                exercise_id=exercise_id
            )
            
            await self.connection_manager.broadcast_exercise_update(exercise_id, message)
            logger.debug(f"Notified module status {exercise_id}: {module_name} - {status}")
            
        except Exception as e:
            logger.error(f"Failed to notify module status {exercise_id}: {str(e)}")
    
    async def notify_system_alert(
        self, 
        message: str, 
        level: str = "info",
        affected_exercises: Optional[list] = None
    ):
        """
        Send system-wide notification.
        
        Args:
            message: Alert message
            level: Alert level (info, warning, error)
            affected_exercises: List of affected exercise IDs
        """
        try:
            notification = WebSocketMessage(
                type=MessageType.SYSTEM_NOTIFICATION,
                data={
                    "message": message,
                    "level": level,
                    "affected_exercises": affected_exercises or [],
                    "timestamp": datetime.now().isoformat()
                }
            )
            
            await self.connection_manager.broadcast_system_notification(notification)
            logger.info(f"Sent system alert: {message} (level: {level})")
            
        except Exception as e:
            logger.error(f"Failed to send system alert: {str(e)}")
    
    async def get_active_subscribers(self, exercise_id: str) -> int:
        """
        Get number of active subscribers for an exercise.
        
        Args:
            exercise_id: Exercise ID
            
        Returns:
            Number of active subscribers
        """
        try:
            if exercise_id in self.connection_manager.exercise_subscribers:
                return len(self.connection_manager.exercise_subscribers[exercise_id])
            return 0
        except Exception as e:
            logger.error(f"Failed to get subscriber count for {exercise_id}: {str(e)}")
            return 0


# Global exercise notifier instance
exercise_notifier: Optional[ExerciseNotifier] = None

def get_exercise_notifier() -> ExerciseNotifier:
    """Get or create the global exercise notifier instance."""
    global exercise_notifier
    if exercise_notifier is None:
        exercise_notifier = ExerciseNotifier()
    return exercise_notifier