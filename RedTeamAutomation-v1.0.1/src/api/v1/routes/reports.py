"""
Report generation and management API routes.
Handles report generation, status tracking, and download endpoints.
"""
from typing import Dict, Any, Optional
from datetime import datetime
import uuid
import asyncio
import logging
import os
from pathlib import Path

from fastapi import APIRouter, HTTPException, Depends, Query, status, BackgroundTasks
from fastapi.responses import FileResponse
from fastapi.security import HTTPBearer
from pydantic import BaseModel, Field

from src.core.interfaces.data_models import ExerciseResult, ExerciseStatus
from src.repositories.exercise_result_repository import ExerciseResultRepository
from src.services.security.auth_service import AuthService
from src.services.security.rbac_service import RBACService
from src.services.reporting.report_engine import ReportEngine
from src.core.interfaces.auth_models import User


router = APIRouter(prefix="/reports", tags=["reports"])
security = HTTPBearer()
logger = logging.getLogger(__name__)


# Report status enum
class ReportStatus:
    PENDING = "pending"
    GENERATING = "generating"
    COMPLETED = "completed"
    FAILED = "failed"


# In-memory report status tracking (in production, use Redis or database)
report_status_cache: Dict[str, Dict[str, Any]] = {}


# Request/Response models
class ReportGenerationRequest(BaseModel):
    """Request model for generating a report."""
    template_name: str = Field(default="comprehensive", description="Report template name")
    output_format: str = Field(default="pdf", description="Output format (pdf, html)")
    custom_variables: Optional[Dict[str, Any]] = Field(default_factory=dict, description="Custom template variables")
    include_sections: Optional[list] = Field(None, description="Specific sections to include")


class ReportGenerationResponse(BaseModel):
    """Response model for report generation request."""
    report_id: str
    exercise_id: str
    status: str
    template_name: str
    output_format: str
    requested_at: datetime
    estimated_completion: Optional[datetime] = None
    message: str = ""


class ReportStatusResponse(BaseModel):
    """Response model for report status query."""
    report_id: str
    exercise_id: str
    status: str
    template_name: str
    output_format: str
    requested_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    progress_percentage: float = Field(default=0.0, ge=0.0, le=100.0)
    file_path: Optional[str] = None
    file_size_bytes: Optional[int] = None
    error_message: Optional[str] = None
    last_updated: datetime = Field(default_factory=datetime.now)


class ReportListResponse(BaseModel):
    """Response model for report list."""
    reports: list[ReportStatusResponse]
    total: int
    page: int
    page_size: int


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


async def check_permission(
    user: User = Depends(get_current_user),
    required_permission: str = "reports:read"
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
@router.post("/{exercise_id}/generate", response_model=ReportGenerationResponse, status_code=status.HTTP_202_ACCEPTED)
async def generate_report(
    exercise_id: str,
    request: ReportGenerationRequest,
    background_tasks: BackgroundTasks,
    user: User = Depends(lambda: check_permission(required_permission="reports:create"))
):
    """
    Trigger report generation for a completed exercise.
    
    Requires 'reports:create' permission.
    """
    try:
        # Verify exercise exists and is completed
        result_repo = ExerciseResultRepository()
        exercise_result = await result_repo.get_by_id(exercise_id)
        
        if not exercise_result:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Exercise not found"
            )
        
        if exercise_result.status != ExerciseStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Report can only be generated for completed exercises"
            )
        
        # Validate template name
        report_engine = ReportEngine()
        available_templates = report_engine.list_available_templates()
        if request.template_name not in available_templates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid template name. Available templates: {available_templates}"
            )
        
        # Validate output format
        if request.output_format not in ["pdf", "html"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Output format must be 'pdf' or 'html'"
            )
        
        # Generate unique report ID
        report_id = str(uuid.uuid4())
        
        # Initialize report status
        report_status_cache[report_id] = {
            "report_id": report_id,
            "exercise_id": exercise_id,
            "status": ReportStatus.PENDING,
            "template_name": request.template_name,
            "output_format": request.output_format,
            "requested_at": datetime.now(),
            "started_at": None,
            "completed_at": None,
            "progress_percentage": 0.0,
            "file_path": None,
            "file_size_bytes": None,
            "error_message": None,
            "last_updated": datetime.now(),
            "custom_variables": request.custom_variables,
            "include_sections": request.include_sections
        }
        
        # Start background report generation
        background_tasks.add_task(
            _generate_report_async,
            report_id,
            exercise_result,
            request
        )
        
        return ReportGenerationResponse(
            report_id=report_id,
            exercise_id=exercise_id,
            status=ReportStatus.PENDING,
            template_name=request.template_name,
            output_format=request.output_format,
            requested_at=datetime.now(),
            message="Report generation started"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to start report generation: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to start report generation"
        )


