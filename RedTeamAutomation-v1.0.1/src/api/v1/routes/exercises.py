"""
Exercise management API routes.
Handles CRUD operations for red team exercises.
"""
from typing import List, Optional, Dict, Any
from datetime import datetime
import uuid
import asyncio
import logging

from fastapi import APIRouter, HTTPException, Depends, Query, status, Request
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field

from src.core.interfaces.data_models import (
    TargetConfig, ExerciseResult, ExerciseStatus, 
    AuthorizationLevel, TestScope
)
from src.repositories.target_config_repository import TargetConfigRepository
from src.repositories.exercise_result_repository import ExerciseResultRepository
from src.services.security.auth_service import AuthService
from src.services.security.rbac_service import RBACService
from src.services.orchestration.workflow_manager import WorkflowManager
from src.services.websocket.exercise_notifier import exercise_notifier
from src.core.interfaces.auth_models import User, Permission
from src.services.localization.localization_service import LocalizationService


router = APIRouter(prefix="/exercises", tags=["exercises"])
security = HTTPBearer()
localization_service = LocalizationService()


# Request/Response models
class ExerciseCreateRequest(BaseModel):
    """Request model for creating a new exercise."""
    name: str = Field(..., min_length=1, max_length=200, description="Exercise name")
    domain: str = Field(..., description="Primary target domain")
    ip_ranges: List[str] = Field(default_factory=list, description="IP ranges to test")
    excluded_ips: List[str] = Field(default_factory=list, description="IPs to exclude")
    authorized_by: str = Field(..., min_length=1, description="Authorization contact")
    authorization_document: str = Field(..., min_length=1, description="Authorization document path")
    authorization_level: AuthorizationLevel = Field(default=AuthorizationLevel.LIMITED)
    test_scope: Optional[TestScope] = Field(default=None, description="Test scope definition")
    contact_email: Optional[str] = Field(None, description="Contact email")
    contact_phone: Optional[str] = Field(None, description="Contact phone")
    emergency_contact: Optional[str] = Field(None, description="Emergency contact")


class ExerciseUpdateRequest(BaseModel):
    """Request model for updating an exercise."""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    domain: Optional[str] = Field(None)
    ip_ranges: Optional[List[str]] = Field(None)
    excluded_ips: Optional[List[str]] = Field(None)
    authorized_by: Optional[str] = Field(None, min_length=1)
    authorization_document: Optional[str] = Field(None, min_length=1)
    authorization_level: Optional[AuthorizationLevel] = Field(None)
    test_scope: Optional[TestScope] = Field(None)
    contact_email: Optional[str] = Field(None)
    contact_phone: Optional[str] = Field(None)
    emergency_contact: Optional[str] = Field(None)


class ExerciseResponse(BaseModel):
    """Response model for exercise data."""
    id: str
    name: str
    domain: str
    ip_ranges: List[str]
    excluded_ips: List[str]
    authorized_by: str
    authorization_document: str
    authorization_level: AuthorizationLevel
    test_scope: TestScope
    created_at: datetime
    updated_at: datetime
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    emergency_contact: Optional[str] = None
    status: Optional[ExerciseStatus] = None


class ExerciseListResponse(BaseModel):
    """Response model for exercise list."""
    exercises: List[ExerciseResponse]
    total: int
    page: int
    page_size: int


class ExerciseExecutionRequest(BaseModel):
    """Request model for starting exercise execution."""
    force_restart: bool = Field(default=False, description="Force restart if already running")
    execution_parameters: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Custom execution parameters")


class ExerciseExecutionResponse(BaseModel):
    """Response model for exercise execution status."""
    exercise_id: str
    status: ExerciseStatus
    workflow_id: Optional[str] = None
    started_at: Optional[datetime] = None
    current_step: Optional[str] = None
    progress_percentage: float = Field(default=0.0, ge=0.0, le=100.0)
    estimated_completion: Optional[datetime] = None
    message: str = ""


