"""
Tests for the LocalizationService class.
"""
import pytest
from datetime import datetime, date
from decimal import D

cla
ss TestEnhancedLocalization:
    """Test cases for enhanced localization features."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.service = LocalizationService()
    
    def test_comprehensive_error_messages(self):
        """Test comprehensive error message translations."""
        error_keys = [
            "exercise_created", "exercise_started", "report_generated",
            "insufficient_permissions", "configuration_error", "network_error"
        ]
        
        for key in error_keys:
            result = self.service.translate(f"api.responses.{key}")
            assert result != f"api.responses.{key}"  # Should be translated
            assert len(result) > 0
    
    def test_field_label_translations(self):
        """Test comprehensive field label translations."""
        field_keys = [
            "exercise_id", "target_config", "ip_ranges", "excluded_ips",
            "authorized_by", "authorization_document", "workflow_id"
        ]
        
        for key in field_keys:
            result = self.service.translate(f"api.fields.{key}")
            assert result != f"api.fields.{key}"  # Should be translated
            assert len(result) > 0
    
    def test_validation_message_interpolation(self):
        """Test validation messages with variable interpolation."""
        # Test min_length with count
        result = self.service.translate("api.validation.min_length", count=8)
        assert "8" in result
        assert "字元" in result
        
        # Test max_length with count
        result = self.service.translate("api.validation.max_length", count=50)
        assert "50" in result
        assert "字元" in result
    
    def test_taiwan_specific_formatting(self):
        """Test Taiwan-specific data formatting."""
        formatter = self.service.formatter
        
        # Test Taiwan phone formatting
        phone_result = formatter.format_phone_number("0912345678")
        assert "-" in phone_result
        
        # Test Taiwan ID formatting
        id_result = formatter.format_taiwan_id("A123456789")
        assert len(id_result) >= 10
    
    def test_localized_security_categories(self):
        """Test security category translations."""
        categories = [
            "network", "web_application", "system", "database",
            "authentication", "authorization", "encryption"
        ]
        
        for category in categories:
            result = self.service.translate(f"security.categories.{category}")
            assert result != f"security.categories.{category}"
            assert len(result) > 0
    
    def test_compliance_translations(self):
        """Test Taiwan compliance framework translations."""
        compliance_items = [
            "pdpa", "cybersecurity_act", "financial_regulations",
            "government_regulations", "iso27001", "nist_framework"
        ]
        
        for item in compliance_items:
            result = self.service.translate(f"security.compliance.{item}")
            assert result != f"security.compliance.{item}"
            assert len(result) > 0
    
    def test_enhanced_api_responses(self):
        """Test enhanced API response translations."""
        # Test exercise-specific responses
        response = self.service.get_api_response("exercise_created")
        assert response["message"] == "演練建立成功"
        
        response = self.service.get_api_response("exercise_started")
        assert response["message"] == "演練開始執行"
        
        response = self.service.get_api_response("report_generated")
        assert response["message"] == "報告生成成功"
    
    def test_validation_messages(self):
        """Test validation message translations."""
        # Test required field validation
        result = self.service.translate("api.validation.required")
        assert result == "此欄位為必填"
        
        # Test email validation
        result = self.service.translate("api.validation.invalid_email")
        assert result == "請輸入有效的電子郵件地址"
        
        # Test length validation with interpolation
        result = self.service.translate("api.validation.min_length", count=5)
        assert "5" in result and "字元" in result


class TestFrontendLocalizationIntegration:
    """Test cases for frontend localization integration."""
    
    def test_frontend_error_messages(self):
        """Test that frontend error messages are comprehensive."""
        # This would be tested in the frontend test suite
        # Here we just verify the backend provides the necessary translations
        service = LocalizationService()
        
        error_keys = [
            "exerciseNotFound", "exerciseAlreadyRunning", "targetUnauthorized",
            "scannerError", "exploitFailed", "persistenceFailed"
        ]
        
        # Convert camelCase to snake_case for backend lookup
        for key in error_keys:
            snake_case_key = ''.join(['_' + c.lower() if c.isupper() else c for c in key]).lstrip('_')
            result = service.translate(f"api.responses.{snake_case_key}")
            assert len(result) > 0
    
    def test_date_format_consistency(self):
        """Test that date formats are consistent between frontend and backend."""
        service = LocalizationService()
        test_date = datetime(2024, 3, 15, 14, 30, 0)
        
        # Backend formatting
        backend_date = service.format_date(test_date, "date")
        backend_datetime = service.format_date(test_date, "datetime")
        
        # Verify format matches expected Taiwan format
        assert "2024年03月15日" in backend_date
        assert "2024年03月15日 14:30:00" in backend_datetime
    
    def test_number_format_consistency(self):
        """Test that number formats are consistent between frontend and backend."""
        service = LocalizationService()
        
        # Test currency formatting
        currency_result = service.format_number(1000, "currency")
        assert "NT$" in currency_result
        
        # Test percentage formatting
        percentage_result = service.format_number(85.5, "percentage")
        assert "%" in percentage_result