@router.get("/{exercise_id}/status", response_model=ReportListResponse)
async def get_exercise_reports_status(
    exercise_id: str,
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(20, ge=1, le=100, description="Items per page"),
    user: User = Depends(lambda: check_permission(required_permission="reports:read"))
):
    """
    Get status of all reports for a specific exercise.
    
    Requires 'reports:read' permission.
    """
    try:
        # Filter reports for this exercise
        exercise_reports = [
            report for report in report_status_cache.values()
            if report["exercise_id"] == exercise_id
        ]
        
        # Sort by requested_at descending
        exercise_reports.sort(key=lambda r: r["requested_at"], reverse=True)
        
        # Apply pagination
        total = len(exercise_reports)
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paginated_reports = exercise_reports[start_idx:end_idx]
        
        # Convert to response models
        reports = [
            ReportStatusResponse(**report) for report in paginated_reports
        ]
        
        return ReportListResponse(
            reports=reports,
            total=total,
            page=page,
            page_size=page_size
        )
        
    except Exception as e:
        logger.error(f"Failed to get exercise reports status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get reports status"
        )


@router.get("/status/{report_id}", response_model=ReportStatusResponse)
async def get_report_status(
    report_id: str,
    user: User = Depends(lambda: check_permission(required_permission="reports:read"))
):
    """
    Get status of a specific report generation.
    
    Requires 'reports:read' permission.
    """
    try:
        if report_id not in report_status_cache:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found"
            )
        
        report_data = report_status_cache[report_id]
        report_data["last_updated"] = datetime.now()
        
        return ReportStatusResponse(**report_data)
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get report status: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get report status"
        )


@router.get("/download/{report_id}")
async def download_report(
    report_id: str,
    user: User = Depends(lambda: check_permission(required_permission="reports:read"))
):
    """
    Download a completed report file.
    
    Requires 'reports:read' permission.
    """
    try:
        if report_id not in report_status_cache:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found"
            )
        
        report_data = report_status_cache[report_id]
        
        if report_data["status"] != ReportStatus.COMPLETED:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Report is not ready for download"
            )
        
        file_path = report_data["file_path"]
        if not file_path or not os.path.exists(file_path):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report file not found"
            )
        
        # Determine media type based on file extension
        file_extension = Path(file_path).suffix.lower()
        media_type = "application/pdf" if file_extension == ".pdf" else "text/html"
        
        # Generate filename
        exercise_id = report_data["exercise_id"]
        template_name = report_data["template_name"]
        timestamp = report_data["completed_at"].strftime("%Y%m%d_%H%M%S")
        filename = f"report_{exercise_id}_{template_name}_{timestamp}{file_extension}"
        
        return FileResponse(
            path=file_path,
            media_type=media_type,
            filename=filename
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to download report: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to download report"
        )


@router.delete("/{report_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_report(
    report_id: str,
    user: User = Depends(lambda: check_permission(required_permission="reports:delete"))
):
    """
    Delete a report and its associated file.
    
    Requires 'reports:delete' permission.
    """
    try:
        if report_id not in report_status_cache:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Report not found"
            )
        
        report_data = report_status_cache[report_id]
        
        # Delete file if it exists
        file_path = report_data.get("file_path")
        if file_path and os.path.exists(file_path):
            try:
                os.remove(file_path)
                logger.info(f"Deleted report file: {file_path}")
            except Exception as e:
                logger.warning(f"Failed to delete report file {file_path}: {str(e)}")
        
        # Remove from cache
        del report_status_cache[report_id]
        
        logger.info(f"Report {report_id} deleted successfully")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to delete report: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to delete report"
        )