class ExerciseStatusResponse(BaseModel):
    """Response model for exercise status query."""
    exercise_id: str
    status: ExerciseStatus
    workflow_id: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    current_step: Optional[str] = None
    progress_percentage: float = Field(default=0.0, ge=0.0, le=100.0)
    steps_completed: int = 0
    total_steps: int = 0
    last_updated: datetime = Field(default_factory=datetime.now)


class ExerciseResultsResponse(BaseModel):
    """Response model for exercise results."""
    exercise_id: str
    status: ExerciseStatus
    results: Optional[ExerciseResult] = None
    summary: Optional[Dict[str, Any]] = None
    download_links: Dict[str, str] = Field(default_factory=dict)


# Dependency injection
async def get_current_user(token: str = Depends(security)) -> User:
    """Get current authenticated user."""
    auth_service = AuthService()
    try:
        user = await auth_service.verify_token(token.credentials)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token"
            )
        return user
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication failed"
        )


def get_user_locale(request) -> str:
    """Get user's preferred locale from request headers."""
    accept_language = getattr(request, 'headers', {}).get('Accept-Language', 'zh-TW')
    # Simple locale detection - in production, this could be more sophisticated
    if 'zh-TW' in accept_language or 'zh-tw' in accept_language:
        return 'zh-TW'
    elif 'en' in accept_language:
        return 'en-US'
    return 'zh-TW'  # Default to Traditional Chinese


def create_localized_error_response(message_key: str, locale: str = 'zh-TW', **kwargs):
    """Create a localized error response."""
    message = localization_service.translate(f"api.responses.{message_key}", locale, **kwargs)
    return {"message": message, "locale": locale}


async def check_permission(
    user: User = Depends(get_current_user),
    required_permission: str = "exercises:read"
) -> User:
    """Check if user has required permission."""
    rbac_service = RBACService()
    if not await rbac_service.check_permission(user.id, required_permission):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Insufficient permissions: {required_permission} required"
        )
    return user


# API endpoints
@router.post("/", response_model=ExerciseResponse, status_code=status.HTTP_201_CREATED)
async def create_exercise(
    request: ExerciseCreateRequest,
    http_request: Request,
    user: User = Depends(lambda: check_permission(required_permission="exercises:create"))
):
    """
    Create a new red team exercise.
    
    Requires 'exercises:create' permission.
    """
    try:
        # Generate unique ID
        exercise_id = str(uuid.uuid4())
        
        # Create target configuration
        target_config = TargetConfig(
            id=exercise_id,
            name=request.name,
            domain=request.domain,
            ip_ranges=request.ip_ranges,
            excluded_ips=request.excluded_ips,
            authorized_by=request.authorized_by,
            authorization_document=request.authorization_document,
            authorization_level=request.authorization_level,
            test_scope=request.test_scope or TestScope(),
            contact_email=request.contact_email,
            contact_phone=request.contact_phone,
            emergency_contact=request.emergency_contact
        )
        
        # Validate authorization
        if not target_config.validate_authorization():
            locale = get_user_locale(http_request)
            error_response = create_localized_error_response("validation_error", locale)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_response["message"]
            )
        
        # Save to repository
        target_repo = TargetConfigRepository()
        await target_repo.create(target_config)
        
        # Create initial exercise result
        exercise_result = ExerciseResult(
            exercise_id=exercise_id,
            target_config=target_config,
            status=ExerciseStatus.PENDING
        )
        
        result_repo = ExerciseResultRepository()
        await result_repo.create(exercise_result)
        
        return ExerciseResponse(
            id=target_config.id,
            name=target_config.name,
            domain=target_config.domain,
            ip_ranges=target_config.ip_ranges,
            excluded_ips=target_config.excluded_ips,
            authorized_by=target_config.authorized_by,
            authorization_document=target_config.authorization_document,
            authorization_level=target_config.authorization_level,
            test_scope=target_config.test_scope,
            created_at=target_config.created_at,
            updated_at=target_config.updated_at,
            contact_email=target_config.contact_email,
            contact_phone=target_config.contact_phone,
            emergency_contact=target_config.emergency_contact,
            status=exercise_result.status
        )
        
    except ValueError as e:
        locale = get_user_locale(http_request)
        error_response = create_localized_error_response("bad_request", locale)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=error_response["message"]
        )
    except Exception as e:
        locale = get_user_locale(http_request)
        error_response = create_localized_error_response("internal_error", locale)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=error_response["message"]
        )


