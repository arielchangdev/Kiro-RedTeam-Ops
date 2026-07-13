"""
Unit tests for PDF generator service.
Tests PDF generation functionality with Traditional Chinese support.
"""
import pytest
import tempfile
import os
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.services.reporting.pdf_generator import (
    PDFGenerator, PDFConfig, ChineseFontManager, PDFStyleManager,
    PDFReportService
)
from src.core.interfaces.data_models import (
    ExerciseResult, SecurityFinding, AttackPath, Recommendation,
    Severity, TargetConfig, ExecutionStep, FindingType
)


class TestChineseFontManager:
    """Test Chinese font management."""
    
    def test_font_manager_initialization(self):
        """Test font manager initialization."""
        font_manager = ChineseFontManager()
        assert not font_manager.fonts_registered
        assert font_manager.available_fonts == {}
    
    def test_register_chinese_fonts_success(self):
        """Test successful font registration."""
        font_manager = ChineseFontManager()
        
        # Mock font registration
        with patch('src.services.reporting.pdf_generator.pdfmetrics.registerFont'), \
             patch('src.services.reporting.pdf_generator.TTFont'), \
             patch('src.services.reporting.pdf_generator.Path.exists', return_value=True):
            
            font_manager.register_chinese_fonts()
            
            assert font_manager.fonts_registered
            assert 'NotoSansCJK' in font_manager.available_fonts
    
    def test_register_chinese_fonts_fallback(self):
        """Test font registration fallback to built-in fonts."""
        font_manager = ChineseFontManager()
        
        # Mock no fonts available
        with patch('src.services.reporting.pdf_generator.Path.exists', return_value=False):
            font_manager.register_chinese_fonts()
            
            assert font_manager.fonts_registered
            assert 'Helvetica' in font_manager.available_fonts
    
    def test_get_font_name(self):
        """Test getting font name."""
        font_manager = ChineseFontManager()
        
        # Test with Chinese font available
        font_manager.available_fonts['NotoSansCJK'] = "test_path"
        assert font_manager.get_font_name() == 'NotoSansCJK'
        
        # Test with fallback font
        font_manager.available_fonts = {'Helvetica': "built-in"}
        assert font_manager.get_font_name() == 'Helvetica'


class TestPDFConfig:
    """Test PDF configuration."""
    
    def test_default_config(self):
        """Test default PDF configuration."""
        config = PDFConfig()
        
        assert config.font_name == "NotoSansCJK"
        assert config.font_size == 12
        assert config.title_font_size == 18
        assert config.header_font_size == 14
        assert config.language == "zh_TW"
        assert not config.include_watermark
    
    def test_custom_config(self):
        """Test custom PDF configuration."""
        config = PDFConfig(
            font_size=14,
            title_font_size=20,
            include_watermark=True,
            watermark_text="測試文件"
        )
        
        assert config.font_size == 14
        assert config.title_font_size == 20
        assert config.include_watermark
        assert config.watermark_text == "測試文件"


class TestPDFStyleManager:
    """Test PDF style management."""
    
    def test_style_manager_initialization(self):
        """Test style manager initialization."""
        config = PDFConfig()
        font_manager = ChineseFontManager()
        font_manager.available_fonts['NotoSansCJK'] = "test_path"
        
        style_manager = PDFStyleManager(config, font_manager)
        
        assert 'Title' in style_manager.styles
        assert 'Heading1' in style_manager.styles
        assert 'Normal' in style_manager.styles
        assert 'Critical' in style_manager.styles
    
    def test_get_severity_style(self):
        """Test getting severity-based styles."""
        config = PDFConfig()
        font_manager = ChineseFontManager()
        font_manager.available_fonts['NotoSansCJK'] = "test_path"
        
        style_manager = PDFStyleManager(config, font_manager)
        
        # Test with Severity enum
        critical_style = style_manager.get_severity_style(Severity.CRITICAL)
        assert critical_style == style_manager.styles['Critical']
        
        # Test with string
        high_style = style_manager.get_severity_style('high')
        assert high_style == style_manager.styles['High']
        
        # Test with unknown severity
        unknown_style = style_manager.get_severity_style('unknown')
        assert unknown_style == style_manager.styles['Normal']