@router.get("/templates", response_model=Dict[str, Any])
async def list_report_templates(
    user: User = Depends(lambda: check_permission(required_permission="reports:read"))
):
    """
    List available report templates and their configurations.
    
    Requires 'reports:read' permission.
    """
    try:
        report_engine = ReportEngine()
        templates = report_engine.list_available_templates()
        sections = report_engine.list_available_sections()
        
        # Get template details
        template_details = {}
        for template_name in templates:
            try:
                template_config = report_engine.get_template_config(template_name)
                template_details[template_name] = {
                    "name": template_config.name,
                    "description": template_config.description,
                    "output_format": template_config.output_format,
                    "sections": template_config.sections,
                    "localization": template_config.localization
                }
            except Exception as e:
                logger.warning(f"Failed to get config for template {template_name}: {str(e)}")
                template_details[template_name] = {
                    "name": template_name,
                    "description": "Template configuration unavailable",
                    "sections": []
                }
        
        return {
            "templates": template_details,
            "available_sections": sections,
            "supported_formats": ["pdf", "html"]
        }
        
    except Exception as e:
        logger.error(f"Failed to list report templates: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to list report templates"
        )


# Background task functions
async def _generate_report_async(
    report_id: str,
    exercise_result: ExerciseResult,
    request: ReportGenerationRequest
):
    """Background task for report generation."""
    try:
        # Update status to generating
        if report_id in report_status_cache:
            report_status_cache[report_id].update({
                "status": ReportStatus.GENERATING,
                "started_at": datetime.now(),
                "progress_percentage": 10.0,
                "last_updated": datetime.now()
            })
        
        # Initialize report engine
        report_engine = ReportEngine()
        
        # Update progress
        if report_id in report_status_cache:
            report_status_cache[report_id].update({
                "progress_percentage": 30.0,
                "last_updated": datetime.now()
            })
        
        # Create output directory
        reports_dir = Path("generated_reports")
        reports_dir.mkdir(exist_ok=True)
        
        # Generate output filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_extension = ".pdf" if request.output_format == "pdf" else ".html"
        output_filename = f"report_{exercise_result.exercise_id}_{request.template_name}_{timestamp}{file_extension}"
        output_path = reports_dir / output_filename
        
        # Update progress
        if report_id in report_status_cache:
            report_status_cache[report_id].update({
                "progress_percentage": 50.0,
                "last_updated": datetime.now()
            })
        
        # Generate report
        if request.output_format == "pdf":
            # Generate PDF report
            pdf_path = report_engine.generate_pdf_report(
                exercise_result=exercise_result,
                output_path=str(output_path),
                template_name=request.template_name,
                custom_variables=request.custom_variables
            )
            final_path = pdf_path
        else:
            # Generate HTML report
            report_data = report_engine.generate_report(
                exercise_result=exercise_result,
                template_name=request.template_name,
                custom_variables=request.custom_variables,
                output_path=str(output_path),
                output_format="html"
            )
            final_path = str(output_path)
        
        # Update progress
        if report_id in report_status_cache:
            report_status_cache[report_id].update({
                "progress_percentage": 90.0,
                "last_updated": datetime.now()
            })
        
        # Get file size
        file_size = os.path.getsize(final_path) if os.path.exists(final_path) else 0
        
        # Update status to completed
        if report_id in report_status_cache:
            report_status_cache[report_id].update({
                "status": ReportStatus.COMPLETED,
                "completed_at": datetime.now(),
                "progress_percentage": 100.0,
                "file_path": final_path,
                "file_size_bytes": file_size,
                "last_updated": datetime.now()
            })
        
        logger.info(f"Report {report_id} generated successfully: {final_path}")
        
    except Exception as e:
        logger.error(f"Failed to generate report {report_id}: {str(e)}")
        
        # Update status to failed
        if report_id in report_status_cache:
            report_status_cache[report_id].update({
                "status": ReportStatus.FAILED,
                "completed_at": datetime.now(),
                "error_message": str(e),
                "last_updated": datetime.now()
            })