@router.get("/", response_model=ExerciseListResponse)
async def list_exercises(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    status_filter: Optional[ExerciseStatus] = Query(None, description="Filter by status"),
    user: User = Depends(lambda: check_permission(required_permission="exercises:read"))
):
    """
    Get list of exercises with pagination.
    
    Requires 'exercises:read' permission.
    """
    try:
        target_repo = TargetConfigRepository()
        result_repo = ExerciseResultRepository()
        
        # Calculate offset
        offset = (page - 1) * page_size
        
        # Get target configs with pagination
        target_configs = await target_repo.find_all(
            limit=page_size,
            offset=offset
        )
        
        # Get total count
        total = await target_repo.count()
        
        # Get exercise results for status information
        exercises = []
        for config in target_configs:
            try:
                result = await result_repo.find_by_exercise_id(config.id)
                status = result.status if result else ExerciseStatus.PENDING
                
                # Apply status filter
                if status_filter and status != status_filter:
                    continue
                    
                exercises.append(ExerciseResponse(
                    id=config.id,
                    name=config.name,
                    domain=config.domain,
                    ip_ranges=config.ip_ranges,
                    excluded_ips=config.excluded_ips,
                    authorized_by=config.authorized_by,
                    authorization_document=config.authorization_document,
                    authorization_level=config.authorization_level,
                    test_scope=config.test_scope,
                    created_at=config.created_at,
                    updated_at=config.updated_at,
                    contact_email=config.contact_email,
                    contact_phone=config.contact_phone,
                    emergency_contact=config.emergency_contact,
                    status=status
                ))
            except Exception:
                # If we can't get the result, still include the config
                exercises.append(ExerciseResponse(
                    id=config.id,
                    name=config.name,
                    domain=config.domain,
                    ip_ranges=config.ip_ranges,
                    excluded_ips=config.excluded_ips,
                    authorized_by=config.authorized_by,
                    authorization_document=config.authorization_document,
                    authorization_level=config.authorization_level,
                    test_scope=config.test_scope,
                    created_at=config.created_at,
                    updated_at=config.updated_at,
                    contact_email=config.contact_email,
                    contact_phone=config.contact_phone,
                    emergency_contact=config.emergency_contact,
                    status=ExerciseStatus.PENDING
                ))
        
        return ExerciseListResponse(
            exercises=exercises,
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve exercises"
        )


@router.get("/{exercise_id}", response_model=ExerciseResponse)
async def get_exercise(
    exercise_id: str,
    user: User = Depends(lambda: check_permission(required_permission="exercises:read"))
):
    """
    Get specific exercise by ID.
    
    Requires 'exercises:read' permission.
    """
    try:
        target_repo = TargetConfigRepository()
        result_repo = ExerciseResultRepository()
        
        # Get target configuration
        target_config = await target_repo.get_by_id(exercise_id)
        if not target_config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Exercise not found"
            )
        
        # Get exercise result for status
        result = await result_repo.find_by_exercise_id(exercise_id)
        status = result.status if result else ExerciseStatus.PENDING
        
        return ExerciseResponse(
            id=target_config.id,
            name=target_config.name,
            domain=target_config.domain,
            ip_ranges=target_config.ip_ranges,
            excluded_ips=target_config.excluded_ips,
            authorized_by=target_config.authorized_by,
            authorization_document=target_config.authorization_document,
            authorization_level=target_config.authorization_level,
            test_scope=target_config.test_scope,
            created_at=target_config.created_at,
            updated_at=target_config.updated_at,
            contact_email=target_config.contact_email,
            contact_phone=target_config.contact_phone,
            emergency_contact=target_config.emergency_contact,
            status=status
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to retrieve exercise"
        )