class TestPDFGenerator:
    """Test PDF generator functionality."""
    
    @pytest.fixture
    def sample_report_data(self):
        """Create sample report data for testing."""
        return {
            'metadata': {
                'template_name': 'comprehensive',
                'generated_at': '2024-01-01T12:00:00',
                'exercise_id': 'test-exercise-001',
                'target_name': '測試目標',
                'report_version': '1.0'
            },
            'sections': {
                'executive_summary': {
                    'key_metrics': {
                        'total_findings': 10,
                        'critical_high_findings': 3,
                        'risk_score': 7.5,
                        'success_rate_percentage': 85.0,
                        'coverage_percentage': 90.0
                    },
                    'risk_level': '高風險'
                },
                'findings': {
                    'findings_by_severity': {
                        'critical': [
                            {
                                'id': 'finding-001',
                                'title': '嚴重SQL注入漏洞',
                                'description': '發現SQL注入漏洞',
                                'cvss_score': 9.8,
                                'affected_assets': ['web-server-1'],
                                'discovered_at': '2024-01-01T10:00:00',
                                'remediation': '使用參數化查詢'
                            }
                        ],
                        'high': [],
                        'medium': [],
                        'low': []
                    },
                    'total_findings': 1
                },
                'attack_paths': {
                    'total_paths': 2,
                    'high_probability_paths': 1,
                    'path_summaries': [
                        {
                            'name': '網頁應用程式攻擊路徑',
                            'steps_count': 5,
                            'success_probability_percentage': 85.0,
                            'impact_level': 'critical',
                            'required_privileges': 'none'
                        }
                    ]
                },
                'recommendations': {
                    'total_recommendations': 3,
                    'implementation_timeline': {
                        'immediate': ['修復SQL注入'],
                        'short_term': ['更新系統'],
                        'medium_term': ['加強監控'],
                        'long_term': []
                    },
                    'recommendations': [
                        {
                            'title': '修復SQL注入漏洞',
                            'priority': 'critical',
                            'effort_level': 'medium',
                            'cost_estimate': 'low',
                            'description': '立即修復所有SQL注入漏洞'
                        }
                    ]
                },
                'technical_details': {
                    'timeline_analysis': {
                        'total_duration_seconds': 3600.0,
                        'total_steps': 20,
                        'successful_steps': 17,
                        'failed_steps': 3,
                        'success_rate': 0.85
                    },
                    'module_performance': {
                        'reconnaissance': {
                            'success_rate': 0.9,
                            'average_duration': 120.0
                        },
                        'vulnerability_scan': {
                            'success_rate': 0.8,
                            'average_duration': 300.0
                        }
                    }
                }
            }
        }
    
    def test_pdf_generator_initialization(self):
        """Test PDF generator initialization."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            generator = PDFGenerator()
            
            assert generator.config is not None
            assert generator.font_manager is not None
            assert generator.style_manager is not None
            assert generator.strings is not None
    
    def test_pdf_generator_with_custom_config(self):
        """Test PDF generator with custom configuration."""
        config = PDFConfig(font_size=14, language="en_US")
        
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            generator = PDFGenerator(config)
            
            assert generator.config.font_size == 14
            assert generator.config.language == "en_US"
    
    def test_generate_pdf_from_report_data(self, sample_report_data):
        """Test PDF generation from report data."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'), \
             patch('src.services.reporting.pdf_generator.SimpleDocTemplate') as mock_doc:
            
            # Mock document build
            mock_doc_instance = Mock()
            mock_doc.return_value = mock_doc_instance
            
            generator = PDFGenerator()
            
            with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_file:
                output_path = tmp_file.name
            
            try:
                result = generator.generate_pdf_from_report_data(
                    sample_report_data, 
                    output_path,
                    "comprehensive"
                )
                
                assert result == output_path
                mock_doc_instance.build.assert_called_once()
                
            finally:
                if os.path.exists(output_path):
                    os.unlink(output_path)
    
    @pytest.mark.skipif(
        True,  # Skip WeasyPrint tests on Windows due to system dependencies
        reason="WeasyPrint not available on Windows"
    )
    def test_generate_pdf_from_html(self):
        """Test PDF generation from HTML."""
        html_content = """
        <html>
        <head><title>測試報告</title></head>
        <body>
            <h1>安全評估報告</h1>
            <p>這是一個測試報告。</p>
        </body>
        </html>
        """
        
        with patch.object(ChineseFontManager, 'register_chinese_fonts'), \
             patch('src.services.reporting.pdf_generator.HTML') as mock_html:
            
            # Mock WeasyPrint HTML class
            mock_html_instance = Mock()
            mock_html.return_value = mock_html_instance
            
            generator = PDFGenerator()
            
            with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_file:
                output_path = tmp_file.name
            
            try:
                result = generator.generate_pdf_from_html(html_content, output_path)
                
                assert result == output_path
                mock_html.assert_called_once_with(string=html_content)
                mock_html_instance.write_pdf.assert_called_once()
                
            finally:
                if os.path.exists(output_path):
                    os.unlink(output_path)
    
    def test_generate_pdf_from_html_without_weasyprint(self):
        """Test PDF generation from HTML when WeasyPrint is not available."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'), \
             patch('src.services.reporting.pdf_generator.WEASYPRINT_AVAILABLE', False):
            
            generator = PDFGenerator()
            
            with pytest.raises(RuntimeError, match="WeasyPrint is not available"):
                generator.generate_pdf_from_html("<html></html>", "test.pdf")
    
    def test_create_title_page(self, sample_report_data):
        """Test title page creation."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            generator = PDFGenerator()
            
            title_content = generator._create_title_page(sample_report_data)
            
            assert len(title_content) > 0
            # Should contain title, metadata table, and disclaimer
            assert len(title_content) >= 3
    
    def test_create_table_of_contents(self, sample_report_data):
        """Test table of contents creation."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            generator = PDFGenerator()
            
            # Test comprehensive template
            toc_content = generator._create_table_of_contents(sample_report_data, "comprehensive")
            assert len(toc_content) > 0
            
            # Test executive template
            toc_content = generator._create_table_of_contents(sample_report_data, "executive")
            assert len(toc_content) > 0
            
            # Test technical template
            toc_content = generator._create_table_of_contents(sample_report_data, "technical")
            assert len(toc_content) > 0
    
    def test_create_executive_summary_section(self, sample_report_data):
        """Test executive summary section creation."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            generator = PDFGenerator()
            
            section_data = sample_report_data['sections']['executive_summary']
            content = generator._create_executive_summary_section(section_data)
            
            assert len(content) > 0
    
    def test_create_findings_section(self, sample_report_data):
        """Test findings section creation."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            generator = PDFGenerator()
            
            section_data = sample_report_data['sections']['findings']
            content = generator._create_findings_section(section_data)
            
            assert len(content) > 0
    
    def test_create_attack_paths_section(self, sample_report_data):
        """Test attack paths section creation."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            generator = PDFGenerator()
            
            section_data = sample_report_data['sections']['attack_paths']
            content = generator._create_attack_paths_section(section_data)
            
            assert len(content) > 0
    
    def test_create_recommendations_section(self, sample_report_data):
        """Test recommendations section creation."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            generator = PDFGenerator()
            
            section_data = sample_report_data['sections']['recommendations']
            content = generator._create_recommendations_section(section_data)
            
            assert len(content) > 0
    
    def test_create_technical_details_section(self, sample_report_data):
        """Test technical details section creation."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            generator = PDFGenerator()
            
            section_data = sample_report_data['sections']['technical_details']
            content = generator._create_technical_details_section(section_data)
            
            assert len(content) > 0
    
    def test_get_severity_chinese(self):
        """Test Chinese severity translation."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            generator = PDFGenerator()
            
            assert generator._get_severity_chinese('critical') == '極高風險'
            assert generator._get_severity_chinese('high') == '高風險'
            assert generator._get_severity_chinese('medium') == '中等風險'
            assert generator._get_severity_chinese('low') == '低風險'
            assert generator._get_severity_chinese('info') == '資訊'
            assert generator._get_severity_chinese('unknown') == 'unknown'
    
    def test_chinese_strings(self):
        """Test Chinese localization strings."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            generator = PDFGenerator()
            
            strings = generator._get_chinese_strings()
            
            assert '報告' in strings['report_title']
            assert '摘要' in strings['executive_summary']
            assert '發現' in strings['security_findings']
            assert '路徑' in strings['attack_paths']
            assert '建議' in strings['recommendations']


