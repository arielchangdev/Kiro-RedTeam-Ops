"""
Localization middleware for API responses.
Provides Traditional Chinese localization for all API responses.
"""
from typing import Dict, Any, Optional, Callable
from fastapi import Request, Response
from fastapi.responses import JSONResponse
import json
import logging

from src.services.localization.localization_service import LocalizationService


class LocalizationMiddleware:
    """
    Middleware to localize API responses based on client preferences.
    """
    
    def __init__(self, app):
        """
        Initialize the localization middleware.
        
        Args:
            app: FastAPI application instance
        """
        self.app = app
        self.localization_service = LocalizationService()
        self.logger = logging.getLogger(__name__)
    
    async def __call__(self, request: Request, call_next: Callable) -> Response:
        """
        Process request and localize response if needed.
        
        Args:
            request: Incoming HTTP request
            call_next: Next middleware/handler in chain
            
        Returns:
            Localized HTTP response
        """
        # Get user's preferred locale
        locale = self._get_user_locale(request)
        
        # Add locale to request state for use in handlers
        request.state.locale = locale
        
        # Process the request
        response = await call_next(request)
        
        # Localize response if it's JSON
        if (isinstance(response, JSONResponse) and 
            response.headers.get("content-type", "").startswith("application/json")):
            
            try:
                # Parse response body
                body = json.loads(response.body.decode())
                
                # Localize the response
                localized_body = self._localize_response(body, locale)
                
                # Create new response with localized content
                return JSONResponse(
                    content=localized_body,
                    status_code=response.status_code,
                    headers=dict(response.headers),
                    media_type=response.media_type
                )
                
            except Exception as e:
                self.logger.warning(f"Failed to localize response: {str(e)}")
                # Return original response if localization fails
                return response
        
        return response
    
    def _get_user_locale(self, request: Request) -> str:
        """
        Determine user's preferred locale from request.
        
        Args:
            request: HTTP request
            
        Returns:
            Locale string (e.g., 'zh-TW')
        """
        # Check query parameter first
        locale = request.query_params.get('locale')
        if locale:
            return locale
        
        # Check Accept-Language header
        accept_language = request.headers.get('Accept-Language', '')
        
        # Simple locale detection
        if 'zh-TW' in accept_language or 'zh-tw' in accept_language:
            return 'zh-TW'
        elif 'zh-CN' in accept_language or 'zh-cn' in accept_language:
            return 'zh-CN'
        elif 'en' in accept_language:
            return 'en-US'
        
        # Default to Traditional Chinese
        return 'zh-TW'
    
    def _localize_response(self, response_data: Dict[str, Any], locale: str) -> Dict[str, Any]:
        """
        Localize response data based on locale.
        
        Args:
            response_data: Original response data
            locale: Target locale
            
        Returns:
            Localized response data
        """
        if not isinstance(response_data, dict):
            return response_data
        
        localized_data = response_data.copy()
        
        # Add locale information
        localized_data['locale'] = locale
        
        # Localize common fields
        self._localize_common_fields(localized_data, locale)
        
        # Localize specific data types
        if 'exercises' in localized_data:
            localized_data['exercises'] = [
                self._localize_exercise_data(exercise, locale)
                for exercise in localized_data['exercises']
            ]
        
        if 'findings' in localized_data:
            localized_data['findings'] = [
                self._localize_finding_data(finding, locale)
                for finding in localized_data['findings']
            ]
        
        if 'status' in localized_data:
            localized_data['status_localized'] = self._localize_status(
                localized_data['status'], locale
            )
        
        # Localize error messages
        if 'detail' in localized_data:
            localized_data['detail'] = self._localize_error_message(
                localized_data['detail'], locale
            )
        
        # Localize timestamps
        self._localize_timestamps(localized_data, locale)
        
        return localized_data
    
    def _localize_common_fields(self, data: Dict[str, Any], locale: str) -> None:
        """
        Localize common field names and values.
        
        Args:
            data: Data dictionary to localize
            locale: Target locale
        """
        # Field name mappings
        field_mappings = {
            'name': 'api.fields.name',
            'description': 'api.fields.description',
            'status': 'api.fields.status',
            'created_at': 'api.fields.created_at',
            'updated_at': 'api.fields.updated_at',
            'domain': 'api.fields.domain',
            'severity': 'api.fields.severity',
            'cvss_score': 'api.fields.cvss_score',
            'risk_score': 'api.fields.risk_score'
        }
        
        # Add localized field labels
        for field, translation_key in field_mappings.items():
            if field in data:
                data[f'{field}_label'] = self.localization_service.translate(
                    translation_key, locale
                )
    
    def _localize_exercise_data(self, exercise: Dict[str, Any], locale: str) -> Dict[str, Any]:
        """
        Localize exercise-specific data.
        
        Args:
            exercise: Exercise data
            locale: Target locale
            
        Returns:
            Localized exercise data
        """
        localized_exercise = exercise.copy()
        
        # Localize status
        if 'status' in localized_exercise:
            localized_exercise['status_localized'] = self.localization_service.translate(
                f"exercise.status.{localized_exercise['status'].lower()}", locale
            )
        
        # Localize authorization level
        if 'authorization_level' in localized_exercise:
            level = localized_exercise['authorization_level'].lower()
            localized_exercise['authorization_level_localized'] = self.localization_service.translate(
                f"exercise.authorization_level.{level}", locale
            )
        
        return localized_exercise
    
    def _localize_finding_data(self, finding: Dict[str, Any], locale: str) -> Dict[str, Any]:
        """
        Localize security finding data.
        
        Args:
            finding: Finding data
            locale: Target locale
            
        Returns:
            Localized finding data
        """
        return self.localization_service.localize_security_finding(finding, locale)
    
    def _localize_status(self, status: str, locale: str) -> str:
        """
        Localize status values.
        
        Args:
            status: Status value
            locale: Target locale
            
        Returns:
            Localized status string
        """
        # Try exercise status first
        exercise_status = self.localization_service.translate(
            f"exercise.status.{status.lower()}", locale
        )
        if exercise_status != f"exercise.status.{status.lower()}":
            return exercise_status
        
        # Try general status
        return self.localization_service.translate(
            f"common.status.{status.lower()}", locale
        )
    
    def _localize_error_message(self, message: str, locale: str) -> str:
        """
        Localize error messages.
        
        Args:
            message: Original error message
            locale: Target locale
            
        Returns:
            Localized error message
        """
        # Common error message mappings
        error_mappings = {
            "Exercise not found": "api.responses.not_found",
            "Invalid authentication token": "api.responses.unauthorized",
            "Insufficient permissions": "api.responses.forbidden",
            "Exercise is already running": "api.responses.resource_conflict",
            "Failed to start exercise": "api.responses.operation_failed",
            "Validation error": "api.responses.validation_error",
            "Internal server error": "api.responses.internal_error"
        }
        
        # Try to find exact match
        for english_msg, translation_key in error_mappings.items():
            if english_msg.lower() in message.lower():
                return self.localization_service.translate(translation_key, locale)
        
        # Return original message if no mapping found
        return message
    
    def _localize_timestamps(self, data: Dict[str, Any], locale: str) -> None:
        """
        Add localized timestamp formats.
        
        Args:
            data: Data dictionary
            locale: Target locale
        """
        timestamp_fields = [
            'created_at', 'updated_at', 'started_at', 'completed_at',
            'start_time', 'end_time', 'last_updated', 'timestamp'
        ]
        
        for field in timestamp_fields:
            if field in data and data[field]:
                try:
                    formatted_time = self.localization_service.format_date(
                        data[field], "datetime", locale
                    )
                    data[f'{field}_formatted'] = formatted_time
                except Exception:
                    # Skip if formatting fails
                    pass


def create_localization_middleware():
    """
    Factory function to create localization middleware.
    
    Returns:
        Localization middleware instance
    """
    return LocalizationMiddleware