@router.put("/{exercise_id}", response_model=ExerciseResponse)
async def update_exercise(
    exercise_id: str,
    request: ExerciseUpdateRequest,
    user: User = Depends(lambda: check_permission(required_permission="exercises:update"))
):
    """
    Update an existing exercise.
    
    Requires 'exercises:update' permission.
    """
    try:
        target_repo = TargetConfigRepository()
        result_repo = ExerciseResultRepository()
        
        # Get existing target configuration
        target_config = await target_repo.get_by_id(exercise_id)
        if not target_config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Exercise not found"
            )
        
        # Check if exercise is running
        result = await result_repo.find_by_exercise_id(exercise_id)
        if result and result.status == ExerciseStatus.RUNNING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot update running exercise"
            )
        
        # Update fields
        update_data = request.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            if hasattr(target_config, field):
                setattr(target_config, field, value)
        
        # Update timestamp
        target_config.updated_at = datetime.now()
        
        # Validate authorization if changed
        if any(field in update_data for field in ['authorized_by', 'authorization_document', 'authorization_level']):
            if not target_config.validate_authorization():
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid authorization configuration"
                )
        
        # Save changes
        await target_repo.update(target_config)
        
        # Get current status
        status_value = result.status if result else ExerciseStatus.PENDING
        
        return ExerciseResponse(
            id=target_config.id,
            name=target_config.name,
            domain=target_config.domain,
            ip_ranges=target_config.ip_ranges,
            excluded_ips=target_config.excluded_ips,
            authorized_by=target_config.authorized_by,
            authorization_document=target_config.authorization_document,
            authorization_level=target_config.authorization_level,
            test_scope=target_config.test_scope,
            created_at=target_config.created_at,
            updated_at=target_config.updated_at,
            contact_email=target_config.contact_email,
            contact_phone=target_config.contact_phone,
            emergency_contact=target_config.emergency_contact,
            status=status_value
        )
        
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to update exercise"
        )


@router.delete("/{exercise_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_exercise(
    exercise_id: str,
    user: User = Depends(lambda: check_permission(required_permission="exercises:delete"))
):
    """
    Delete an exercise.
    
    Requires 'exercises:delete' permission.
    """
    try:
        target_repo = TargetConfigRepository()
        result_repo = ExerciseResultRepository()
        
        # Check if exercise exists
        target_config = await target_repo.get_by_id(exercise_id)
        if not target_config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Exercise not found"
            )
        
        # Check if exercise is running
        result = await result_repo.find_by_exercise_id(exercise_id)
        if result and result.status == ExerciseStatus.RUNNING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete running exercise"
            )
        
        # Delete exercise result first (foreign key constraint)
        if result:
            await result_repo.delete(exercise_id)
        
        # Delete target configuration
        await target_repo.delete(exercise_id)
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete exercise"
        )