class TestPDFReportService:
    """Test PDF report service."""
    
    def test_service_initialization(self):
        """Test service initialization."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            service = PDFReportService()
            
            assert service.pdf_generator is not None
    
    def test_service_with_custom_config(self):
        """Test service with custom configuration."""
        config = PDFConfig(font_size=14)
        
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            service = PDFReportService(config)
            
            assert service.pdf_generator.config.font_size == 14
    
    def test_generate_pdf_report(self):
        """Test PDF report generation through service."""
        report_data = {
            'metadata': {'exercise_id': 'test'},
            'sections': {}
        }
        
        with patch.object(ChineseFontManager, 'register_chinese_fonts'), \
             patch.object(PDFGenerator, 'generate_pdf_from_report_data') as mock_generate:
            
            mock_generate.return_value = "test_output.pdf"
            
            service = PDFReportService()
            result = service.generate_pdf_report(report_data, "test_output.pdf")
            
            assert result == "test_output.pdf"
            mock_generate.assert_called_once_with(report_data, "test_output.pdf", "comprehensive")
    
    def test_generate_pdf_from_html_service(self):
        """Test HTML to PDF generation through service."""
        html_content = "<html><body>Test</body></html>"
        
        with patch.object(ChineseFontManager, 'register_chinese_fonts'), \
             patch.object(PDFGenerator, 'generate_pdf_from_html') as mock_generate:
            
            mock_generate.return_value = "test_output.pdf"
            
            service = PDFReportService()
            result = service.generate_pdf_from_html(html_content, "test_output.pdf")
            
            assert result == "test_output.pdf"
            mock_generate.assert_called_once_with(html_content, "test_output.pdf")
    
    def test_get_supported_formats(self):
        """Test getting supported formats."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            service = PDFReportService()
            
            formats = service.get_supported_formats()
            
            assert "comprehensive" in formats
            assert "executive" in formats
            assert "technical" in formats
    
    def test_validate_config(self):
        """Test configuration validation."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            service = PDFReportService()
            
            # Test successful validation
            assert service.validate_config() is True
    
    def test_validate_config_failure(self):
        """Test configuration validation failure."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'):
            service = PDFReportService()
            
            # Mock validation failure
            with patch.object(service.pdf_generator.font_manager, 'register_chinese_fonts', side_effect=Exception("Font error")):
                # Test validation failure
                assert service.validate_config() is False