# Exercise execution endpoints
@router.post("/{exercise_id}/execute", response_model=ExerciseExecutionResponse)
async def start_exercise_execution(
    exercise_id: str,
    request: ExerciseExecutionRequest,
    user: User = Depends(lambda: check_permission(required_permission="exercises:execute"))
):
    """
    Start execution of a red team exercise.
    
    Requires 'exercises:execute' permission.
    """
    try:
        target_repo = TargetConfigRepository()
        result_repo = ExerciseResultRepository()
        workflow_manager = WorkflowManager()
        
        # Get target configuration
        target_config = await target_repo.get_by_id(exercise_id)
        if not target_config:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Exercise not found"
            )
        
        # Check current exercise status
        existing_result = await result_repo.find_by_exercise_id(exercise_id)
        if existing_result and existing_result.status == ExerciseStatus.RUNNING:
            if not request.force_restart:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Exercise is already running. Use force_restart=true to restart."
                )
            else:
                # Cancel existing execution
                if hasattr(existing_result, 'workflow_id') and existing_result.workflow_id:
                    try:
                        workflow_manager.cancel_workflow(existing_result.workflow_id)
                    except Exception as e:
                        logging.warning(f"Failed to cancel existing workflow: {str(e)}")
        
        # Validate authorization before starting
        if not target_config.validate_authorization():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid authorization configuration. Cannot start exercise."
            )
        
        # Create new workflow
        workflow_id = workflow_manager.create_workflow(target_config)
        
        # Create or update exercise result
        if existing_result:
            existing_result.status = ExerciseStatus.RUNNING
            existing_result.start_time = datetime.now()
            existing_result.end_time = None
            existing_result.workflow_id = workflow_id
            existing_result.execution_timeline = []
            existing_result.findings = []
            existing_result.attack_paths = []
            existing_result.recommendations = []
            await result_repo.update(existing_result)
            exercise_result = existing_result
        else:
            exercise_result = ExerciseResult(
                exercise_id=exercise_id,
                target_config=target_config,
                status=ExerciseStatus.RUNNING,
                start_time=datetime.now(),
                workflow_id=workflow_id
            )
            await result_repo.create(exercise_result)
        
        # Send WebSocket notification for exercise start
        await exercise_notifier.notify_exercise_started(
            exercise_id, 
            target_config.model_dump()
        )
        
        # Start workflow execution asynchronously
        asyncio.create_task(
            _execute_workflow_async(workflow_id, exercise_id, workflow_manager, result_repo)
        )
        
        return ExerciseExecutionResponse(
            exercise_id=exercise_id,
            status=ExerciseStatus.RUNNING,
            workflow_id=workflow_id,
            started_at=exercise_result.start_time,
            current_step="Initializing",
            progress_percentage=0.0,
            message="Exercise execution started successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start exercise execution: {str(e)}"
        )


@router.post("/{exercise_id}/stop", response_model=ExerciseExecutionResponse)
async def stop_exercise_execution(
    exercise_id: str,
    user: User = Depends(lambda: check_permission(required_permission="exercises:execute"))
):
    """
    Stop execution of a running exercise.
    
    Requires 'exercises:execute' permission.
    """
    try:
        result_repo = ExerciseResultRepository()
        workflow_manager = WorkflowManager()
        
        # Get current exercise result
        exercise_result = await result_repo.find_by_exercise_id(exercise_id)
        if not exercise_result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Exercise not found"
            )
        
        if exercise_result.status != ExerciseStatus.RUNNING:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Exercise is not currently running"
            )
        
        # Cancel workflow
        if hasattr(exercise_result, 'workflow_id') and exercise_result.workflow_id:
            workflow_manager.cancel_workflow(exercise_result.workflow_id)
        
        # Update exercise status
        exercise_result.status = ExerciseStatus.CANCELLED
        exercise_result.end_time = datetime.now()
        if exercise_result.start_time:
            exercise_result.duration_seconds = (exercise_result.end_time - exercise_result.start_time).total_seconds()
        
        await result_repo.update(exercise_result)
        
        return ExerciseExecutionResponse(
            exercise_id=exercise_id,
            status=ExerciseStatus.CANCELLED,
            workflow_id=getattr(exercise_result, 'workflow_id', None),
            started_at=exercise_result.start_time,
            message="Exercise execution stopped successfully"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to stop exercise execution: {str(e)}"
        )


@router.get("/{exercise_id}/status", response_model=ExerciseStatusResponse)
async def get_exercise_status(
    exercise_id: str,
    user: User = Depends(lambda: check_permission(required_permission="exercises:read"))
):
    """
    Get current status of exercise execution.
    
    Requires 'exercises:read' permission.
    """
    try:
        result_repo = ExerciseResultRepository()
        workflow_manager = WorkflowManager()
        
        # Get exercise result
        exercise_result = await result_repo.find_by_exercise_id(exercise_id)
        if not exercise_result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Exercise not found"
            )
        
        # Get workflow details if available
        current_step = None
        progress_percentage = 0.0
        steps_completed = 0
        total_steps = 0
        
        if hasattr(exercise_result, 'workflow_id') and exercise_result.workflow_id:
            try:
                workflow = workflow_manager.get_workflow(exercise_result.workflow_id)
                if workflow:
                    current_step = workflow.current_step
                    total_steps = len(workflow.steps)
                    steps_completed = len([s for s in workflow.steps if hasattr(s, 'status') and s.status.value in ['completed', 'failed']])
                    
                    if total_steps > 0:
                        progress_percentage = (steps_completed / total_steps) * 100.0
            except Exception as e:
                logging.warning(f"Failed to get workflow details: {str(e)}")
        
        return ExerciseStatusResponse(
            exercise_id=exercise_id,
            status=exercise_result.status,
            workflow_id=getattr(exercise_result, 'workflow_id', None),
            started_at=exercise_result.start_time,
            completed_at=exercise_result.end_time,
            current_step=current_step,
            progress_percentage=progress_percentage,
            steps_completed=steps_completed,
            total_steps=total_steps,
            last_updated=datetime.now()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get exercise status: {str(e)}"
        )


@router.get("/{exercise_id}/results", response_model=ExerciseResultsResponse)
async def get_exercise_results(
    exercise_id: str,
    include_details: bool = Query(True, description="Include detailed results"),
    user: User = Depends(lambda: check_permission(required_permission="exercises:read"))
):
    """
    Get results from completed exercise.
    
    Requires 'exercises:read' permission.
    """
    try:
        result_repo = ExerciseResultRepository()
        
        # Get exercise result
        exercise_result = await result_repo.find_by_exercise_id(exercise_id)
        if not exercise_result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Exercise not found"
            )
        
        # Generate summary
        summary = None
        if exercise_result.status in [ExerciseStatus.COMPLETED, ExerciseStatus.FAILED]:
            summary = exercise_result.generate_executive_summary()
        
        # Generate download links for reports
        download_links = {}
        if exercise_result.status == ExerciseStatus.COMPLETED:
            download_links = {
                "executive_report": f"/api/v1/reports/{exercise_id}/executive",
                "technical_report": f"/api/v1/reports/{exercise_id}/technical",
                "comprehensive_report": f"/api/v1/reports/{exercise_id}/comprehensive"
            }
        
        return ExerciseResultsResponse(
            exercise_id=exercise_id,
            status=exercise_result.status,
            results=exercise_result if include_details else None,
            summary=summary,
            download_links=download_links
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get exercise results: {str(e)}"
        )