class TestPDFGeneratorIntegration:
    """Integration tests for PDF generator."""
    
    @pytest.fixture
    def complete_exercise_result(self):
        """Create a complete exercise result for testing."""
        target_config = TargetConfig(
            id="target-001",
            name="測試目標系統",
            domain="example.com",
            ip_ranges=["192.168.1.0/24"],
            excluded_ips=["192.168.1.1"],
            authorized_by="測試人員",
            authorization_document="auth-001.pdf",
            test_scope={"web_apps": True, "network": True},
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
        
        findings = [
            SecurityFinding(
                id="finding-001",
                title="SQL注入漏洞",
                description="在登入頁面發現SQL注入漏洞",
                severity=Severity.CRITICAL,
                finding_type=FindingType.VULNERABILITY,
                cvss_score=9.8,
                affected_assets=["web-server-1"],
                exploit_proof="' OR 1=1 --",
                remediation="使用參數化查詢",
                references=["CVE-2023-1234"],
                module_source="web_scanner",
                discovered_at=datetime.now()
            )
        ]
        
        attack_paths = [
            AttackPath(
                id="path-001",
                name="網頁應用程式攻擊",
                description="通過SQL注入獲得系統存取權限",
                steps=[
                    {"action": "scan_target", "description": "掃描目標系統"},
                    {"action": "exploit_sqli", "description": "利用SQL注入漏洞"},
                    {"action": "escalate_privileges", "description": "提升權限"}
                ],
                success_probability=0.85,
                impact_level=Severity.CRITICAL,
                required_privileges="none",
                detection_difficulty="low"
            )
        ]
        
        recommendations = [
            Recommendation(
                id="rec-001",
                title="修復SQL注入漏洞",
                description="立即修復所有SQL注入漏洞",
                priority=Severity.CRITICAL,
                effort_level="medium",
                cost_estimate="low",
                implementation_steps=["審查程式碼", "使用參數化查詢", "測試修復"],
                expected_outcome="消除SQL注入風險"
            )
        ]
        
        execution_timeline = [
            ExecutionStep(
                step_id="step-001",
                module_name="reconnaissance",
                action="port_scan",
                target="192.168.1.0/24",
                duration=120.0,
                status="success",
                result_summary="Found 2 open ports on target network",
                details={"open_ports": [80, 443]}
            )
        ]
        
        return ExerciseResult(
            exercise_id="exercise-001",
            target_config=target_config,
            execution_timeline=execution_timeline,
            findings=findings,
            attack_paths=attack_paths,
            recommendations=recommendations,
            risk_score=7.5,
            status="completed",
            modules_executed=["reconnaissance", "vulnerability_scan"],
            coverage_percentage=85.0,
            success_rate=0.9,
            created_at=datetime.now(),
            updated_at=datetime.now()
        )
    
    def test_end_to_end_pdf_generation(self, complete_exercise_result):
        """Test end-to-end PDF generation with real data."""
        with patch.object(ChineseFontManager, 'register_chinese_fonts'), \
             patch('src.services.reporting.pdf_generator.SimpleDocTemplate') as mock_doc:
            
            # Mock document build
            mock_doc_instance = Mock()
            mock_doc.return_value = mock_doc_instance
            
            # Create report data (simulating report engine output)
            report_data = {
                'metadata': {
                    'exercise_id': complete_exercise_result.exercise_id,
                    'target_name': complete_exercise_result.target_config.name,
                    'generated_at': datetime.now().isoformat(),
                    'report_version': '1.0'
                },
                'sections': {
                    'executive_summary': {
                        'key_metrics': {
                            'total_findings': len(complete_exercise_result.findings),
                            'critical_high_findings': 1,
                            'risk_score': complete_exercise_result.risk_score,
                            'success_rate_percentage': complete_exercise_result.success_rate * 100,
                            'coverage_percentage': complete_exercise_result.coverage_percentage
                        },
                        'risk_level': '高風險'
                    }
                }
            }
            
            service = PDFReportService()
            
            with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp_file:
                output_path = tmp_file.name
            
            try:
                result = service.generate_pdf_report(report_data, output_path, "executive")
                
                assert result == output_path
                mock_doc_instance.build.assert_called_once()
                
            finally:
                if os.path.exists(output_path):
                    os.unlink(output_path)


if __name__ == "__main__":
    pytest.main([__file__])