# Helper function for asynchronous workflow execution
async def _execute_workflow_async(
    workflow_id: str,
    exercise_id: str,
    workflow_manager: WorkflowManager,
    result_repo: ExerciseResultRepository
):
    """Execute workflow asynchronously and update results with WebSocket notifications."""
    import logging
    
    try:
        logger.info(f"Starting workflow execution for exercise {exercise_id}")
        
        # Send initial progress notification
        await exercise_notifier.notify_exercise_progress(
            exercise_id, 
            "Initializing workflow", 
            5.0,
            {"workflow_id": workflow_id}
        )
        
        # Execute workflow with progress tracking
        module_results = workflow_manager.execute_workflow(workflow_id)
        
        # Send progress updates as modules complete
        total_modules = len(module_results) if module_results else 1
        for i, result in enumerate(module_results or []):
            progress = ((i + 1) / total_modules) * 90.0  # Reserve 10% for final processing
            
            await exercise_notifier.notify_exercise_progress(
                exercise_id,
                f"Completed module: {result.module_name if hasattr(result, 'module_name') else f'Module {i+1}'}",
                progress,
                {"module_result": result.data if hasattr(result, 'data') else {}}
            )
            
            # Notify about new findings if any
            if hasattr(result, 'data') and result.data and 'findings' in result.data:
                for finding_data in result.data['findings']:
                    # Create a simplified finding notification
                    await exercise_notifier.notify_security_finding(
                        exercise_id,
                        type('Finding', (), finding_data)()  # Simple object from dict
                    )
        
        # Get updated exercise result
        exercise_result = await result_repo.find_by_exercise_id(exercise_id)
        if not exercise_result:
            logger.error(f"Exercise result not found for ID: {exercise_id}")
            await exercise_notifier.notify_exercise_error(
                exercise_id,
                "Exercise result not found after workflow execution"
            )
            return
        
        # Update exercise result with workflow results
        exercise_result.status = ExerciseStatus.COMPLETED
        exercise_result.end_time = datetime.now()
        if exercise_result.start_time:
            exercise_result.duration_seconds = (exercise_result.end_time - exercise_result.start_time).total_seconds()
        
        # Process module results and update findings, attack paths, etc.
        findings_count = 0
        for result in module_results or []:
            if hasattr(result, 'data') and result.data:
                # Extract findings from module results
                if 'findings' in result.data:
                    findings_count += len(result.data['findings'])
                    for finding_data in result.data['findings']:
                        # Convert to SecurityFinding object and add to results
                        pass  # Implementation would depend on specific module result format
                
                # Extract attack paths
                if 'attack_paths' in result.data:
                    for path_data in result.data['attack_paths']:
                        # Convert to AttackPath object and add to results
                        pass  # Implementation would depend on specific module result format
        
        # Calculate final metrics
        if hasattr(exercise_result, 'calculate_risk_score'):
            exercise_result.risk_score = exercise_result.calculate_risk_score()
        if hasattr(exercise_result, 'calculate_success_rate'):
            exercise_result.success_rate = exercise_result.calculate_success_rate()
        
        # Final progress update
        await exercise_notifier.notify_exercise_progress(
            exercise_id,
            "Finalizing results",
            100.0,
            {"findings_count": findings_count}
        )
        
        # Save updated results
        await result_repo.update(exercise_result)
        
        # Generate summary for completion notification
        summary = {
            "status": exercise_result.status.value,
            "duration_seconds": getattr(exercise_result, 'duration_seconds', 0),
            "findings_count": findings_count,
            "risk_score": getattr(exercise_result, 'risk_score', 0.0)
        }
        
        # Send completion notification
        await exercise_notifier.notify_exercise_completed(
            exercise_id,
            exercise_result.status,
            summary
        )
        
        logger.info(f"Workflow {workflow_id} completed successfully")
        
    except Exception as e:
        logger.error(f"Workflow execution failed: {str(e)}")
        
        # Send error notification
        await exercise_notifier.notify_exercise_error(
            exercise_id,
            f"Workflow execution failed: {str(e)}",
            {"workflow_id": workflow_id}
        )
        
        # Update exercise status to failed
        try:
            exercise_result = await result_repo.find_by_exercise_id(exercise_id)
            if exercise_result:
                exercise_result.status = ExerciseStatus.FAILED
                exercise_result.end_time = datetime.now()
                if exercise_result.start_time:
                    exercise_result.duration_seconds = (exercise_result.end_time - exercise_result.start_time).total_seconds()
                await result_repo.update(exercise_result)
                
                # Send final completion notification with failed status
                summary = {
                    "status": ExerciseStatus.FAILED.value,
                    "error": str(e),
                    "duration_seconds": getattr(exercise_result, 'duration_seconds', 0)
                }
                await exercise_notifier.notify_exercise_completed(
                    exercise_id,
                    ExerciseStatus.FAILED,
                    summary
                )
        except Exception as update_error:
            logger.error(f"Failed to update exercise status after workflow failure: {str(update_error)}")